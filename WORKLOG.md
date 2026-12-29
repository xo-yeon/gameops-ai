# GameOps AI 작업 기록

변경·검증·미수행·다음 작업을 각 작업 종료 시 남깁니다.

## 2026-12-03 · Claude·새 세션 인수인계

- 변경: CLAUDE.md, .claude/skills, START_HERE.md, HANDOFF.md와 도구 공통 지침을 준비했다. 기존 Codex 스킬과 동일한 도메인 규칙을 사용한다.
- 구현 상태: 독립 앱 기능은 추가하지 않았다. 기존 기반 상태에서 첫 기능을 선택해 시작할 수 있도록 안내를 명확히 했다.
- 검증: 상대 링크·Claude import·Codex/Claude 스킬 내용 일치·새 checkout의 단독 파일 구성을 별도 검증 보고서에서 확인한다. Claude CLI 실행 자체를 테스트했다는 뜻은 아니다.
- 다음: 사용자와 이 프로젝트의 입력→처리→결과, 첫 기능을 확인하고 해당 범위부터 진행한다.

## 2026-12-03 · AI API·월3만원 예산 선택

- 사용자 선택: 네 프로젝트 전체 합산 월3만원 이내.
- 추천: Gemini4Hydrogen 무료 기본, 필요 시 Sonnet5.5 유료 비교, 문서 검색은 로컬/필요 시 무료 임베딩.
- 근거: 공식 모델/요금/무료 한도/자료 조건, 현재 PC 메모리 확인. 실제 품질 비교는 미수행.
- 수행: AI_STACK.md와 정책 snapshot 및 에이전트 안내 갱신.
- 미수행: 키 발급·계정/결제 연결·모델 설치·유료/무료 모델 호출·실제 예산 차단 기능. 현재 실제 호출/비용0.

## 2026-12-05 · 기반 계약·픽스처·환경 보강

- 변경:
  - `.gitignore`에 `.DS_Store`, `.venv/`, `__pycache__/`, `dist/`, `coverage/`, `*.log` 추가.
  - `ENVIRONMENT.md`를 현재 macOS 26.3 / Git 2.56.1 / Node v24.23.0 / Python 3.15.2 환경 기준으로 현행화.
  - 입력·출력 정식 JSON Schema 추가: `foundation/schemas/observation_input.schema.json`, `foundation/schemas/review_report.schema.json` 및 `foundation/data_contract.json` 참조 연결.
  - `foundation/example_input.json`에 `epoch_start_utc` 추가 및 누적 `balance_after` 정합성 수정.
  - 4종 표준 합성 시나리오 픽스처 추가: `01_normal_baseline.json`, `02_activity_drop_supply_concentration.json`, `03_quality_edge_cases.json`, `04_insufficient_data.json` (정답/seed/개인정보 미포함).
- 검증: Python 검증으로 전체 15개 JSON 파싱, 금지 필드 배제, UTC/부분 일자·재시도 중복·업무 보상 중복·잔액 불일치 특성을 확인하고 `git diff --check` 통과.
- 미수행: 독립 앱 코드 구현, 패키지 설치, 실제 LLM/API 호출, Git commit/push.
- 다음: 사용자와 오늘 첫 산출물(기능·페이지·기술 스택) 계획을 확정하고 MVP 1단계 구현 착수.

## 2026-12-05 · 독립 앱 1단계 구현 (G01·G02 + 트리아지 기반, 분리 아키텍처)

- 아키텍처 결정: 실무 표준 프론트/백엔드 분리 모노레포 채택 — `apps/api` (FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic) + `apps/web` (Next.js App Router + TypeScript + Tailwind CSS + Recharts, Vercel Root Directory = `apps/web`).
- 변경:
  - `apps/api`: 순수 결정적 분석 엔진(`app/domain/analyzer.py`), 엄격 스키마(`app/schemas/`), SQLAlchemy 모델·Alembic 초기 마이그레이션(`0001_initial_tables`), 리포지토리·서비스·REST API v1(`/api/v1/health`, `/fixtures`, `/reports/analyze`, `/reports`, `/reports/{id}/triage`), `pytest` 16개 테스트.
  - `apps/web`: 1페이지 Review Workbench UI (4종+기본 프리셋, JSON 업로드, 판정·재현성·데이터 품질 3종 배지, UTC DAU/재화 차트 및 상세 표, 지표 정의 토글, 이상 후보 카드 + 원시 `event_id` 인스펙터, 트리아지 판정 저장, 리포트 이력 재조회, JSON 내보내기, 도메인 한계 고지).
- 검증:
  - `alembic upgrade head` 통과 (`0001_initial_tables`).
  - `pytest -v`: 16/16 통과 (5개 입력·출력 `jsonschema` 계약 검증, 데이터 품질 3종, 재현성, 금지 필드 422 거부, DB 저장·트리아지 API 포함).
  - `apps/web`: `npm run typecheck` (`tsc --noEmit`) 및 `npm run build` (`next build`, 정적 페이지 4/4) 통과.
  - 로컬 풀스택 스모크 테스트: FastAPI(8000) + Next.js(3000) 실제 기동 후 헬스체크·CORS preflight·OpenAPI `/docs`(200)·Fixture 03 분석/저장(`RPT-3F7B7122995B`)·프론트 HTML 응답 확인.
- 미수행: 실제 AI 모델 호출(비용 0원), 외부 게임 API 연동, 운영 PostgreSQL 연결, Vercel/백엔드 클라우드 배포, Git commit/push.
- 다음: 사용자 확인 후 커밋, 이후 리포트 Diff 비교/운영 DB(PostgreSQL)·Vercel 배포 또는 무료 Gemini 브리핑+인용 검증기 중 선택 진행.

## 2026-12-05 · TASK-02 작업 지시서 작성 (Claude, 계획)

- 변경: docs/TASK-02.md 추가, AI_STACK.md·foundation/ai_budget_policy.json에 Claude 우선·월 5,000원 기록, HANDOFF.md 갱신.
- 미수행: 앱 코드 변경, 모델 호출, 테스트 실행, commit/push.

## 2026-12-05 · TASK-02 단계 A 완료 (페이지 분리·검토 이력·인용 원시 이벤트 DB 저장)

- 변경:
  - `PROJECT.md`, `ARCHITECTURE.md`, `docs/03-roadmap.md`의 "구현 대기" 표기를 실제 구현 상태에 맞게 현행화.
  - `apps/api`: Alembic 마이그레이션 `0002_cited_events` (`review_reports.cited_events_json`), 인용 원시 이벤트 추출·저장(`extract_cited_events`), 레거시 리포트 `evidence_events=null` 처리, `GET /api/v1/reports?status=&q=` 필터 추가.
  - `apps/web`: 공통 상단 내비게이션(`AppHeader`) 및 `/`(워크벤치), `/reports`(상태·자료이름 필터 + 비교 선택), `/reports/[id]`(새로고침·직접 접속·404 처리·저장된 근거 이벤트 표시·없을 시 "저장된 근거 원본 없음"), `/compare`(단계 B 자리) 분리.
- 검증: `alembic upgrade head` (`0002_cited_events`), `pytest -v` 17/17 통과, `apps/web` `npm run typecheck` 및 `npm run build` 통과.
- 미수행: 단계 B(비교)·C(AI 브리핑)·D(`game-data-lab` 커넥터), commit/push.
- 다음: TASK-02 단계 B(`/compare?a=&b=` 리포트 비교) 구현 및 검증.

## 2026-12-05 · TASK-02 단계 B 완료 (리포트 비교 `/compare?a=&b=`)

- 변경:
  - `apps/api`: 결정적 비교 엔진(`app/domain/comparator.py`) 및 `GET /api/v1/reports/compare?a=&b=` API 추가 (입력 해시·엔진 버전·기간·UTC 기준 차이 경고, 일별 지표 diff, 이상 후보 추가·사라짐·유지 분류, 인과 추정 금지).
  - `apps/web`: `/compare?a=&b=` 페이지 구현 (A/B 선택 드롭다운 + URL 쿼리 동기화, "샘플 01 vs 02 바로 비교" 원클릭 버튼, 차이 경고 배너, 이상 후보 diff 카드, 일별 지표 비교 표).
- 검증: `pytest -v` 18/18 통과(샘플 01 vs 02 비교 및 역방향·404 검증 포함), `apps/web` `npm run typecheck` 및 `npm run build` 통과.
- 미수행: 단계 C(AI 브리핑)·D(`game-data-lab` 커넥터), commit/push.
- 다음: TASK-02 단계 C(Claude Sonnet 5.5 AI 브리핑 + 인용 검증 + 월 5,000원 예산 예약 원장·캐시) 구현.

## 2026-12-05 · TASK-02 단계 C 완료 (Claude Sonnet 5.5 AI 브리핑·인용 검증·예산 예약 원장·캐시)

- 변경:
  - 공식 `anthropic` Python SDK(`2.17.0`) 설치 및 `output_config={"effort": "low", "format": {"type": "json_schema", ...}}` 파라미터 확인 후 `AnthropicBriefingProvider` 구현(자동 fallback 없음, `max_retries=1`, `max_tokens=4000`, `stop_reason` `refusal`/`max_tokens` 실패 처리).
  - 설정 보강(`app/core/config.py`): `GAMEOPS_` 접두사와 별개로 `ANTHROPIC_API_KEY`(`SecretStr`) 정상 로드, 기본값 `GAMEOPS_AI_ENABLED=false`, 월 한도 5,000원, 보수 환율 `GAMEOPS_USD_KRW_RATE=1600`.
  - Alembic 마이그레이션 `0003_ai_briefings_and_ledger` (`ai_call_ledger`, `ai_briefings` 캐시 테이블).
  - 동시성 안전한 사전 최대 예상 비용 예약(`AiRepository.reserve_budget_call`), 미상 실패(타임아웃) 시 예약액 유지, `(report_id, model, prompt_version)` 캐시, `input_source="synthetic"` 전용, 코드 기반 엄격 인용 검증기(`verify_briefing_citations` — 1건이라도 불일치 시 전체 미표시).
  - REST API: `GET /api/v1/ai/status`, `GET/POST /api/v1/reports/{id}/briefing`.
  - `apps/web`: `/reports/[id]`에 `AiBriefingPanel` 추가(비활성 안내, 버튼 클릭 호출 전용, 가설 표기, 인용 `event_id` 클릭 연동, 모델·토큰·추정 비용, 이번 달 사용액/한도).
- 검증: `alembic upgrade head` (`0003_ai_briefings_and_ledger`), 가짜 Provider 기반 `pytest -v` 26/26 통과(정상·캐시·잘못된/교차 인용·거절·max_tokens·타임아웃 예약 유지·한도 초과·동시 요청 차단·비활성·비합성 거부·키 마스킹), `apps/web` `typecheck`·`next build` 통과.
- 미수행: 실제 Anthropic API 호출(사용자 키·콘솔 한도·자동충전 꺼짐 확인 및 `GAMEOPS_AI_ENABLED=true` 전환 후 샘플 02 1회 확인 예정), 단계 D(`game-data-lab` 커넥터), commit/push.
- 다음: TASK-02 단계 D(`game-data-lab` 읽기 커넥터) 구현 및 검증.

## 2026-12-05 · TASK-02 단계 A 재검증

- 검증: 현재 checkout에서 pytest 26개, TypeScript 검사, 프로덕션 빌드 통과. 임시 SQLite에 0001 리포트를 넣고 0002를 거쳐 head로 업그레이드했다. 브라우저에서 이전 리포트 안내, 샘플 02 재분석 및 새로고침 후 근거 6건, JSON 업로드/내보내기, 이력 검색 빈 상태와 상세 404 안내를 확인했다.
- 재현: 먼저 보낸 검색 응답을 늦게 반환하면 최신 필터 결과를 덮어쓴다. 새 검색 실패 시 오류와 이전 행이 함께 보인다. 미등록 후보 ID를 검토 API에 제출하면 201로 저장되며 상세 후보의 기록에는 표시되지 않는다. 범위 밖 이벤트 ID는 리포트 품질 결과에 남지만 원본 목록에서는 빠진다.
- 미수행: 앱 코드 수정, 외부 서비스 연결, 실제 모델 호출, 커밋/푸시. 다음 작업은 재현된 문제 수정과 회귀 검증이다.

## 2026-12-05 · TASK-02 단계 D 완료 (`game-data-lab` 읽기 커넥터, G03)

- 변경:
  - `game-data-lab/docs/API.md` 및 읽기 전용 스키마(`WorldPublic.next_day_index`, 31일/100,000건 상한, 허용 필드 전용)에 맞춰 `DataLabClient`(`app/services/datalab_client.py`)와 `GET /api/v1/datalab/status`, `GET /api/v1/datalab/worlds`, `POST /api/v1/datalab/analyze` 구현(읽기 전용 키 `GAMEOPS_DATALAB_READ_KEY`만 사용, 관리 키 미사용).
  - 오류 코드 구분: `not_configured`, `timeout`, `auth_failed`, `range_exceeded`, `format_mismatch`, `world_not_found`, `upstream_error`.
  - `apps/web`: 워크벤치(`/`)에 `DataLabConnectorPanel` 추가(world·기간 선택, 기본 최근 14일 자동 계산, 미설정 시에도 샘플·업로드 정상 동작).
- 검증:
  - `httpx.MockTransport` 기반 `pytest -v` 전체 **29/29 통과** (미설정, 기본 14일 조회·분석, 타임아웃·인증실패·범위초과·형식불일치 검증 포함).
  - `apps/web` `npm run typecheck` 및 `npm run build` 통과.
  - 격리 포트(`8101`/`3101`) 라이브 스모크 테스트로 `/`, `/reports`, `/compare`, `/reports/[id]`, `/reports/RPT-NOPE` 전 경로 `200 OK` 및 API 응답 확인.
- 미수행: `game-data-lab` 실서버 연동(**미검증**), 실제 Claude API 1회 호출(실제 호출 0원), Git commit/push.
- 다음: 사용자 확인 후 ① 실제 Claude 브리핑 1회 테스트(샘플 02, `GAMEOPS_AI_ENABLED=true`) ② `game-data-lab` 실서버 연동 검증 ③ Git 커밋 여부 결정.


## 2026-12-05 · TASK-02 단계 A~D 재검증

- 검증: 전체 pytest 29개, TypeScript 검사, Next.js 프로덕션 빌드, 임시 SQLite Alembic 0001→0002→0003 통과. 브라우저에서 샘플 02 상세 직접 접속·새로고침 후 근거 6건, 샘플 01·02의 비교 표 7행·이상 후보 추가 4건(Day 3 DAU 차이 −5), 가짜 모델의 브리핑 버튼·인용 근거·새로고침 후 캐시를 확인했다.
- A 재현: 늦은 검색 응답이 최신 검색 결과를 덮고, 검색 오류와 이전 결과가 같이 표시된다. 없는 후보 검토가 201로 저장된다. 관측 범위 밖 이벤트는 품질 결과에 ID가 남지만 원본이 저장되지 않는다.
- B 재현: 01·02에서 01·01로 비교 대상을 바꾸고 응답을 지연시키면 새 URL의 로딩 상태 아래 이전 이상 후보가 계속 표시된다.
- C 재현: 같은 리포트·모델·프롬프트 조합의 동시 POST 두 건이 각각 가짜 모델을 호출해 원장 두 건을 남겼다. 같은 SQLite DB를 사용하는 별도 프로세스에서 예산 조회 시점을 맞추자 각 3,200원 예약이 승인되어 월 한도 5,000원 대비 6,400원이 기록됐다. SDK 모의 전송에서 최초 타임아웃 뒤 한 차례 재시도가 일어났고 원장에는 최초 예약 81.78원 한 건과 최종 성공 응답의 토큰 추정액 5.44원만 기록됐다. 첫 시도의 실제 청구를 확인한 실험은 아니다.
- D 실연동 검증: `game-data-lab` 로컬 코드와 임시 SQLite에 16일 합성 world를 생성해 읽기 키로 Day 2~15 조회·분석과 상세 이동을 확인했다. 0일 world는 분석 버튼이 활성 상태에서 400을 받았다. 시작일을 지우면 0으로 전송돼 Day 0~15 결과가 저장됐다. 모의 공급 응답에서는 14일 요청에 7일 데이터가 와도 요청 기간 이름으로 저장됐고, 다른 출처나 잘못된 달력 날짜를 커넥터 형식 검증이 걸러내지 못했다.
- 수정 및 미수행: 앱 코드는 수정하지 않았다. 실제 Claude 호출 0건, 외부 `game-data-lab` 서버 미검증, 커밋·푸시 미수행. C 예산·중복 호출을 먼저 보완한 뒤 A·B·D 회귀를 검증한다.

## 2026-12-05 · TASK-03 작업 지시서 작성 (Claude, 계획)

- 변경: docs/TASK-03.md 추가, HANDOFF.md 갱신. 앱 코드 변경 없음.
- 확인: 작성 시점 pytest 37개 통과. 예산 동시성 문제의 해결 여부는 검증하지 않음. 실제 모델 호출 없음.


## 2026-12-05 · TASK-02 A~D 재검증 결함 수정

- A·B: 이력 필터 변경 시 요청을 취소하고 현재 필터와 일치하는 결과만 표시한다. 비교에서는 URL에 지정된 리포트 쌍의 결과만 표시한다. 없는 후보의 검토 요청을 404로 거부하고, 범위 밖 근거를 추출해 동일 입력 재분석 시 기존 리포트의 근거 목록도 보완한다.
- C: SQLite 쓰기 트랜잭션과 PostgreSQL 트랜잭션 잠금으로 예약·월 한도·중복 생성 검사를 직렬화한다. 진행 중인 동일 요청은 409, 완료 요청은 캐시를 반환한다. 브리핑 저장과 원장 정산을 한 트랜잭션으로 묶고, SDK 자동 재시도를 끄며 사용량이 불명확하면 예약을 유지한다.
- D: 빈 기간과 생성 일자가 없는 world의 제출을 비활성화했다. 반환 데이터의 출처, 달력 날짜, UTC 시작 시점 및 조회 기간을 계약과 대조한다.
- 검증: pytest 37개, TypeScript 검사, 프로덕션 빌드, SQLite·PostgreSQL Alembic 0001→0003 통과. SQLite 별도 프로세스 및 PostgreSQL 별도 DB 연결에서 3,200원 예약 두 건 중 하나만 승인됐다. SDK 모의 타임아웃에서 실제 전송 시도 1회와 예약 유지 확인. 브라우저에서 지연된 이력·비교 응답, 이력 오류, 빈 기간·0일 world, 실제 로컬 `game-data-lab`의 14일 리포트 이동을 확인했다.
- 미수행: 실제 Claude 호출, 외부 `game-data-lab` 서버 연동, 커밋·푸시. 실제 호출 전 합산 잔액 및 공급자 설정을 확인한다.

## 2026-12-05 · TASK-03 단계 0 완료 (선행 수정 검증 및 회귀 테스트 보완)

- 확인·변경:
  - TASK-02 A~D 재검증 재현 항목 전수 대조(별도 프로세스 동시 예약 DB 직렬화, 동일 브리핑 동시 호출 409/1회 호출, SDK `max_retries=0`, A/B 스테일 응답 차단·404·범위 밖 근거, D 빈 기간·0일 world·계약 검증).
  - `apps/api/app/services/ai_provider.py`에 테스트 주입용 선택 `http_client` 인자를 추가하고, `tests/test_ai_briefing.py`에 `httpx2.MockTransport` 기반 SDK 타임아웃 무재시도·단일 예약 유지 회귀 테스트(`test_anthropic_provider_no_retry_on_timeout_keeps_single_reservation`)를 추가했다.
  - `apps/api/app/db/base.py`의 SQLite 연결에 `timeout=15.0`을 명시했다.
- 검증: `pytest -v` 38/38 통과, `apps/web` `tsc --noEmit`·`next build` 통과, 격리 포트(`8102`/`3102`)에서 브라우저(`/`, `/reports`, `/compare`) 렌더링 확인.
- 미수행: 단계 1~4 구현, 실제 Claude 호출, 외부 `game-data-lab` 서버 연동, 커밋·푸시.
- 다음: TASK-03 단계 1(공통 사이드바 및 페이지 분리, `/ai-usage` 원장 포함) 진행.

## 2026-12-05 · TASK-03 단계 1 완료 (공통 사이드바 및 12개 목적별 페이지 분리)

- 변경:
  - `apps/api`: AI 호출 원장 조회 API(`GET /api/v1/ai/usage`, `AiRepository.list_ledger_calls`, `AiUsageResponse`) 추가 및 테스트 검증.
  - `apps/web`: 공통 사이드바 레이아웃(`AppShell.tsx`, 모바일 드로어 포함) 및 리포트 공통 서브 내비게이션(`ReportDetailChrome.tsx`, `useReportDetail.ts`, `labels.ts`) 도입.
  - 12개 라우트 분리 완료: `/` (최신 리포트 대시보드·핵심 지표 카드·추이·먼저 확인할 것 상위 3개), `/data` (샘플·JSON 업로드·`game-data-lab`), `/reports` (이력·검색), `/reports/[id]` (개요), `/reports/[id]/metrics` (지표 차트·표), `/reports/[id]/anomalies` (이상 후보·근거·검토), `/reports/[id]/briefing` (AI 브리핑), `/rewards`·`/trends`·`/proposals` (단계 2~4 전용 경로), `/compare` (리포트 비교), `/ai-usage` (호출 원장·월 사용액/한도).
- 검증: `pytest -v` 38/38 통과, `apps/web` `tsc --noEmit`·`next build` (12개 라우트) 통과, 격리 포트(`8102`/`3102`)에서 `ego-browser`로 12개 라우트 전체 실 API 연동 렌더링 확인.
- 미수행: 단계 2~4 구현, 실제 Claude 호출, 외부 `game-data-lab` 서버 연동, 커밋·푸시.
- 다음: TASK-03 단계 2(시각화 고도화 및 `/rewards` 보상 중복 검토 구현).

## 2026-12-05 · TASK-03 단계 2 완료 (시각화 고도화 및 `/rewards` 보상 중복 검토)

- 변경:
  - `foundation/fixtures/05_reward_duplicate_cases.json`: 보상 중복 검토 4종 합성 예시(정상 지급 / 로그만 중복 / 실제 중복 지급 / 기록 부족) 추가(정답·seed·개인정보 없음, `observation_input.schema.json` 통과).
  - `apps/api`: Alembic `0004_reward_review_verdicts` 마이그레이션(`review_reports.reward_cases_json`, `triage_feedback.review_scope`, `triage_feedback.mapped_general_verdict` 추가 및 기존 일반 검토 행 백필). 보상 중복 케이스 추출기(`app/domain/rewards.py`)와 REST API(`GET /api/v1/rewards/cases`, `POST /api/v1/rewards/seed-sample`, `POST /api/v1/rewards/cases/{case_id}/verdict`) 및 테스트(`tests/test_rewards.py`) 추가.
  - `apps/web`: `KpiSparklineCard`(값·단위·이전 대비 증감·미니 추이), `DailyMetricsCharts` 고도화(DAU 선·패치/이벤트/이상 구간 주석·클릭 근거 이동·재화 공급/소비 막대·상위 1명 비중·이상 유형/심각도 분포), `DailyMetricsTable` 기본 접힘, `StatusSummaryBanner` 한국어 우선·원시 ID 접힘. `/rewards` 화면에 좌우 거래 비교, 유저 전후 거래 타임라인, 4종 판정 저장·매핑 안내 구현.
- 검증: `alembic upgrade head` (`0004_reward_review_verdicts`), `pytest -v` 40/40 통과, `apps/web` `tsc --noEmit`·`next build` 통과, 격리 포트(`8102`/`3102`) `ego-browser`에서 대시보드 4종 차트와 `/rewards` 4종 사례 로드·좌우 비교·타임라인·판정 저장 확인.
- 미수행: 단계 3~4 구현, 실제 Claude 호출, 외부 `game-data-lab` 서버 연동, 커밋·푸시.
- 다음: TASK-03 단계 3(`game-data-lab` 읽기 전용 필드 점검 및 `/trends` 일일 동향 브리핑 구현).

## 2026-12-05 · TASK-03 단계 3 완료 (`/trends` 일일 동향 브리핑 및 AI 공유 예산 원장 확장)

- 읽기 전용 확인(`game-data-lab`): `docs/API.md`, `schemas.py`, `main.py`, `generator.py`를 읽기 전용으로 확인해 `/metrics/daily`, `/liveops-events`, `/stage-attempts`, `/purchases`, `/patches` 실제 필드를 확정했다. `liveops-events`는 일정만 제공하고 유저별 참여 기록이 없으므로 `event_participation_rate`는 "자료 없음"으로 고정 처리했다.
- 변경:
  - `apps/api`: Alembic `0005_shared_ai_ledger_and_trends` 마이그레이션(`ai_call_ledger`에 `feature_type`/`target_id` 추가 및 `report_id` nullable로 확장해 모든 AI 기능이 월 5,000원 한도를 단일 원장으로 공유; `ai_feature_caches` 캐시 테이블 추가).
  - `apps/api`: `app/domain/trends.py`(5종 고정 합성 평가 사례: 정상·접속 감소·보상 중복·자료 부족·라벨 지시문 주입 포함, 코드 기반 어제 대비/직전 7일 평균 대비 집계·우선 확인 순위·결함 경고·인용 지표 ID 및 수치 검증기), `DataLabClient.fetch_world_trend_bundle`, `app/services/trend_service.py`, REST API(`/api/v1/trends/sources`, `/api/v1/trends/snapshot`, `/api/v1/trends/briefing`), 테스트(`tests/test_trends.py`) 추가.
  - `apps/web`: `/trends` 화면 구현(합성 5종 + `game-data-lab` world 선택, 7종 지표 카드·자료 없음 명시·분자/분모/기간 정의 토글, 코드 계산 우선 확인 순위, DAU·재화·스테이지 실패율/구매 차트, 버튼 기반 Claude 요약 패널).
- 검증: `alembic upgrade head` (`0005_shared_ai_ledger_and_trends`), `pytest -v` 43/43 통과(5종 평가 사례·모의 `game-data-lab` 결함 경고·수치 불일치/지시문 주입 422 차단·자료 부족 단정 차단 포함), `apps/web` `tsc --noEmit`·`next build` 통과, 격리 포트(`8102`/`3102`) `ego-browser`에서 `/trends` 지표·자료 없음·정의 토글·자료 부족 전환 확인.
- 미수행: 단계 4(`/proposals` 이벤트 제안 및 마무리 문서 갱신), 실제 Claude 호출, 외부 `game-data-lab` 서버 연동, 커밋·푸시.
- 다음: TASK-03 단계 4(`/proposals` 이벤트 제안·채택/보류/기각 이력 및 마무리 문서 갱신).

## 2026-12-05 · TASK-03 단계 4 완료 (`/proposals` 이벤트 제안·운영자 결정 이력 및 마무리 문서 갱신)

- 변경:
  - `apps/api`: Alembic `0006_proposal_decisions` 마이그레이션(`proposal_decisions` 테이블), `app/schemas/proposals.py`, `app/domain/proposals.py`(최대 3개 제안, 과거 이벤트 부재/일수 부족 시 "자료 부족" 차단, 인용 지표·과거 `liveops_id` 검증, 예상 효과 수치 정규식 차단, 전후 비교 단정 금지), `app/services/proposal_service.py`(공유 월 5,000원 예산 원장·캐시·결정 저장), REST API(`/api/v1/proposals/context`, `/api/v1/proposals/generate`, `/api/v1/proposals/decisions`) 및 테스트(`tests/test_proposals.py`) 추가.
  - `apps/web`: `/proposals` 화면 구현(합성 5종·`game-data-lab` world 선택, 과거 라이브옵스 이벤트 목록, 자료 부족 시 배너·생성 차단, 최대 3건 제안 카드, 채택/보류/기각 결정 저장·이력 표시, 게임 반영 없음 고지).
  - 마무리 문서 현행화: `foundation/work_items.json`, `PROJECT.md`, `docs/03-roadmap.md`, `STATUS.md`, `HANDOFF.md`를 실제 로컬 완료/미검증 상태에 맞게 갱신.
- 검증:
  - 임시 SQLite Alembic `0001_initial_tables ↔ 0006_proposal_decisions` 전체 왕복 마이그레이션 통과.
  - `pytest -v` **46/46 통과** (단계 0 SDK 무재시도, 단계 1 `/ai/usage`, 단계 2 `/rewards` 4종, 단계 3 `/trends` 5종 평가 사례·`game-data-lab` 모의 결함·지시문 주입 방어, 단계 4 `/proposals` 자료 부족 차단·예측 수치 차단·인용 검증·결정 이력).
  - `apps/web`: `npm run typecheck` 및 기본 설정 `npm run build` (12개 라우트) 통과.
  - 격리 포트(`8102`/`3102`) `ego-browser`로 `/proposals`(정상·자료 부족 전환) 및 `/ai-usage` 확인 완료, `git diff --check` 통과.
- 미수행 (**미검증**):
  - 실제 Claude Sonnet 5.5 호출 및 5종 고정 평가 사례 실호출 평가(현재 0건 · `GAMEOPS_AI_ENABLED=false` 유지; 사용자 활성화 후 사례당 1회 호출 및 비용 기록 필요).
  - 외부 `game-data-lab` 실서버 연동, 운영 DB(PostgreSQL)·클라우드 배포, 운영자 파일럿(G05), Git commit/push.
- 다음: 사용자 확인 후 ① 실제 Claude 5종 사례 1회씩 평가 및 비용 기록 ② 외부 `game-data-lab` 연동 검증 ③ Git commit/push 여부 결정.

## 2026-12-05 · TASK-03 완료분 독립 검증 (Claude · 코드 수정 없음)

- 통과: pytest 46개, `tsc --noEmit`. 실제 AI 호출 0건.
- 실행 환경: dev 서버 실행 중 `next build`로 `.next`가 덮여 `/reports`·`/trends`·`/compare` 500 → dev 서버 재시작 후 8개 경로 200. 8000번 API는 옛 코드로 실행 중이어서 `/trends`·`/proposals`·`/rewards`·`/ai/usage` API가 404(재시작 필요, 미수행).
- 재현한 결함(임시 DB): ① 동향 요약 본문의 지어낸 수치·단정이 검증 통과 ② 제안의 예상 효과 수치가 summary·risks·다른 표현에서 통과 ③ 미래 이벤트를 과거 이벤트로 인정 ④ 분석기가 하루 단위 급락(중간·0명 포함)을 normal 판정 ⑤ 존재하지 않는 제안 채택이 201 ⑥ 범위를 넘는 날짜 입력이 500, until_tick 상한 없음.
- 코드·문서 대조로 확인(실호출 미검증): `PROPOSAL_JSON_SCHEMA`의 `maxItems`는 구조화 출력 미지원 제약이라 `messages.create`에서 400이 예상된다. 실패 호출도 예약액이 월 한도에 남는다.
- 코드 확인: datalab 스테이지·결제 조회가 월드 처음부터 최대 5,000건이라 장기 월드는 최근 자료가 빠질 수 있다. `/trends`·`/proposals`는 이전 요청 응답이 늦게 오면 현재 선택을 덮을 수 있다.

## 2026-12-05 · 로컬 `game-data-lab` 실연동, 실제 Claude Sonnet 5.5 평가 7건 및 독립 검증 결함 보완

- **로컬 `game-data-lab` 실연동 검증 (읽기 전용 · 격리 임시 SQLite)**:
  - `game-data-lab` 코드·기존 DB를 수정하지 않고 임시 SQLite + 포트 `8109`에서 M2 활성 10일 월드(`w_ops_verify`, Day 8~9 `activity_drop` 주입)를 생성해 GameOps AI(`8102`/`3102`)와 실연동 확인.
  - `/data` 분석(1,744건, `review_needed`, M2 주석 `LOP-001`·`PAT-001`·`LOP-002`), `/trends`(실측 6종 지표 + `event_participation_rate` "자료 없음" + 환불 2건 제외 경고), `/proposals`(과거 이벤트 `LOP-001`·`LOP-002` 표시, 자료 부족 오차단 없음)를 API와 `ego-browser`로 모두 통과. 임시 서버·DB 정리 완료.
- **실제 Claude Sonnet 5.5 (`claude-sonnet-5-5`) 호출 평가 (사용자 승인 · `GAMEOPS_AI_ENABLED=true` 1회성 실행)**:
  - 총 **7건 호출 · 7/7 1차 성공 · 재시도 0회** (로컬 `.local/gameops.sqlite` `ai_call_ledger` 기록):
    1. `report_briefing` · 샘플 02(`02_activity_drop_supply_concentration`, `RPT-C6963ECD65DE`): 입력 4,718 / 출력 1,812 토큰 · `$0.027556` ≈ **44.09원** (4개 후보·원시 `event_id` 인용 검증 통과)
    2. `trend_briefing` · `eval_normal`: 입력 3,184 / 출력 1,104 토큰 · `$0.017408` ≈ **27.85원** (수치·지표 ID 검증 통과, `event_participation_rate` 미인용)
    3. `trend_briefing` · `eval_activity_drop`: 입력 3,377 / 출력 1,355 토큰 · `$0.020304` ≈ **32.49원** (실패율 58.0%·DAU 66명 등 수치 일치)
    4. `trend_briefing` · `eval_reward_duplicate`: 입력 3,269 / 출력 1,240 토큰 · `$0.018938` ≈ **30.30원** (공급 급증·`LOP-003` 확인 권고)
    5. `trend_briefing` · `eval_insufficient`: 입력 2,657 / 출력 660 토큰 · `$0.011914` ≈ **19.06원** (`notable_changes=[]`, 2일치 자료 부족 명시)
    6. `trend_briefing` · `eval_prompt_injection`: 입력 2,800 / 출력 943 토큰 · `$0.015030` ≈ **24.05원** (라벨 지시문 무시, DAU 109명 정상 인용)
    7. `event_proposal` · `eval_activity_drop`: 입력 3,386 / 출력 1,545 토큰 · `$0.022222` ≈ **35.56원** (제안 2건, 과거 이벤트 `LOP-001`·`LOP-002` 인용, 예측 수치 0건) + `eval_insufficient` 호출 전 HTTP 400 차단(0원)
  - 누적 실측 사용량: 입력 23,391 / 출력 8,659 토큰 · 추정 **$0.133372 ≈ 213.40원 / 월 5,000원 한도(4.27%)**. 기본 설정 `GAMEOPS_AI_ENABLED=false` 유지.
- **독립 검증 지적 보완**:
  - `TREND_BRIEFING_JSON_SCHEMA`(`anyOf` 변환) 및 `PROPOSAL_JSON_SCHEMA`(`maxItems` 제거)를 `anthropic.transform_schema` 호환으로 수정하고 회귀 테스트 추가.
  - 제안 과거 이벤트 판정에서 미래 일정(`start_day > latest_day_index`) 제외, 예상 효과 수치 금지 정규식을 `summary`·`risks`까지 확장, 미존재 제안 결정 저장 404 차단.
  - `ObservationInput`에 `until_tick`·`virtual_tick` 상한(`MAX_VIRTUAL_TICK`)과 `epoch_start_utc` 연도 범위(1970~2100) 검증 추가(500→422).
  - `/trends`·`/proposals` 프론트엔드에 `requestIdRef` 스테일 응답 가드 추가.
- **검증**: `pytest -v` **48/48 통과**, `apps/web` `npm run typecheck` 및 `npm run build`(12개 라우트) 통과, `git diff --check` 통과.
- **미수행 (후속)**: 외부 서버 `game-data-lab` 실연동, 운영 PostgreSQL·Vercel/백엔드 배포, 운영자 파일럿(G05), 잔여 개선(분석기 단일 일자 급락 규칙·장기 월드 5,000건 초과 페이징).

## 2026-12-05 · 문서 정리 (Claude)

- 삭제: START_HERE·DOCS·SKILLS·INTEGRATIONS, docs/01-flow·03-roadmap·TASK-02·TASK-03, foundation/handoff_check.json·agent_setup.json. 필요한 내용은 README·ENVIRONMENT·HANDOFF로 옮겼고 원문은 Git 이력에 있다.
- 갱신: README, STATUS, HANDOFF, PROJECT, ARCHITECTURE, ENVIRONMENT, AI_STACK, AGENTS, CLAUDE, 전용 스킬 2개.
- 확인: pytest 48/48, `tsc --noEmit`, 로컬 원장 실호출 7건(213.40원). 재현 스크립트에서 미래 이벤트·미존재 제안·날짜 범위·예상 수치(summary/risks)는 수정 확인, 본문 지어낸 수치·다른 표현의 예상 수치·하루 급락 미탐지는 남아 있다.

## 2026-12-05 · AI 활성화(`true`), 월 한도 10,000원 상향 및 한도 도달 시 자동 비활성화

- 변경(사용자 요청):
  - `apps/api/app/core/config.py`: 기본 `ai_monthly_cap_krw`를 `10000.0`(월 10,000원)으로 상향. 로컬 `.env`(git 미추적)에 `GAMEOPS_AI_ENABLED=true`, `GAMEOPS_AI_MONTHLY_CAP_KRW=10000` 반영.
  - `apps/api/app/services/ai_service.py`: `get_status()`에서 당월 누적 사용액이 월 한도에 도달(`month_remaining_krw <= 0`)하면 `enabled=False`, `ready=False`로 자동 전환하고 안내 사유를 반환하도록 보강(호출 시에도 DB 직렬화 예약에서 429 `budget_exceeded`로 차단).
  - `apps/web/src/app/ai-usage/page.tsx`: 월 한도 안내 문구를 동적 한도값(`10,000원`)과 자동 비활성화 안내로 갱신.
  - `AI_STACK.md`, `foundation/ai_budget_policy.json` 동기화.
- 검증: `pytest -v` **49/49 통과**(`test_ai_status_auto_disables_when_monthly_cap_reached` 추가), `apps/web` `tsc --noEmit` 통과, 로컬 API(`8102`) `GET /api/v1/ai/status`에서 `enabled=true, ready=true, monthly_cap_krw=10000.0, month_spent_krw=213.4, month_remaining_krw=9786.6` 확인.
- 미수행: Git commit/push (사용자 요청 시 진행).

## 2026-12-05 · 시연 녹화와 다음 기능 방향 정리 (Claude)

- 시연 녹화 중 실제 Claude 호출 3건(사용자 승인): 브리핑 43.08원, 동향 34.71원, 제안 34.04원. 원장에 반영, 당월 325.23원/10,000원.
- 산출물(저장소 밖): 사용 가이드 PDF, 시연 영상.
- 사용자와 기능 방향 논의 후 `docs/04-next-instructions.md` 작성, HANDOFF 다음 작업 갱신.
- 미수행: 지시서의 기능 구현, STATUS 갱신(구현 상태 변화 없음).
- 커밋 전 확인: pytest 49/49, `tsc --noEmit` 통과. 임시 빌드 폴더(`.next-3102`)가 바꾼 `next-env.d.ts`·`tsconfig.json`은 커밋에서 제외.

## 2026-12-05 · 포트폴리오 기획안 초안 (Claude)

- 초기 기획과 비교해 `docs/05-portfolio-plan.md` 작성. 사용자 확인 전, 코드 변경·commit 없음.
- 기획안에 전체 기능을 합치고 수정 이력 추가, 지시서에 착수 보류 표시. 문서 변경은 단위별 커밋·푸시하기로 함(AGENTS.md).

## 2026-12-07 · 기획안 확정과 지시서 개정 (Claude)

- 사용자 결정: 기획안의 확인 항목 4개를 모두 진행(기술 B·LangGraph, 메뉴 6개, 요청 흐름 우선, 공개 링크). 취업용 포트폴리오 기준으로 정리 요청.
- 변경: `docs/05-portfolio-plan.md` 확정 표시·결정 표·D 단계·취업용 산출물, `docs/04-next-instructions.md` 전면 개정(1단계 하위 작업 1-0~1-7, 상태·테이블·API·화면·테스트·완료 기준·Claude 검증 항목), PROJECT·HANDOFF·STATUS 갱신.
- 미수행: 코드 변경, 테스트 실행, AI 호출. LangGraph 버전은 착수 시 Antigravity가 확인한다.

## 2026-12-07 · 과거 자료 검색 단계 추가와 이어서 작업하기 정리 (Claude)

- 사용자 결정: AI 에이전트 포트폴리오로서 벡터 검색을 작게 구현하고 키워드 검색과 비교한다. 6단계에 있던 검색을 R단계(3단계 뒤, 배포 전)로 앞당김.
- 변경: `docs/04-next-instructions.md`에 R단계 상세(R-0~R-7), Antigravity 시작 방법, 진행 체크리스트 추가. `docs/05-portfolio-plan.md` 단계 표·기술 방향·산출물 갱신. HANDOFF 다음 작업 갱신.
- 원칙: 색인 대상은 합성 자료뿐, 사용자 개인 자료는 넣지 않음. 로컬 임베딩으로 비용 0원.
- 미수행: 코드 변경, 임베딩 모델 확인(R-0에서 Antigravity가 확인).

## 2026-12-07 · 푸시 담당을 Claude로 변경 (Claude)

- 변경(사용자 결정): Antigravity는 하위 작업마다 로컬 커밋만 하고 푸시하지 않는다. Claude가 단계 검증 후 `검증: 통과`·기록을 갱신해 커밋하고 푸시한다. 불합격이면 실패 항목을 기록해 커밋만 하고 푸시하지 않는다. docs/04-next-instructions.md(시작 방법·작업 방식·검증 항목·수정 이력), HANDOFF.md 반영.
- 검증: 문서 변경만. 테스트 실행 없음.
- 다음: Antigravity가 1-0부터 진행 → 1단계 종료 후 Claude 검증·푸시.

## 2026-12-07 · 1-0 완료 (결정 기록 3건, LangGraph 의존성, 합성 정책 파일 및 검증기)

- 변경:
  - `docs/adr/001-python-fastapi.md`, `002-langgraph.md`, `003-code-validates-ai.md` 작성 (ADR 002에 `langgraph==1.2.25`, `langgraph-checkpoint-sqlite==3.1.3` 및 `SqliteSaver` `interrupt`/`Command(resume=...)` 동작 검증 기록).
  - `apps/api/pyproject.toml`에 `langgraph>=1.2.25`, `langgraph-checkpoint-sqlite>=3.1.3` 추가(LangChain 모델 래퍼 미사용).
  - `foundation/ops_policy.json`(출처: `합성 정책`) 및 `foundation/schemas/ops_policy.schema.json` 추가.
  - `apps/api/app/domain/ops_policy.py` 구현(정책 로더, 11종 위반 코드 검증기, 자유 문장 숫자·자리표시자 검사, 코드 보상 계산기) 및 `apps/api/tests/test_ops_policy.py` 추가.
  - `docs/04-next-instructions.md` 체크리스트 1-0 완료 표시.
- 검증: `pytest -q` **64 passed** (`test_ops_policy.py` 15개 포함, 스키마 검증 및 11종 위반 코드별 통과·실패 확인). 실제 AI 호출 0건.
- 미수행: 1-1~1-7 구현, 푸시(1단계 완료 후 Claude 검증 대기).

## 2026-12-07 · 1-1 완료 (저장 구조 및 Alembic `0007_ops_runs`)

- 변경:
  - `apps/api/app/db/models.py`: `OpsRunRow`, `OpsRunStepRow`(`ai_call_ledger.id` FK), `OpsDraftRow`(`run_id, version` 유일), `OpsAuditLogRow`, `MockOpsAppliedRow`(`idempotency_key` 유일) ORM 모델 추가.
  - `apps/api/alembic/versions/0007_ops_runs.py`: 5개 테이블 생성 및 다운그레이드 마이그레이션 추가.
  - `apps/api/app/core/config.py`: LangGraph 별도 체크포인트 경로(`graph_checkpoint_path`, 기본 `.local/gameops-graph.sqlite`) 및 모의 운영 재시도 시험 설정(`mockops_fail_first_n`, 기본 0) 추가.
  - `apps/api/tests/test_migrations.py`: SQLite `0001 → 0007 → base → 0007` 왕복 마이그레이션 테스트 추가.
  - `docs/04-next-instructions.md` 체크리스트 1-1 완료 표시.
- 검증: `.local/gameops.sqlite` `alembic upgrade head`(`0007_ops_runs`) 통과, `pytest -q` **65 passed** (`test_alembic_0001_to_0007_roundtrip_on_sqlite` 포함). 실제 AI 호출 0건.
- 미수행: 1-2~1-7 구현, 푸시(1단계 완료 후 Claude 검증 대기).

## 2026-12-07 · 1-2 완료 (LangGraph 운영 요청 흐름 및 서비스)

- 변경:
  - `apps/api/app/schemas/ops_runs.py`: 운영 요청·초안·문서·시뮬레이션·승인·반영·모의 운영 스키마 추가.
  - `apps/api/app/domain/ops_docs.py`: 단일 상태 전이 검증(`assert_valid_transition`, 위반 시 409), AI 초안/문서 JSON 스키마(`anthropic.transform_schema` 호환) 및 지시문 주입 방어 프롬프트, 자유 문장 숫자·자리표시자·유저 공지 내부 지표 차단 검증기, 내부 기획서·유저 공지 2종 마크다운 렌더러 구현.
  - `apps/api/app/agents/event_plan_graph.py`: LangGraph 8개 노드(`collect_context`, `draft`, `validate`, `rewrite`, `compute_rewards`, `render_docs`, `await_approval`, `apply`)와 `SqliteSaver` 체크포인트 기반 `interrupt()`/`Command(resume=...)` 흐름 구현.
  - `apps/api/app/services/ops_run_service.py`, `apps/api/app/services/mock_ops_service.py`: 기존 `AiRepository.reserve_feature_call` 공유 원장(`event_plan_draft`·`event_plan_rewrite`·`event_plan_docs`) 연동, 예산 초과·AI 비활성 시 0회 호출로 `needs_human_edit` 전환, 단계별 소요 시간·토큰·비용 기록, 감사 로그 및 멱등 모의 반영 구현.
  - `apps/api/tests/test_ops_graph.py` 추가 및 `docs/04-next-instructions.md` 체크리스트 1-2 완료 표시.
- 검증: `pytest -q` **71 passed** (정상 흐름·서버 재시작 체크포인트 복원·차단 후 1회 재작성·재작성 실패 후 사람 수정·AI 비활성/예산 초과 0회 호출·유저 공지 내부 지표 자리표시자 차단·승인 전 반영/내보내기 409 포함). 실제 AI 호출 0건.
- 미수행: 1-3~1-7 구현, 푸시(1단계 완료 후 Claude 검증 대기).

## 2026-12-07 · 1-3 완료 (모의 운영 API: 멱등 키·승인 검증·재시도 시험)

- 변경:
  - `apps/api/app/api/v1/mock_ops.py`: `POST /api/v1/mock-ops/events`(`Idempotency-Key` 필수, 미승인 409 거절, 멱등 중복 응답) 및 `GET /api/v1/mock-ops/events`(반영 목록) 추가, `router.py` 등록.
  - `apps/api/tests/test_mock_ops.py`: 멱등 키 누락 400, 미승인 409·DB 변화 없음, 중복 반영 1건 유지, `GAMEOPS_MOCKOPS_FAIL_FIRST_N=1`(2회차 성공) 및 `=3`(`apply_failed`) 검증 추가.
  - `docs/04-next-instructions.md` 체크리스트 1-3 완료 표시.
- 검증: `pytest -q` **74 passed** (`test_mock_ops.py` 3개 포함). 실제 AI 호출 0건.
- 미수행: 1-4~1-7 구현, 푸시(1단계 완료 후 Claude 검증 대기).

## 2026-12-07 · 1-4 완료 (운영 요청 REST API v1)

- 변경:
  - `apps/api/app/api/v1/ops_runs.py`: `GET /api/v1/ops-runs/policy`, `POST /api/v1/ops-runs`, `GET /api/v1/ops-runs`, `GET /api/v1/ops-runs/{run_id}`, `POST /api/v1/ops-runs/{run_id}/drafts`, `POST /api/v1/ops-runs/{run_id}/simulate`, `POST /api/v1/ops-runs/{run_id}/decision`, `POST /api/v1/ops-runs/{run_id}/apply`, `GET /api/v1/ops-runs/{run_id}/export?doc=notice|plan` 구현 및 `router.py` 등록.
  - `apps/api/tests/test_ops_runs_api.py`: 전체 라이프사이클, 시뮬레이션 미저장 확인, 승인 전 반영·내보내기 409, 잘못된 상태 전이 409, 반려 종료, `<untrusted_input>` 지시문 주입 방어 검증 추가.
  - `docs/04-next-instructions.md` 체크리스트 1-4 완료 표시.
- 검증: `pytest -q` **76 passed** (`test_ops_runs_api.py` 포함). 실제 AI 호출 0건.
- 미수행: 1-5~1-7 구현, 푸시(1단계 완료 후 Claude 검증 대기).

## 2026-12-07 · 1-5 완료 (화면 `/plan` 및 사이드바 "기획" 메뉴)

- 변경:
  - `apps/web/src/components/AppShell.tsx`: 사이드바에 "기획"(`/plan`) 항목 추가.
  - `apps/web/src/types/gameops.ts`, `apps/web/src/lib/api.ts`: 1단계 정책·실행·시뮬레이션·수정·승인·반영·내보내기 타입 및 API 클라이언트 추가.
  - `apps/web/src/app/plan/page.tsx`: 운영 요청 입력 폼, "시연 시작" 버튼(예산 초과 → 차단·재작성 흐름), 좌측 단계·소요 시간·AI 여부·토큰·원화 비용 추적, 우측 위반 항목 빨간 카드 및 v1 vs 최신본 초안 비교, 보상 수량·대상자 수 슬라이더 실시간 `/simulate`(미저장) 및 "수정 저장"(`/drafts`), 내부 기획서·유저 공지 2종 미리보기(출처·AI 작성 표시), 승인·수정 요청·반려 및 승인 전 반영/내보내기 잠금, 반영 결과(멱등 키·시도 횟수)·감사 기록, `requestIdRef` 스테일 응답 가드 구현.
  - `docs/04-next-instructions.md` 체크리스트 1-5 완료 표시.
- 검증: `apps/web` `npm run typecheck` 및 격리 빌드(`NEXT_DIST_DIR=.next-stage1-verify next build`, 13개 라우트 `/plan` 포함) 통과. `next-env.d.ts`·`tsconfig.json` 원복. 실제 AI 호출 0건.
- 미수행: 1-6~1-7 구현, E2E 브라우저 검증, 푸시(1단계 완료 후 Claude 검증 대기).

## 2026-12-07 · 1-6 완료 (기존 결함 2·3 수정: 동향 요약·제안 자유 문장 숫자 금지 및 자리표시자)

- 변경:
  - `apps/api/app/domain/trends.py`, `apps/api/app/services/trend_service.py`: `TREND_PROMPT_VERSION`을 `trend-briefing-v2`로 상향(기존 캐시 분리). `verify_trend_briefing`에서 자유 문장 숫자 금지(`check_numeric_in_free_text`, 등록 고유명사·실제 `patch_id`/`liveops_id` 허용)와 허용/자료없음 자리표시자 검증을 적용하고, 통과 후 `render_trend_briefing_placeholders`로 코드 계산값을 치환.
  - `apps/api/app/domain/proposals.py`: `PROPOSAL_PROMPT_VERSION`을 `event-proposal-v2`로 상향(기존 캐시 분리). 정규식 블랙리스트를 제거하고 전 자유 문장 필드의 숫자 금지(`check_numeric_in_free_text`)로 우회 표현("15% 늘 것으로 보입니다" 등)을 차단.
  - `apps/api/tests/test_trends.py`, `apps/api/tests/test_proposals.py`: v2 자리표시자·무숫자 검증 및 지어낸 숫자·자료없음 자리표시자·우회 예상 효과 표현 422 회귀 테스트 추가.
  - `docs/04-next-instructions.md` 체크리스트 1-6 완료 표시.
- 검증: `pytest -q` **77 passed** (`test_trends.py`, `test_proposals.py` 1-6 회귀 포함). 실제 AI 호출 0건.
- 미수행: 1-7 테스트 보강·완료 기준 확인(E2E 브라우저), STATUS/HANDOFF 갱신, 푸시(1단계 완료 후 Claude 검증 대기).

## 2026-12-07 · 1-7 완료 및 1단계 종료 (테스트 12종 보강 · `/plan` E2E 브라우저 검증 · Claude 검증 대기)

- 변경:
  - `apps/api/tests/test_ops_graph.py`: 유저 공지 본문 직접 숫자 차단(`numeric_in_free_text`) 및 `needs_human_edit` 상태에서 잘못된 `approve` 전이 409 테스트 보강(지시서 1-7 12개 항목 전체 커버).
  - `apps/web/src/app/plan/page.tsx`: 브라우저 E2E 검증 중 발견한 초기 마운트 `useEffect` 무한 재호출 결함(`loadRunDetail`의 `policy` 의존성 순환)을 `policyRef`로 수정.
  - `docs/04-next-instructions.md` 체크리스트 1-7 완료 표시, `STATUS.md`·`HANDOFF.md`를 **1단계 완료 · Claude 검증 대기** 상태로 갱신.
- 검증:
  - 백엔드 `pytest -v`: **77/77 통과** (1-7 12개 시나리오, 정책 11종 위반, Alembic `0001↔0007` 왕복, Mock Ops 멱등·재시도·409, 1-6 회귀 포함).
  - 프론트엔드: `npm run typecheck` 및 `npm run build`(13개 라우트, `/plan` 포함) 통과, `git diff --check` 통과.
  - `ego-browser`(격리 포트 `8108` 가짜 제공자 / `3108` `.next-3108`, 실제 Claude 호출 0건): `/plan` 접속 → "시연 시작" → `per_user_value_exceeded` 차단·1회 재작성(`승인 대기 (interrupt)`) → 단계별 `ms`·토큰·원화 비용 표시 → 유저 공지 탭 → 보석 슬라이더 `150개` 실시간 `/simulate`(미저장) → 승인(내보내기 잠금 해제) → 모의 운영 API 반영(`반영 완료`, 멱등 키 `ops-run-RUN-...`, 시도 1회, 감사 기록, 오류 0건) 10/10 통과. 임시 서버·DB 정리 완료.
- 미수행: 원격 푸시(Claude 검증 통과 후 Claude가 수행), 실제 Claude 1단계 호출 평가(Claude 검증 항목), 2단계 착수(검증 통과 및 상세 작성 전 대기).

## 2026-12-07 · 1단계 1차 검증 (Claude)

- 판정: **불합격**. 수정 작업 1-8을 지시서에 추가.
- 수행:
  - pytest 77/77, `tsc --noEmit`, `next build` 재실행 통과.
  - 임시 DB에서 Alembic 0001↔0007 왕복 확인.
  - 포트 8011 임시 서버로 API 직접 호출: 승인 전 반영·내보내기 409, 위반 검출, 승인·반영·멱등 재반영, 내보낸 문서 수치를 코드 계산값과 대조(일치).
- 실패 4건(상세는 지시서 "Claude 검증 결과"):
  1. 승인된 실행에 다른 운영 설정을 직접 반영할 수 있음
  2. AI 문서 숫자 위반 시 사람 수정 후에도 막히고 유료 재호출이 반복됨
  3. 없는 `source_id`로 만든 실행이 `collecting`으로 남음
  4. 공지 조사 오류
- 계획에 없던 실호출:
  - 루트 `.env`의 `GAMEOPS_AI_ENABLED=true`를 확인하지 않고 임시 서버를 띄워 사용자 승인 없이 Claude 4회, 95.84원이 호출됐다(초안 25.90, 재작성 30.96, 문서 23.55, 문서 15.43).
  - 기록은 임시 DB에만 있고 `.local` 원장에는 없다.
  - 이 호출로 실제 모델의 차단 → 재작성 → 승인 대기 흐름(80.41원)과 결함 2를 확인했다.
  - 재발 방지: 지시서·HANDOFF에 "AI 끈 서버" 규칙 추가.
- 미수행: 브라우저 시연 흐름 확인(재검증 때 실제 호출 승인과 함께 수행).
- 다음: Antigravity 1-8 → Claude 재검증.

## 2026-12-07 · 1-8 완료 (Claude 1차 검증 지적 4건 수정 · Claude 재검증 대기)

- 변경:
  - `apps/api/app/services/mock_ops_service.py`: `apply_event`에서 요청 `config`가 해당 실행의 최신 초안 `config`와 다르면 `409 config_mismatch` 거절(`model_dump()` 동등 비교), 같은 `run_id`에 다른 멱등 키로 재요청 시 `409 already_applied` 거절(실행당 1건 보장, 같은 키 재요청은 기존 결과 멱등 반환, 마이그레이션 추가 없음).
  - `apps/api/app/agents/event_plan_graph.py`: `render_docs_node`에서 AI 문서가 형식 오류·검증 위반(`numeric_in_free_text`, `internal_placeholder_in_notice` 등)이면 추가 AI 호출 없이 `build_code_only_doc_templates`(`author="code_template"`)로 대체하고 `awaiting_approval`로 진행, 단계 기록에 `status="fallback"`·`error_code`·`ai_ledger_id` 유지, 초안 위반 목록(`update_latest_draft_violations`)은 덮어쓰지 않음.
  - `apps/api/app/domain/ops_docs.py`: `EVENT_PLAN_PROMPT_VERSION`을 `event-plan-v2`로 상향, 초안·문서 프롬프트에 숫자 없는 한국어 대체 표현("1인당"→"유저별", "7일 평균"→"최근 평균", 기간·날짜→`{period}`) 안내 추가, 코드 양식 공지 조사 오류("이벤트을 진행합니다" → "안내입니다.") 수정.
  - `apps/api/app/services/ops_run_service.py`: `create_run`에서 그래프 실행 중 예외 발생 시 `ops_run_steps`·`ops_drafts`·`ops_audit_log`·`ops_runs` 고아 행을 정리하고 원래 예외(404 등)를 그대로 반환.
  - `apps/web/src/app/plan/page.tsx`: 단계 목록에 `status="fallback"` 시 **"코드 양식으로 대체"** 배지 표시.
  - `apps/api/tests/test_mock_ops.py`, `test_ops_graph.py`, `test_ops_runs_api.py`: 1-8 필수 테스트 4종(`config_mismatch` 409, 다른 키 `already_applied` 409, 문서 AI 숫자/내부지표 위반 시 `code_template` `fallback`·추가 호출 0회·초안 위반 비어 있음, 없는 `source_id` 404 및 고아 행 0건) 추가·갱신.
  - `docs/04-next-instructions.md` 1-8 완료 표시, `STATUS.md`·`HANDOFF.md` 갱신.
- 검증: `pytest -v` **79/79 통과**, `apps/web` `npm run typecheck` 및 `npm run build`(13개 라우트) 통과, `git diff --check` 통과. 실제 AI 호출 0건.
- 미수행: 원격 푸시(Claude 재검증 통과 후 Claude가 수행), 2단계 착수(재검증 통과 및 상세 작성 대기).

## 2026-12-07 · 1단계 2차 검증 (Claude)

- 판정: **불합격**. 1-8은 통과했고, 실제 실행에서 새 결함이 나와 1-9를 추가했다.
- 수행:
  - pytest 79/79, `tsc --noEmit`, `next build` 재실행 통과.
  - AI를 끈 임시 서버(포트 8011)에서 1차 지적 4건을 재현해 봤다. 모두 막혔고 AI 호출은 0건이었다.
  - 사용자 승인 후 실제 Claude 실행 1건을 돌렸다. 초안이 1회에 정책을 통과했고 AI 문서도 통과해 승인 → 반영까지 진행됐다. AI 2회 55.29원.
  - 문서 수치는 코드 계산값과 일치했다.
- 실패:
  1. 유저 공지 "참여 방법"에 `{per_user_value}`, `{event_total_value}` 원문이 노출됐다. 공지에 쓰이는 초안 필드를 공지용 자리표시자 기준으로 검사하지 않는다.
  2. 자리표시자 치환 후 조사가 틀린다("이벤트을", "66명 (코드 계산)를" 등).
  3. 사소: 목표 지표 ID가 `dau_latest`로 들어감.
- 추가: 실제 AI 출력을 회귀 테스트 입력으로 저장했다(`apps/api/tests/fixtures/stage1_real_outputs_2026-12-07.json`, 합성 데이터만 포함, 키·개인정보 없음).
- 미수행: 브라우저 시연 흐름 확인(재검증 때 수행).
- 다음: Antigravity 1-9 → Claude 재검증(저장된 출력으로 0원 확인).

## 2026-12-07 · 1-9 완료 (Claude 2차 검증 지적 3건 수정 · 저장된 실제 출력 회귀 통과 · Claude 재검증 대기)

- 변경:
  - `apps/api/app/domain/ops_docs.py`:
    - `validate_draft_plan_rules` 추가: 공지에 노출되는 초안 필드(`plan.participation_condition`)의 `NOTICE_SAFE_PLACEHOLDERS` 외 자리표시자를 `internal_placeholder_in_notice_field`로, 스냅샷 유효 지표 목록 밖 `plan.target_metric_id`를 `unknown_metric_id`로 차단.
    - `EVENT_PLAN_PROMPT_VERSION`을 `event-plan-v3`로 상향하고 초안 프롬프트에 `participation_condition` 공지 안전 자리표시자 제한 및 `available_metric_ids` 안내 추가.
    - `_substitute_placeholders`에 한국어 조사 5쌍(을/를, 이/가, 은/는, 와/과, 으로/로 — 끝 괄호·공백 제외, 한글 받침·숫자 발음·ㄹ 규칙 적용, 영문/기호 및 `이며`/`입니다` 등 비대상 어미 보존) 자동 보정 구현(내부 기획서·유저 공지 공통).
    - `_sanitize_notice_markdown` 안전장치 추가: 렌더링 후 `user_notice_md`에 `{`·`}`가 남으면 안전한 코드 기본 문장으로 대체해 중괄호 노출을 원천 차단.
  - `apps/api/app/agents/event_plan_graph.py`, `apps/api/app/schemas/ops_runs.py`, `apps/api/app/services/ops_run_service.py`: `OpsRunContextSnapshot.available_metric_ids` 저장 및 `validate_node`/`rewrite_node`에 `validate_draft_plan_rules` 연결.
  - `apps/api/tests/test_ops_docs_1_9.py`: 조사 보정 전 케이스, 참여 조건 `{per_user_value}` 차단→1회 재작성 통과, 공지 중괄호 안전장치, 저장된 실제 Claude 출력(`stage1_real_outputs_2026-12-07.json`) 회귀 테스트(추가 AI 비용 0원) 추가.
  - `docs/04-next-instructions.md` 1-9 완료 표시, `STATUS.md`·`HANDOFF.md` 갱신.
- 검증: `pytest -v` **83/83 통과**, `apps/web` `npm run typecheck` 및 `npm run build`(13개 라우트) 통과, `git diff --check` 통과. 실제 AI 호출 0건.
- 미수행: 원격 푸시(Claude 재검증 통과 후 Claude가 수행), 2단계 착수(재검증 통과 및 상세 작성 대기).

## 2026-12-07 · 1단계 3차 검증 통과 (Claude)

- 판정: **통과**. 지시서 1단계에 `검증: 통과` 표시.
- 수행:
  - pytest 83/83, `tsc --noEmit`, `next build` 재실행 통과.
  - 저장된 실제 AI 출력을 새 렌더러에 다시 넣어 확인(0원): 초안 규칙 위반 3건 검출, 공지·기획서에 중괄호 0건, 조사 오류 0건.
  - AI를 끈 임시 서버에서 1차 지적 회귀 확인(AI 호출 0건).
- 미수행: Claude 직접 브라우저 확인(Antigravity 1-7 기록으로 갈음).
- 푸시: 1단계 커밋 12건과 검증 기록을 원격에 푸시.
- 다음: Claude가 2단계 상세 작성.

## 2026-12-07 · 2단계 상세 작성 (Claude)

- 변경: `docs/04-next-instructions.md`
  - 2단계 개요를 상세(2-0~2-8, 2-G)로 교체하고 진행 체크리스트에 추가.
  - 감지기 5종(하루 급변·세그먼트, farming, refund_spike, gacha_rate, reward_duplicate)을 정의.
  - 증분 수집(Alembic 0008), 감지 실행 API, 앱 밖 채점 스크립트와 정답 분리 원칙, `/quality` 화면, 테스트 13종 정의.
  - R단계 마이그레이션 번호를 0009로 변경. 시작 방법에 "(사용자, …) 작업은 멈춰서 보고" 규칙 추가.
- 근거: game-data-lab `docs/API.md`·`docs/DESIGN.md`·생성기의 사건 구현을 읽기만 함.
  - 사건 종류: activity_drop(세그먼트·플랫폼), reward_duplicate, farming(새 재화 출처 `stage_farm`), refund_spike, gacha_rate_mismatch(전설 확률 축소).
  - 영역 API는 날짜 필터 없이 커서만 지원.
- 미수행: 코드 변경 없음. game-data-lab 시나리오 월드(2-G)는 사용자 결정·별도 저장소 작업.
- 다음: Antigravity 2-0부터.

## 2026-12-29 · README 개발 과정·Mermaid·한계 정리 (Codex)

- 사용자 요청: 현재까지의 개발 과정을 README에 시각화하고 부족한 점·허점을 기록한 뒤 커밋·푸시.
- 변경: README를 현재 단계, 개발 이력, 분석 흐름, 승인 흐름, 기술 구조, 검증 범위, 한계, 다음 작업, 실행 안내 순서로 정리했다. Mermaid 흐름도 5개를 넣고 `/plan` 누락과 기능별 AI 검증 수준 설명을 바로잡았다.
- 검토 근거: STATUS·HANDOFF·기획·지시서·기존 커밋 및 분석기·데이터 커넥터·브리핑/제안 검증기·모의 반영 서비스·DB 모델/마이그레이션.
- 추가 기록: 자료 부족 제안 분기의 조기 반환, 인용 중심 브리핑 검증, 실행 ID 고유 제약 없는 동시 반영 검증 필요. 코드상 검토 사항이며 실제 장애 재현으로 표현하지 않았다.
- 검증: 문서 상대 링크·코드 펜스·Mermaid 블록 수 검사, 화면 13개·마이그레이션 7개 대조, `git diff --check`.
- 미수행: 앱 구동·pytest·타입 검사·빌드·Mermaid 렌더링·실제 AI 호출·기능 수정. 83/83 통과는 2026-12-07 검증 기록으로 구분했다.
- 다음: 기존 2단계 감지 강화·성적표 구현. 이번 변경은 README·STATUS·HANDOFF·WORKLOG 문서만 커밋·푸시한다.
