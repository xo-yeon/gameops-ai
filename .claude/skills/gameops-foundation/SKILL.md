---
name: gameops-foundation
description: "Prepare GameOps AI source catalogs, synthetic observation contracts, UTC activity/economy metrics and cited review reports in xo-yeon/gameops-ai. Use during foundation work and guided implementation of this project; not financial or medical advice."
---

# gameops-foundation

GameOps AI 저장소에서 이 프로젝트의 기반·계약·근거를 관리할 때 사용한다.

- 먼저 루트 AGENTS.md와 STATUS.md를 읽는다. PROJECT.md/ARCHITECTURE.md는 목적·입력/출력·경계를 확인할 때, ENVIRONMENT.md/INTEGRATIONS.md는 실행·연결을 실제 준비할 때 읽는다.
- 현재는 기반 우선, 독립 앱 개발 대기이다. 사용자가 이 프로젝트를 선택하고 입력→처리→결과 및 첫 기능을 확인한 뒤에만 해당 기능을 구현한다. 다음 프로젝트로 자동 이동하지 않는다. 기존 사용자 승인이나 지시가 있으면 반복 확인을 요구하지 않는다.
- DAU는 UTC 날짜별 고유 활동 사용자로 정의한다. 세션 수나 코호트 리텐션과 혼동하지 않는다.
- 관측 재생은 지갑·원장 상태 주입과 다르다. 재화 공급 증가로 가격 인플레이션이나 원인을 단정하지 않는다.
- 전송 재시도와 서로 다른 거래의 업무 보상 중복을 구분한다.
- 외부 추세 API의 집계를 내부 사용자 데이터와 합쳐 개인 행동으로 추정하지 않는다.
- 카탈로그의 확인 일자와 실제 실행 증거를 유지한다. 문서 접근을 인증 연동으로, 기존 공통 시연을 독립 제품의 완료로 올려 적지 않는다.
- 필요한 기존 연결을 먼저 확인하고 키·개인정보를 문서/로그에 넣지 않는다. 현재의 설치 요청을 유료 자원 생성·외부 복구·타인 연락 권한으로 확대하지 않는다.

관련 문서: [기획](../../../PROJECT.md), [상태](../../../STATUS.md), [환경](../../../ENVIRONMENT.md), [연결](../../../INTEGRATIONS.md).
