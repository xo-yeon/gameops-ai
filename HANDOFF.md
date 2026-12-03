# GameOps AI · 새 에이전트 인수인계

기준2026-12-03. 이 파일과 저장소 내용만으로 시작할 수 있도록 요약했다.

## 정체성과 범위

- 저장소: https://github.com/xo-yeon/gameops-ai
- 역할: GameOps AI의 독립 포트폴리오 프로젝트
- 다른 프로젝트의 기능을 동시에 진행하지 않는다.

## 현재 준비된 것

- 기획/사용자/문제 가설/MVP/완료 조건: [PROJECT.md](PROJECT.md)
- 흐름과 데이터 경계: [ARCHITECTURE.md](ARCHITECTURE.md)
- API/데이터/인증/권리의 확인 기록과 계약: foundation/
- 작은 입력 또는 자료 위치 메타데이터: [foundation/example_input.json](foundation/example_input.json)
- Codex 스킬: [gameops-foundation](.agents/skills/gameops-foundation/SKILL.md)
- Claude Code 스킬: [gameops-foundation](.claude/skills/gameops-foundation/SKILL.md)
- 환경·연결·설치 상태: [ENVIRONMENT.md](ENVIRONMENT.md), [INTEGRATIONS.md](INTEGRATIONS.md)

## 실제 구현 상태

이 독립 저장소에는 아직 실행할 앱·package.json·requirements.txt가 없다. 앱 테스트/모델 API/운영 DB/배포가 준비됐다고 가정하지 않는다. 과거 공통 기반18/22와 합성 밤샘13,851통과는 독립 제품 완료율이 아니다.

## 다음 한 가지 작업

사용자가 이 프로젝트를 선택해 구현을 요청하면 PROJECT.md의 첫 기능 후보를 읽고 **입력1개→처리→결과1개** 흐름과 완료 조건을 짧게 설명한다. 확인된 범위의 첫 기능을 구현한다. 이미 흐름/범위를 확인한 지시가 있다면 같은 확인을 반복하지 않는다. 다음 프로젝트는 별도 사용자 선택이 필요하다.

## 남은 결정과 제약

- 독립 앱의 실제 기술 선택·실제 모델·외부 데이터 접근·비용/운영 범위는 미결정 또는 미연결이다.
- 카탈로그에서 문서 확인·공개 소량 GET·인증 연동·실제 앱 검증을 구분한다.
- 비밀키·개인정보·환자 기록과 평가 정답을 공유 문서/분석 입력에 넣지 않는다. BioGuard와 게임은 실제 데이터·키·DB를 분리한다.
- 자동 복구는 사전 승인된 모의 작업 범위만 허용한다. 별도 승인 없는 유료 자원·외부 조치·고객 연락을 추가하지 않는다.

## 환경과 도구는 세션에서 확인

이전 Codex 세션의 GitHub/Drive 연결이 다른 도구/컴퓨터/계정에 자동 승계되는 것은 아니다. 필요한 자료가 없으면 해당 사실을 기록하고 로컬 계약/예시부터 진행한다. 웹 채팅은 파일 업로드 또는 저장소 연결 없이 로컬 폴더를 자동으로 읽지 않는다.

## 기록 위치

[STATUS.md](STATUS.md): 현재 상태, [WORKLOG.md](WORKLOG.md): 변경/검증/미수행, 이 파일: 다음 에이전트가 해야 할 일. 중앙 시트는 추가 요약이며 이 저장소의 단독 작업을 위한 필수 로그인으로 만들지 않는다.

## AI API·공유 예산

[AI_STACK.md](AI_STACK.md)에 무료 주력/유료 품질 검토 선택과 **네 프로젝트 합산 월3만원** 예산을 기록했습니다. 실제 계정 한도·과금 연결과 한도 집행 코드는 아직 준비하지 않았습니다. 모델 선택이 필요한 작업은 이 문서부터 확인하세요.
