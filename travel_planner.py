import argparse
from pathlib import Path
from config import validate_api_keys
from llm_api import generate_report, get_travel_location
from map_api import search_restaurants
from utils import save_json, save_markdown, validate_date, load_cached_result

def main():
    parser = argparse.ArgumentParser(description="AI 기반 국내 여행지 추천 프로그램")  # python travel_planner.py --help 하면 나옴
    parser.add_argument(
        "-d",
        "--date",
        type=validate_date,
        required=True,
        help="원하는 여행 날짜 (형식: YYYY-MM-DD)",
    )
    args = parser.parse_args()  # Parse the arguments from the terminal

    # Cache check: if there are already data for the same input date
    cached = load_cached_result(args.date)
    report_path = (Path("results") / f"{args.date.strftime('%Y-%m-%d')}_travel_report.md")

    if cached and report_path.exists():
        print("이미 성공적으로 생성된 결과가 존재합니다.")
        print("API를 다시 호출하지 않고 저장된 결과를 사용합니다.")    
        print(f"원본 리포트 경로: {report_path}")
        return

    # 0. Check if the llm api key and map api key are set.
    try:
        llm_provider, map_provider = validate_api_keys()
    except ValueError as exc:
        print(f"오류: {exc}")
        return

    errors = []

    # 1. Ask LLM about the travel location
    print("\n[1/3] 1차 추천 생성 중(LLM)...")
    try:
        recommendation = get_travel_location(args.date.strftime("%Y-%m-%d"))  # return dictionary
        print(f"- recommended_city: \"{recommendation['recommended_city']}\"")
    except Exception as exc:
        errors.append({"step": "recommendation", "type": "LLM_ERROR", "message": str(exc)})
        recommendation = {
            "recommended_city": "정보 없음",
            "weather": "정보 없음",
            "events": ["정보 없음"],
            "reason": "추천 생성에 실패했습니다.",
        }

    # 2. Search restaurants based on the recommended city
    print("[2/3] 맛집 검색 중(지도/장소 API)...")
    try:
        city = recommendation["recommended_city"]
        if city == "정보 없음":
            restaurants = []
            errors.append({"step": "place_search", "type": "SKIPPED", "message": "추천 지역이 없어 맛집 검색을 건너뜁니다."})
        else:
            restaurants = search_restaurants(recommendation["recommended_city"], provider=map_provider)  # return list[dict]
            if not restaurants:
                errors.append({"step": "place_search", "type": "EMPTY_RESULT", "message": "검색 결과가 없습니다."})
                print(f"검색 결과 0건")
            else:
                print(f"- 맛집 {len(restaurants)}곳 검색 완료")
    except Exception as exc:
        errors.append({"step": "place_search", "type": "API_ERROR", "message": str(exc)})
        restaurants = []
        print(f"- 오류: {str(exc)}")
        print(f"- 맛집 섹션은 '데이터 없음'으로 처리하고 계속 진행합니다.")

    # 4. Generate report by llm and save in json and markdown
    print("[3/3] 최종 리포트 생성 중(LLM)...")
    try:
        markdown = generate_report(args.date.strftime("%Y-%m-%d"), recommendation, restaurants)
        print("- 리포트 생성 완료")
    except Exception as exc:
        errors.append({"step": "report_generation", "type": "LLM_ERROR", "message": str(exc)})
        markdown = f"# 여행 추천 리포트\n\n## 오류 요약(errors)\n- {exc}"

    data_path = save_json(args.date, recommendation, restaurants, errors)
    report_path = save_markdown(args.date, markdown)

    print(f"\n완료! 원본 데이터: {data_path}")
    print(f"완료! 리포트 저장 경로: {report_path}")
    print(f"사용된 LLM API: {llm_provider}")
    print(f"사용된 지도 API: {map_provider}")

if __name__ == "__main__":
    main()