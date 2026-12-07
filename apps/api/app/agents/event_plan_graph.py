"""LangGraph state graph for Stage 1 event planning, policy validation, approval interrupt, and mock apply."""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from typing import Any, Literal, Protocol, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from app.domain.ops_docs import (
    DOCS_JSON_SCHEMA,
    DOCS_SYSTEM_PROMPT,
    DRAFT_JSON_SCHEMA,
    DRAFT_SYSTEM_PROMPT,
    EVENT_PLAN_PROMPT_VERSION,
    assert_valid_transition,
    build_code_only_doc_templates,
    build_docs_user_prompt,
    build_draft_user_prompt,
    extract_draft_free_text_fields,
    render_ops_documents,
    validate_draft_plan_rules,
    verify_document_templates,
)
from app.domain.ops_policy import (
    OpsPolicy,
    PolicyViolation,
    RewardComputation,
    compute_reward_table,
    validate_ops_event_config,
)
from app.schemas.ops_runs import (
    OpsApplyResult,
    OpsDocumentsTemplates,
    OpsDraftContent,
    OpsRenderedDocuments,
    OpsRunContextSnapshot,
    OpsRunCreateRequest,
)
from app.services.mock_ops_service import MockOpsTransientError


class AiNodeCallResult(TypedDict):
    ok: bool
    raw_text: str | None
    ledger_id: int | None
    error_code: str | None
    unavailable: bool


class EventPlanRuntime(Protocol):
    """Side-effect boundary injected into LangGraph nodes without entering checkpointer state."""

    policy: OpsPolicy

    def get_request(self, run_id: str) -> OpsRunCreateRequest: ...
    def get_status(self, run_id: str) -> str: ...
    def set_status(self, run_id: str, new_status: str) -> str: ...
    def set_rewrite_count(self, run_id: str, count: int) -> None: ...
    def collect_context(self, run_id: str, request: OpsRunCreateRequest) -> OpsRunContextSnapshot: ...
    def get_context(self, run_id: str) -> OpsRunContextSnapshot: ...
    def record_step(
        self,
        *,
        run_id: str,
        step: str,
        status: str,
        started_at_utc: str,
        ended_at_utc: str,
        duration_ms: int,
        ai_ledger_id: int | None = None,
        error_code: str | None = None,
    ) -> None: ...
    def save_draft(
        self,
        *,
        run_id: str,
        author: Literal["ai", "human"],
        content: OpsDraftContent,
        violations: list[PolicyViolation],
    ) -> int: ...
    def update_latest_draft_violations(
        self, run_id: str, violations: list[PolicyViolation]
    ) -> None: ...
    def get_latest_draft(self, run_id: str) -> tuple[int, str, OpsDraftContent] | None: ...
    def save_reward_table(self, run_id: str, table: RewardComputation) -> None: ...
    def get_reward_table(self, run_id: str) -> RewardComputation: ...
    def save_documents(self, run_id: str, docs: OpsRenderedDocuments) -> None: ...
    def save_apply_result(self, run_id: str, result: OpsApplyResult) -> None: ...
    def record_audit(
        self, *, run_id: str, actor_label: str, action: str, note: str
    ) -> None: ...
    def call_ai(
        self,
        *,
        feature_type: str,
        target_id: str,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict[str, Any],
        prompt_version: str,
    ) -> AiNodeCallResult: ...
    def invoke_mock_ops_apply(
        self, *, run_id: str, idempotency_key: str, draft: OpsDraftContent
    ) -> tuple[int, str]: ...


class EventPlanState(TypedDict):
    run_id: str
    status: str
    rewrite_count: int
    ai_unavailable: bool
    has_violations: bool
    latest_author: str
    route_after_approval: str


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_event_plan_graph(runtime: EventPlanRuntime, checkpointer: Any):
    """Build and compile the Stage 1 LangGraph workflow with SqliteSaver checkpointer."""

    def collect_context_node(state: EventPlanState) -> dict[str, Any]:
        run_id = state["run_id"]
        t0 = time.perf_counter()
        started = _utc_now()
        request = runtime.get_request(run_id)
        runtime.collect_context(run_id, request)
        new_status = runtime.set_status(run_id, "drafting")
        ended = _utc_now()
        runtime.record_step(
            run_id=run_id,
            step="collect_context",
            status="succeeded",
            started_at_utc=started,
            ended_at_utc=ended,
            duration_ms=int((time.perf_counter() - t0) * 1000),
        )
        return {"status": new_status}

    def draft_node(state: EventPlanState) -> dict[str, Any]:
        run_id = state["run_id"]
        t0 = time.perf_counter()
        started = _utc_now()
        request = runtime.get_request(run_id)
        context = runtime.get_context(run_id)
        user_prompt = build_draft_user_prompt(request, context, runtime.policy)

        ai_res = runtime.call_ai(
            feature_type="event_plan_draft",
            target_id=f"{run_id}:v1",
            system_prompt=DRAFT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            json_schema=DRAFT_JSON_SCHEMA,
            prompt_version=EVENT_PLAN_PROMPT_VERSION,
        )
        ended = _utc_now()
        dur_ms = int((time.perf_counter() - t0) * 1000)

        if not ai_res["ok"] or not ai_res["raw_text"]:
            runtime.record_step(
                run_id=run_id,
                step="draft",
                status="skipped" if ai_res["unavailable"] else "failed",
                started_at_utc=started,
                ended_at_utc=ended,
                duration_ms=dur_ms,
                ai_ledger_id=ai_res["ledger_id"],
                error_code=ai_res["error_code"],
            )
            new_status = runtime.set_status(run_id, "needs_human_edit")
            return {
                "status": new_status,
                "ai_unavailable": True,
                "has_violations": True,
                "latest_author": "none",
            }

        try:
            draft_obj = OpsDraftContent.model_validate(json.loads(ai_res["raw_text"]))
        except Exception:
            runtime.record_step(
                run_id=run_id,
                step="draft",
                status="failed",
                started_at_utc=started,
                ended_at_utc=ended,
                duration_ms=dur_ms,
                ai_ledger_id=ai_res["ledger_id"],
                error_code="invalid_draft_schema",
            )
            new_status = runtime.set_status(run_id, "needs_human_edit")
            return {
                "status": new_status,
                "ai_unavailable": True,
                "has_violations": True,
                "latest_author": "none",
            }

        runtime.save_draft(
            run_id=run_id,
            author="ai",
            content=draft_obj,
            violations=[],
        )
        new_status = runtime.set_status(run_id, "validating")
        runtime.record_step(
            run_id=run_id,
            step="draft",
            status="succeeded",
            started_at_utc=started,
            ended_at_utc=ended,
            duration_ms=dur_ms,
            ai_ledger_id=ai_res["ledger_id"],
        )
        return {
            "status": new_status,
            "ai_unavailable": False,
            "latest_author": "ai",
        }

    def route_after_draft(state: EventPlanState) -> str:
        if state["status"] == "needs_human_edit":
            return "await_approval"
        return "validate"

    def validate_node(state: EventPlanState) -> dict[str, Any]:
        run_id = state["run_id"]
        t0 = time.perf_counter()
        started = _utc_now()
        request = runtime.get_request(run_id)
        context = runtime.get_context(run_id)
        latest = runtime.get_latest_draft(run_id)

        if latest is None:
            new_status = runtime.set_status(run_id, "needs_human_edit")
            runtime.record_step(
                run_id=run_id,
                step="validate",
                status="failed",
                started_at_utc=started,
                ended_at_utc=_utc_now(),
                duration_ms=int((time.perf_counter() - t0) * 1000),
                error_code="no_draft",
            )
            return {"status": new_status, "has_violations": True}

        _version, author, draft_obj = latest
        violations = validate_ops_event_config(
            runtime.policy,
            draft_obj.config,
            existing_events=context.existing_events,
            baseline_dau=context.baseline_dau,
            per_user_value_cap_override=request.per_user_budget_cap,
            event_total_value_cap_override=request.event_total_budget_cap,
            free_text_fields=extract_draft_free_text_fields(draft_obj),
        )
        violations.extend(
            validate_draft_plan_rules(
                draft_obj,
                available_metric_ids=context.available_metric_ids,
            )
        )
        runtime.update_latest_draft_violations(run_id, violations)

        has_violations = len(violations) > 0
        ended = _utc_now()
        dur_ms = int((time.perf_counter() - t0) * 1000)

        if not has_violations:
            runtime.record_step(
                run_id=run_id,
                step="validate",
                status="succeeded",
                started_at_utc=started,
                ended_at_utc=ended,
                duration_ms=dur_ms,
            )
            return {
                "status": runtime.get_status(run_id),
                "has_violations": False,
                "latest_author": author,
            }

        # Violations found: rewrite once only for initial AI draft when AI is available
        can_rewrite = (
            state["rewrite_count"] == 0
            and not state["ai_unavailable"]
            and author == "ai"
        )
        next_status = "drafting" if can_rewrite else "needs_human_edit"
        new_status = runtime.set_status(run_id, next_status)
        runtime.record_step(
            run_id=run_id,
            step="validate",
            status="failed",
            started_at_utc=started,
            ended_at_utc=ended,
            duration_ms=dur_ms,
            error_code=violations[0].code,
        )
        return {
            "status": new_status,
            "has_violations": True,
            "latest_author": author,
        }

    def route_after_validate(state: EventPlanState) -> str:
        if not state["has_violations"]:
            return "compute_rewards"
        if state["status"] == "drafting":
            return "rewrite"
        return "await_approval"

    def rewrite_node(state: EventPlanState) -> dict[str, Any]:
        run_id = state["run_id"]
        t0 = time.perf_counter()
        started = _utc_now()
        request = runtime.get_request(run_id)
        context = runtime.get_context(run_id)
        latest = runtime.get_latest_draft(run_id)
        assert latest is not None
        prev_version, _author, prev_draft = latest

        # Recompute violations to pass exact reasons to rewrite prompt
        prev_violations = validate_ops_event_config(
            runtime.policy,
            prev_draft.config,
            existing_events=context.existing_events,
            baseline_dau=context.baseline_dau,
            per_user_value_cap_override=request.per_user_budget_cap,
            event_total_value_cap_override=request.event_total_budget_cap,
            free_text_fields=extract_draft_free_text_fields(prev_draft),
        )
        prev_violations.extend(
            validate_draft_plan_rules(
                prev_draft,
                available_metric_ids=context.available_metric_ids,
            )
        )
        user_prompt = build_draft_user_prompt(
            request,
            context,
            runtime.policy,
            previous_draft=prev_draft,
            violations=prev_violations,
        )

        new_rewrite_count = state["rewrite_count"] + 1
        runtime.set_rewrite_count(run_id, new_rewrite_count)

        ai_res = runtime.call_ai(
            feature_type="event_plan_rewrite",
            target_id=f"{run_id}:v{prev_version + 1}",
            system_prompt=DRAFT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            json_schema=DRAFT_JSON_SCHEMA,
            prompt_version=EVENT_PLAN_PROMPT_VERSION,
        )
        ended = _utc_now()
        dur_ms = int((time.perf_counter() - t0) * 1000)

        if not ai_res["ok"] or not ai_res["raw_text"]:
            runtime.record_step(
                run_id=run_id,
                step="rewrite",
                status="failed",
                started_at_utc=started,
                ended_at_utc=ended,
                duration_ms=dur_ms,
                ai_ledger_id=ai_res["ledger_id"],
                error_code=ai_res["error_code"],
            )
            new_status = runtime.set_status(run_id, "needs_human_edit")
            return {
                "status": new_status,
                "rewrite_count": new_rewrite_count,
                "ai_unavailable": True,
                "has_violations": True,
            }

        try:
            rewritten = OpsDraftContent.model_validate(json.loads(ai_res["raw_text"]))
        except Exception:
            runtime.record_step(
                run_id=run_id,
                step="rewrite",
                status="failed",
                started_at_utc=started,
                ended_at_utc=ended,
                duration_ms=dur_ms,
                ai_ledger_id=ai_res["ledger_id"],
                error_code="invalid_rewrite_schema",
            )
            new_status = runtime.set_status(run_id, "needs_human_edit")
            return {
                "status": new_status,
                "rewrite_count": new_rewrite_count,
                "has_violations": True,
            }

        runtime.save_draft(
            run_id=run_id,
            author="ai",
            content=rewritten,
            violations=[],
        )
        new_status = runtime.set_status(run_id, "validating")
        runtime.record_step(
            run_id=run_id,
            step="rewrite",
            status="succeeded",
            started_at_utc=started,
            ended_at_utc=ended,
            duration_ms=dur_ms,
            ai_ledger_id=ai_res["ledger_id"],
        )
        return {
            "status": new_status,
            "rewrite_count": new_rewrite_count,
            "latest_author": "ai",
        }

    def route_after_rewrite(state: EventPlanState) -> str:
        if state["status"] == "needs_human_edit":
            return "await_approval"
        return "validate"

    def compute_rewards_node(state: EventPlanState) -> dict[str, Any]:
        run_id = state["run_id"]
        t0 = time.perf_counter()
        started = _utc_now()
        context = runtime.get_context(run_id)
        latest = runtime.get_latest_draft(run_id)
        assert latest is not None
        _version, _author, draft_obj = latest
        table = compute_reward_table(
            runtime.policy,
            draft_obj.config,
            baseline_dau=context.baseline_dau,
        )
        runtime.save_reward_table(run_id, table)
        runtime.record_step(
            run_id=run_id,
            step="compute_rewards",
            status="succeeded",
            started_at_utc=started,
            ended_at_utc=_utc_now(),
            duration_ms=int((time.perf_counter() - t0) * 1000),
        )
        return {}

    def render_docs_node(state: EventPlanState) -> dict[str, Any]:
        run_id = state["run_id"]
        t0 = time.perf_counter()
        started = _utc_now()
        request = runtime.get_request(run_id)
        context = runtime.get_context(run_id)
        latest = runtime.get_latest_draft(run_id)
        assert latest is not None
        version, _author, draft_obj = latest
        reward_table = runtime.get_reward_table(run_id)

        templates: OpsDocumentsTemplates
        doc_author = "code_template"
        ledger_id: int | None = None
        step_status = "succeeded"
        step_error_code: str | None = None

        if not state["ai_unavailable"]:
            user_prompt = build_docs_user_prompt(
                draft_obj, context, runtime.policy, request
            )
            ai_res = runtime.call_ai(
                feature_type="event_plan_docs",
                target_id=f"{run_id}:docs:v{version}",
                system_prompt=DOCS_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                json_schema=DOCS_JSON_SCHEMA,
                prompt_version=EVENT_PLAN_PROMPT_VERSION,
            )
            ledger_id = ai_res["ledger_id"]
            if ai_res["ok"] and ai_res["raw_text"]:
                parsed_templates: OpsDocumentsTemplates | None = None
                try:
                    parsed_templates = OpsDocumentsTemplates.model_validate(
                        json.loads(ai_res["raw_text"])
                    )
                except Exception:
                    step_status = "fallback"
                    step_error_code = "invalid_docs_schema"

                if parsed_templates is not None:
                    doc_violations = verify_document_templates(
                        parsed_templates, runtime.policy
                    )
                    if doc_violations:
                        # Do NOT overwrite draft violations or loop back to needs_human_edit.
                        # Substitute deterministic code template with zero extra AI calls.
                        templates = build_code_only_doc_templates(draft_obj)
                        doc_author = "code_template"
                        step_status = "fallback"
                        step_error_code = doc_violations[0].code
                    else:
                        templates = parsed_templates
                        doc_author = "ai"
                else:
                    templates = build_code_only_doc_templates(draft_obj)
                    doc_author = "code_template"
            else:
                # AI unavailable / budget cap / provider error -> fallback to code template
                templates = build_code_only_doc_templates(draft_obj)
                doc_author = "code_template"
                step_status = "fallback"
                step_error_code = ai_res["error_code"]
        else:
            templates = build_code_only_doc_templates(draft_obj)

        rendered = render_ops_documents(
            author=doc_author,
            templates=templates,
            draft=draft_obj,
            reward_table=reward_table,
            context=context,
        )
        runtime.save_documents(run_id, rendered)
        new_status = runtime.set_status(run_id, "awaiting_approval")
        runtime.record_step(
            run_id=run_id,
            step="render_docs",
            status=step_status,
            started_at_utc=started,
            ended_at_utc=_utc_now(),
            duration_ms=int((time.perf_counter() - t0) * 1000),
            ai_ledger_id=ledger_id,
            error_code=step_error_code,
        )
        return {"status": new_status, "has_violations": False}

    def await_approval_node(state: EventPlanState) -> dict[str, Any]:
        run_id = state["run_id"]
        current_status = runtime.get_status(run_id)
        payload = interrupt({"phase": current_status, "run_id": run_id})
        if not isinstance(payload, dict):
            return {"route_after_approval": "wait", "status": current_status}

        action = str(payload.get("action") or "")
        actor = str(payload.get("actor_label") or "liveops-lead")
        note = str(payload.get("note") or "")

        if action == "human_edit":
            assert_valid_transition(current_status, "validating")
            draft_obj = OpsDraftContent.model_validate(payload["content"])
            runtime.save_draft(
                run_id=run_id,
                author="human",
                content=draft_obj,
                violations=[],
            )
            runtime.record_audit(
                run_id=run_id, actor_label=actor, action="edit", note=note
            )
            new_status = runtime.set_status(run_id, "validating")
            return {
                "status": new_status,
                "latest_author": "human",
                "route_after_approval": "validate",
            }

        if action == "request_changes":
            new_status = runtime.set_status(run_id, "needs_human_edit")
            runtime.record_audit(
                run_id=run_id, actor_label=actor, action="request_changes", note=note
            )
            return {"status": new_status, "route_after_approval": "wait"}

        if action == "reject":
            new_status = runtime.set_status(run_id, "rejected")
            runtime.record_audit(
                run_id=run_id, actor_label=actor, action="reject", note=note
            )
            return {"status": new_status, "route_after_approval": "end"}

        if action == "approve":
            new_status = runtime.set_status(run_id, "approved")
            runtime.record_audit(
                run_id=run_id, actor_label=actor, action="approve", note=note
            )
            return {"status": new_status, "route_after_approval": "wait"}

        if action == "apply":
            new_status = runtime.set_status(run_id, "applying")
            runtime.record_audit(
                run_id=run_id, actor_label=actor, action="apply", note=note
            )
            return {"status": new_status, "route_after_approval": "apply"}

        return {"status": current_status, "route_after_approval": "wait"}

    def route_after_approval(state: EventPlanState) -> str:
        nxt = state.get("route_after_approval", "wait")
        if nxt == "validate":
            return "validate"
        if nxt == "apply":
            return "apply"
        if nxt == "end":
            return END
        return "await_approval"

    def apply_node(state: EventPlanState) -> dict[str, Any]:
        run_id = state["run_id"]
        t0 = time.perf_counter()
        started = _utc_now()
        latest = runtime.get_latest_draft(run_id)
        assert latest is not None
        _version, _author, draft_obj = latest

        idempotency_key = f"ops-run-{run_id}"
        max_attempts = 3  # 1 initial attempt + up to 2 retries
        last_error: str | None = None

        for attempt in range(1, max_attempts + 1):
            try:
                mock_event_id, applied_at = runtime.invoke_mock_ops_apply(
                    run_id=run_id,
                    idempotency_key=idempotency_key,
                    draft=draft_obj,
                )
                result = OpsApplyResult(
                    idempotency_key=idempotency_key,
                    attempts=attempt,
                    status="applied",
                    mock_event_id=mock_event_id,
                    applied_at_utc=applied_at,
                    error_message=None,
                )
                runtime.save_apply_result(run_id, result)
                new_status = runtime.set_status(run_id, "applied")
                runtime.record_step(
                    run_id=run_id,
                    step="apply",
                    status="succeeded",
                    started_at_utc=started,
                    ended_at_utc=_utc_now(),
                    duration_ms=int((time.perf_counter() - t0) * 1000),
                )
                return {"status": new_status, "route_after_approval": "end"}
            except MockOpsTransientError as exc:
                last_error = exc.message
                continue

        result = OpsApplyResult(
            idempotency_key=idempotency_key,
            attempts=max_attempts,
            status="apply_failed",
            mock_event_id=None,
            applied_at_utc=None,
            error_message=last_error or "모의 운영 API 재시도 한도를 초과했습니다.",
        )
        runtime.save_apply_result(run_id, result)
        new_status = runtime.set_status(run_id, "apply_failed")
        runtime.record_step(
            run_id=run_id,
            step="apply",
            status="failed",
            started_at_utc=started,
            ended_at_utc=_utc_now(),
            duration_ms=int((time.perf_counter() - t0) * 1000),
            error_code="mock_ops_unavailable",
        )
        return {"status": new_status, "route_after_approval": "wait"}

    def route_after_apply(state: EventPlanState) -> str:
        if state["status"] == "applied":
            return END
        return "await_approval"

    builder = StateGraph(EventPlanState)
    builder.add_node("collect_context", collect_context_node)
    builder.add_node("draft", draft_node)
    builder.add_node("validate", validate_node)
    builder.add_node("rewrite", rewrite_node)
    builder.add_node("compute_rewards", compute_rewards_node)
    builder.add_node("render_docs", render_docs_node)
    builder.add_node("await_approval", await_approval_node)
    builder.add_node("apply", apply_node)

    builder.add_edge(START, "collect_context")
    builder.add_edge("collect_context", "draft")
    builder.add_conditional_edges(
        "draft",
        route_after_draft,
        {"validate": "validate", "await_approval": "await_approval"},
    )
    builder.add_conditional_edges(
        "validate",
        route_after_validate,
        {
            "compute_rewards": "compute_rewards",
            "rewrite": "rewrite",
            "await_approval": "await_approval",
        },
    )
    builder.add_conditional_edges(
        "rewrite",
        route_after_rewrite,
        {"validate": "validate", "await_approval": "await_approval"},
    )
    builder.add_edge("compute_rewards", "render_docs")
    builder.add_edge("render_docs", "await_approval")
    builder.add_conditional_edges(
        "await_approval",
        route_after_approval,
        {
            "validate": "validate",
            "apply": "apply",
            "await_approval": "await_approval",
            END: END,
        },
    )
    builder.add_conditional_edges(
        "apply",
        route_after_apply,
        {"await_approval": "await_approval", END: END},
    )

    return builder.compile(checkpointer=checkpointer)
