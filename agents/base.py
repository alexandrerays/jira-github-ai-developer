import json
from typing import Protocol

from pydantic import BaseModel

from config.logging import get_logger

logger = get_logger(__name__)


class AgentClient(Protocol):
    """Protocol for LLM agent backends. Isolates Foundry SDK behind this interface."""

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel: ...


class FoundryAgentClient:
    """Azure OpenAI implementation of the AgentClient protocol."""

    def __init__(
        self, endpoint: str, model_deployment: str, api_key: str = ""
    ) -> None:
        self._endpoint = endpoint
        self._model = model_deployment
        self._api_key = api_key

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel:
        from openai import AsyncAzureOpenAI

        schema = response_model.model_json_schema()
        full_system = (
            f"{system_prompt}\n\n"
            f"You MUST respond with valid JSON matching this schema:\n"
            f"```json\n{json.dumps(schema, indent=2)}\n```\n\n"
            f"Respond ONLY with the JSON object. No explanation, no markdown fences."
        )

        client = AsyncAzureOpenAI(
            azure_endpoint=self._endpoint,
            api_key=self._api_key,
            api_version="2024-10-21",
        )

        try:
            response = await client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": full_system},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content
            logger.info(
                "foundry_call_completed",
                model=self._model,
                usage_prompt=getattr(response.usage, "prompt_tokens", None),
                usage_completion=getattr(response.usage, "completion_tokens", None),
            )
        finally:
            await client.close()

        result = response_model.model_validate_json(_extract_json(content))
        return result


def _extract_json(text: str) -> str:
    """Strip markdown code fences if the model wraps its JSON response."""
    stripped = text.strip()
    if stripped.startswith("```"):
        first_newline = stripped.index("\n")
        stripped = stripped[first_newline + 1:]
        if stripped.endswith("```"):
            stripped = stripped[:-3].strip()
    return stripped


class MockAgentClient:
    """Mock implementation for testing. Returns a default instance of the model."""

    def __init__(self, responses: dict[str, BaseModel] | None = None) -> None:
        self._responses = responses or {}

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel:
        key = response_model.__name__
        if key in self._responses:
            return self._responses[key]
        # Build a minimal valid instance
        fields = response_model.model_fields
        kwargs = {}
        for name, field in fields.items():
            if field.default is not None:
                continue
            annotation = field.annotation
            if annotation is str:
                kwargs[name] = ""
            elif annotation is bool:
                kwargs[name] = False
            elif annotation is float:
                kwargs[name] = 0.0
            elif annotation is int:
                kwargs[name] = 0
            elif hasattr(annotation, "__origin__") and annotation.__origin__ is list:
                kwargs[name] = []
        return response_model(**kwargs)
