# GameOps AI · 여기서 시작

## 무엇을 열면 되나

이 저장소 https://github.com/xo-yeon/gameops-ai의 루트 폴더만 작업 창/에이전트에 연다. 로컬에서는 프로젝트마다 Git 저장소가 분리되어 있고, 새 컴퓨터에서는 이 저장소 하나를 clone하면 된다. 전체 outputs 폴더나 네 프로젝트를 한꺼번에 열 필요는 없다.

## 새 에이전트가 읽을 순서

1. [AGENTS.md](AGENTS.md) 또는 Claude Code의 [CLAUDE.md](CLAUDE.md): 지속 지침
2. [HANDOFF.md](HANDOFF.md): 정체성·현재 단계·남은 일·시작 위치
3. [PROJECT.md](PROJECT.md)와 [ARCHITECTURE.md](ARCHITECTURE.md): 목적·입력/처리/출력
4. [STATUS.md](STATUS.md), [ENVIRONMENT.md](ENVIRONMENT.md), [INTEGRATIONS.md](INTEGRATIONS.md): 실제 상태·실행 조건·연결
5. [WORKLOG.md](WORKLOG.md): 수행 이력, [DOCS.md](DOCS.md): 전체 문서

## 바로 전달할 시작 문장

> 이 저장소의 START_HERE.md, AGENTS.md 또는 CLAUDE.md, HANDOFF.md, PROJECT.md, STATUS.md를 읽어 주세요. GameOps AI만 진행하겠습니다. 입력→처리→결과 흐름과 첫 기능의 완료 조건을 먼저 설명하고, 확인된 범위부터 구현해 주세요. 기존 공통 시연을 이 프로젝트의 구현 완료로 계산하지 마세요.

## 준비 완료와 남은 결정

기획·계약·카탈로그·스킬·환경/진행 지침은 이 저장소에 있다. 독립 앱 코드·실제 모델·운영 배포는 아직 없으며 언어/프레임워크/DB 선택은 첫 구현 시 함께 결정한다.

작은 자체 창작 입력 또는 공개 스냅샷 메타데이터를 참조할 수 있다. 실제 외부 자료·공통 실행 코드·대량 원본은 링크로 구분되어 있으며, 없는 자료를 이미 내려받았거나 연결했다고 가정하지 않는다. 초기 기획 확인과 독립 앱의 첫 구조 준비에 공통 저장소의 로컬 checkout은 필수가 아니다.

## 작업을 마칠 때

실제 변경·검증 결과·아직 하지 않은 일·다음 작업을 STATUS.md/HANDOFF.md/WORKLOG.md에 갱신한다. 다른 프로젝트로 자동으로 넘어가지 않는다.

일반 Claude 웹 채팅은 이 로컬 폴더가 자동 연결된 것으로 가정하지 않는다. 그 경우 필요한 Markdown을 업로드하거나 해당 서비스에서 허용한 저장소 연결을 사용한다.
