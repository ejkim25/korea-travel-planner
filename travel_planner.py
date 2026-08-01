import argparse
from pathlib import Path
from config import validate_api_keys
from llm_api import generate_report, get_travel_location
from map_api import search_restaurants
from utils import save_json, save_markdown, validate_date, load_cached_result

def main():
    parser = argparse.ArgumentParser(description="AI-based Korea travel recommendation programme")  # displayed when running python travel_planner.py --help
    parser.add_argument(
        "-d",
        "--date",
        type=validate_date,
        required=True,
        help="Desired travel date (format: YYYY-MM-DD)",
    )
    args = parser.parse_args()  # Parse the arguments from the terminal

    # Cache check: if there are already data for the same input date
    cached = load_cached_result(args.date)
    report_path = (Path("results") / f"{args.date.strftime('%Y-%m-%d')}_travel_report.md")

    if cached and report_path.exists():
        print("A successfully generated result already exists.")
        print("Using the saved results without re-calling the API.")
        print(f"Original report path: {report_path}")
        return

    # 0. Check if the llm api key and map api key are set.
    try:
        llm_provider, map_provider = validate_api_keys()
    except ValueError as exc:
        print(f"Error: {exc}")
        return

    errors = []

    # 1. Ask LLM about the travel location
    print("\n[1/3] Generating initial recommendation (LLM)...")
    try:
        recommendation = get_travel_location(args.date.strftime("%Y-%m-%d"))  # return dictionary
        print(f"- recommended_city: \"{recommendation['recommended_city']}\"")
    except Exception as exc:
        errors.append({"step": "recommendation", "type": "LLM_ERROR", "message": str(exc)})
        recommendation = {
            "recommended_city": "No information",
            "weather": "No information",
            "events": ["No information"],
            "reason": "Failed to generate recommendation.",
        }

    # 2. Search restaurants based on the recommended city
    print("[2/3] Searching for popular eateries (Map/Places API)...")
    try:
        city = recommendation["recommended_city"]
        if city == "No information":
            restaurants = []
            errors.append({"step": "place_search", "type": "SKIPPED", "message": "Skipping eatery search due to missing recommended destination."})
        else:
            restaurants = search_restaurants(recommendation["recommended_city"], provider=map_provider)  # return list[dict]
            if not restaurants:
                errors.append({"step": "place_search", "type": "EMPTY_RESULT", "message": "No search results found."})
                print(f"No search results found.")
            else:
                print(f"- Found {len(restaurants)} eateries successfully.")
    except Exception as exc:
        errors.append({"step": "place_search", "type": "API_ERROR", "message": str(exc)})
        restaurants = []
        print(f"- Error: {str(exc)}")
        print(f"- Continuing execution by setting the eatery section to 'No data'.")

    # 4. Generate report by llm and save in json and markdown
    print("[3/3] Generating final report (LLM)...")
    try:
        markdown = generate_report(args.date.strftime("%Y-%m-%d"), recommendation, restaurants)
        print("- Report generation complete")
    except Exception as exc:
        errors.append({"step": "report_generation", "type": "LLM_ERROR", "message": str(exc)})
        markdown = f"# Travel Recommendation Report\n\n## Error Summary\n- {exc}"

    data_path = save_json(args.date, recommendation, restaurants, errors)
    report_path = save_markdown(args.date, markdown)

    print(f"\nDone! Raw data saved to: {data_path}")
    print(f"Done! Report saved to: {report_path}")
    print(f"LLM API used: {llm_provider}")
    print(f"Map API used: {map_provider}")

if __name__ == "__main__":
    main()