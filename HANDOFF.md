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

[포트폴리오 기획안](docs/05-portfolio-plan.md)이 2026-12-07 확정됐다(기술 B·LangGraph, 메뉴 6개, 요청 흐름 우선, 공개 링크).

**현재 상태:** **1단계(1-0~1-9) 수정·테스트·로컬 커밋 완료 · Claude 3차 재검증 대기** (원격 푸시 미수행). 2차 검증 지적 3건(공지 노출 초안 필드 `plan.participation_condition` 내부 자리표시자 차단 `internal_placeholder_in_notice_field`·프롬프트 `event-plan-v3`·공지 중괄호 제거 안전장치, 자리표시자 치환 직후 한국어 조사 5쌍 자동 보정, `target_metric_id` 유효성 `unknown_metric_id`) 반영 및 저장된 실제 AI 출력(`stage1_real_outputs_2026-12-07.json`) 회귀 포함 pytest 83/83·`tsc --noEmit`·`next build` 통과.

**Antigravity:** 1-9 완료 후 멈춘 상태. Claude 재검증 통과(`검증: 통과`)와 2단계 상세 작성 전에는 2단계로 넘어가지 않는다. 진행 순서 1 → 2 → 3 → R(과거 자료 검색) → D(배포).

**Claude:** 1-9 완료 후 재검증한다. 저장된 실제 AI 출력(`apps/api/tests/fixtures/stage1_real_outputs_2026-12-07.json`)을 새 렌더러에 넣어 추가 비용 없이 확인한다. 통과하면 검증 표시·기록 갱신 후 커밋·푸시하고 2단계 상세를 쓴다.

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
