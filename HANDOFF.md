# GameOps AI · 새 에이전트 인수인계

기준2026-12-05 (초기 작성2026-12-03). 이 파일과 저장소 내용만으로 시작할 수 있도록 요약했다.

## 정체성과 범위

- 저장소: https://github.com/xo-yeon/gameops-ai
- 역할: GameOps AI의 독립 포트폴리오 프로젝트
- 다른 프로젝트의 기능을 동시에 진행하지 않는다.

## 현재 준비된 것

- 기획/사용자/문제 가설/MVP/완료 조건: [PROJECT.md](PROJECT.md)
- 흐름과 데이터 경계: [ARCHITECTURE.md](ARCHITECTURE.md)
- API/데이터/인증/권리의 확인 기록과 계약: foundation/
- 입력·리포트 정식 JSON Schema: [observation_input.schema.json](foundation/schemas/observation_input.schema.json), [review_report.schema.json](foundation/schemas/review_report.schema.json)
- 보완된 기본 입력과 4종 표준 합성 픽스처: [foundation/example_input.json](foundation/example_input.json), `foundation/fixtures/`
- Codex 스킬: [gameops-foundation](.agents/skills/gameops-foundation/SKILL.md)
- Claude Code 스킬: [gameops-foundation](.claude/skills/gameops-foundation/SKILL.md)
- 환경·연결·설치 상태: [ENVIRONMENT.md](ENVIRONMENT.md), [INTEGRATIONS.md](INTEGRATIONS.md)

## 실제 구현 상태

- **독립 앱 1단계 구현 완료 (`apps/api` + `apps/web`)**:
  - `apps/api`: FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic 기반 결정적 분석 엔진 및 REST API v1 (`GET /api/v1/health`, `GET /api/v1/fixtures`, `POST /api/v1/reports/analyze`, `GET /api/v1/reports`, `POST /api/v1/reports/{id}/triage`). 로컬 SQLite(`.local/gameops.sqlite`)로 검증 완료, 운영 PostgreSQL은 `GAMEOPS_DATABASE_URL`로 전환 가능.
  - `apps/web`: Next.js App Router + React + TypeScript + Tailwind CSS + Recharts 기반 Review Workbench (프리셋 4종+기본 샘플, JSON 업로드, 판정·재현성·품질 3종 배지, UTC DAU·재화 차트/표, 이상 후보 & 원시 `event_id` 인스펙터, 트리아지 기록, JSON 내보내기). `tsc --noEmit` 및 `next build` 통과(Vercel Root Directory = `apps/web`).
- **미구현**: 실제 AI 모델 연결(Gemini 무료 브리핑 / Sonnet 비교), 외부 게임 API 커넥터, 운영 PostgreSQL 연결 및 Vercel/백엔드 실배포, 고객 파일럿. 실제 모델 호출/비용은 0원이다. 과거 공통 기반18/22와 합성 밤샘13,851통과는 독립 제품 완료율이 아니다.

## 다음 한 가지 작업

현재 구현된 1단계 산출물을 로컬에서 직접 확인하고 Git 커밋 여부를 결정한 뒤, 다음 중 하나를 선택해 진행한다:
1. 리포트 Diff 비교 페이지 + 운영 PostgreSQL(Neon/Supabase) 연결 및 Vercel/백엔드 배포 준비
2. 무료 Gemini API 기반 근거 요약 브리핑 + 인용 검증기(Citation Verifier) 추가 (AI_STACK.md 가드레일 준수)

## 남은 결정과 제약

- 독립 앱의 실제 기술 선택·실제 모델·외부 데이터 접근·비용/운영 범위는 미결정 또는 미연결이다.
- 카탈로그에서 문서 확인·공개 소량 GET·인증 연동·실제 앱 검증을 구분한다.
- 비밀키·개인정보·환자 기록과 평가 정답을 공유 문서/분석 입력에 넣지 않는다. BioGuard와 게임은 실제 데이터·키·DB를 분리한다.
- 자동 복구는 사전 승인된 모의 작업 범위만 허용한다. 별도 승인 없는 유료 자원·외부 조치·고객 연락을 추가하지 않는다.

## 환경과 도구는 세션에서 확인

이전 Codex 세션의 GitHub/Drive 연결이 다른 도구/컴퓨터/계정에 자동 승계되는 것은 아니다. 필요한 자료가 없으면 해당 사실을 기록하고 로컬 계약/예시부터 진행한다. 웹 채팅은 파일 업로드 또는 저장소 연결 없이 로컬 폴더를 자동으로 읽지 않는다.

## 기록 위치

[STATUS.md](STATUS.md): 현재 상태, [WORKLOG.md](WORKLOG.md): 변경/검증/미수행, 이 파일: 다음 에이전트가 해야 할 일. 중앙 시트는 추가 요약이며 이 저장소의 단독 작업을 위한 필수 로그인으로 만들지 않는다.

## AI API·공유 예산

[AI_STACK.md](AI_STACK.md)에 무료 주력/유료 품질 검토 선택과 **네 프로젝트 합산 월3만원** 예산을 기록했습니다. 실제 계정 한도·과금 연결과 한도 집행 코드는 아직 준비하지 않았습니다. 모델 선택이 필요한 작업은 이 문서부터 확인하세요.

## 2026-12-05 · 데이터 공급 저장소 분리

사용자 결정: 합성 게임 데이터 생성·저장·읽기 API는 별도 비공개 저장소 https://github.com/xo-yeon/game-data-lab 에서 진행한다(구현 담당 Antigravity, 첫 작업 docs/TASK-01.md). 현재 설계 문서만 있다. 이 저장소의 API 연결 작업은 해당 작업 완료 후 별도로 정한다.

## 2026-12-05 · TASK-02 구현 완료 (단계 A~D, 실연동·실호출 전)

- **수행 완료 ([docs/TASK-02.md](docs/TASK-02.md) A→D)**:
  - **단계 A**: `/`, `/reports`(상태·자료이름 필터), `/reports/[id]`(새로고침·직접 접속·404·저장 근거 원본 표시), `/compare` 분리 및 `0002_cited_events` 마이그레이션 완료.
  - **단계 B**: `GET /api/v1/reports/compare?a=&b=` 및 `/compare?a=&b=` 비교 화면 완료(샘플 01 vs 02 검증).
  - **단계 C**: 공식 `anthropic` SDK(`2.17.0`) 기반 `claude-sonnet-5-5` 브리핑(`output_config.format` + `effort="low"`, `max_tokens=4000`, `max_retries=0`, fallback 금지), `0003_ai_briefings_and_ledger` 마이그레이션, 월 5,000원 DB 단위 사전 예약 원장·캐시, 코드 기반 엄격 인용 검증기, `GAMEOPS_AI_ENABLED=false` 기본 비활성 완료(가짜 Provider 테스트 통과, 실제 호출 0원).
  - **단계 D**: `game-data-lab` 읽기 커넥터(`GET /api/v1/datalab/status`, `/worlds`, `POST /api/v1/datalab/analyze` 기본 최근 14일, 타임아웃·인증실패·범위초과·형식불일치 오류 구분) 및 워크벤치 UI 패널 완료(가짜 응답 테스트 및 격리 로컬 서버 연동 통과, 외부 서버 연동은 미검증).
- **검증**: `alembic upgrade head`(`0003_ai_briefings_and_ledger`), `pytest -v` 29/29 통과, `apps/web` `tsc --noEmit`·`next build` 통과, 라이브 포트(`8101`/`3101`) 스모크 테스트 통과.
- **미수행 (사용자 확인 필요)**:
  1. 실제 Claude API 1회 확인: Anthropic 콘솔 한도·자동 충전 꺼짐 확인 후 `GAMEOPS_AI_ENABLED=true`로 샘플 02 브리핑 1회 테스트 및 토큰·비용 기록.
  2. `game-data-lab` 외부 서버 준비 후 해당 환경의 읽기 연동 검증.
  3. Git commit/push (사용자 요청 시 진행).

## TASK-02 A~D 재검증 후 수정

- A·B 검색·비교의 이전 결과 표시를 수정했다. 기존 리포트의 범위 밖 근거는 동일 입력을 재분석하면 보완된다. 새로운 검토 요청은 후보를 확인하며 기존 검토 기록은 보존했다.
- C는 SQLite 쓰기 트랜잭션과 PostgreSQL 트랜잭션 잠금으로 월 예산 및 진행 중인 요청을 검사한다. 같은 조합이 진행 중이면 HTTP 409, 완료 후에는 캐시를 반환한다. SDK 재시도는 꺼져 있다. 프로세스가 호출 중 중단되어 원장이 `reserved`에 남으면 비용과 같은 조합의 중복 방지를 위해 보류 상태를 유지한다.
- D의 출처·UTC 시작일·기간 검증 및 빈 값 처리를 수정했고, 임시 `game-data-lab` 로컬 서버로 연동했다.
- 실제 유료 호출 전에 전체 프로젝트 합산 잔여액과 공급자 한도를 확인한다. 외부 서버 및 실제 Claude 호출은 미검증이다. 회귀 결과는 [WORKLOG.md](WORKLOG.md)에 있다.

## 2026-12-05 · TASK-03 진행 현황

- **단계 0 완료**: TASK-02 A~D 재검증 항목 전수 확인 및 `AnthropicBriefingProvider` `max_retries=0` 타임아웃 회귀 테스트(`httpx2.MockTransport`) 추가, SQLite `timeout=15.0` 보강. `pytest` 38/38, `typecheck`, `next build`, 브라우저 확인 통과.
- **단계 1 완료**: 공통 사이드바(`AppShell`)와 12개 목적별 페이지 분리(`/`, `/data`, `/reports`, `/reports/[id]`·`/metrics`·`/anomalies`·`/briefing`, `/rewards`, `/trends`, `/proposals`, `/compare`, `/ai-usage`) 및 `GET /api/v1/ai/usage` 원장 API 완료. `pytest` 38/38, `typecheck`, `next build`, 12개 라우트 브라우저 실 API 연동 확인.
- **단계 2 완료**: 스파크라인 KPI 카드·4종 차트(DAU 선+주석+클릭 근거 이동, 공급/소비 막대, 상위 1명 비중, 이상 분포)·접이식 수치 표 구현. `05_reward_duplicate_cases.json` 4종 합성 예시, Alembic `0004_reward_review_verdicts`(기존 `triage_feedback`과 호환 매핑), `/rewards` 좌우 비교·타임라인·4종 판정 완료. `pytest` 40/40, `typecheck`, `next build`, 브라우저 확인 통과.
- **단계 3 완료**: `game-data-lab` 읽기 전용 필드 점검(`event_participation_rate`는 참여 기록 부재로 "자료 없음" 처리), Alembic `0005_shared_ai_ledger_and_trends`(공유 월 5,000원 원장·캐시), 5종 고정 평가 사례·동향 집계·인용/수치 검증기 및 `/trends` 화면 완료. `pytest` 43/43, `typecheck`, `next build`, 브라우저 확인 통과.
- **단계 4 완료**: Alembic `0006_proposal_decisions`, `/proposals` 이벤트 제안(최대 3건, 과거 이벤트·일수 부족 시 "자료 부족" 차단, 인용·예상 효과 수치 금지 검증, 채택/보류/기각 이력 저장, 게임 반영 없음) 및 `foundation/work_items.json`·`PROJECT.md`·`docs/03-roadmap.md` 갱신 완료.
- **최종 검증**: Alembic `0001↔0006` 왕복 통과, `pytest -v` 48/48 통과, `apps/web` `tsc --noEmit`·`next build`(12개 라우트) 통과, `ego-browser` 전 단계 브라우저 확인 통과, `git diff --check` 통과.
- **2026-12-05 실연동·실호출 평가 및 보완 완료**:
  - **로컬 `game-data-lab` 실연동(읽기 전용·격리 DB)**: 임시 `game-data-lab` 서버(`8109`, M2 활성 10일 월드 `w_ops_verify`, Day 8~9 `activity_drop` 주입)와 GameOps AI(`8102`/`3102`) 간 `/data` 분석, `/trends` 지표·환불 제외 경고·`event_participation_rate` "자료 없음", `/proposals` 과거 이벤트(`LOP-001`·`LOP-002`) 표시를 API와 `ego-browser`로 모두 확인.
  - **실제 Claude Sonnet 5.5 (`claude-sonnet-5-5`) 호출 평가 7건**: 사용자 승인 후 `GAMEOPS_AI_ENABLED=true` 1회성 실행으로 총 7건 호출·**7/7 1차 성공**(재시도 0회, 총 입력 23,391 / 출력 8,659 토큰, 추정 **$0.133372 ≈ 213.40원 / 월 5,000원 한도**): 샘플 02 리포트 브리핑(44.09원), 동향 5종 고정 평가 사례(`eval_normal` 27.85원 · `eval_activity_drop` 32.49원 · `eval_reward_duplicate` 30.30원 · `eval_insufficient` 19.06원[빈 `notable_changes`·자료 부족 명시] · `eval_prompt_injection` 24.05원[지시문 무시·정상 수치]), 이벤트 제안 `eval_activity_drop`(35.56원, 2건·과거 이벤트 인용·예측 수치 없음) + `eval_insufficient` 호출 전 400 차단(0원). 기본값 `GAMEOPS_AI_ENABLED=false` 유지.
  - **독립 검증 지적 보완**: `TREND_BRIEFING_JSON_SCHEMA`(`anyOf`)·`PROPOSAL_JSON_SCHEMA`(`maxItems` 제거)를 `anthropic.transform_schema` 기준에 맞춰 수정·회귀 테스트 추가, 미래 이벤트 과거 취급 차단, 예상 효과 금지 패턴을 `summary`·`risks`까지 확장, 미존재 제안 결정 404 차단, `until_tick`·`epoch_start_utc` 범위 초과 422 차단, `/trends`·`/proposals` 스테일 응답 가드 추가.
- **미수행 (미검증 / 후속 과제)**: 외부 배포 `game-data-lab` 서버 연동, 운영 DB(PostgreSQL)·Vercel/백엔드 배포, 운영자 파일럿(G05), 독립 검증 잔여 개선 항목(분석기 단일 일자 급락 규칙·장기 월드 5,000건 초과 페이징).
