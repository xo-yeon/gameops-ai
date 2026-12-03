@AGENTS.md

# GameOps AI · Claude Code 진입점

이 저장소는 https://github.com/xo-yeon/gameops-ai이다. 새 세션에서 START_HERE.md와 HANDOFF.md를 읽고 PROJECT.md·STATUS.md를 확인한다. 이전 대화 없이도 이 프로젝트만 진행하도록 준비했다.

도메인 스킬: [gameops-foundation](.claude/skills/gameops-foundation/SKILL.md). Claude Code에서는 `/gameops-foundation` 명령으로 요청할 수 있다.

기존 공통 시연과 이 독립 프로젝트의 완료 상태를 구분한다. 구현 요청을 받으면 입력→처리→결과와 첫 기능을 먼저 짧게 확인하고 그 범위의 개발을 진행한다. 이미 확인된 지시를 반복 승인 요청으로 바꾸지 않는다.

Codex의 플러그인·로그인·전역 설정은 Claude로 자동 전달되는 구성으로 가정하지 않는다. 현재 에이전트에서 실제로 사용 가능한 도구·계정·환경을 ENVIRONMENT.md/INTEGRATIONS.md와 대조한다. 모델 키·유료 자원·운영 권한을 파일로 복사하지 않는다.

공식 형식: [CLAUDE.md와 AGENTS.md 가져오기](https://code.claude.com/docs/en/memory) · [프로젝트 스킬](https://code.claude.com/docs/en/skills)
