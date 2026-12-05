# GameOps AI 환경

기준일2026-12-05 (초기 기록2026-12-03). **독립 앱 1단계(`apps/api` FastAPI + `apps/web` Next.js)가 구현·로컬 검증되었으며, 운영 DB·AI API·배포는 미연결입니다.**

## 현재 확인한 환경

| 항목 | 확인 상태 | 이 저장소에서의 의미 |
|---|---|---|
| macOS | 26.3 (Build 25D125) 현재 작업 환경 | 파일·Git·문서·로컬 앱 개발 환경 (2026-12-03 초기 문서 작성은 Windows/PowerShell 기준이었음) |
| Git | 2.56.1 실행 확인 | 비공개 remote main(`origin/main`)과 로컬 commit 대조 가능 |
| Node.js | v24.23.0 (`/opt/homebrew/opt/node@24/bin/node`) 실행 확인 | 독립 앱 구현 후보 런타임 |
| Python | 3.15.2 (`/opt/homebrew/bin/python3`) 실행 확인 | 계약/픽스처 검증 및 선택적 백엔드·분석 후보 런타임 |
| Playwright / JSZip | 공통 QA 환경의1.62.1 /3.10.1 사용 기록 | 각 독립 저장소에 설치한 런타임 의존성이 아님 |
| 모델 API 키 | 이 저장소에 저장하지 않음 | 실제 LLM 연동 미착수 |
| 운영 DB·클라우드 | 독립 제품용 생성 없음 | 비용·계정·데이터 범위 결정 후 별도 작업 |

## 지금 필요한 것

Markdown은 GitHub나 편집기에서 읽으면 됩니다. Git 변경 상태와 문서 차이는 아래처럼 확인할 수 있습니다.

```text
git status --short
git diff --check
```

여기에는 package.json이나 requirements.txt, npm test 대상 앱이 없습니다. 기존 공통 시연의 명령을 이 독립 저장소에서 실행하지 마세요.

## 나중에 결정할 환경

- 실제 구현 언어·프레임워크·DB·모델 공급자 또는 로컬 모델
- 실제 데이터의 읽기 권한·원본 보관·삭제·평가 분리
- Agent/도구 권한, 모델 비용 상한, 필요한 테스트 도구

SimPy/Faker/Locust/OpenTelemetry/LangGraph/MCP는 카탈로그나 설계에 있다는 이유로 이 프로젝트에 설치·연결됐다고 간주하지 않습니다. 현재 독립 프로젝트의 의존성으로 설치·고정하지 않았습니다.

## 스킬 위치

이 저장소의 전용 스킬은 [.agents/skills/gameops-foundation/SKILL.md](.agents/skills/gameops-foundation/SKILL.md)에 있습니다. 해당 저장소를 작업 폴더로 연 다음 턴부터 사용할 수 있습니다. 현재 프로젝트 없는 채팅에서 모든 하위 저장소의 스킬이 전역으로 노출되는 구성은 아닙니다.

스킬이 보이지 않으면 [AGENTS.md](AGENTS.md)의 경로로 파일을 직접 읽고, 필요하면 Codex를 다시 열어 확인합니다. 사용자 전역 모델·권한·MCP 설정은 변경하지 않았습니다.

공식 근거: [스킬 위치/동작](https://learn.chatgpt.com/docs/build-skills) · [AGENTS.md 지침](https://developers.openai.com/codex/guides/agents-md)

[스킬](SKILLS.md) · [플러그인/연결](INTEGRATIONS.md)

## 이번 설정 검증 도구

공식 스킬 구조 검증기에 필요한 PyYAML6.0.4를 작업 공간의 검증 전용 폴더에 추가했습니다. 사용자 전역 Python이나 독립 앱 의존성은 변경하지 않았습니다. 실제 설치 범위와 해시는 설정 검증 보고서에 기록했습니다.

## Claude와 다른 환경에서 사용

Claude Code용 진입점은 [CLAUDE.md](CLAUDE.md), 전용 스킬은 [.claude/skills/gameops-foundation/SKILL.md](.claude/skills/gameops-foundation/SKILL.md)입니다. Codex는 기존 .agents 경로를 사용합니다. 두 파일의 규칙은 동일하게 유지합니다.

gameops-foundation은 Codex에서 $gameops-foundation, Claude Code에서 /gameops-foundation로 요청할 수 있습니다. 다른 에이전트는 AGENTS.md와 HANDOFF.md를 직접 읽습니다. 도구별 로그인·플러그인·전역 환경은 자동 공유되지 않으므로 현재 세션에서 확인합니다.

이번에는 문서/import/스킬 경로와 독립 checkout을 검증합니다. 이 PC에서 Claude CLI 실행/인증을 테스트하거나 Claude 앱을 설치한 것은 아닙니다.

공식 참고: [Claude 프로젝트 지침](https://code.claude.com/docs/en/memory), [Claude 프로젝트 스킬](https://code.claude.com/docs/en/skills).

## AI API·공유 예산

[AI_STACK.md](AI_STACK.md)에 무료 주력/유료 품질 검토 선택과 **네 프로젝트 합산 월3만원** 예산을 기록했습니다. 실제 계정 한도·과금 연결과 한도 집행 코드는 아직 준비하지 않았습니다. 모델 선택이 필요한 작업은 이 문서부터 확인하세요.
