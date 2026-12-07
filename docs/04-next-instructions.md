# 다음 작업 지시서

작성 2026-12-05 · 개정 2026-12-07 · 구현 Antigravity, 계획·검증 Claude · **1단계 검증 통과 · 2단계 착수 가능**

기획 근거: [포트폴리오 기획안](05-portfolio-plan.md)(2026-12-07 확정). 이 문서는 그 기획안을 구현 순서로 옮긴 것이다. 기획이 바뀌면 05를 먼저 고치고 이 문서를 맞춘다.

## 목표

취업용 포트폴리오로 쓸 수 있는 라이브옵스 에이전트를 만든다. 면접관이 3분 시연과 README만 보고 다음을 확인할 수 있어야 한다.

1. AI 초안을 코드 규칙이 검증하고, 틀리면 막고 다시 만든다.
2. 사람이 승인하기 전에는 게임(모의 운영 API)에 반영되지 않는다.
3. 감지 정확도와 처리 비용·시간이 숫자로 보인다.
4. 기술 선택의 이유가 문서로 남아 있다.

## Antigravity 시작 방법

사용자가 "해줘", "이어서 해줘"라고만 해도 아래 순서로 진행한다. 입력→처리→결과 흐름은 사용자가 2026-12-07에 확정했으므로 다시 묻지 않는다.

1. HANDOFF.md를 읽고, 이 문서의 **진행 체크리스트**에서 `[ ]`인 첫 하위 작업을 찾는다.
2. 해당 하위 작업의 상세 절을 읽고 구현·테스트한다.
3. 체크리스트를 `[x]`로 바꾸고 WORKLOG.md에 기록한 뒤, 같은 커밋에 넣는다. **푸시하지 않는다**(푸시는 Claude가 검증 후에 한다).
4. 같은 단계의 다음 하위 작업으로 계속한다.
5. 단계의 마지막 하위 작업이 끝나면 **멈추고** STATUS·HANDOFF를 갱신한 뒤 "Claude 검증 대기"로 보고한다. 검증 통과 표시(`검증: 통과`)가 붙기 전에는 다음 단계로 넘어가지 않는다.
6. 다음 단계의 상세가 "개요"뿐이면 구현하지 말고 Claude에게 상세 작성을 요청한다. "(사용자, …)"로 표시된 하위 작업은 구현하지 말고 멈춰서 보고한다.
7. 막히면(테스트가 이유 없이 실패, 문서와 코드가 충돌, 유료 자원·외부 계정 필요) 멈추고 WORKLOG에 상황을 적는다.

## 진행 체크리스트

하위 작업이 끝날 때마다 Antigravity가 갱신한다. 단계 검증 표시와 푸시는 Claude가 한다.

**1단계 · 운영 요청 흐름** — 검증: 통과(2026-12-07 3차, Claude)
- [x] 1-0 결정 기록, 의존성, 정책 파일, 정책 검증 함수
- [x] 1-1 저장 구조 (Alembic 0007)
- [x] 1-2 LangGraph 흐름
- [x] 1-3 모의 운영 API
- [x] 1-4 REST API
- [x] 1-5 화면 `/plan`
- [x] 1-6 기존 결함 2·3 수정
- [x] 1-7 테스트 보강과 완료 기준 확인
- [x] 1-8 Claude 검증 지적 수정 (아래 "1-8" 절)
- [x] 1-9 Claude 2차 검증 지적 수정 (아래 "1-9" 절)

**2단계 · 감지 강화와 성적표** — 검증: 대기
- [ ] 2-0 결정 기록과 감지 정책 파일
- [ ] 2-1 일별 시계열과 하루 급변 감지 (남은 문제 1)
- [ ] 2-2 영역 감지기 4종
- [ ] 2-3 증분 수집 (Alembic 0008, 남은 문제 4)
- [ ] 2-4 감지 실행 API와 저장
- [ ] 2-5 성적표 채점 스크립트
- [ ] 2-6 화면 `/quality`
- [ ] 2-7 테스트와 완료 기준 확인
- [ ] 2-G (사용자, game-data-lab 저장소) 시나리오 월드 준비 — 2-8 선행
- [ ] 2-8 실제 월드 성적표 생성

**3단계 · 감지부터 해결까지** — 상세 작성 전 (Claude)

**R단계 · 과거 자료 검색** — 검증: 대기
- [ ] R-0 결정 기록과 임베딩 모델 선택
- [ ] R-1 합성 자료 묶음과 평가 질문
- [ ] R-2 색인
- [ ] R-3 검색 3종
- [ ] R-4 검색 성능 평가
- [ ] R-5 기획 흐름 연결
- [ ] R-6 API와 화면
- [ ] R-7 테스트와 완료 기준 확인

**D단계 · 공개 시연 배포** — 착수 전 계정·비용 확인 (Claude·사용자)

## 작업 방식

- 단계는 하위 작업(1-0, 1-1 …) 단위로 진행한다. 하위 작업마다 **구현 → 테스트 → 기록 → 로컬 커밋**한다. Antigravity는 푸시하지 않는다.
- **검증·푸시는 Claude**(사용자 결정 2026-12-07): 단계가 끝나면 Claude가 검증 항목을 수행하고, 통과하면 `검증: 통과`·WORKLOG·STATUS·HANDOFF를 갱신해 커밋한 뒤 그때까지의 커밋을 함께 푸시한다. 불합격이면 실패 항목을 체크리스트 아래와 WORKLOG에 적어 커밋만 하고 푸시하지 않는다. Antigravity가 고친 뒤 다시 검증한다.
- 문서 단위 커밋·푸시 규칙(AGENTS.md)은 Claude의 기획 문서 작업에 적용한다. Antigravity 구현 중 함께 바뀐 문서는 위 검증 뒤 푸시에 포함한다.
- 하위 작업이 끝나면 WORKLOG.md에 변경·검증·미수행을 남기고, 단계가 끝나면 STATUS.md·HANDOFF.md를 갱신한다.
- 이 문서와 다르게 구현해야 하면 멈추고 사유를 WORKLOG에 적는다. 임의로 범위를 늘리지 않는다.
- 커밋에서 `apps/web/next-env.d.ts`, `apps/web/tsconfig.json`의 임시 빌드 폴더 변경은 제외한다.
- 기존 작업 규칙(HANDOFF.md)을 따른다: API 코드를 바꾸면 8000번 서버 재시작, dev 서버가 켜진 폴더에서 `npm run build` 금지.

## 공통 원칙

- **역할 분리:** 감지·수치 계산·정책 검증·보상 계산은 코드. 해석·문장·초안은 AI.
- **수치 규칙:** AI가 쓰는 자유 문장에는 숫자를 넣지 않는다. 수치는 `{reward_table}`, `{period}`, `{dau_latest}` 같은 자리표시자로 쓰고 코드가 채운다. 검증기는 자유 문장 필드에 숫자가 있으면 실패시킨다(허용 목록: 스테이지 이름 등 정책 파일에 등록된 고유명사).
- **승인:** 게임에 영향을 주는 일(모의 반영, 공지 내보내기)은 승인 상태를 **서버에서** 확인한다. 화면 버튼 비활성만으로 막지 않는다.
- **AI 호출:** 기존 `services/ai_provider.py`와 `AiRepository.reserve_feature_call`을 그대로 쓴다. 월 한도 10,000원 공유, 재시도·대체 모델 없음. LangChain 모델 래퍼(`langchain-anthropic` 등)는 쓰지 않는다. 원장을 우회하기 때문이다.
- **실제 호출:** 개발과 테스트는 가짜 제공자로 한다. 실제 Claude 호출은 단계 검증 때 Claude가 사용자 승인을 받아 소수만 실행한다.
- **AI 끈 서버:** 루트 `.env`는 `GAMEOPS_AI_ENABLED=true`이고 키가 들어 있다. 검증·시연 확인용으로 서버를 띄울 때는 승인된 실호출이 아니면 `GAMEOPS_AI_ENABLED=false GAMEOPS_ANTHROPIC_API_KEY=`를 명시한다.
- **데이터:** 합성 데이터만 쓴다. game-data-lab은 읽기 키로만 접근하고, 채점 정답(incidents)은 앱이 읽지 않는다.
- **원인:** 원인은 후보로만 표시하고 근거 ID를 붙인다.

## 단계 지도

| 단계 | 내용 | 상태 |
|---|---|---|
| 1 | 운영 요청 → 기획서·보상표·공지 → 정책 검증·재작성 → 승인 → 모의 반영 | 검증 통과 |
| 2 | 감지 강화와 정확도 성적표 | **다음** |
| 3 | 오늘 화면, 타임라인, 이슈 상태, 메뉴 6개 재구성, 이슈→1단계 연결 | 대기 |
| R | 과거 자료 검색(키워드·벡터·혼합 비교), 기획 초안에 근거로 연결 | 대기 (상세 작성됨) |
| D | 공개 시연 배포 | 대기 (착수 전 계정·비용 확인) |
| 4 | 결제 동향, 커뮤니티 분위기 | 대기 |
| 5 | 매일 자동 실행 | 대기 |
| 6 | 자료 등록 화면, 실행 추적·수정률·성능 화면 | 대기 |
| 7 | 다국어 공지, 용어 검사, Slack·Jira, 방식 비교 | 대기 |

1~3단계, R, D가 포트폴리오 최소 완성선이다. 진행 순서는 1 → 2 → 3 → R → D.

---

## 1단계 · 운영 요청 흐름 (상세)

### 입력 → 처리 → 결과

- **입력:** 운영자가 목적·대상·기간·예산과 참고할 게임 데이터(합성 예시 또는 game-data-lab world)를 고른다.
- **처리:** LangGraph 흐름이 근거를 모으고 → AI가 초안을 만들고 → 코드가 정책을 검증하고(실패 시 AI 재작성 1회) → 코드가 보상을 계산하고 → 문서를 만든 뒤 → 승인 대기에서 멈춘다. 승인되면 모의 운영 API에 반영한다.
- **결과:** 내부 기획서, 유저 공지, 보상표, 운영 설정(JSON), 검증 결과, 실행 기록(단계별 시간·토큰·비용), 감사 기록.

### 흐름도

```mermaid
flowchart TB
  A["요청 입력"] --> B["근거 수집 (코드)<br/>지표 스냅샷, 기존 일정"]
  B --> C["초안 (AI)<br/>기획 항목, 보상 구성, 운영 설정"]
  C --> D{"정책 검증 (코드)"}
  D -->|"실패, 재작성 0회"| C2["재작성 (AI)<br/>위반 사유 첨부"]
  C2 --> D
  D -->|"실패, 재작성 1회 후"| H["사람 수정 필요"]
  H -->|"수정 저장"| D
  D -->|통과| E["보상 계산 (코드)"]
  E --> F["문서 생성<br/>AI 문장 + 코드 수치"]
  F --> G["승인 대기 (interrupt)"]
  G -->|반려| R["반려 종료"]
  G -->|수정| D
  G -->|승인| M["모의 반영<br/>멱등 키, 재시도 2회"]
  M --> Z["반영 완료"]
```

### 실행 상태

`collecting` → `drafting` → `validating` → (`needs_human_edit`) → `awaiting_approval` → `approved` | `rejected` → `applying` → `applied` | `apply_failed`

상태 전이는 서버의 한 함수에서만 바꾸고, 허용되지 않은 전이는 409로 거절한다.

### 1-0 · 기반: 결정 기록과 정책 파일

1. `docs/adr/` 폴더를 만들고 결정 기록 3건을 쓴다(각 1쪽 이내: 배경, 선택지, 결정, 결과).
   - `001-python-fastapi.md`: Python·FastAPI를 고른 이유(데이터 계산, AI 생태계, 타입 검사). 자바·Spring은 자바 직무 지원 시 유리하다는 점도 적는다.
   - `002-langgraph.md`: 승인에서 멈추고 재개하는 흐름이 필요해서 LangGraph를 대응·요청 흐름에만 쓴다. 기존 기능은 바꾸지 않는다.
   - `003-code-validates-ai.md`: 수치·정책은 코드, 문장은 AI. 자리표시자 규칙.
2. 의존성: `langgraph`, `langgraph-checkpoint-sqlite`. 착수 시 PyPI 최신 안정판을 확인해 `pyproject.toml`에 하한을 적고, 사용한 버전과 `interrupt`/`Command(resume=...)` 사용 가능 여부를 ADR 002에 기록한다.
3. 합성 운영 정책 파일 `foundation/ops_policy.json`과 스키마 `foundation/schemas/ops_policy.schema.json`을 만든다. 최소 항목:

```json
{
  "schema_version": "gameops-ops-policy-1",
  "currency_unit": "gem_equivalent",
  "items": [
    {"item_id": "ITM-GEM", "name": "보석", "value": 1, "max_per_user_per_event": 300, "usable_min_level": 1},
    {"item_id": "ITM-STAMINA-50", "name": "행동력 50", "value": 10, "max_per_user_per_event": 10, "usable_min_level": 1},
    {"item_id": "ITM-SSR-TICKET", "name": "SSR 확정권", "value": 300, "max_per_user_per_event": 1, "usable_min_level": 30}
  ],
  "per_user_value_cap": 600,
  "event_total_value_cap": 3000000,
  "max_duration_days": 30,
  "max_concurrent_events": 2,
  "no_overlap_same_kind": true,
  "segments": ["all", "new_7d", "returning_14d", "payers", "level_30_plus"],
  "event_kinds": ["login_bonus", "double_reward", "comeback", "compensation", "stage_challenge"],
  "numeric_proper_nouns": ["SSR"]
}
```

값은 예시다. 실제 값은 합성으로 정하고 출처를 "합성 정책"으로 표시한다.

4. 정책 검증 순수 함수 `apps/api/app/domain/ops_policy.py`. 입력은 운영 설정과 기존 일정, 출력은 위반 목록(`code`, `field`, `message`, `limit`, `actual`). 최소 위반 코드:
   - `unknown_item`: 정책에 없는 아이템 ID
   - `item_per_user_exceeded`: 아이템별 1인 한도 초과
   - `per_user_value_exceeded`: 1인 보상 가치 합계 초과
   - `event_total_exceeded`: 예상 대상자 × 1인 가치 > 이벤트 총액 한도
   - `level_restriction`: 대상 구간이 아이템 사용 레벨을 만족하지 못함(예: `new_7d`에 SSR 확정권)
   - `duration_exceeded`, `schedule_overlap_same_kind`, `too_many_concurrent`
   - `unknown_segment`, `unknown_event_kind`
   - `numeric_in_free_text`: 자유 문장 필드의 숫자

**완료 기준:** 위반 코드마다 통과·실패 테스트가 있다. 정책 파일이 스키마를 통과한다.

### 1-1 · 저장 구조 (Alembic `0007_ops_runs`)

| 테이블 | 주요 열 |
|---|---|
| `ops_runs` | `run_id`, `kind`(`event_plan`, 3단계에서 `incident_response` 추가), `status`, `request_json`, `source_type`, `source_id`, `snapshot_id`, `rewrite_count`, `created_at_utc`, `updated_at_utc` |
| `ops_run_steps` | `run_id`, `step`, `status`, `started_at_utc`, `ended_at_utc`, `duration_ms`, `ai_ledger_id`(nullable), `error_code` |
| `ops_drafts` | `run_id`, `version`, `author`(`ai`/`human`), `content_json`, `violations_json`, `created_at_utc` |
| `ops_audit_log` | `run_id`, `actor_label`, `action`(`approve`/`reject`/`edit`/`apply`/`export`), `note`, `created_at_utc` |
| `mock_ops_applied` | `idempotency_key`(unique), `run_id`, `config_json`, `applied_at_utc` |

- 토큰·비용은 `ai_call_ledger`에 이미 있으므로 `ai_ledger_id`로 연결만 한다.
- LangGraph 체크포인트는 별도 파일 `.local/gameops-graph.sqlite`에 둔다. Alembic 대상이 아니다.
- 사람 수정은 `ops_drafts`에 새 버전으로 저장한다. 6단계 수정률 계산의 원천이다.

**완료 기준:** SQLite에서 0001→0007 왕복 마이그레이션 통과.

### 1-2 · LangGraph 흐름

위치: `apps/api/app/agents/event_plan_graph.py`(그래프), `apps/api/app/services/ops_run_service.py`(서비스).

- 노드: `collect_context`, `draft`, `validate`, `rewrite`, `compute_rewards`, `render_docs`, `await_approval`, `apply`.
- `thread_id`는 `run_id`. `await_approval`에서 `interrupt()`로 멈추고, 승인·반려·수정 요청이 오면 `Command(resume=...)`로 재개한다.
- `draft`·`rewrite`·`render_docs`만 AI를 부른다. 각 호출은 `feature_type`을 `event_plan_draft`, `event_plan_rewrite`, `event_plan_docs`로 원장에 남긴다. 예산 초과·AI 비활성이면 실행을 `needs_human_edit`로 보내고, 운영자가 빈 양식에서 직접 작성할 수 있게 한다.
- `rewrite`는 위반 목록을 프롬프트에 붙여 **최대 1회**. 그래도 실패하면 `needs_human_edit`.
- `compute_rewards`: 대상 구간 예상 인원은 스냅샷의 코드 계산값(예: 최근 DAU 평균, 구간 비율은 정책 파일의 합성 비율)으로 정한다. 출력은 보상표(아이템, 1인 수량, 1인 가치, 예상 대상자, 총 가치)와 "확정 필요" 표시.
- 노드마다 `ops_run_steps`에 시작·종료·소요 시간을 남긴다.
- 입력 문자열(목적 메모, 데이터 이름)은 비신뢰 데이터로 프롬프트에 넣는다. 기존 프롬프트의 지시문 주입 방어 문구를 따른다.

**AI 출력 형식(초안):** 기획 항목(배경, 목표 지표 ID, 대상, 참여 조건, 위험, 성과 확인 방법, 출시 전 점검표)과 운영 설정(`event_kind`, `segment`, `start_day`, `end_day`, `rewards: [{item_id, qty_per_user}]`, `reward_multiplier`). 자유 문장에는 자리표시자만 쓴다.

**문서 2종:**

| | 내부 기획서 | 유저 공지 |
|---|---|---|
| 항목 | 배경과 근거 수치, 목표 지표, 대상, 기간, 참여 조건, 보상표, 위험, 성과 확인 방법, 출시 전 점검표 | 제목, 기간, 대상, 참여 방법, 보상, 유의사항 |
| 제외 | | 내부 지표, 원인 추정, 예상 대상자 수 |

수치는 코드가 자리표시자를 채워 넣는다. 공지에 내부 지표 자리표시자가 있으면 검증 실패.

### 1-3 · 모의 운영 API

위치: `apps/api/app/api/v1/mock_ops.py`, `apps/api/app/services/mock_ops_service.py`. game-data-lab과 무관한, gameops-ai 내부의 가짜 게임 운영 서버다.

- `POST /api/v1/mock-ops/events`, 헤더 `Idempotency-Key` 필수. 같은 키는 처음 결과를 그대로 반환하고 중복 반영하지 않는다.
- `GET /api/v1/mock-ops/events`: 반영된 이벤트 목록(일정 중복 검증에도 사용).
- 재시도 시험용 설정 `GAMEOPS_MOCKOPS_FAIL_FIRST_N`(기본 0): 처음 N번 503을 반환.
- `apply` 노드는 `run_id` 기반 고정 멱등 키로 최대 2회 재시도한다. 모두 실패하면 `apply_failed`.
- 모의 반영 엔드포인트도 실행 상태가 `approved`가 아니면 거절한다(409).

### 1-4 · REST API

| 경로 | 내용 |
|---|---|
| `POST /api/v1/ops-runs` | 요청 생성과 흐름 시작(승인 대기 또는 사람 수정 필요까지 진행) |
| `GET /api/v1/ops-runs`, `GET /api/v1/ops-runs/{run_id}` | 목록, 상세(단계, 초안 버전, 위반, 문서, 감사 기록, 비용 합계) |
| `POST /api/v1/ops-runs/{run_id}/drafts` | 사람 수정 저장 → 코드 재검증 |
| `POST /api/v1/ops-runs/{run_id}/simulate` | 보상 총량·수량 변경 → 코드로 재계산·재검증만, 저장 안 함 |
| `POST /api/v1/ops-runs/{run_id}/decision` | `approve` / `reject` / `request_changes`, 감사 기록 |
| `POST /api/v1/ops-runs/{run_id}/apply` | 승인된 실행만 모의 반영 |
| `GET /api/v1/ops-runs/{run_id}/export?doc=notice\|plan` | 마크다운 내보내기. 승인 전 409 |

### 1-5 · 화면 `/plan`

- 사이드바에 "기획" 항목을 추가한다. 메뉴 6개 재구성은 3단계에서 한다.
- **입력:** 목적(정책의 `event_kinds`와 메모), 대상 구간, 시작일·기간, 예산(1인 가치·총액), 데이터 출처. "시연 시작" 버튼은 예산을 넘기도록 준비된 요청을 채운다(차단 → 재작성 장면을 보여주기 위함).
- **진행:** 왼쪽에 단계 목록(상태, 소요 시간, AI 여부, 비용), 오른쪽에 결과 미리보기.
- **검증:** 위반을 빨간 항목으로 표시하고, 재작성 전후 초안을 비교해서 보여준다.
- **보상 시뮬레이션:** 슬라이더로 총량·수량을 바꾸면 `/simulate` 결과(통과·위반)가 바로 보인다. 저장은 "수정 저장"으로만.
- **승인:** 승인·수정 요청·반려 버튼, 담당자 라벨과 메모. 승인 전에는 반영·내보내기 버튼이 잠긴다.
- **반영:** 결과(멱등 키, 시도 횟수)와 감사 기록.
- 모든 수치 옆에 출처(코드 계산·정책 파일·사람 수정), AI 문장에는 "AI 작성" 표시.
- 기존 화면처럼 늦게 도착한 이전 요청 응답이 현재 화면을 덮지 않게 한다(`requestIdRef` 방식).

### 1-6 · 기존 결함 수정 (같은 방식 적용)

- `domain/trends.py` `verify_trend_briefing`: 자유 문장의 숫자 금지와 자리표시자 방식으로 바꾼다.
- `domain/proposals.py`: 예상 효과 수치를 정규식 대신 "자유 문장 숫자 금지"로 막는다.
- 프롬프트 버전을 올려 이전 캐시와 섞이지 않게 한다.

### 1-7 · 테스트

가짜 제공자로 다음을 검사한다.

1. 정상: 요청 → 초안 통과 → 승인 대기 → 승인 → 반영 → `applied`
2. 차단과 재작성: 첫 초안이 `per_user_value_exceeded` → 재작성 통과
3. 재작성 실패: 두 번 모두 위반 → `needs_human_edit` → 사람 수정 → 통과
4. 승인 없는 반영·내보내기: 409, 모의 반영 테이블 변화 없음
5. 멱등: 같은 실행을 두 번 반영해도 1건
6. 재시도: `FAIL_FIRST_N=1`이면 2번째 시도에 성공, `3`이면 `apply_failed`
7. 숫자 규칙: 자유 문장에 숫자가 있으면 실패, 등록 고유명사는 통과. 공지에 내부 지표 자리표시자가 있으면 실패
8. 예산 초과·AI 비활성: AI 호출 없이 `needs_human_edit`
9. 재개: 서버 재시작(새 그래프 인스턴스) 뒤에도 같은 `run_id`로 승인·재개 가능
10. 잘못된 상태 전이: 409
11. 지시문 주입: 목적 메모의 지시문이 출력 형식을 바꾸지 못함
12. 1-6 회귀: 동향 요약·제안의 지어낸 수치가 거절됨

### 1단계 완료 기준

- pytest 전체 통과, `tsc --noEmit` 통과, `next build` 통과(dev 서버와 다른 폴더 또는 서버 종료 후).
- 브라우저에서 "시연 시작" → 차단 → 재작성 → 슬라이더 조정 → 승인 → 반영까지 끊김 없이 진행.
- 실행 상세에 단계별 시간·토큰·원화 비용이 보인다.
- WORKLOG·STATUS·HANDOFF 갱신.

### Claude 검증 항목 (1단계 종료 후)

- 위 테스트를 직접 재실행하고, 승인 없는 반영을 API로 직접 호출해 본다.
- 사용자 승인 후 실제 Claude로 3회 이내 실행(정상 1, 차단 유도 1, 예비 1). 건당 비용을 기록한다. 예상: 실행 1건에 AI 2~3회, 합계 150원 이내(미실측).
- 문서 2종의 수치가 코드 계산값과 일치하는지 대조한다.
- 통과하면 `검증: 통과` 표시, 기록 갱신, 커밋·푸시. 이어서 2단계 상세를 작성해 커밋·푸시한다.

### Claude 검증 결과 (2026-12-07, 1차) — 불합격

통과한 항목:
- pytest 77/77, `tsc --noEmit`, `next build` 통과. Alembic 0001↔0007 왕복 통과(임시 DB).
- 승인 전 `/apply`·`/export` 409, 승인 전 모의 반영 직접 호출 409, 모의 반영 테이블 변화 없음.
- 사람 수정의 위반 3종(`item_per_user_exceeded`, `per_user_value_exceeded`, `numeric_in_free_text`) 검출, 승인 → 반영 → 재반영 시 같은 결과, 감사 기록 `edit·edit·approve·apply`.
- 문서 수치 대조 일치: 예상 대상자 18명(기준 DAU 115.71 × 합성 비율 0.15, 올림), 1인 350, 총 6,300, 보석 5,400·행동력 900, 최근 DAU 66, 실패율 58%. 공지에 내부 지표 없음.
- 실제 Claude 실행 1건(계획에 없던 호출, 아래 참고): 초안이 `numeric_in_free_text`("7일", "1인당")로 차단 → 재작성 통과 → 문서 통과 → 승인 대기. AI 3회 80.41원으로 예상(150원 이내)과 맞았다. 검증기는 `{dau_avg_7d}` 같은 자리표시자 안의 숫자는 정상적으로 제외했다.

실패한 항목(1-8에서 수정):
1. 승인 우회. 승인된 실행에 대해 `POST /api/v1/mock-ops/events`를 다른 운영 설정(SSR 확정권 99개, 정책 위반)과 다른 멱등 키로 직접 부르면 그대로 반영되고, 한 실행에 반영 기록이 2건 생긴다.
2. 문서 단계 막힘. 사람 수정이 정책을 통과해도 AI 문서 문장에 숫자가 있으면 `needs_human_edit`로 간다. 사람은 문서가 아니라 초안만 고칠 수 있어 다시 저장해도 같은 유료 호출이 반복된다. 실제 문서 호출 2회 중 1회가 "1인당"의 "1"로 실패했다. 이때 문서 위반이 초안 위반 목록을 덮어써서 화면에 초안 문제처럼 보인다.
3. 고아 실행. 없는 `source_id`로 만들면 404를 반환하지만 실행 행이 `collecting`으로 남아 목록에 계속 보인다.
4. 사소: 코드 양식 공지의 조사 오류("출석 보너스 이벤트을 진행합니다").

계획에 없던 실제 호출: Claude가 검증용 임시 서버를 띄울 때 루트 `.env`의 AI 활성 설정을 확인하지 않아 사용자 승인 없이 4회(95.84원)가 호출됐다. 기록은 임시 DB에만 있고 `.local/gameops.sqlite` 원장에는 없다. 재발 방지로 위 "AI 끈 서버" 규칙을 추가했다.

### 1-8 · Claude 검증 지적 수정

1. **모의 반영 우회 차단(필수).** `services/mock_ops_service.py` `apply_event`:
   - 본문 `config`가 해당 실행의 최신 초안 `config`와 다르면 409 `config_mismatch`. 비교는 `model_dump()` 동등 비교.
   - 실행당 반영 1건. 같은 `run_id`로 반영된 행이 이미 있으면 키가 달라도 새 행을 만들지 않고 409 `already_applied`. 같은 키 재요청은 지금처럼 처음 결과를 반환한다. 마이그레이션은 추가하지 않는다. 서비스에서 검사한다.
2. **문서 단계 대체(필수).** `agents/event_plan_graph.py` `render_docs_node`:
   - AI 문서가 형식 오류이거나 `verify_document_templates` 위반이면 추가 AI 호출 없이 `build_code_only_doc_templates`로 대체하고 `awaiting_approval`로 진행한다. 문서 `author`는 `code_template`이다.
   - 단계 기록은 `status="fallback"`, `error_code`에 첫 위반 코드, `ai_ledger_id`는 그대로 남긴다. 초안 위반 목록(`update_latest_draft_violations`)은 덮어쓰지 않는다.
   - `/plan` 단계 목록에 `fallback`을 "코드 양식으로 대체"로 표시한다.
   - `ops_docs.py`의 초안·문서 시스템 프롬프트에 대체 표현 안내를 추가한다. 예: "1인당"→"유저별", "7일 평균"→"최근 평균", 기간·날짜는 `{period}`. `EVENT_PLAN_PROMPT_VERSION`을 올린다.
3. **고아 실행 정리(권장).** `create_run`에서 그래프 실행 중 예외가 나면 그 실행의 `ops_run_steps`·`ops_drafts`·`ops_runs` 행을 지우고 예외를 다시 던진다. 404 응답은 유지한다.
4. **공지 조사(사소).** 코드 양식 문장에서 라벨 뒤 조사를 받침에 맞게 고르거나, 조사가 필요 없는 문장으로 바꾼다.

테스트 추가(가짜 제공자):
- 승인 후 다른 `config`로 직접 호출 시 409 `config_mismatch`, 반영 행 수 변화 없음.
- 같은 `config`, 다른 키로 두 번 호출 시 두 번째 409 `already_applied`, 반영 행 1건.
- 문서 AI가 숫자 포함 문장을 반환하면 `awaiting_approval`, `documents.author == "code_template"`, 문서 단계 `fallback`, 제공자 호출 수 증가 없음, 초안 위반 목록 비어 있음.
- 없는 `source_id`로 생성 시 404, 실행 목록에 남지 않음.

완료 후 STATUS·HANDOFF·WORKLOG를 갱신하고 "Claude 검증 대기"로 멈춘다. Claude 재검증은 위 지적을 API로 재현하고, 사용자 승인 후 실제 실행 1건(AI 3회 이내, 100원 이내 예상)으로 문서 단계를 확인한다.

### Claude 검증 결과 (2026-12-07, 2차) — 불합격

1-8 확인(통과):
- pytest 79/79, `tsc --noEmit`, `next build` 통과.
- AI를 끈 임시 서버에서 1차 지적 재현 시도:
  - 다른 설정으로 직접 반영하면 409, 반영 행 0건.
  - 같은 설정·다른 키로 다시 반영하면 409 `already_applied`, 반영 행 1건.
  - 없는 `source_id`는 404이고, 실행 목록에 남지 않음.
  - 공지 조사 "이벤트 안내입니다"로 수정됨.
  - AI 호출 0건.
- 실제 Claude 실행 1건(사용자 승인): 초안이 1회에 정책을 통과했고(프롬프트 v2), AI 문서도 숫자 규칙을 통과해 승인 대기 → 승인 → 반영까지 진행. AI 2회 55.29원.
- 문서 수치는 코드 계산값과 일치: 예상 대상자 18명, 1인 175, 총 3,150, 보석 1,800·행동력 900·골드 주머니 450.

실패한 항목(1-9에서 수정):
1. **유저 공지에 내부 자리표시자 노출.** 공지 "참여 방법"은 AI 초안의 `plan.participation_condition`을 그대로 쓴다. 실제 출력에서 이 문장에 `{per_user_value}`, `{event_total_value}`가 들어 있었다. 공지용 치환에는 내부 값이 없으므로 중괄호 원문이 유저 공지에 그대로 찍혔다. 문서 검증(`verify_document_templates`)은 AI 문서 필드만 보고 공지에 들어가는 초안 필드는 보지 않는다. "공지에 내부 지표 자리표시자가 있으면 검증 실패" 규칙 위반이다.
2. **조사 오류.** AI는 자리표시자 이름을 보고 조사를 고르고, 코드는 나중에 값을 넣는다. 그래서 값의 받침과 조사가 어긋난다. 실제 출력 예: "복귀 유저 (14일 미접속 후 복귀)을", "출석 보너스 이벤트이 진행됩니다", "출석 보너스 이벤트을", "66명 (코드 계산)를", "115.71명 (코드 계산)와", "골드 주머니 5개을". 시연에서 가장 먼저 보이는 산출물이라 고친다.
3. 사소: 목표 지표 ID에 자리표시자 이름(`dau_latest`)이 들어감. 지표 ID는 스냅샷 지표(`dau` 등)여야 한다.

### 1-9 · Claude 2차 검증 지적 수정

1. **공지에 들어가는 초안 필드 검사(필수).**
   - `plan.participation_condition`처럼 공지에 쓰이는 초안 필드에 `NOTICE_SAFE_PLACEHOLDERS` 밖의 자리표시자가 있으면 초안 위반 `internal_placeholder_in_notice_field`(field는 해당 필드)로 처리한다. 초안 검증 단계에서 잡혀 재작성 1회 대상이 된다.
   - 초안 프롬프트에 "참여 조건은 유저 공지에도 쓰이므로 {period}, {segment_label}, {event_kind_label}, {reward_list}만 쓴다"를 추가하고 `EVENT_PLAN_PROMPT_VERSION`을 올린다.
   - 안전장치: 공지 렌더링 뒤 `user_notice_md`에 치환되지 않은 `{...}`가 남으면 해당 줄을 코드 기본 문장으로 바꾼다. 유저 공지에는 중괄호가 절대 나가지 않는다.
2. **조사 자동 보정(필수).**
   - `_substitute_placeholders`가 값을 넣은 직후, 바로 뒤에 붙은 조사를 값의 마지막 글자 기준으로 고친다.
   - 대상 쌍: 을/를, 이/가, 은/는, 와/과, 으로/로(ㄹ 받침은 "로").
   - 마지막 글자 판정: 끝의 괄호 부분 `( … )`과 공백을 빼고 본다. 한글이면 받침으로 판단한다. 숫자로 끝나면 읽는 소리로 판단한다(0영·1일·3삼·6육·7칠·8팔은 받침 있음, 1·7·8은 ㄹ, 나머지 없음). 영문·기호로 끝나면 바꾸지 않는다.
   - 내부 기획서와 공지 모두에 적용한다. "이며/며", "이다/다"처럼 위 다섯 쌍 밖은 바꾸지 않는다.
3. **목표 지표 ID 검사(권장).** `plan.target_metric_id`가 스냅샷 지표 ID 목록에 없으면 초안 위반 `unknown_metric_id`.

테스트 추가(가짜 제공자):
- 참여 조건에 `{per_user_value}`가 있는 초안 → `internal_placeholder_in_notice_field` → 재작성 → 통과.
- 렌더링 안전장치: 어떤 입력이든 `user_notice_md`에 `{`가 없음.
- 조사 보정: "{event_kind_label}을"→"출석 보너스 이벤트를", "{segment_label}을"(복귀 유저 (14일 미접속 후 복귀))→"…를", "{dau_latest}를"(66명 (코드 계산))→"66명 (코드 계산)을", "{reward_list}을"(…5개)→"…5개를", "{dau_avg_7d}와"(115.71명 …)→"…과", 영문 끝 값은 그대로.
- 실제 출력 회귀: `apps/api/tests/fixtures/stage1_real_outputs_2026-12-07.json`(2차 검증의 실제 AI 초안·문서 출력, 문맥, 보상표)을 가짜 제공자 입력으로 넣어, 초안은 `internal_placeholder_in_notice_field`로 걸리고 문서 렌더링 결과에 조사 오류·중괄호가 없는지 확인한다.

재검증: Claude는 2차 검증에서 저장한 실제 AI 출력을 새 렌더러에 다시 넣어 확인한다(추가 비용 0원). 새 실제 호출은 필요할 때만 사용자 승인 후 1건.

### Claude 검증 결과 (2026-12-07, 3차) — 통과

- pytest 83/83, `tsc --noEmit`, `next build` 통과.
- 저장된 실제 AI 출력으로 재확인(추가 비용 0원):
  - 초안이 `internal_placeholder_in_notice_field` 2건, `unknown_metric_id` 1건으로 걸린다. 재작성 대상이다.
  - 렌더링한 공지·기획서에 중괄호가 없다.
  - 2차에서 지적한 조사 오류 6종이 모두 고쳐졌다. 예: "이벤트가 진행됩니다", "복귀)를 대상으로", "66명 (코드 계산)을", "115.71명 (코드 계산)으로", "5개를".
- AI를 끈 임시 서버에서 1차 지적 4건 회귀를 확인했다. 모두 막혔고 AI 호출은 0건이었다.
- 브라우저 시연 흐름(시연 시작 → 차단 → 재작성 → 슬라이더 → 승인 → 반영)은 1-7에서 Antigravity가 가짜 제공자로 확인한 기록을 근거로 삼았다. 1-8은 단계 배지만, 1-9는 화면을 바꾸지 않았다. Claude가 브라우저를 직접 돌리지는 않았다.
- 남은 사소한 점(3단계 시연 정리 때 처리):
  - 공지 안전장치가 줄 전체를 기본 문장으로 바꾸므로, 제목 줄이라면 `#`가 사라진다. 현재는 문서 검증이 먼저 막아 도달하지 않는다.
  - AI 기획서 본문에 요약과 배경이 일부 중복된다.

---

## 2단계 · 감지 강화와 정확도 성적표 (상세)

작성 2026-12-07 (Claude). 이 단계는 AI를 부르지 않는다. 감지는 전부 코드이고, 비용은 0원이다.

### 입력 → 처리 → 결과

- **입력:** 합성 예시(`foundation/fixtures`) 또는 game-data-lab world(읽기 키)의 관측 묶음, 결제, 가챠 기록.
- **처리:** 일별 시계열을 만든다 → 감지기 5종이 규칙으로 이상을 찾는다 → 근거(날짜, 관측값, 기준값, 임계값, 대상 유저·이벤트 ID)와 함께 저장한다.
- **결과:** 감지 결과 목록과 정확도 성적표. 성적표는 사건 유형별로 감지·미감지·오탐·재현율·정밀도·감지 지연을 보여준다.

### 정답 분리 원칙 (면접 설명의 핵심)

- 사건 정답(어느 world에 무슨 사건을 언제 넣었나)은 game-data-lab 관리 영역에만 있다. gameops-ai 앱은 읽기 키만 쓰고 정답을 읽지 않는다.
- 채점은 앱 밖의 스크립트(`apps/api/eval/`)가 한다. 이 스크립트는 정답 파일과 앱이 저장한 감지 결과를 대조해 결과 파일만 만든다. 앱은 그 결과 파일만 읽는다.
- `apps/api/app/` 아래 코드는 `eval` 모듈과 정답 파일을 import하거나 열지 않는다. 테스트로 강제한다(2-7).
- gameops-ai 저장소에 game-data-lab 관리 키를 두지 않는다. 정답 파일은 사용자가 game-data-lab 쪽에서 내보내 이 저장소로 옮긴다(2-G).

### 2-0 · 결정 기록과 감지 정책 파일

1. `docs/adr/005-detection-and-scorecard.md`(1쪽 이내):
   - 왜 규칙 기반 감지인가: 설명 가능, 임계값 조정 가능, 비용 0원.
   - 왜 정답을 앱에서 분리하는가.
   - 성적표 지표의 정의.
2. `foundation/detection_policy.json`과 `foundation/schemas/detection_policy.schema.json`. 감지기별 임계값을 코드 밖에 둔다. 최소 항목(값은 시작값이고, 성적표를 보고 조정한다):

```json
{
  "schema_version": "gameops-detection-policy-1",
  "daily_spike": {"baseline_days": 7, "min_baseline_days": 5, "robust_z": 3.5, "drop_ratio": 0.3, "spike_ratio": 0.8,
                  "metrics": ["dau", "currency_supply", "currency_sink", "purchase_amount_usd"], "per_segment": true},
  "farming": {"new_source_max_baseline_days": 0, "min_users": 2, "user_outlier_multiplier": 3.0, "user_floor_amount": 300},
  "refund_spike": {"baseline_days": 14, "default_base_rate": 0.02, "min_purchases": 10, "rate_multiplier": 3.0, "min_rate_gap": 0.15, "z": 3.0},
  "gacha_rate": {"min_expected_count": 5, "z": 3.0, "window_days": 7},
  "reward_duplicate": {"use_analyzer_rule": true},
  "variants": {"strict": {"robust_z": 4.5, "z": 4.0}, "loose": {"robust_z": 2.5, "z": 2.0}}
}
```

`variants`는 성적표의 임계값 비교(2-5)에만 쓴다.

### 2-1 · 일별 시계열과 하루 급변 감지 (남은 문제 1)

위치: `apps/api/app/domain/detectors/series.py`, `detectors/daily_spike.py`(새 폴더, 순수 함수).

- **시계열:** 관측 묶음에서 UTC 일별 값을 만든다. `dau`(세션 유저 수), `currency_supply`(양수 변동 합), `currency_sink`(음수 변동 절대값 합), 결제가 있으면 `purchase_amount_usd`. `per_segment`가 켜져 있으면 `dau`를 유저 세그먼트별로도 만든다. game-data-lab의 activity_drop은 세그먼트나 플랫폼 단위로 들어가기 때문이다.
- **하루 급변 규칙:** 대상일 d의 값 x를 직전 `baseline_days`일의 중앙값 m, MAD와 비교한다.
  - 직전 자료가 `min_baseline_days`보다 적으면 판정하지 않고 "기준 기간 부족"을 남긴다.
  - 급락: `x ≤ m × (1 − drop_ratio)`이면서 로버스트 z `0.6745 × (x − m) / MAD`가 `−robust_z` 이하. MAD가 0이면 비율 조건만 본다.
  - 급등: `x ≥ m × (1 + spike_ratio)`이면서 z가 `robust_z` 이상.
  - `x = 0`이고 `m > 0`이면 무조건 급락이고 심각도는 high다.
  - 기준값 계산에는 이미 급변으로 판정된 날을 넣지 않는다. 연속 급락이 기준을 끌어내려 둘째 날부터 놓치는 것을 막기 위해서다.
- **분석기 연결:** `domain/analyzer.py`의 기존 처음·마지막 평균 비교는 유지하고, `dau`·`currency_supply` 하루 급변 결과를 리포트 근거에 추가한다. 하루 급변이 하나라도 있으면 상태는 `review_needed`다.
- **회귀 자료:** `foundation/fixtures/06_single_day_crash.json`. 10일 중 6일째 DAU가 0명이고 처음·마지막 평균은 비슷하다. 지금 분석기는 `normal`로 판정하고, 고친 뒤에는 `review_needed`여야 한다.

### 2-2 · 영역 감지기 4종

위치: `apps/api/app/domain/detectors/`. 모두 순수 함수다. 입력은 시계열·기록, 출력은 아래 형식의 감지 결과 목록이다.

**감지 결과 형식(`Finding`):**
- `finding_id`: 감지기·대상·날짜로 만든 결정적 해시.
- `detector`: `daily_spike` | `farming` | `refund_spike` | `gacha_rate` | `reward_duplicate`
- `incident_type`: `activity_drop` | `reward_duplicate` | `farming` | `refund_spike` | `gacha_rate_mismatch` | `purchase_shift` | `other`. 성적표 대조용이다. `daily_spike`의 `dau` 급락은 `activity_drop`, `purchase_amount_usd` 급변은 `purchase_shift`, 나머지는 `other`로 둔다.
- `metric`, `segment`(없으면 null), `start_day`, `end_day`, `severity`(`low` | `medium` | `high`), `observed`, `baseline`, `threshold`.
- `evidence`: 유저 ID나 이벤트 ID 최대 20개, 전체 건수.
- `summary`: 코드가 만든 한국어 한 문장. AI가 아니다.

**감지기:**

1. **farming:** game-data-lab의 farming은 일부 유저에게 평소에 없던 출처(`source`)의 재화 지급을 반복해서 넣는다.
   - 새 출처: 기준 기간에 `new_source_max_baseline_days`일 이하로만 보이던 출처가 오늘 `min_users`명 이상에게 지급되면 감지한다.
   - 유저 이상치: 유저의 하루 재화 획득이 `max(user_floor_amount, 기준 기간 전체 유저 하루 획득 p95 × user_outlier_multiplier)`를 넘으면 감지한다.
   - 근거에는 유저 목록과 출처를 넣는다.
2. **refund_spike:** 결제일 기준 환불 비율 = 그날 결제 중 나중에 환불된 건수 ÷ 그날 결제 건수. 3일 이동 합으로 계산한다.
   - 결제가 `min_purchases`건 미만이면 판정하지 않고 "표본 부족"을 남긴다.
   - 기준 비율 b는 직전 `baseline_days`일이다. 자료가 없으면 `default_base_rate`를 쓴다.
   - `rate ≥ max(b × rate_multiplier, b + min_rate_gap)`이면서 이항 z가 `z` 이상이면 감지한다.
3. **gacha_rate:** 가챠 ID와 등급별로 `window_days` 이동 구간의 관측 횟수와 기대 횟수(n × 표 확률)를 비교한다.
   - 기대 횟수가 `min_expected_count` 미만이면 판정하지 않고 "표본 부족"을 남긴다. 작은 world에서는 전설 등급이 대부분 여기에 해당한다. 성적표에서 그대로 드러낸다.
   - 양측 이항 z의 절대값이 `z` 이상이면 감지한다. game-data-lab은 전설 확률을 낮추는 방향으로 사건을 넣으므로 낮은 쪽이 주 대상이지만, 높은 쪽도 잡는다.
4. **reward_duplicate:** 기존 분석기의 `business_reward_duplicate`를 감지 결과 형식으로 옮긴다. 새 규칙을 만들지 않는다.

자료가 없는 감지기(예: 합성 예시에는 결제·가챠가 없음)는 결과 0건과 "자료 없음"을 남긴다. 오류가 아니다.

### 2-3 · 증분 수집 (Alembic `0008_datalab_sync`, 남은 문제 4)

지금은 `stage-attempts`·`purchases`를 매번 처음부터 최대 5,000건 읽는다. 그래서 오래된 world는 최근 자료가 빠진다. game-data-lab의 영역 API는 날짜 필터가 없고 커서(`after`, `limit`)만 있다(game-data-lab `docs/API.md`). 그래서 받은 기록을 로컬에 쌓고, 커서 위치를 저장해 다음에는 새 기록만 받는다.

- **테이블:**
  - `datalab_sync_state`: `world_id`, `endpoint`, `cursor`, `row_count`, `last_synced_at_utc`. 기본키는 (`world_id`, `endpoint`).
  - `datalab_records`: `world_id`, `endpoint`, `record_id`, `day_index`, `payload_json`. (`world_id`, `endpoint`, `record_id`)는 유니크, (`world_id`, `endpoint`, `day_index`)에 인덱스.
- **대상:**
  - `purchases`: 기록 ID는 `purchase_id`.
  - `stage-attempts`: ID 필드는 game-data-lab `docs/DESIGN.md`에서 확인한다.
  - `/events`: 커서는 `after_seq`이고, `gacha_pulled`만 저장한다.
  - `/gacha-tables`: 작아서 매번 전체를 읽는다.
  - 필드명은 game-data-lab 문서를 읽어 확인한다. game-data-lab 파일은 읽기만 하고 수정하지 않는다.
- **동작:**
  - `sync(world_id, endpoint)`는 저장된 커서부터 `has_more`가 거짓이 될 때까지 받는다.
  - 페이지마다 기록 upsert와 커서 저장을 한 트랜잭션으로 묶는다. 중간에 끊겨도 다음 호출이 이어서 받는다.
  - 한 호출의 상한은 `GAMEOPS_DATALAB_SYNC_MAX_PAGES`(기본 50)다. 상한에 걸리면 부분 수집 표시와 경고를 남기고, 다음 호출이 이어서 받는다.
  - 동향 묶음(`fetch_world_trend_bundle`)과 감지기는 로컬 테이블에서 필요한 날짜만 조회한다. 기존 5,000건 경고 경로는 지운다.
- `/observations`는 날짜 범위(최대 31일)를 받으므로 그대로 쓴다. 31일이 넘는 구간은 31일 단위로 나눠 받는다.

### 2-4 · 감지 실행 API와 저장

같은 Alembic `0008`에 다음 두 테이블을 만든다.

| 테이블 | 주요 열 |
|---|---|
| `detection_runs` | `run_id`, `source_type`, `source_id`, `from_day`, `to_day`, `policy_sha256`, `status`, `warnings_json`, `created_at_utc` |
| `detection_findings` | `run_id`, `finding_id`, `detector`, `incident_type`, `metric`, `segment`, `start_day`, `end_day`, `severity`, `observed`, `baseline`, `threshold`, `evidence_json`, `summary` |

| 경로 | 내용 |
|---|---|
| `POST /api/v1/detections/run` | `{source_type, source_id, from_day?, to_day?}`. world면 증분 수집 후 감지. 결과 저장 후 반환 |
| `GET /api/v1/detections/runs`, `GET /api/v1/detections/runs/{run_id}` | 목록, 상세(감지 결과, 경고, "표본 부족"·"자료 없음" 목록) |
| `GET /api/v1/quality/scorecard` | `foundation/scorecard/latest.json`을 그대로 반환. 없으면 404 `scorecard_missing` |

3단계에서 감지 결과를 이슈로 묶는다. 이 단계에서는 이슈 상태를 만들지 않는다.

### 2-5 · 성적표 채점 스크립트

위치: `apps/api/eval/`(앱 패키지 밖). 실행: `cd apps/api && .venv/bin/python -m eval.score --answers eval/answers/<파일>.json --variant default`.

- **정답 파일 형식:** `{"worlds":[{"world_id":..., "role":"incident"|"control", "days":[from,to], "incidents":[{"type":..., "start_day":..., "end_day":..., "params":{...}}]}]}`
- **채점 절차:** 각 world에 앱 API(`POST /detections/run`)나 같은 서비스 함수를 호출해 감지 결과를 얻는다. 감지기는 정답을 모른다. 그 뒤 정답과 대조한다.
  - **감지(TP):** 같은 `incident_type`이고, 감지 구간이 사건 구간과 겹치거나 종료일 뒤 2일 안. 한 사건에 여러 감지가 붙으면 1건이다.
  - **미감지(FN):** 맞는 감지가 없는 사건.
  - **오탐(FP):** 어떤 사건과도 맞지 않는 감지. `other` 유형도 오탐으로 센다. 대조 world의 오탐은 "대조 world 30일당 오탐 수"로 따로 낸다.
  - **감지 지연:** 첫 감지일 − 사건 시작일.
- **출력:**
  - `foundation/scorecard/latest.json`: 앱이 읽는 결과. 유형별 TP·FN·FP, 재현율, 정밀도, 평균 지연, 대조 world 오탐률, world별 목록, 정책 해시, 실행 시각, 정답 파일 이름.
  - `docs/detection-scorecard.md`: 사람이 읽는 표. `strict`·`default`·`loose` 세 설정의 비교 표도 넣는다. 임계값을 낮추면 재현율은 오르고 오탐도 는다는 교환 관계를 보여주는 것이 목적이다.
  - 놓친 사건은 이유를 한 줄씩 남긴다(예: "전설 기대 횟수 1.8회로 표본 부족"). 100%가 아니어도 된다. 숫자를 지어내거나 임계값을 정답에 맞춰 world별로 바꾸지 않는다.
- **개발용 정답:** `apps/api/eval/answers/dev_fixture.json`과 테스트 전용 소형 묶음으로 채점 흐름을 먼저 완성한다. 이 결과는 성적표로 발표하지 않는다. 문서에 "개발용"으로 표시한다.

### 2-6 · 화면 `/quality`

- 사이드바에 "품질"을 추가한다(3단계 메뉴 6개 중 하나).
- **성적표:**
  - 유형별 표(사건 수, 감지, 미감지, 오탐, 재현율, 정밀도, 평균 지연)와 대조 world 오탐률.
  - 임계값 세 설정 비교 표.
  - world별 펼침.
  - "채점은 앱 밖 스크립트가 하고, 앱은 결과 파일만 읽는다" 안내, 정답 파일 이름, 생성 시각.
  - 개발용 결과면 눈에 띄게 표시한다.
- **감지 실행:** 출처(합성 예시 / world)와 기간을 고르고 실행하면 감지 결과 목록이 나온다. 각 항목은 감지기, 유형, 기간, 관측값과 기준값, 근거 ID, 요약이다. "표본 부족"·"자료 없음" 목록도 보여준다.
- 늦게 도착한 이전 응답이 현재 화면을 덮지 않게 한다(`requestIdRef` 방식).

### 2-7 · 테스트

1. 하루 급락: `06_single_day_crash`의 0명인 날을 high로 감지하고, 분석기 상태가 `review_needed`다(남은 문제 1 회귀).
2. 완만한 변동: 15% 하락은 감지하지 않는다.
3. 급등 감지. 연속 2일 급락은 둘째 날도 감지한다(기준값 오염 방지).
4. 기준 기간 부족: 감지 없음, "기준 기간 부족" 기록.
5. 세그먼트 급락: 전체 DAU는 기준 안이지만 한 세그먼트만 급락하면 해당 `segment`로 감지한다.
6. farming: 새 출처와 유저 이상치를 감지하고 유저 목록이 맞는다.
7. refund_spike: 감지와 표본 부족을 구분한다.
8. gacha_rate: 전설 0.1배이고 표본이 충분하면 감지, 표본이 부족하면 판정하지 않는다.
9. reward_duplicate: 기존 분석기 결과가 감지 결과로 옮겨진다.
10. 증분 수집: 가짜 클라이언트에 12,000건이 있을 때 모두 저장된다(남은 문제 4 회귀). 중간에 끊긴 뒤 이어 받기, 같은 기록 재수신 시 중복이 없다.
11. 채점: 손으로 만든 정답·감지 결과로 TP·FN·FP·지연·대조 오탐률이 맞는다.
12. 정답 분리: `apps/api/app/` 아래 파이썬 파일에 `eval` import, `eval/answers` 경로 문자열이 없다.
13. API: 감지 실행·조회, 성적표 파일이 없을 때 404 `scorecard_missing`.

### 2-G · 시나리오 월드 준비 (사용자, game-data-lab 저장소)

gameops-ai에서 하지 않는다. 사용자가 game-data-lab 저장소에서 진행하도록 요청한다(다른 프로젝트 작업이므로 사용자 승인 필요). Antigravity는 2-7까지 끝나면 여기서 멈추고 보고한다.

- **world 구성(제안):** 유저 1,000명, 45일, 사건 시작은 20~30일 사이, 기간 3~7일.
  - 대조 world 2개(사건 없음).
  - 사건 world 5개(유형별 1개, 중간 강도).
  - 약한 강도 world 3개(farming, refund_spike, gacha_rate_mismatch).
- 생성 후 관리 API `GET /worlds/{id}/incidents` 결과를 위 정답 파일 형식으로 내보내 `apps/api/eval/answers/datalab_stage2.json`에 둔다. 합성 사건 정보만 들어 있어야 하고, 키는 없어야 한다.
- gameops-ai의 루트 `.env`에는 game-data-lab 주소와 **읽기 키**만 넣는다.

### 2-8 · 실제 월드 성적표 생성

- 2-G가 끝나면 `eval.score`를 `datalab_stage2.json`으로 세 설정 모두 실행해 `latest.json`과 `docs/detection-scorecard.md`를 만든다.
- 결과가 나쁘면 정책 파일의 기본값을 한 번 조정할 수 있다. 조정 전후 표를 모두 남기고, 조정 이유를 ADR 005에 적는다. world별로 임계값을 바꾸지 않는다.

### 2단계 완료 기준

- pytest 전체 통과, `tsc --noEmit`, `next build` 통과.
- 남은 문제 1·4가 테스트로 재현되지 않는다. HANDOFF 표를 갱신한다.
- 2-8까지 마쳤다면 `/quality`에 실제 world 성적표가 보인다. 2-G가 준비되지 않았으면 2-7까지로 1차 검증을 받고, 2-8은 따로 검증한다.

### Claude 검증 항목 (2단계 종료 후)

- 테스트를 재실행한다. `06_single_day_crash`와 12,000건 수집을 직접 확인한다.
- `apps/api/app/` 전체에서 정답 파일·`eval` 참조가 없는지 확인한다.
- 채점 스크립트를 직접 다시 실행해 `latest.json` 수치를 재현한다. 미감지·오탐 몇 건은 근거를 직접 따라가 본다.
- 실제 AI 호출은 없다(0원).
- 통과하면 `검증: 통과` 표시, 기록 갱신, 커밋·푸시. 이어서 3단계 상세를 작성한다.

## 3단계 · 감지부터 해결까지 (개요)

- 메뉴 6개: 오늘, 타임라인, 대응, 기획, 동향, 품질. 기존 데이터·리포트·비교·보상 중복 검토 화면은 해당 메뉴의 상세 화면으로 옮긴다.
- 오늘: 긴급·주의·승인 대기 이슈 카드, 핵심 지표, 공지, 일일 브리핑.
- 타임라인: 이벤트·패치·점검·이슈를 한 시간축에, 지표를 겹쳐 본다.
- 이슈 상태(신규 → 대응 중 → 해결)와 조치 후 회복 확인.
- 이슈에서 1단계 흐름으로 연결: `kind=incident_response`, 대응 보고서·사과 보상 공지·대상자 목록.
- 이 단계가 끝나면 기획안의 3분 대표 시나리오를 시연할 수 있어야 한다.

## R단계 · 과거 자료 검색 (상세)

사용자 결정(2026-12-07): AI 에이전트 포트폴리오로서 벡터 검색을 작게 구현하고, 키워드 검색과 **비교해서** 선택 근거를 남긴다. 3단계 다음, 배포 전에 한다. 1단계 흐름이 완성되어 있어야 R-5를 할 수 있다.

### 입력 → 처리 → 결과

- **입력:** 직접 만든 합성 자료(과거 이벤트 기획서, 회고, 사고 대응 보고서, 운영 정책 설명) 30~50건. 새 기획 요청의 목적·대상·이벤트 종류.
- **처리:** 자료를 절 단위로 나눠 색인 → 키워드·벡터·혼합 검색 → 상위 자료를 기획 초안의 근거로 AI에 전달 → AI가 인용한 자료 ID를 코드가 검증.
- **결과:** 초안 옆 "참고한 과거 자료" 목록, 검색 방식 비교 성적표, 선택 근거 결정 기록.

### 원칙

- 색인 대상은 `foundation/knowledge/`의 합성 자료뿐이다. 사용자 개인 자료, 실제 게임 자료, 외부 문서는 넣지 않는다.
- 임베딩은 **로컬 모델**로 만든다. 외부 임베딩 API를 쓰지 않으므로 비용은 0원이다.
- 검색된 자료는 비신뢰 데이터로 프롬프트에 넣는다. 자료 속 지시문은 무시하게 한다.
- 자료 속 수치를 AI 문장에 옮기지 못한다. 1단계의 "자유 문장 숫자 금지" 규칙이 그대로 적용된다.
- 기본 설치와 기본 테스트는 임베딩 모델 없이 돌아가야 한다.

### R-0 · 결정 기록과 임베딩 모델 선택

- `docs/adr/004-retrieval.md`: 왜 검색이 필요한가(과거 유사 이벤트를 근거로 기획), 왜 벡터 DB 서버가 아니라 SQLite인가(자료 수가 작음), 왜 로컬 임베딩인가(비용 0, 자료 외부 전송 없음). 최종 기본 검색 방식은 R-4 결과로 채운다.
- 모델 후보: 한국어를 지원하는 다국어 소형 모델(예: `intfloat/multilingual-e5-small`). 기준은 한국어 지원, CPU 실행, 내려받기 크기, 라이선스. 착수 시 실제 크기·라이선스·메모리 사용량을 확인해 ADR에 적는다.
- 의존성은 `pyproject.toml`의 선택 묶음 `[rag]`에 둔다. 무거운 의존성(예: torch)이 따라오면 그 크기도 기록하고, ONNX 기반 경량 라이브러리를 대안으로 비교한다.

### R-1 · 합성 자료 묶음과 평가 질문

- `foundation/knowledge/*.md` 30~50건. 각 파일 머리에 `doc_id`, `doc_type`(`event_plan`/`retrospective`/`incident_report`/`policy_note`), `event_kind`, `segment`, `period`, `title`, `synthetic: true`.
- 종류별로 섞는다. 비슷하지만 다른 자료(같은 이벤트 종류, 다른 대상)를 일부러 넣어 검색 난이도를 만든다.
- 지시문이 섞인 자료 1건을 넣는다(주입 방어 시험용, `doc_type: policy_note`).
- 평가 질문 `foundation/knowledge_eval.json` 30개: 질문, 정답 `doc_id` 목록, 질문 유형(낱말 일치형 / 의미만 같은 바꿔 말하기형 / 조건 필터형). 바꿔 말하기형을 3분의 1 이상 넣는다. 벡터 검색의 장점은 여기서 드러난다.
- 같은 사람이 자료와 질문을 만들어 생기는 편향은 한계로 적는다.

### R-2 · 색인

- 위치: `apps/api/app/domain/knowledge.py`(자르기·점수), `apps/api/app/services/knowledge_service.py`(색인·검색).
- 자르기: 마크다운 제목 단위, 조각당 300~800자. 조각 ID는 `doc_id#순번`.
- Alembic `0009_knowledge`(2단계가 0008을 쓴다): `knowledge_docs`(`doc_id`, 메타데이터, `content_sha256`), `knowledge_chunks`(`chunk_id`, `doc_id`, `text`, `embedding` BLOB(float32), `embedding_model`).
- 재색인은 내용 해시가 같으면 건너뛴다. 임베딩 모델이 바뀌면 전부 다시 만든다.
- 임베딩 인터페이스 `Embedder`를 두고, 테스트용 가짜 구현(고정 벡터)을 만든다. 저장소 인터페이스 `VectorStore`를 두어 D단계에서 PostgreSQL pgvector로 바꿀 수 있게 한다.

### R-3 · 검색 3종

| 방식 | 구현 |
|---|---|
| `keyword` | BM25, 한국어는 글자 2-gram 토큰. 외부 검색 엔진 없이 직접 구현하거나 작은 라이브러리 사용 |
| `vector` | 질문 임베딩과 조각 임베딩의 코사인 유사도. 조각 수천 개 이하라 전체 비교로 충분(numpy) |
| `hybrid` | 두 결과를 순위 기반 결합(RRF, k=60) |

- 메타데이터 필터: `event_kind`, `segment`, `doc_type`.
- 결과는 문서 단위로 묶어 상위 k개, 각 결과에 점수·방식·일치 조각을 붙인다.
- `[rag]` 의존성이나 모델이 없으면 `keyword`로 자동 전환하고 경고를 응답에 넣는다.

### R-4 · 검색 성능 평가

- 스크립트 `apps/api/scripts/eval_retrieval.py`: 평가 질문 30개를 세 방식으로 돌려 Recall@5, MRR@10을 질문 유형별로 계산한다.
- 결과를 `docs/retrieval-eval.md`에 표로 남긴다(실행 날짜, 모델, 자료 수).
- 기본 방식은 결과로 정한다. 미리 혼합 방식이 이긴다고 가정하지 않는다. 키워드가 이기면 그대로 기록하고 기본값으로 쓴다.
- ADR 004의 결정 칸을 이 결과로 채운다.

### R-5 · 기획 흐름 연결

- 1단계 그래프의 `collect_context` 다음에 `retrieve_similar` 노드를 넣는다. 요청의 목적·이벤트 종류·대상으로 상위 3건을 찾는다.
- `draft`·`rewrite` 프롬프트에 검색 결과를 `<past_documents>` 비신뢰 데이터로 넣는다. AI 출력에 `references: [doc_id]`를 추가한다.
- 검증기: 인용한 `doc_id`가 이번 검색 결과에 있어야 한다. 없으면 `unknown_reference` 위반. 인용이 0건이어도 통과(관련 자료가 없을 수 있음).
- 검색 결과와 방식은 `ops_run_steps`에 남긴다. 프롬프트 버전을 올린다.
- 3단계의 `incident_response` 흐름에도 같은 노드로 과거 사고 대응 보고서를 붙인다.

### R-6 · API와 화면

| 경로 | 내용 |
|---|---|
| `POST /api/v1/knowledge/reindex` | 재색인(추가·변경·건너뜀 건수 반환) |
| `GET /api/v1/knowledge/search?q=&mode=&k=&event_kind=` | 검색 |
| `GET /api/v1/knowledge/docs` | 자료 목록 |

- 화면 `/plan/knowledge`(기획 메뉴 하위): 같은 질문을 세 방식으로 나란히 보여주는 비교 화면, 평가 성적표 표. 시연에서 "키워드로는 못 찾는 바꿔 말한 질문을 벡터가 찾는" 장면을 보여줄 질문 하나를 미리 넣는다.
- `/plan` 결과 미리보기에 "참고한 과거 자료" 패널(제목, 종류, 점수, 인용 여부).

### R-7 · 테스트

1. 자르기: 제목 단위 분할, 길이 범위
2. BM25: 낱말 일치 질문에서 정답이 1위
3. 가짜 임베더로 벡터 검색 순위
4. RRF 결합 결과
5. 메타데이터 필터
6. 재색인 멱등(두 번째는 전부 건너뜀), 모델 변경 시 전체 재생성
7. `[rag]` 미설치 시 `keyword` 전환과 경고
8. 인용 검증: 검색 결과에 없는 `doc_id` 인용 시 `unknown_reference`
9. 지시문이 섞인 자료가 검색돼도 출력 형식이 바뀌지 않음
10. 색인 대상 경로가 `foundation/knowledge/` 밖이면 거절

### R단계 완료 기준

- pytest 전체 통과(`[rag]` 없이), `[rag]` 설치 환경에서 평가 스크립트 실행 결과가 `docs/retrieval-eval.md`에 있음.
- ADR 004에 결정과 근거 수치가 있음.
- 브라우저에서 비교 화면과 `/plan`의 참고 자료 패널 확인.
- AI 추가 비용 없음(검색은 로컬). R-5 실호출 확인은 Claude가 사용자 승인 후 1~2회.

### Claude 검증 항목 (R단계 종료 후)

- 평가 스크립트를 직접 재실행해 수치를 재현한다.
- 평가 질문과 자료가 겹치게 쓰였는지(질문 문장이 자료에 그대로 있는지) 확인한다.
- 개인 자료·실제 자료가 색인에 없는지 색인 테이블을 확인한다.
- 통과하면 `검증: 통과` 표시, 기록 갱신, 커밋·푸시.

## D · 공개 시연 배포 (개요)

착수 전 Claude가 사용자와 계정·비용을 확인한다. 무료 범위만 사용한다.

- 후보: 웹은 Vercel, API는 무료 컨테이너 호스팅, DB는 무료 PostgreSQL. 착수 시 각 서비스의 무료 조건을 다시 확인한다.
- 검색 색인은 pgvector로 옮기거나, 무료 호스팅의 메모리 한도 때문에 임베딩 모델을 올리기 어려우면 미리 만든 임베딩만 올리고 질문 임베딩은 키워드로 대체한다. 어느 쪽인지 착수 때 정한다.
- **공개 시연 모드:** 방문자 화면에서는 새 AI 호출을 끄고 미리 저장한 결과를 보여준다. 쓰기는 시연용 데이터에만 하고 주기적으로 초기화한다. 공개 링크로 비용이 나가지 않게 하는 것이 핵심이다.
- GitHub Actions로 pytest·타입 검사를 돌린다(비공개 저장소 무료 분 확인).
- 저장소 공개 전환은 과거 커밋 작성자 정보 처리를 사용자가 정한 뒤에 한다.

## 4~7단계

[기획안](05-portfolio-plan.md)의 단계 표를 따른다. 각 단계 착수 전에 이 문서에 상세를 추가한다.

## 미정

- 팀 기획서 양식(없으면 위 항목 사용)
- 2단계 감지 기준값과 성적표 목표 수치
- 배포 서비스 최종 선택

## 확인 안 된 가정

"운영자가 중요하게 보는 것"은 일반적인 관행 기준이며 실제 운영자 인터뷰로 확인하지 않았다.

## 수정 이력

| 날짜 | 내용 |
|---|---|
| 2026-12-05 | 사용자 논의 기반 초안(감지 강화 우선) |
| 2026-12-05 | 기획안 재검토로 착수 보류 |
| 2026-12-07 | 기획안 확정에 맞춰 전면 개정: 1단계를 운영 요청 흐름(LangGraph)으로, 1단계 상세 명세·테스트·검증 항목, 배포 단계 D 추가 |
| 2026-12-07 | R단계(과거 자료 검색: 키워드·벡터·혼합 비교) 상세 추가, 3단계 뒤로 배치. Antigravity 시작 방법과 진행 체크리스트 추가 |
| 2026-12-07 | 푸시 담당 변경: Antigravity는 로컬 커밋만, Claude가 단계 검증 후 커밋·푸시 |
| 2026-12-07 | 1단계 1차 검증 불합격: 검증 결과와 1-8(승인 우회 차단, 문서 단계 대체, 고아 실행, 조사) 추가. AI 끈 서버 규칙 추가 |
| 2026-12-07 | 1단계 2차 검증 불합격: 1-8 통과 확인, 실제 실행에서 공지 내부 자리표시자 노출·조사 오류 발견. 1-9 추가 |
| 2026-12-07 | 1단계 3차 검증 통과 |
| 2026-12-07 | 2단계 상세(2-0~2-8, 2-G) 작성. R단계 마이그레이션을 0009로 변경 |
