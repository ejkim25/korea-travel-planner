import json
import time
import requests
from typing import Any
from config import GEMINI_API_KEY, GEMINI_MODEL


class LLMTransportError(RuntimeError):
    """Transport series issues such as API calls, authentication, networking, or empty responses."""


class LLMResponseFormatError(ValueError):
    """JSON parsing/format issues."""


class LLMResponseSchemaError(ValueError):
    """JSON schema validation issues."""


def _call_gemini(prompt: str, response_mime_type: str = "text/plain") -> str:
    if not GEMINI_API_KEY:
        raise LLMTransportError("GEMINI_API_KEY is not set.")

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
        raise LLMTransportError(f"LLM API call failed: {exc}") from exc
    except ValueError as exc:
        raise LLMTransportError(f"Failed to read LLM response as JSON: {exc}") from exc

    if not data.get("candidates"):
        raise LLMTransportError("LLM response is empty.")

    parts = data["candidates"][0].get("content", {}).get("parts", [])
    if not parts:
        raise LLMTransportError("LLM response body is empty.")

    return parts[0].get("text", "")


def parse_json_response(response_text: str) -> dict[str, Any]:
    if not response_text:
        raise LLMResponseFormatError("Empty response.")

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
        raise LLMResponseFormatError("JSON object not found.")
 
    cleaned = cleaned[start : end + 1]

    # Convert JSON text into Python objects
    try:
        data_json = json.loads(cleaned)
    except json.JSONDecodeError as exc:  # specific exception that json.loads() raises when the input string is not valid JSON
        raise LLMResponseFormatError(f"Failed to parse JSON: {exc}") from exc

    # Verify if the parsed object is dictionary
    if not isinstance(data_json, dict):
        raise LLMResponseFormatError("Response is not a JSON object.")

    return data_json

def validate_travel_recommendation_schema(data: dict[str, Any]) -> dict[str, Any]:
    required_keys = ["recommended_city", "weather", "events", "reason"]
    missing_keys = [key for key in required_keys if key not in data]

    if missing_keys:
        raise LLMResponseSchemaError(f"Required keys are missing: {', '.join(missing_keys)}")

    if not isinstance(data["recommended_city"], str) or not data["recommended_city"].strip():
        raise LLMResponseSchemaError("recommended_city must be a non-empty string.")

    if not isinstance(data["weather"], str) or not data["weather"].strip():
        raise LLMResponseSchemaError("weather must be a non-empty string.")

    if not isinstance(data["reason"], str) or not data["reason"].strip():
        raise LLMResponseSchemaError("reason must be a non-empty string.")

    if not isinstance(data["events"], list):
        raise LLMResponseSchemaError("events must be a list.")

    if not data["events"]:
        raise LLMResponseSchemaError("events must contain at least one item.")

    for index, event in enumerate(data["events"]):
        if not isinstance(event, str) or not event.strip():
            raise LLMResponseSchemaError(f"events[{index}] must be a non-empty string.")

    return data

def get_travel_location(travel_date: str) -> dict[str, Any]:
    prompt = f"""
You are a Korea travel recommendation expert.
The user's travel date is {travel_date}.
Recommend one domestic travel city suitable for this date, and output the general weather of the region at that time, 1-3 candidate events/festivals, and 2-4 sentences of recommendation reasons in the JSON format below in English.
Include only the following keys and output only the JSON object without any other explanations.
{{
    "recommended_city": "string",
    "weather": "string",
    "events": ["string1", "string2"],
    "reason": "string"
}}
Example:
{{"recommended_city": "Jeju", "weather": "Mid-March average around 15°C, windy but relatively mild", "events": ["Local rapeseed flower festivals", "Spring seasonal local festivals (e.g., dates may vary)", "Beach delicacy festivals"], "reason": "Mid-March is a great time to enjoy spring flowers in Jeju. Flights and accommodations are less burdensome compared to peak season, and outdoor activities are manageable."}}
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

            # Defensive fallback (It should not occur after schema validation, but it is a final safeguard in preparation for future changes to the validation logic.)
            if not normalized["events"]:
                normalized["events"] = ["No information available"]
            return normalized

        except LLMTransportError:
            if attempt == 0:
                time.sleep(2)
                continue
            raise

        except (LLMResponseFormatError, LLMResponseSchemaError) as exc:
            if attempt == 0:
                prompt += f"\nThe previous response had JSON format/schema issues: {exc}. Please include only the 'recommended_city', 'weather', 'events', 'reason' keys and output only the JSON object."
                time.sleep(2)
            else:
                raise


def generate_report(travel_date: str, recommendation: dict[str, Any], restaurants: list[dict[str, Any]]) -> str:
    prompt = f"""
You are a travel report writing expert.
Based on the following information, write a Markdown report in English.
- Travel Date: {travel_date}
- Recommended City: {recommendation.get('recommended_city', 'No information available')}
- Reason for Recommendation: {recommendation.get('reason', 'No information available')}
- Weather Summary: {recommendation.get('weather', 'No information available')}
- Events/Festivals: {', '.join(recommendation.get('events', []))}
- Restaurant List: {restaurants if restaurants else 'No information available'}

Be sure to include the section below, and if there are no restaurants, indicate 'No Data'.
# {travel_date} Korea Travel Recommendation Report
## Recommended City
## Summary of Recommendation
## Weather Summary
## Events/Festivals
## Restaurant List (If none, indicate "No Data")
## One-Day Itinerary Suggestion (Morning/Afternoon/Evening level)
## Error Summary
"""

    response_text = _call_gemini(prompt)  # MIME type "text/markdown" not needed. Returning "text/plain" is perfectly fine because Markdown is just plain text with formatting syntax. If _call_gemini() raises an error, it will propagate to main().
    return response_text.strip() or "Failed to generate report."