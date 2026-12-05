# GameOps AI 환경과 연결

기준일 2026-12-05. 실행 방법과 환경 변수는 [README.md](README.md)에 있습니다.

## 확인한 환경

| 항목 | 버전 |
|---|---|
| macOS | 26.3 |
| Python | 3.15.2 (`pyproject.toml` 요구: 3.11 이상) |
| Node.js | v24.23.0 |
| DB | 로컬 SQLite `.local/gameops.sqlite` (PostgreSQL용 선택 의존성 있음) |

## 연결 상태

| 대상 | 상태 |
|---|---|
| Anthropic API | 코드 연결 완료, 실호출 확인. 기본 비활성 |
| game-data-lab | 읽기 커넥터 구현, 로컬 확인. 외부 서버 미검증 |
| OpenAI·Gemini | 코드에서 사용하지 않음 |
| 고객 게임 API·클라우드·운영 DB | 미연결 |

키는 루트 `.env`에만 두며 `.gitignore`로 제외합니다. 도구별 로그인·플러그인은 에이전트 사이에 공유되지 않으므로 현재 세션에서 확인합니다.
