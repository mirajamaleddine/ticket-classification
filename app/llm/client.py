"""OpenAI client wrapper with timeout and structured output."""
from __future__ import annotations

import json
import logging
from typing import Optional

from openai import AsyncOpenAI

from app.core.config import get_settings
from app.llm.prompts import SYSTEM_PROMPT, get_user_prompt
from app.llm.schemas import TriageStructuredOutput

logger = logging.getLogger(__name__)


class OpenAILLMClient:
    """Wrapper around OpenAI API with timeout and schema validation."""

    def __init__(self, api_key: Optional[str] = None, timeout: Optional[float] = None):
        settings = get_settings()
        self._client = AsyncOpenAI(api_key=api_key or settings.openai_api_key)
        self._timeout = timeout if timeout is not None else settings.llm_timeout
        self._model = settings.model
        self._temperature = settings.temperature
        self._top_p = settings.top_p

    async def triage(
        self, message: str, system_addendum: Optional[str] = None
    ) -> TriageStructuredOutput:
        """
        Call OpenAI chat completion and parse response into TriageStructuredOutput.
        Raises LLMValidationError on parse failure, LLMTimeoutError on timeout.
        system_addendum: appended to system prompt (e.g. for retry "fix to schema").
        """
        from app.utils.errors import LLMTimeoutError, LLMValidationError

        system_content = SYSTEM_PROMPT
        if system_addendum:
            system_content = system_content + "\n" + system_addendum

        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": system_content},
                    {"role": "user", "content": get_user_prompt(message)},
                ],
                temperature=self._temperature,
                top_p=self._top_p,
                timeout=self._timeout,
            )
        except Exception as e:
            from openai import APIConnectionError, APITimeoutError

            if isinstance(e, (APIConnectionError, APITimeoutError)):
                from app.utils.errors import LLMTimeoutError

                raise LLMTimeoutError(str(e)) from e
            from app.utils.errors import TriageError

            raise TriageError(f"LLM request failed: {e}") from e
        content = response.choices[0].message.content
        if not content or not content.strip():
            raise LLMValidationError("Empty LLM response")

        content = content.strip()
        # Strip markdown code block if present
        if content.startswith("```"):
            lines = content.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            content = "\n".join(lines)

        try:
            data = json.loads(content)
        except json.JSONDecodeError as e:
            raise LLMValidationError(f"Invalid JSON from LLM: {e}") from e

        try:
            return TriageStructuredOutput.model_validate(data)
        except Exception as e:
            raise LLMValidationError(f"Schema validation failed: {e}") from e
