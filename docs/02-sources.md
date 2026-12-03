# API·데이터 기반

원 카탈로그 확인일2026-12-02. 아래 검증 상태는 당시 기록이며, 별도 최신 구현 근거는 sources.json의 supplemental_evidence에 구분했습니다.
문서200 응답, 공개 API 소량 GET, 실제 인증 연동, 제품 기능 검증을 서로 구분합니다.

| 자료 | 목적 | 인증 | 검증 상태 | 공식 출처 |
|---|---|---|---|---|
| PlayFab Event Model | 로그인·인벤토리·재화·오류 이벤트 매핑 | 공식 문서 열람; 서비스는 title 권한 | 문서만 확인; 계정/전송 시험 안 함 | [공식 문서](https://learn.microsoft.com/en-us/gaming/playfab/api-references/events/) |
| PlayFab Metrics | DAU unique login·UTC, exact-N-day retention 정의 비교 | 문서 무인증 | 일부 페이지 authorization 배너와 본문 동시 노출; 정의 본문 확인 | [공식 문서](https://learn.microsoft.com/en-us/gaming/playfab/data-analytics/learn-data/reports/metrics-and-terminology) |
| PlayFab Telemetry | 배치 계측 수집과 이벤트 스키마 참고 | X-EntityToken 또는 별도 Telemetry Key 방식 | 인증 호출 미실행; title/계약별 quota 재확인 | [공식 문서](https://learn.microsoft.com/en-us/gaming/playfab/data-analytics/ingest-data/telemetry-overview) |
| Unity Standard/Custom Events | gameStarted/session_started, transaction/purchase_completed; 의미 차이 명시 | 서비스 계정/project 설정; SDK 설정 필요 | 문서 확인; SDK 수집 안 함 | [공식 문서](https://docs.unity.com/en-us/analytics/events/standard-events) |
| Unity Dashboards / Fair Usage | 활동·잔존·매출 지표와 프로젝트 정의 비교 | 문서 열람 무인증; 운영 서비스는 인증 | 문서 확인; live 대시보드 미검증 | [공식 문서](https://docs.unity.com/en-us/analytics/dashboards/dashboards) |
| SimPy | 환경.now·timeout·resource로 이산 사건과 가상 시간 설계 | 없음 | 조사만; 이번 샘플은 Node 자체 생성기 사용 | [공식 문서](https://simpy.readthedocs.io/en/stable/) |
| Faker | 합성 별칭·내용 생성 후보; 이메일/전화/실명 생성하지 않음 | 없음 | 조사만; 설치/실행 안 함 | [공식 문서](https://faker.readthedocs.io/en/stable/) |
| Steam Current Players | 동시접속 snapshot; 내부 DAU/잔존/매출 대체 금지 | 이 endpoint 소량 무키 호출 시험 | 소량 GET 200·JSON 저장 완료 | [공식 문서](https://partner.steamgames.com/doc/webapi/ISteamUserStats) |
| NEXON Open API | 지원 게임의 공개 캐릭터/장비; 합성 서버 IP 재사용 안 함 | 계정/앱 등록; x-nxopen-api-key | 키 없어 미호출; 게임별 재확인 | [공식 문서](https://openapi.nexon.com/guide/prepare-in-advance/) |
| LangGraph | checkpoint·interrupt 승인 대기와 재개; side effect 멱등성 | 로컬 없음; 모델/도구별 별도 | 문서 확인; 실제 graph/LLM 실행 안 함 | [공식 문서](https://docs.langchain.com/oss/python/langgraph/interrupts) |
| MCP Authorization | tools/list·tools/call adapter; 업무 승인과 tenant 권한은 자체 구현 | HTTP OAuth 기반 명세; stdio는 환경별 비밀 주입 | 문서 확인; 최신이라고 단정 안 함; MCP 연결 미실행 | [공식 문서](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization) |

## 저장 원칙

- 인증 값·개인정보·환자 개별 기록을 저장소나 공유 문서에 넣지 않습니다.
- 원본·정제·평가 정답은 분리하고 입력에 정답·seed·라벨을 섞지 않습니다.
- 자료의 상업 이용/RAG/학습/재배포 권리는 각각 검토하며, 공개 접근을 포괄 이용 허가로 해석하지 않습니다.
- 자료별 한도·비용은 수집을 실제 시작할 때 공식 문서를 다시 확인합니다.
- 도구가 목록에 있다는 사실을 설치/실행/연동 완료로 계산하지 않습니다.
