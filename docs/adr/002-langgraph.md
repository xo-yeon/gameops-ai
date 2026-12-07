# ADR 002 · 운영 요청·대응 흐름에 LangGraph 도입

- 상태: 확정 (2026-12-07)
- 검증 버전: `langgraph==1.2.25`, `langgraph-checkpoint-sqlite==3.1.3` (Python 3.15.2)
- `interrupt` / `Command(resume=...)` 확인: `SqliteSaver` 체크포인터에서 일시 정지(`__interrupt__`) 및 `Command(resume=...)` 재개 동작 확인 완료(2026-12-07).

## 배경

1단계 운영 요청 흐름(및 3단계 사고 대응 흐름)은 다음 조건을 만족해야 한다.

1. 근거 수집 → AI 초안 → 코드 정책 검증 → 실패 시 1회 재작성 → 보상 계산 → 문서 생성까지 단계별 상태를 보존한다.
2. **사람 승인 대기 지점에서 실행을 멈추고**, 서버가 재시작되더라도 같은 `run_id`로 승인·반려·수정 요청을 받아 이어서 실행한다.
3. 기존에 완성된 리포트 분석·비교·보상 중복 검토·동향·이벤트 제안 기능은 불필요하게 재작성하지 않는다.

## 선택지

1. **직접 만든 상태 머신(DB 컬럼 + 서비스 분기)**
   - 장점: 외부 의존성이 없고 코드가 단순하다.
   - 단점: 체크포인트 복원·재개 규약과 분기 흐름을 직접 설계·유지해야 하며, AI 에이전트 포트폴리오에서 표준 오케스트레이션 프레임워크 활용 근거가 약하다.
2. **LangGraph (`langgraph` + `langgraph-checkpoint-sqlite`)를 요청·대응 흐름에만 도입 (선택)**
   - 장점: `interrupt()`와 `Command(resume=...)` 및 SQLite 체크포인터(`.local/gameops-graph.sqlite`)로 승인 대기·재개를 명확한 그래프로 표현할 수 있다.
   - 단점: 의존성과 체크포인트 DB 파일 관리가 추가된다.
3. **LangChain 모델 래퍼(`langchain-anthropic`)까지 전면 도입**
   - 단점: 기존 `services/ai_provider.py`와 `AiRepository`의 월 10,000원 DB 직렬화 예약 원장·무재시도·무대체 규칙을 우회할 위험이 크다.

## 결정

- **운영 요청·대응 흐름에만 `langgraph` + `langgraph-checkpoint-sqlite`를 도입**한다. 기존 기능은 변경하지 않는다.
- **LangChain 모델 래퍼는 사용하지 않는다.** 그래프의 AI 노드(`draft`, `rewrite`, `render_docs`)는 기존 `services/ai_provider.py`와 `AiRepository.reserve_feature_call`을 그대로 호출해 단일 월 한도 원장을 공유한다.

## 결과

- 승인 대기(`await_approval`)의 멈춤·재개와 서버 재시작 후 복원이 체크포인트로 보장된다.
- 모든 AI 비용·예약·차단 정책은 기존 원장 한 곳에서만 통제된다.
