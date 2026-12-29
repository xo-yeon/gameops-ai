# GameOps AI · 인수인계

기준 2026-12-07.

## 범위

- 저장소: https://github.com/xo-yeon/gameops-ai (이 프로젝트만 진행한다)
- 역할 분담(사용자 결정): 계획·검증은 Claude, 구현은 Antigravity
- 데이터 공급: 별도 비공개 저장소 game-data-lab. GameOps는 읽기 API와 읽기 키만 사용하고 관리 키는 쓰지 않는다.
- 읽는 순서: [AGENTS.md](AGENTS.md) → 이 파일 → [STATUS.md](STATUS.md) → [PROJECT.md](PROJECT.md) · [ARCHITECTURE.md](ARCHITECTURE.md)
- 실행 방법: [README.md](README.md)

## 남은 문제

| 순위 | 문제 | 위치 | 상태 |
|---|---|---|---|
| 1 | 분석기가 하루 급락(중간 날, 0명 포함)을 `normal`로 판정. 처음·마지막 평균만 비교 | `apps/api/app/domain/analyzer.py` | 2단계 예정 |
| 2 | 동향 요약 본문의 지어낸 수치·단정이 검증을 통과 | `apps/api/app/domain/trends.py` `verify_trend_briefing` | **1-6 수정 완료 (자유 문장 숫자 금지 + 자리표시자, v2)** |
| 3 | 예상 효과 수치가 다른 표현("15% 늘 것으로 보입니다")으로 통과 | `apps/api/app/domain/proposals.py` | **1-6 수정 완료 (자유 문장 숫자 금지, v2)** |
| 4 | 스테이지·결제 조회가 월드 처음부터 최대 5,000건이라 장기 월드는 최근 자료 누락 | `apps/api/app/services/datalab_client.py` | 2단계 예정 |

## 다음 작업

### 2026-12-29 README 정리 시 추가 확인

- README에 개발 과정·Mermaid 흐름·현재 한계와 검증 범위를 정리했다. 앱 코드는 수정하지 않았다.
- `domain/briefing.py`: 후보·근거 ID 검증이 자유 문장의 수치·의미 정확성까지 보장하지 않는다.
- `domain/proposals.py`: 자료 부족 분기의 조기 반환으로 뒤의 자유 문장 숫자 검사를 건너뛴다. 공통 검증 적용과 회귀 확인이 필요하다.
- `services/mock_ops_service.py`, `db/models.py`, Alembic `0007`: 실행당 중복 조회 검사는 있지만 DB 고유 제약은 멱등 키에만 있다. 서로 다른 키의 동시 반영 요청 보장은 미검증이며, 실제 중복 장애를 재현한 것은 아니다.
- 이번 검증은 문서 정합성 검사만 수행했다. 앱 테스트 통과 기록은 2026-12-07 기준이다. 후속 코드 수정 시 해당 경로와 동시 요청을 검증한다.

### 기존 구현 순서 (2026-12-07)

[포트폴리오 기획안](docs/05-portfolio-plan.md)이 2026-12-07 확정됐다(기술 B·LangGraph, 메뉴 6개, 요청 흐름 우선, 공개 링크).

**현재 상태:** **1단계 검증 통과(2026-12-07, Claude 3차)**. 운영 요청 → AI 초안 → 코드 정책 검증·재작성 → 보상 계산 → 문서 → 승인 → 모의 반영까지 동작한다. 검증 결과는 지시서 "Claude 검증 결과" 1~3차 참고.

**Antigravity:** 지시서 체크리스트의 2-0부터 진행한다("해줘"/"이어서 해줘"). 2-7까지 마치면 멈추고 보고한다. 2-G는 사용자가 game-data-lab 저장소에서 할 일이다. 2단계는 AI 호출이 없다. 진행 순서 1 → 2 → 3 → R(과거 자료 검색) → D(배포).

**Claude:** 2-7 종료 후 2단계 1차 검증, 2-8 종료 후 성적표 검증. 통과 시 커밋·푸시하고 3단계 상세를 쓴다.

별도 항목:

1. game-data-lab 연결 설정을 루트 `.env`에 추가하고 실제 앱에서 확인
2. 배포(D 단계) 착수 전 계정·무료 조건 확인
3. 저장소 공개 전환은 보류 중: 과거 커밋 작성자 정보 처리를 사용자가 결정해야 한다(취업 지원 전에 필요)

## 작업 규칙

- API 코드를 바꾸면 8000번 서버를 재시작한다. 옛 서버는 새 경로에 404를 반환한다.
- `npm run dev`가 켜진 상태에서 같은 폴더에 `npm run build`를 돌리지 않는다. `.next`가 덮여 500이 난다.
- 실제 AI 호출 전에 사용자 승인, 전체 합산 잔여액, 공급자 한도를 확인한다. 루트 `.env`는 AI 활성 상태이므로 확인용 서버는 `GAMEOPS_AI_ENABLED=false GAMEOPS_ANTHROPIC_API_KEY=`로 띄운다.
- 비밀키·개인정보를 문서와 저장소에 넣지 않는다. BioGuard의 데이터·자격증명은 게임과 분리한다.
- 작업 후 STATUS·HANDOFF·WORKLOG를 갱신한다.
