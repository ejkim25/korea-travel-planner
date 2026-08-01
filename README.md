# AI-based Korea Travel Recommendation Programme (Korea Travel Planner)

## 📌 1. Programme Overview

This project is a CLI tool that takes a travel date (`YYYY-MM-DD`) entered by the user, uses an LLM to generate travel destination recommendations along with reasonings, searches for local popular eateries via map/places APIs, and ultimately produces a comprehensive travel report.

* Development Period: 9 July 2026 (Thu) - 17 July 2026 (Fri)
* Programming Language: Python 3.12.10

## 🛠️ 2. Features

- CLI execution powered by `argparse`
- Input date validation
- Travel recommendation generation in JSON via the Gemini API (incl. recommended destinations, reasonings, weather forecasts, and local festivals/events)
- Eatery search powered by Kakao or Naver Local API
- Export results as structured JSON file and Markdown report
- Fault-tolerant workflow: continues report generation even if the map/places API fails or LLM JSON parsing encounters an error

## 📂 3. Directory Structure

```text
travel_planner/
│
├── travel_planner.py        # Entry point (main script)
├── config.py                # Environment variable & API key management
├── llm_api.py               # Gemini API client (travel recommendations & report generation)
├── map_api.py               # Kakao/Naver place search API client
├── utils.py                 # Utility functions (date validation, JSON/Markdown saving, etc.)
│
├── results/                 # Output folder for generated results (automatic generation)
│   ├── 2026-07-16_travel_data.json
│   └── 2026-07-16_travel_report.md
│
├── .env                     # Secrets & API keys (excluded from Git)
├── .gitignore               # Excluded files list
├── requirements.txt         # Project dependencies
└── README.md                # Project documentation & usage instructions
```

## 📥 4. Installation

Clone the repository and install the required dependencies:

```bash
git clone git@github.com:ejkim25/korea-travel-planner.git
cd prompt_manager
pip install -r requirements.txt
```

## 🔑 5. API Key Setup

Create a `.env` file in the root directory and add your API keys as follows:

```text
GEMINI_API_KEY=your_gemini_key_here
KAKAO_API_KEY=your_kakao_key_here
```

Alternatively, export environment variables in your terminal:
```bash
$> export GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
$> export KAKAO_API_KEY="YOUR_KAKAO_API_KEY"
```

## ▶️ 6. Usage

```bash
python travel_planner.py --date 2026-12-24
```
* An error is thrown if the date does not follow the `YYYY-MM-DD` format.
* Invalid dates (e.g. `2026-13-30`) will trigger an error.
* Past dates are rejected.
* Re-entering a previously searched date displays the location of the existing report. However, if the prior report contains logged errors, it will be regenerated automatically.

<details>
<summary>[Note: Workflow for duplicate date entries]</summary>
<br>

```text
              User inputs date
                     │
                     ▼
    Does JSON file exist for that date?
                     │
         ┌───────────┴───────────┐
         │                       │
        YES                     NO
         │                       │
   No errors found?        Call Gemini API
         │                 Call Kakao API
         │                  Save results 
   ┌─────┴─────┐                 
   │           │                 
  YES          NO                 
   │           │                 
Read JSON &  Re-call APIs       
print report (overwrite file)          
```
* If a valid, successfully generated result already exists ➔ Skip API calls.
* If the previous run logged errors ➔ Regenerate results.

<br>
</details>

## ✔️ 7. Checking Output Files

After running the script, generated output files are stored in the `results/` directory under the following naming conventions:
- `YYYY-MM-DD_travel_data.json`
- `YYYY-MM-DD_travel_report.md`

## 🔒 8. Security Notice

- Never hardcode API keys in source code or generated output files. Always manage them securely via `.env` or system environment variables.
- Ensure API keys are kept safe and never committed to GitHub or public repositories.

---

<details>
<summary>[Programme Workflow Chart]</summary>
<br>

```text
▼ [1. 📅 Input Date Validation]
│   └─ (On Error) ➔ Terminate Programme
│
▼ [2. 📂 Cache Lookup]
│
├──⚡[Filter 1] Existing JSON + Markdown Present
│     │
│     └── Yes ➔ Print existing report and exit
│
▼ [3. 🔑 API Key Verification]
│   └─ (On Error) ➔ Terminate Programme
│
▼ [4. 🤖 Gemini - Destination Recommendation (_call_gemini)]
│
├──⚡[Transport Error?] (API Key, HTTP 4xx/5xx, Timeout, Network Error, Empty Response)
│           └─ Retry x1 (Wait 2s)
│                    │
│                    └─ Failure ➜ recommendation="No information" + errors(LLM_ERROR)           
│
▼ [5. ⚙️ JSON Parsing]
│   
├── Parse JSON (Empty Response, JSON Object Not Found, JSONDecodeError, Response is not Dictionary)
│
├── Schema Validation (Missing Required Keys, Invalid Keys, events Not List, events Empty, event item Invalid)
│
├──⚡[Format / Schema Error?]
│      │
│      └─ Refine Prompt ("Output strictly JSON") + Retry x1 (Wait 2s)
│              │
│              └─ Retry Failure ➜ recommendation="No information" + errors(LLM_ERROR)
│
▼ [6. 🔀 Router]
│   │
│   ├─── [Path A] Recommended City Available
│   │     │
│   │     ▼ [7. 🗺️ Kakao/Naver Eatery Search]
│   │     │   └─ (API Error) ➜ restaurants=[] + errors(API_ERROR)
│   │     │
│   │     └──⚡[Filter 2] Search Results Exist
│   │             │
│   │             └── No ➜ errors(EMPTY_RESULT)
│   │
│   └─── [Path B] No Recommended City ("No information")
│         │
│         ▼ Skip Eatery Search ➜ errors(SKIPPED)            
│
▼ [8. 🤖 Gemini - Generate Markdown Report]
│   └─ (On Error) ➔ Generate Error Markdown + errors(LLM_ERROR)
│
▼ [9. 💾 Save JSON]
│
▼ [10. 📝 Save Markdown]
│
▼ [11. ✅ Complete]
│   ├─ Print data file path
│   ├─ Print report file path
│   ├─ Print LLM engine used
│   └─ Print Map API service used
```

<br>
</details>