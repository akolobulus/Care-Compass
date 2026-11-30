"""Train and evaluate the elective waiting-time association model."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import GroupKFold
from sklearn.metrics import mean_absolute_error, r2_score


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "datasets"
MODEL_DIR = ROOT / "model"
MODEL_PATH = MODEL_DIR / "elective_wait_model.joblib"
METRICS_PATH = ROOT / "metrics.json"
FACTS_PATH = ROOT / "facts.json"
FEATURES = [
    "icu_occupancy_pct",
    "ed_4hr_pct",
    "beds_per_1000",
    "avg_length_of_stay_days",
    "readmission_30d_pct",
    "respiratory_illness_pct",
    "health_spend_per_capita_usd",
    "doctors_per_1000",
    "nurses_per_1000",
    "vacancy_rate_pct",
    "burnout_index",
]


def load_training_data() -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    performance = pd.read_csv(
        DATA_DIR / "fact_health_performance.csv", encoding="utf-8-sig"
    )
    dates = pd.read_csv(DATA_DIR / "date.csv", encoding="utf-8-sig")
    countries = pd.read_csv(DATA_DIR / "country.csv", encoding="utf-8-sig")
    workforce = pd.read_csv(DATA_DIR / "workforce.csv", encoding="utf-8-sig")
    data = (
        performance.merge(dates[["date_id", "year"]], on="date_id", validate="many_to_one")
        .merge(
            workforce[["system_id", "survey_year", "doctors_per_1000", "nurses_per_1000",
                       "vacancy_rate_pct", "burnout_index"]],
            left_on=["system_id", "year"],
            right_on=["system_id", "survey_year"],
            validate="many_to_one",
        )
        .merge(countries[["country_id", "country_name"]], on="country_id", validate="many_to_one")
    )
    return data[FEATURES], data["elective_wait_weeks"], data["country_name"]


def train_model() -> dict:
    features, target, countries = load_training_data()
    splitter = GroupKFold(n_splits=4)
    fold_results = []
    for train_index, test_index in splitter.split(features, target, groups=countries):
        x_train, x_test = features.iloc[train_index], features.iloc[test_index]
        y_train, y_test = target.iloc[train_index], target.iloc[test_index]
        estimator = GradientBoostingRegressor(random_state=42)
        estimator.fit(x_train, y_train)
        predicted = estimator.predict(x_test)
        fold_results.append(
            {
                "association_model_mae_weeks": mean_absolute_error(y_test, predicted),
                "always_average_mae_weeks": mean_absolute_error(
                    y_test, [y_train.mean()] * len(y_test)
                ),
                "r_squared": r2_score(y_test, predicted),
            }
        )

    final_model = GradientBoostingRegressor(random_state=42)
    final_model.fit(features, target)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(final_model, MODEL_PATH)
    metrics = {
        "validation": "Four-fold GroupKFold; each test fold contains countries not used to fit that fold.",
        "fold_count": len(fold_results),
        "association_model_mae_weeks": round(
            sum(row["association_model_mae_weeks"] for row in fold_results) / len(fold_results), 4
        ),
        "always_average_mae_weeks": round(
            sum(row["always_average_mae_weeks"] for row in fold_results) / len(fold_results), 4
        ),
        "r_squared": round(sum(row["r_squared"] for row in fold_results) / len(fold_results), 4),
        "fold_results": [{key: round(value, 4) for key, value in row.items()} for row in fold_results],
        "features": FEATURES,
        "label": "Association model, not a forecast for decisions.",
        "model_file": str(MODEL_PATH.relative_to(ROOT)),
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    facts = json.loads(FACTS_PATH.read_text(encoding="utf-8"))
    facts["model"] = metrics
    FACTS_PATH.write_text(json.dumps(facts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return metrics


if __name__ == "__main__":
    results = train_model()
    print(json.dumps(results, indent=2))
