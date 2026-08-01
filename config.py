import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_MODEL="gemini-3.1-flash-lite"  # currently free models: gemini-2.5-flash, gemini-2.5-flash-lite, gemini-3-flash, gemini-3.1-flash-lite, gemini-3.5-flash
#GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
KAKAO_API_KEY = os.getenv("KAKAO_API_KEY", "").strip()
NAVER_CLIENT_ID = os.getenv("NAVER_CLIENT_ID", "").strip()
NAVER_CLIENT_SECRET = os.getenv("NAVER_CLIENT_SECRET", "").strip()

def validate_api_keys():
    if not GEMINI_API_KEY:
        raise ValueError(
            "GEMINI_API_KEY is not set.\n"
            "Please configure it in your .env file or export it in your shell.\n"
            "Example of setting environment variables in the terminal: $> export GEMINI_API_KEY=\"YOUR_KEY\""
        )   # if this is raised, the function stops immediately.
    map_provider = None
    if KAKAO_API_KEY:
        map_provider = "kakao"
    elif NAVER_CLIENT_ID and NAVER_CLIENT_SECRET:
        map_provider = "naver"
    if not map_provider:
        raise ValueError(
            "Map provider's API KEY is not set (KAKAO_API_KEY or both NAVER_CLIENT_ID and NAVER_CLIENT_SECRET).\n"
            "Please configure it in your .env file or export it in your shell.\n"
            "Example of setting environment variables in the terminal: $> export KAKAO_API_KEY=\"YOUR_KEY\""
        )
    return "gemini", map_provider