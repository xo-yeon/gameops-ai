# GameOps AI 플러그인·연결 상태

확인일2026-12-03. 계정 비밀값은 저장하지 않습니다.

| 연결 | 실제 상태 | 현재 용도/한계 |
|---|---|---|
| GitHub 플러그인 | 설치·활성 상태 확인 | 일부 새 비공개 저장소는 연결 도구에서404였음. 이미 인증된 동일 계정의 Git/GCM으로 remote/main 대조 확인. 플러그인 권한을 임의 확대하지 않음 |
| Google Drive 플러그인 | 설치·활성, 기존 파일 읽기/쓰기 확인 | Docs/Sheets/Drive 사용. 기존 허브와 자료 폴더 재사용 |
| 웹 검색 | 기본 도구 | 공식 문서 조사; 비공개 자료 접근 수단으로 쓰지 않음 |
| 실제 모델/Agent 공급자 | 이 프로젝트 미연결 | 모델·예산·입력 범위를 먼저 결정 |
| 고객 게임 API/CI/오류 수집 | 미연결 | 사용자가 대상과 권한을 정한 뒤 최소 권한 연동 |
| 새 MCP 서버 | 설정하지 않음 | 프로토콜 조사와 실제 서버 연결을 구분 |

현재 필요한 GitHub/Drive는 이미 설치돼 있어 중복 설치하지 않았습니다. 새 플러그인 설치·연결은0건입니다. Notion/배포/Sentry/모델 공급자 등은 현재 필수 연결로 추가하지 않았습니다.

## 자료 연결 원칙

- DAU는 UTC 날짜별 고유 활동 사용자로 정의한다. 세션 수나 코호트 리텐션과 혼동하지 않는다.
- 관측 재생은 지갑·원장 상태 주입과 다르다. 재화 공급 증가로 가격 인플레이션이나 원인을 단정하지 않는다.
- 전송 재시도와 서로 다른 거래의 업무 보상 중복을 구분한다.
- 외부 추세 API의 집계를 내부 사용자 데이터와 합쳐 개인 행동으로 추정하지 않는다.

[출처별 인증·제한·권리](foundation/sources.json)에서 문서 확인과 실제 호출을 구분합니다. 전체 계정 권한이나 결제 활성화를 암묵적으로 요구하지 않습니다.

[환경](ENVIRONMENT.md) · [스킬](SKILLS.md) · [상태](STATUS.md)

## Claude와 다른 환경에서 사용

Claude Code용 진입점은 [CLAUDE.md](CLAUDE.md), 전용 스킬은 [.claude/skills/gameops-foundation/SKILL.md](.claude/skills/gameops-foundation/SKILL.md)입니다. Codex는 기존 .agents 경로를 사용합니다. 두 파일의 규칙은 동일하게 유지합니다.

gameops-foundation은 Codex에서 $gameops-foundation, Claude Code에서 /gameops-foundation로 요청할 수 있습니다. 다른 에이전트는 AGENTS.md와 HANDOFF.md를 직접 읽습니다. 도구별 로그인·플러그인·전역 환경은 자동 공유되지 않으므로 현재 세션에서 확인합니다.

이번에는 문서/import/스킬 경로와 독립 checkout을 검증합니다. 이 PC에서 Claude CLI 실행/인증을 테스트하거나 Claude 앱을 설치한 것은 아닙니다.

공식 참고: [Claude 프로젝트 지침](https://code.claude.com/docs/en/memory), [Claude 프로젝트 스킬](https://code.claude.com/docs/en/skills).
