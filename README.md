# AI 기반 국내 여행 추천 프로그램 (Travel Planner)

## 📌 1. 프로그램 개요

이 프로젝트는 사용자가 입력한 여행 날짜(YYYY-MM-DD)를 바탕으로, LLM을 통해 여행지와 추천 이유를 생성하고 지도/장소 API로 맛집 정보를 검색한 뒤 최종 여행 리포트를 생성하는 CLI 프로그램이다.

## 🛠️ 2. 기능

- argparse 기반 CLI 실행
- 날짜 입력 검증
- Gemini API를 통한 여행 추천 JSON 생성 (추천 지역, 추천 이유, 날씨, 행사/축제 포함)
- Kakao 또는 Naver Local API를 통한 맛집 검색
- 결과를 JSON 및 Markdown 리포트로 저장
- 지도/장소 API 실패나 LLM JSON 파싱 실패가 발생해도 리포트 생성 흐름을 계속 진행

## 📂 3. 디렉터리 구조

```text
travel_planner/
│
├── travel_planner.py        # 프로그램 시작(main)
├── config.py                # 환경변수 및 API Key 관리
├── llm_api.py               # Gemini API 호출 (여행 추천 및 리포트 생성)
├── map_api.py               # Kakao/Naver 장소 검색 API 호출
├── utils.py                 # 공통 함수(날짜 검증, JSON 저장, Markdown 리포트 저장 등)
│
├── results/                 # 실행 결과 저장 폴더
│   ├── 2026-07-16_travel_data.json
│   └── 2026-07-16_travel_report.md
│
├── .env                     # API Key (Git에 업로드하지 않음)
├── .gitignore               # .env 및 불필요한 파일 제외
├── requirements.txt         # 프로젝트 의존성 목록
└── README.md                # 프로젝트 설명 및 실행 방법
```

## 📥 4. 설치 방법

저장소 클론 후 필요한 종속성 설치:

```bash
git clone git@github.com:freepoincare/prompt_manager.git
cd prompt_manager
pip install -r requirements.txt
```

## 🔑 5. API 키 설정 방법

root 디렉터리에 `.env` 파일을 생성하고 키를 아래와 같이 추가:

```text
GEMINI_API_KEY=your_gemini_key_here
KAKAO_API_KEY=your_kakao_key_here
```

또는 터미널에서 환경 변수 설정:
```bash
$> export GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
$> export KAKAO_API_KEY="YOUR_KAKAO_API_KEY"
```

## ▶️ 6. 실행 방법

```bash
python travel_planner.py --date 2026-12-24
```
* 유저가 YYYY-MM-DD의 형식을 따르지 않으면 에러 발생
* 2026-13-30와 같은 없는 날짜를 넣어도 에러 발생
* 유저가 과거의 날짜를 넣으면 에러 발생하게 만듦
* 유저가 이미 전에 넣은 날짜를 입력하면 전에 만들어진 리포트 위치 안내. 단, 이미 있는 리포트에 오류가 있었던 경우에는 리포트를 다시 생성.

<details>
<summary>[참고: 같은 날짜를 입력한 경우 이 흐름을 따름]</summary>
<br>

```text
               사용자가 날짜 입력
                       │
                       ▼
         해당 날짜의 JSON 파일이 존재하는가?
                       │
           ┌───────────┴───────────┐
           │                       │
          YES                      NO
           │                       │
     errors가 없는가?          Gemini 호출
           │                  Kakao 호출
           │                   결과 저장  
     ┌─────┴─────┐                 
     │           │                 
    YES          NO                 
     │           │                 
 JSON 읽어서   API 다시 호출       
 리포트 출력    (덮어쓰기)          
```
* 성공적으로 생성된 결과가 있으면 → API를 호출하지 않는다.
* 이전 결과가 오류만 있었으면 → 다시 생성한다.

<br>
</details>

## ✔️ 7. 결과물 확인 방법

실행 후 `results/` 폴더에 다음의 형식으로 파일이 생성된다.
- `YYYY-MM-DD_travel_data.json`
- `YYYY-MM-DD_travel_report.md`

## 🔒 8. 보안 주의 사항

- API 키는 코드나 결과물에 직접 작성하지 말고 `.env` 또는 환경변수를 통해 관리해야 한다.
- GitHub나 공유 저장소에 키가 노출되지 않도록 주의해야 한다.

---

<details>
<summary>[프로그램 흐름도]</summary>
<br>

```text
▼ [1. 📅 입력 날짜 검증]
│   └─ (에러 발생 시) ➔ 프로그램 종료
│
▼ [2. 📂 캐시 조회]
│
├──⚡[Filter 1] 기존 JSON + Markdown 존재
│     │
│     └── Yes ➔ 기존 결과 출력 후 종료
│
▼ [3. 🔑 API Key 검증]
│   └─ (에러 발생 시) ➔ 프로그램 종료
│
▼ [4. 🤖 Gemini - 여행지 추천 (_call_gemini)]
│
├──⚡[Transport Error?] (API Key, HTTP 4xx/5xx, Timeout, Network Error, Empty Response)
│           └─ Retry 1회 (2초 대기)
│                    │
│                    └─ 실패 ➜ recommendation="정보 없음" + errors(LLM_ERROR)           
│
▼ [5. ⚙️ JSON 파싱]
│   
├── Parse JSON (Empty Response, JSON Object Not Found, JSONDecodeError, Response is not Dictionary)
│
├── Schema Validation (Missing Required Keys, Invalid Keys, events Not List, events Empty, event item Invalid)
│
├──⚡[Format / Schema Error?]
│      │
│      └─ Prompt 보강 ("반드시 JSON만 출력") + Retry 1회 (2초 대기)
│              │
│              └─ Retry 실패 ➜ recommendation="정보 없음" + errors(LLM_ERROR)
│
▼ [6. 🔀 Router]
│   │
│   ├─── [Path A] 추천 도시 사용 가능
│   │     │
│   │     ▼ [7. 🗺️ Kakao/Naver 맛집 검색]
│   │     │   └─ (API 오류) ➜ restaurants=[] + errors(API_ERROR)
│   │     │
│   │     └──⚡[Filter 2] 검색 결과 존재
│   │             │
│   │             └── No ➜ errors(EMPTY_RESULT)
│   │
│   └─── [Path B] 추천 도시 없음 ("정보 없음")
│         │
│         ▼ 맛집 검색 Skip ➜ errors(SKIPPED)            
│
▼ [8. 🤖 Gemini - Markdown 리포트 생성]
│   └─ (에러 발생 시) ➔ 오류 Markdown 생성 + errors(LLM_ERROR)
│
▼ [9. 💾 JSON 저장]
│
▼ [10. 📝 Markdown 저장]
│
▼ [11. ✅ 완료]
    ├─ 데이터 경로 출력
    ├─ 리포트 경로 출력
    ├─ 사용된 LLM 출력
    └─ 사용된 지도 API 출력
```

<br>
</details>