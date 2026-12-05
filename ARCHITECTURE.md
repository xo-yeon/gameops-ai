# GameOps AI 구조와 데이터 경계

기준일 2026-12-05. 로컬 구현 상태이며 배포하지 않았습니다.

```mermaid
flowchart LR
  A["합성 관측<br/>(예시·업로드·game-data-lab)"] --> B["스키마·중복·UTC 검증"]
  B --> C["코드 계산<br/>지표·이상 후보·근거"]
  C --> D["저장 (SQLite)"]
  D --> E["웹 화면"]
  C -.선택.-> F["Claude 설명·제안"]
  F --> G["인용·수치 검증"]
  G --> E
  E --> H["사람의 판정·결정 기록"]
```

## 코드 위치 (`apps/api/app`)

| 폴더 | 역할 |
|---|---|
| `domain/` | 결정적 분석, 비교, 보상 검토, 동향, 제안 검증 |
| `services/` | 분석·AI·동향·제안 흐름, game-data-lab 클라이언트 |
| `repositories/` | 리포트·AI 원장 저장 |
| `api/v1/` | REST 경로 |
| `schemas/` | 입력·출력 계약 |

## AI 호출 규칙

- 기본 비활성. 버튼을 눌렀을 때만 호출하고 같은 대상은 캐시를 반환합니다.
- 호출 전 DB에서 예상 최대액을 예약하며 모든 AI 기능이 월 한도 하나를 공유합니다.
- 재시도·대체 모델 없음. 검증에 실패한 응답은 표시하지 않습니다.
- 원시 이벤트 전체는 보내지 않고 집계 결과와 인용 ID만 보냅니다.

## 데이터 경계

- 분석 입력과 평가 정답·생성 seed를 분리합니다. 대량 원본은 저장소에 넣지 않습니다.
- 관측 재생은 게임 지갑·원장의 변경이 아닙니다.
- game-data-lab은 읽기 전용 키로만 접근합니다.

자료 계약: [data_contract.json](foundation/data_contract.json) · [schemas](foundation/schemas/)
