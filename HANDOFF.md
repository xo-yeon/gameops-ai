# GameOps AI · 인수인계

기준 2026-12-05.

## 범위

- 저장소: https://github.com/xo-yeon/gameops-ai (이 프로젝트만 진행한다)
- 역할 분담(사용자 결정): 계획·검증은 Claude, 구현은 Antigravity
- 데이터 공급: 별도 비공개 저장소 game-data-lab. GameOps는 읽기 API와 읽기 키만 사용하고 관리 키는 쓰지 않는다.
- 읽는 순서: [AGENTS.md](AGENTS.md) → 이 파일 → [STATUS.md](STATUS.md) → [PROJECT.md](PROJECT.md) · [ARCHITECTURE.md](ARCHITECTURE.md)
- 실행 방법: [README.md](README.md)

## 남은 문제

| 순위 | 문제 | 위치 |
|---|---|---|
| 1 | 분석기가 하루 급락(중간 날, 0명 포함)을 `normal`로 판정. 처음·마지막 평균만 비교 | `apps/api/app/domain/analyzer.py` |
| 2 | 동향 요약 본문의 지어낸 수치·단정이 검증을 통과 | `apps/api/app/domain/trends.py` `verify_trend_briefing` |
| 3 | 예상 효과 수치가 다른 표현("15% 늘 것으로 보입니다")으로 통과 | `apps/api/app/domain/proposals.py` |
| 4 | 스테이지·결제 조회가 월드 처음부터 최대 5,000건이라 장기 월드는 최근 자료 누락 | `apps/api/app/services/datalab_client.py` |

2·3은 자유 문장의 수치를 금지하고 화면에서 코드 계산값을 붙이는 방식을 권한다.

## 다음 작업

[포트폴리오 기획안](docs/05-portfolio-plan.md) 초안을 사용자가 확인하는 중이다. 확정 전에는 코드를 작성하지 않는다.

기능 방향과 단계는 [다음 작업 지시서](docs/04-next-instructions.md)를 따른다. 바로 할 일은 1단계(감지 강화와 정확도 성적표)의 설계 확인이며, 확인 전에는 구현하지 않는다.

별도 항목:

1. game-data-lab 연결 설정을 루트 `.env`에 추가하고 실제 앱에서 확인
2. 배포·운영 DB 착수 여부는 사용자가 결정
3. 저장소 공개 전환은 보류 중: 과거 커밋 작성자 정보 노출을 어떻게 처리할지 사용자 결정 필요

## 작업 규칙

- API 코드를 바꾸면 8000번 서버를 재시작한다. 옛 서버는 새 경로에 404를 반환한다.
- `npm run dev`가 켜진 상태에서 같은 폴더에 `npm run build`를 돌리지 않는다. `.next`가 덮여 500이 난다.
- 실제 AI 호출 전에 사용자 승인, 전체 합산 잔여액, 공급자 한도를 확인한다.
- 비밀키·개인정보를 문서와 저장소에 넣지 않는다. BioGuard의 데이터·자격증명은 게임과 분리한다.
- 작업 후 STATUS·HANDOFF·WORKLOG를 갱신한다.
