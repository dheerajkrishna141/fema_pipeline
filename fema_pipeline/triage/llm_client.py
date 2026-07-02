from __future__ import annotations

import asyncio

import litellm


async def call_llm(
    messages: list[dict[str, str]],
    model: str,
    max_retries: int = 3,
) -> str:
    for attempt in range(max_retries):
        try:
            response = await litellm.acompletion(model=model, messages=messages)
            content = response.choices[0].message.content
            return content if content is not None else ""
        except litellm.RateLimitError:
            await asyncio.sleep(2**attempt)
        except litellm.APIError as e:
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(2**attempt)
            _ = e

    raise RuntimeError(f"LLM call failed after {max_retries} retries for model={model}")
