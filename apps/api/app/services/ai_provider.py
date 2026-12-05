from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


class ProviderTimeoutError(RuntimeError):
    """Raised when the upstream AI provider times out."""


class ProviderCallError(RuntimeError):
    """Raised on upstream AI provider errors."""


@dataclass(frozen=True)
class ProviderCallResult:
    stop_reason: str
    raw_text: str
    input_tokens: int | None
    output_tokens: int | None


class BriefingProvider(Protocol):
    provider_name: str

    def generate_briefing(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict[str, Any],
        max_tokens: int,
        effort: str,
    ) -> ProviderCallResult: ...


class AnthropicBriefingProvider:
    provider_name = "anthropic"

    def __init__(
        self,
        *,
        api_key: str,
        timeout_seconds: float = 45.0,
        http_client: Any | None = None,
    ) -> None:
        self._api_key = api_key
        self._timeout_seconds = timeout_seconds
        self._http_client = http_client

    def generate_briefing(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict[str, Any],
        max_tokens: int,
        effort: str,
    ) -> ProviderCallResult:
        import anthropic

        client_kwargs: dict[str, Any] = {
            "api_key": self._api_key,
            # Each attempt must have its own reservation. Unknown usage
            # from a timed-out attempt remains in the ledger.
            "max_retries": 0,
            "timeout": self._timeout_seconds,
        }
        if self._http_client is not None:
            client_kwargs["http_client"] = self._http_client
        client = anthropic.Anthropic(**client_kwargs)
        try:
            response = client.messages.create(
                model=model,
                max_tokens=max_tokens,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
                output_config={
                    "effort": effort,  # type: ignore[typeddict-item]
                    "format": {
                        "type": "json_schema",
                        "schema": json_schema,
                    },
                },
            )
        except anthropic.APITimeoutError as exc:
            raise ProviderTimeoutError("Anthropic API request timed out") from exc
        except anthropic.APIError as exc:
            raise ProviderCallError(f"Anthropic API error: {exc.__class__.__name__}") from exc

        text_parts = [
            block.text
            for block in response.content
            if getattr(block, "type", None) == "text"
        ]
        usage = getattr(response, "usage", None)
        return ProviderCallResult(
            stop_reason=str(getattr(response, "stop_reason", "unknown")),
            raw_text="".join(text_parts),
            input_tokens=int(usage.input_tokens) if usage is not None else None,
            output_tokens=int(usage.output_tokens) if usage is not None else None,
        )
