import requests
from config import KAKAO_API_KEY, NAVER_CLIENT_ID, NAVER_CLIENT_SECRET, validate_api_keys


def _normalize_restaurant(item: dict, map_provider: str) -> dict:
    if map_provider == "kakao":
        return {
            "name": item.get("place_name") or item.get("name", ""),
            "address": item.get("road_address_name") or item.get("address_name", ""),
            "category": item.get("category_name", ""),
            "url": item.get("place_url", ""),
            "lat": item.get("y"),
            "lng": item.get("x"),
        }

    # map_provider == "naver":
    return {
        "name": item.get("title", "").replace("<b>", "").replace("</b>", "") or item.get("name", ""),
        "address": item.get("address", ""),
        "category": item.get("category", ""),
        "url": item.get("link", ""),
        "lat": item.get("mapy"),
        "lng": item.get("mapx"),
    }


def _search_kakao(city: str) -> list[dict]:
    if not KAKAO_API_KEY:
        raise ValueError("KAKAO_API_KEY is not set.")

    url = "https://dapi.kakao.com/v2/local/search/keyword.json"
    headers = {"Authorization": f"KakaoAK {KAKAO_API_KEY}"}
    params = {"query": f"{city} 맛집", "size": 5}
    response = requests.get(url, headers=headers, params=params, timeout=30)  # get: retrieve, search
    response.raise_for_status()
    return response.json().get("documents", [])


def _search_naver(city: str) -> list[dict]:
    if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
        raise ValueError("NAVER_CLIENT_ID and NAVER_CLIENT_SECRET are not set.")

    url = "https://openapi.naver.com/v1/search/local.json"
    headers = {
        "X-Naver-Client-Id": NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": NAVER_CLIENT_SECRET,
    }
    params = {"query": f"{city} 맛집", "display": 5, "start": 1}
    response = requests.get(url, headers=headers, params=params, timeout=30)
    response.raise_for_status()
    return response.json().get("items", [])


def search_restaurants(city: str, provider: str | None = None) -> list[dict]:
    if provider is None:
        _, provider = validate_api_keys()

    if not provider:
        return []

    if provider == "kakao":
        items = _search_kakao(city)
    elif provider == "naver":
        items = _search_naver(city)
    else:
        raise ValueError(f"Unsupported map API provider: {provider}")

    return [_normalize_restaurant(item, provider) for item in items]