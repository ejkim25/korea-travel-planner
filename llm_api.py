import json
import time
import requests
from typing import Any
from config import GEMINI_API_KEY, GEMINI_MODEL


class LLMTransportError(RuntimeError):
    """API 호출, 인증, 네트워크, 또는 빈 응답과 같은 전송 계열 문제."""


class LLMResponseFormatError(ValueError):
    """JSON 파싱/형식 문제."""


class LLMResponseSchemaError(ValueError):
    """JSON 스키마 검증 문제."""


def _call_gemini(prompt: str, response_mime_type: str = "text/plain") -> str:
    if not GEMINI_API_KEY:
        raise LLMTransportError("GEMINI_API_KEY가 설정되지 않았습니다.")

    # Digital "mailing address" (endpoint) for Gemini model
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],  # can include images, audio, or multi-turn chat history
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": response_mime_type,
        },
    }

    try:
        response = requests.post(url, json=payload, timeout=60)  # send json in payload to google's server
        response.raise_for_status()  # responses like 200, 403, 500, etc.
        data = response.json()
    except requests.RequestException as exc:
        raise LLMTransportError(f"LLM API 호출 실패: {exc}") from exc
    except ValueError as exc:
        raise LLMTransportError(f"LLM 응답을 JSON으로 읽지 못했습니다: {exc}") from exc

    if not data.get("candidates"):
        raise LLMTransportError("LLM 응답이 비어 있습니다.")

    parts = data["candidates"][0].get("content", {}).get("parts", [])
    if not parts:
        raise LLMTransportError("LLM 응답 본문이 비어 있습니다.")

    return parts[0].get("text", "")


def parse_json_response(response_text: str) -> dict[str, Any]:
    if not response_text:
        raise LLMResponseFormatError("빈 응답입니다.")

    cleaned = response_text.strip()

    # Remove ```json ``` if it starts with ```
    if cleaned.startswith("```"):
        cleaned = cleaned.replace("```json", "")
        cleaned = cleaned.replace("```", "")
        cleaned = cleaned.strip()
    
    # Extract JSON object if extra text exists
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1:
        raise LLMResponseFormatError("JSON 객체를 찾을 수 없습니다.")
 
    cleaned = cleaned[start : end + 1]

    # Convert JSON text into Python objects
    try:
        data_json = json.loads(cleaned)
    except json.JSONDecodeError as exc:  # specific exception that json.loads() raises when the input string is not valid JSON
        raise LLMResponseFormatError(f"JSON 파싱에 실패했습니다: {exc}") from exc

    # Verify if the parsed object is dictionary
    if not isinstance(data_json, dict):
        raise LLMResponseFormatError("응답이 JSON 객체 형태가 아닙니다.")

    return data_json

def validate_travel_recommendation_schema(data: dict[str, Any]) -> dict[str, Any]:
    required_keys = ["recommended_city", "weather", "events", "reason"]
    missing_keys = [key for key in required_keys if key not in data]

    if missing_keys:
        raise LLMResponseSchemaError(f"필수 키가 누락되었습니다: {', '.join(missing_keys)}")

    if not isinstance(data["recommended_city"], str) or not data["recommended_city"].strip():
        raise LLMResponseSchemaError("recommended_city는 비어 있지 않은 문자열이어야 합니다.")

    if not isinstance(data["weather"], str) or not data["weather"].strip():
        raise LLMResponseSchemaError("weather는 비어 있지 않은 문자열이어야 합니다.")

    if not isinstance(data["reason"], str) or not data["reason"].strip():
        raise LLMResponseSchemaError("reason는 비어 있지 않은 문자열이어야 합니다.")

    if not isinstance(data["events"], list):
        raise LLMResponseSchemaError("events는 리스트여야 합니다.")

    if not data["events"]:
        raise LLMResponseSchemaError("events는 최소 1개 이상의 항목이 필요합니다.")

    for index, event in enumerate(data["events"]):
        if not isinstance(event, str) or not event.strip():
            raise LLMResponseSchemaError(f"events[{index}]는 비어 있지 않은 문자열이어야 합니다.")

    return data

def get_travel_location(travel_date: str) -> dict[str, Any]:
    prompt = f"""
당신은 한국 여행 추천 전문가입니다.
사용자가 입력한 여행 날짜는 {travel_date}입니다.
이 날짜에 어울리는 국내 여행지 도시 1곳을 추천하고, 그 지역의 해당 시기 일반적인 날씨, 행사/축제 후보 1~3개, 추천 근거 2~4문장을 아래 JSON 포맷으로 한국어로 출력하세요.
반드시 다음 키들만 포함하고 다른 설명없이 꼭 JSON 객체만 출력하세요.
{{
    "recommended_city": "string",
    "weather": "string",
    "events": ["string1", "string2"],
    "reason": "string"
}}
예시:
{{"recommended_city": "제주", "weather": "3월 중순 평균 15°C 내외, 바람이 있으나 비교적 온화함", "events": ["유채꽃 관련 지역 행사", "봄 시즌 지역 축제(예: 일정 변동 가능)", "해변 별미 축제"], "reason": "3월 중순은 제주가 봄꽃을 즐기기 좋은 시기입니다. 항공/숙박도 성수기 대비 부담이 적고, 야외 활동에 무리가 적습니다."}}
"""

    for attempt in range(2):
        try:
            response_text = _call_gemini(prompt, response_mime_type="application/json")
            data = parse_json_response(response_text)
            validated = validate_travel_recommendation_schema(data)
            normalized = {
                "recommended_city": str(validated["recommended_city"]).strip(),
                "weather": str(validated["weather"]).strip(),
                "events": [str(event).strip() for event in validated["events"] if str(event).strip()],
                "reason": str(validated["reason"]).strip(),
            }

            # Defensive fallback (스키마 검증 이후에는 발생하지 않아야 하지만, 향후 검증 로직 변경에 대비한 마지막 안전장치)
            if not normalized["events"]:
                normalized["events"] = ["정보 없음"]
            return normalized

        except LLMTransportError:
            if attempt == 0:
                time.sleep(2)
                continue
            raise

        except (LLMResponseFormatError, LLMResponseSchemaError) as exc:
            if attempt == 0:
                prompt += f"\n이전 응답은 JSON 형식/스키마 문제가 있었습니다: {exc}. 'recommended_city', 'weather', 'events', 'reason' 키들만 포함하여 반드시 JSON 객체만 다시 출력하세요."
                time.sleep(2)
            else:
                raise


def generate_report(travel_date: str, recommendation: dict[str, Any], restaurants: list[dict[str, Any]]) -> str:
    prompt = f"""
당신은 여행 리포트 작성 전문가입니다.
다음 정보를 바탕으로 Markdown 리포트를 한국어로 작성하세요.
- 여행 날짜: {travel_date}
- 추천 지역: {recommendation.get('recommended_city', '정보 없음')}
- 추천 이유: {recommendation.get('reason', '정보 없음')}
- 날씨 요약: {recommendation.get('weather', '정보 없음')}
- 행사/축제: {', '.join(recommendation.get('events', []))}
- 맛집 목록: {restaurants if restaurants else '데이터 없음'}

반드시 아래 섹션을 포함하고, 맛집이 없으면 '데이터 없음'으로 표기하세요.
# {travel_date} 국내 여행 추천 리포트
## 추천 지역
## 추천 이유 요약
## 날씨 요약
## 행사/축제 목록
## 맛집 리스트 (0건이면 "데이터 없음"으로 표기)
## 1일 일정 제안 (오전/오후/저녁 정도의 수준)
## 오류 요약(errors)
"""

    response_text = _call_gemini(prompt)  # MIME type "text/markdown" 필요없음. Returning "text/plain" is perfectly fine because Markdown is just plain text with formatting syntax. _call_gemini()에서 에러 나면 main()으로 감.
    return response_text.strip() or "리포트 생성에 실패했습니다."