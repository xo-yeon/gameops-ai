# 다음 작업 지시서

작성 2026-12-05 · 개정 2026-12-07 · 구현 Antigravity, 계획·검증 Claude · **1단계 착수 가능, 미구현**

기획 근거: [포트폴리오 기획안](05-portfolio-plan.md)(2026-12-07 확정). 이 문서는 그 기획안을 구현 순서로 옮긴 것이다. 기획이 바뀌면 05를 먼저 고치고 이 문서를 맞춘다.

## 목표

취업용 포트폴리오로 쓸 수 있는 라이브옵스 에이전트를 만든다. 면접관이 3분 시연과 README만 보고 다음을 확인할 수 있어야 한다.

1. AI 초안을 코드 규칙이 검증하고, 틀리면 막고 다시 만든다.
2. 사람이 승인하기 전에는 게임(모의 운영 API)에 반영되지 않는다.
3. 감지 정확도와 처리 비용·시간이 숫자로 보인다.
4. 기술 선택의 이유가 문서로 남아 있다.

## 작업 방식

- 단계는 하위 작업(1-0, 1-1 …) 단위로 진행한다. 하위 작업마다 **구현 → 테스트 → 기록 → 커밋**한다. 푸시는 Claude 검증 통과 뒤에 한다.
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
- **데이터:** 합성 데이터만 쓴다. game-data-lab은 읽기 키로만 접근하고, 채점 정답(incidents)은 앱이 읽지 않는다.
- **원인:** 원인은 후보로만 표시하고 근거 ID를 붙인다.

## 단계 지도

| 단계 | 내용 | 상태 |
|---|---|---|
| 1 | 운영 요청 → 기획서·보상표·공지 → 정책 검증·재작성 → 승인 → 모의 반영 | **다음** |
| 2 | 감지 강화와 정확도 성적표 | 대기 |
| 3 | 오늘 화면, 타임라인, 이슈 상태, 메뉴 6개 재구성, 이슈→1단계 연결 | 대기 |
| D | 공개 시연 배포 | 대기 (착수 전 계정·비용 확인) |
| 4 | 결제 동향, 커뮤니티 분위기 | 대기 |
| 5 | 매일 자동 실행 | 대기 |
| 6 | 과거 자료 검색(RAG), 실행 추적·수정률·성능 화면 | 대기 |
| 7 | 다국어 공지, 용어 검사, Slack·Jira, 방식 비교 | 대기 |

1~3단계와 D가 포트폴리오 최소 완성선이다.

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

---

## 2단계 · 감지 강화와 정확도 성적표 (개요)

1단계 종료 후 설계를 확정한다.

- 하루짜리 급락·급등 감지. 현재 `domain/analyzer.py`는 처음·마지막 평균만 비교한다(HANDOFF 남은 문제 1).
- 결제 급변, 환불 급증, 보상 중복, 재화 어뷰징, 가챠 확률 이상 감지.
- `services/datalab_client.py`의 5,000건 상한 해결: 필요한 기간만 조회(남은 문제 4).
- 성적표: 사고를 심은 월드와 대조 월드에서 감지·미감지·오탐을 센다. 채점은 앱 밖 스크립트가 game-data-lab 정답과 대조하고, 결과 파일만 앱이 읽는다.
- 선행(별도 저장소): game-data-lab에 사고 월드와 대조 월드 준비.

## 3단계 · 감지부터 해결까지 (개요)

- 메뉴 6개: 오늘, 타임라인, 대응, 기획, 동향, 품질. 기존 데이터·리포트·비교·보상 중복 검토 화면은 해당 메뉴의 상세 화면으로 옮긴다.
- 오늘: 긴급·주의·승인 대기 이슈 카드, 핵심 지표, 공지, 일일 브리핑.
- 타임라인: 이벤트·패치·점검·이슈를 한 시간축에, 지표를 겹쳐 본다.
- 이슈 상태(신규 → 대응 중 → 해결)와 조치 후 회복 확인.
- 이슈에서 1단계 흐름으로 연결: `kind=incident_response`, 대응 보고서·사과 보상 공지·대상자 목록.
- 이 단계가 끝나면 기획안의 3분 대표 시나리오를 시연할 수 있어야 한다.

## D · 공개 시연 배포 (개요)

착수 전 Claude가 사용자와 계정·비용을 확인한다. 무료 범위만 사용한다.

- 후보: 웹은 Vercel, API는 무료 컨테이너 호스팅, DB는 무료 PostgreSQL. 착수 시 각 서비스의 무료 조건을 다시 확인한다.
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
