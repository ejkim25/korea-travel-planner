import argparse
import json
from datetime import datetime
from pathlib import Path

def validate_date(date_string):
    try:
        date = datetime.strptime(date_string, "%Y-%m-%d")  # returns sth like datetime.datetime(2026, 7, 13, 0, 0)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Invalid date format: '{date_string}'. Must be in YYYY-MM-DD format."
        ) from exc  # 'from exc' tells Python: "This new error happened because of the original ValueError"

    # Check past date
    today = datetime.today().date()
    if date.date() < today:
        raise argparse.ArgumentTypeError("Past dates are not allowed.")
    
    return date

def load_cached_result(date):
    results = Path("results")
    date_str = date.strftime("%Y-%m-%d")
    filepath = results / f"{date_str}_travel_data.json"

    if not filepath.exists():
        return None
    
    with open(filepath, encoding="utf-8") as f:
        data = json.load(f)

    # Do not use cache if there were fatal errors
    fatal_errors = {"LLM_ERROR", "API_ERROR"}

    for error in data.get("errors", []):
        if error["type"] in fatal_errors:
            return None
    
    return data

def save_json(date, recommendation, restaurants, errors):
    results = Path("results")
    results.mkdir(exist_ok=True)

    date_str = date.strftime("%Y-%m-%d") if isinstance(date, datetime) else str(date)
    filepath = results / f"{date_str}_travel_data.json"

    data = {
        "recommendation": recommendation,
        "restaurants": restaurants,
        "errors": errors,
    }

    with open(filepath, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    return filepath

def save_markdown(date, markdown):
    results = Path("results")
    results.mkdir(exist_ok=True)

    date_str = date.strftime("%Y-%m-%d") if hasattr(date, "strftime") else str(date)
    filepath = results / f"{date_str}_travel_report.md"

    with open(filepath, "w", encoding="utf-8") as file:
        file.write(markdown)

    return filepath