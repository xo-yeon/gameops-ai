# GameOps AI

현재 단계: **API·데이터 기반 정리 완료 / 독립 앱 개발 미착수**.

게임 운영자가 활동·재화 변화의 근거를 보고 다음 조치를 검토하도록 돕기.

사용자의 작업 방식: 네 제품을 동시에 개발하지 않습니다. 한 프로젝트를 선택하고 **입력 → 처리 → 결과** 흐름을 함께 이해한 뒤 작은 기능부터 진행합니다.

## 먼저 볼 문서

1. [흐름과 개발 시작 조건](docs/01-flow.md)
2. [API·데이터 출처](docs/02-sources.md)
3. [데이터 규칙](foundation/data_contract.json)
4. [작업 순서](docs/03-roadmap.md)

## 현재 포함한 것

- API/공개 데이터/도구의 인증·제한·권리·목적·검증 상태
- 입력/출력과 도메인 경계, 자료 링크, 소규모 자체 창작 예시 또는 공개 스냅샷 메타데이터
- 공통 시연과 향후 독립 제품 구현의 구분

## 아직 시작하지 않은 것

- 독립 앱·실제 AI Agent·운영 배포·고객/전문가 검증
- 유료 자원·외부 복구·고객 연락·GitHub Actions

공통 저장소의 기존 시연 코드는 보존되어 있습니다. 이 저장소로 앱 코드를 복사하거나 독립 제품 구현을 시작하지 않았습니다.

## 공통 기반과 기록

- [공통 API·가상 게임·Agent 설정·기존 시연](https://github.com/xo-yeon/ai-portfolio-hub)
- [진척·작업·결정 기록](https://docs.google.com/spreadsheets/d/1ONILx3x8c6h4-mTPpPU_mttqqZCymz0aPJ_LCXoms3Y/edit)
- 데이터 파일은 기존 Google Drive의 원본/합성/정제/평가/운영/피드백 폴더를 사용합니다.

활동 감소는 리텐션·이탈 원인의 증명이 아닙니다. 재화 공급 증가는 가격 인플레이션의 증명이 아닙니다.

## 기획·에이전트·환경 문서

[전체 문서 순서](DOCS.md) · [기획](PROJECT.md) · [구조](ARCHITECTURE.md) · [환경](ENVIRONMENT.md) · [에이전트 지침](AGENTS.md) · [스킬](SKILLS.md) · [플러그인](INTEGRATIONS.md) · [현재 상태](STATUS.md)

전용 스킬: [gameops-foundation](.agents/skills/gameops-foundation/SKILL.md). 현재는 문서/스킬 설정 단계이며 독립 앱 구현은 대기입니다.

## 새 창·Claude·다른 에이전트

[START_HERE.md](START_HERE.md)부터 읽으세요. [HANDOFF.md](HANDOFF.md)에 이전 대화 없이 필요한 현재 맥락을 정리했습니다.

Codex: [AGENTS.md](AGENTS.md)와 [.agents 스킬](.agents/skills/gameops-foundation/SKILL.md). Claude Code: [CLAUDE.md](CLAUDE.md)와 [.claude 스킬](.claude/skills/gameops-foundation/SKILL.md).

[프로젝트 작업 기록](WORKLOG.md)을 갱신하고 이 저장소의 첫 기능부터 진행합니다. 프로젝트를 선택하고 흐름을 확인한 구현 요청은 진행할 수 있으며, '개발 대기'는 현재 구현 상태를 설명하는 말입니다.

## AI API·공유 예산

[AI_STACK.md](AI_STACK.md)에 무료 주력/유료 품질 검토 선택과 **네 프로젝트 합산 월3만원** 예산을 기록했습니다. 실제 계정 한도·과금 연결과 한도 집행 코드는 아직 준비하지 않았습니다. 모델 선택이 필요한 작업은 이 문서부터 확인하세요.
