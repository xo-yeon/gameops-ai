# GameOps AI 에이전트 스킬

## 실제 설정한 전용 스킬

| 이름 | 위치 | 용도 | 범위 |
|---|---|---|---|
| gameops-foundation | [SKILL.md](.agents/skills/gameops-foundation/SKILL.md) | 활동·경제 변화 후보와 정확한 지표 정의, 근거 이벤트를 보고 다음 검토를 결정 | 이 저장소를 작업 폴더로 열 때 |

자동 선택을 허용하고 UI 메타데이터를 함께 설정했습니다. 명시적으로 요청할 때는 `$gameops-foundation`을 사용할 수 있습니다. 새로 설정한 스킬은 해당 저장소를 연 다음 턴에서 확인합니다.

## 지침과 스킬의 역할

- [AGENTS.md](AGENTS.md): 프로젝트의 지속 규칙과 문서 읽는 순서
- 위 전용 스킬: 이 도메인 작업을 할 때의 구체적인 판단 기준
- [INTEGRATIONS.md](INTEGRATIONS.md): 실제 연결과 설치/미설치 상태
- [ENVIRONMENT.md](ENVIRONMENT.md): 확인한 실행 환경과 향후 선택

Google Drive 문서/시트 작업에는 이미 설치된 해당 플러그인의 문서·시트 지침을 사용합니다. 일반 검색은 기본 검색 기능을 사용하고, 이 스킬이 새로운 계정이나 모델 키를 만들지는 않습니다.

## 추가 설치 판단

기존 큐레이션 목록도 확인했지만 현재는 기획·자료 기반 단계이므로 외부 CI/배포/설계 도구용 스킬을 추가하지 않았습니다. 실제 기능을 선택했을 때 필요한 도구만 설치합니다. LangGraph/MCP는 각각 라이브러리/프로토콜로 별도 구분합니다.

## 검증 한계

공식 로컬 검증기로 스킬의 구조·frontmatter를 검사하고 문서 경로/YAML을 확인합니다. 이는 앱 기능·실제 모델의 판단 품질 검증이 아닙니다. 독립 제품 구현은 여전히 대기입니다.

## Claude와 다른 환경에서 사용

Claude Code용 진입점은 [CLAUDE.md](CLAUDE.md), 전용 스킬은 [.claude/skills/gameops-foundation/SKILL.md](.claude/skills/gameops-foundation/SKILL.md)입니다. Codex는 기존 .agents 경로를 사용합니다. 두 파일의 규칙은 동일하게 유지합니다.

gameops-foundation은 Codex에서 $gameops-foundation, Claude Code에서 /gameops-foundation로 요청할 수 있습니다. 다른 에이전트는 AGENTS.md와 HANDOFF.md를 직접 읽습니다. 도구별 로그인·플러그인·전역 환경은 자동 공유되지 않으므로 현재 세션에서 확인합니다.

이번에는 문서/import/스킬 경로와 독립 checkout을 검증합니다. 이 PC에서 Claude CLI 실행/인증을 테스트하거나 Claude 앱을 설치한 것은 아닙니다.

공식 참고: [Claude 프로젝트 지침](https://code.claude.com/docs/en/memory), [Claude 프로젝트 스킬](https://code.claude.com/docs/en/skills).
