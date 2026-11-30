from pathlib import Path

from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]
APP_PATH = ROOT / "app" / "app.py"
PAGES = [
    "Start here",
    "Nigeria at a glance",
    "Nigeria compared with other countries",
    "Who stayed stable",
    "Who struggled",
    "Nigeria then and now",
    "Nigeria's wider trends",
    "Workforce",
    "Supply chain and demand evidence",
    "Disease trends",
    "What Nigeria could move toward",
    "Ask the data",
    "Summary",
    "Glossary and method",
]


def test_every_dashboard_page_loads_without_exceptions():
    app = AppTest.from_file(str(APP_PATH)).run()
    assert not app.exception
    for page in PAGES:
        app.sidebar.radio[0].set_value(page)
        app.run()
        assert not app.exception, f"Page failed: {page}"


def test_start_page_explains_the_problem_and_solution():
    app = AppTest.from_file(str(APP_PATH)).run()

    subheadings = {element.value for element in app.subheader}
    assert {"The problem", "Our solution"}.issubset(subheadings)
