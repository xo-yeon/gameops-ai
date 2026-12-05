# GameOps AI

게임 운영자가 활동·재화 변화를 **근거 이벤트와 함께** 확인하고 다음 조치를 검토하도록 돕는 도구입니다.

수치와 이상 후보는 코드가 결정적으로 계산하고, AI(Claude)는 선택적으로 설명·가설·제안만 작성합니다. 게임 데이터나 지갑·원장은 변경하지 않습니다.

> 상태: 로컬에서 동작하는 포트폴리오 프로젝트입니다. 배포·운영 DB·실사용자 검증은 하지 않았습니다. 모든 데이터는 합성 데이터입니다.

## 화면

| 경로 | 내용 |
|---|---|
| `/` | 최신 리포트 대시보드(지표 카드·차트·먼저 확인할 것) |
| `/data` | 합성 예시·JSON 업로드·game-data-lab에서 분석 |
| `/reports`, `/reports/[id]` | 리포트 이력, 지표·이상 후보·AI 브리핑 |
| `/compare` | 리포트 두 건 비교 |
| `/rewards` | 보상 중복 좌우 비교와 4종 판정 |
| `/trends` | 일일 동향 집계와 AI 요약 |
| `/proposals` | 이벤트 제안과 채택·보류·기각 기록 |
| `/ai-usage` | AI 호출 원장과 월 한도 |

## 구성

- `apps/api`: Python 3.11+, FastAPI, Pydantic, SQLAlchemy, Alembic, SQLite
- `apps/web`: Next.js, TypeScript, Tailwind CSS, Recharts
- `foundation/`: 입력·리포트 스키마, 합성 예시, 출처·예산 정책

## 실행

API (터미널 1):

```bash
cd apps/api
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/alembic upgrade head    # API를 처음 띄우기 전에 실행
.venv/bin/uvicorn app.main:app --port 8000
```

웹 (터미널 2):

```bash
cd apps/web
npm install
npm run dev                       # http://localhost:3000
```

검사:

```bash
(cd apps/api && .venv/bin/pytest)
(cd apps/web && npm run typecheck)
```

## 설정 (선택)

저장소 루트의 `.env`에 둡니다. 이 파일은 커밋하지 않습니다. 설정이 없어도 합성 예시 분석은 동작합니다.

| 변수 | 용도 |
|---|---|
| `GAMEOPS_AI_ENABLED` | 기본 `false`. `true`일 때만 AI 호출 |
| `ANTHROPIC_API_KEY` | Claude API 키 |
| `GAMEOPS_DATALAB_BASE_URL` | game-data-lab API 주소 |
| `GAMEOPS_DATALAB_READ_KEY` | game-data-lab **읽기 전용** 키 |
| `GAMEOPS_DATABASE_URL` | 기본값은 `.local/gameops.sqlite` |

합성 데이터 공급 서비스 game-data-lab은 별도 저장소(비공개)입니다.

## 알아둘 한계

- 이상 탐지는 처음·마지막 최대 3일 평균 비교라서 **중간의 하루 급락은 놓칩니다.**
- AI 응답 검증은 인용 ID와 구조화된 수치 위주이며, **자유 문장 속 수치는 걸러지지 않을 수 있습니다.**
- 활동 감소는 리텐션·이탈 원인의 증명이 아니고, 재화 공급 증가는 가격 인플레이션의 증명이 아닙니다.
- 인증이 없으므로 로컬에서만 사용하세요.

## 문서

[기획](PROJECT.md) · [구조](ARCHITECTURE.md) · [환경](ENVIRONMENT.md) · [AI·예산](AI_STACK.md) · [데이터 출처](docs/02-sources.md) · [상태](STATUS.md) · [인수인계](HANDOFF.md) · [작업 기록](WORKLOG.md)
