# ADR 001 · 백엔드 스택으로 Python + FastAPI 선택

- 상태: 확정 (2026-12-07)
- 관련 문서: [포트폴리오 기획안](../05-portfolio-plan.md), [다음 작업 지시서](../04-next-instructions.md)

## 배경

GameOps AI는 게임 관측 지표 집계, 이상 후보 탐지, 보상 계산, 정책 검증, 구조화 AI 출력 검증, 상태 기반 워크플로우(LangGraph)와 향후 로컬 임베딩 검색(R단계)을 하나의 API 백엔드에서 다룬다. 프론트엔드는 Vercel 배포에 맞춘 Next.js(TypeScript)로 분리되어 있다.

## 선택지

1. **Python + FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic**
   - 장점: 데이터 집계·수치 검증·AI SDK(`anthropic`, `langgraph`, 추후 로컬 임베딩/numpy) 생태계가 가장 직접적이며, Pydantic v2와 OpenAPI 자동 문서화로 엄격한 입출력 계약을 코드로 강제하기 쉽다.
   - 단점: JVM 기반 대규모 엔터프라이즈 백엔드(Spring 생태계) 경험 증빙으로는 직접적이지 않다.
2. **Java/Kotlin + Spring Boot**
   - 장점: 자바/스프링 백엔드 직무 지원 시 실무 표준 기술 스택 적합도가 높고, 대규모 트래픽·트랜잭션 구조 설명에 유리하다.
   - 단점: AI 오케스트레이션(LangGraph), 로컬 임베딩/수치 검증 스크립트와 언어 경계가 나뉘어 별도 Python 워커나 브리지가 필요해지고 포트폴리오 구현 범위가 불필요하게 커진다.
3. **Node.js(TypeScript) 단일 백엔드**
   - 장점: Next.js 프론트엔드와 언어·타입 공유가 쉽다.
   - 단점: Python 중심의 AI·데이터 검증·로컬 임베딩 도구 지원이 상대적으로 약하다.

## 결정

백엔드는 **Python + FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic**을 유지한다.

## 결과

- 지표 계산·정책 검증·AI 구조화 출력 검증·LangGraph 흐름·향후 로컬 검색을 단일 런타임과 단일 테스트 스위트(`pytest`)로 일관되게 유지한다.
- 자바·Spring 직무 지원이 필요한 경우, 이 결정은 AI 에이전트/데이터 파이프라인 특화 선택임을 명시하고 Spring 기반 역량은 별도 프로젝트로 보완한다.
