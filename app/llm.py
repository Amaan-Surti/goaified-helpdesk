"""The language model. Any service that speaks the OpenAI chat format works: OpenRouter, Ollama and others."""

import os

from langchain_openai import ChatOpenAI

BASE_URL = os.getenv("LLM_BASE_URL") or "http://host.docker.internal:11434/v1"
# One name, or several with commas. The next one is tried when the first one fails.
MODELS = [m.strip() for m in (os.getenv("LLM_MODEL") or "qwen3.5:9b").split(",") if m.strip()]


def _client(name: str, max_tokens: int) -> ChatOpenAI:
    if "openrouter.ai" in BASE_URL:
        # Use only providers that do not keep the text.
        extra = {"provider": {"data_collection": "deny"}, "reasoning": {"effort": "minimal"}}
    else:
        extra = {"reasoning_effort": "none"}
    return ChatOpenAI(model=name, base_url=BASE_URL, api_key=os.getenv("LLM_API_KEY") or "not-needed",
                      temperature=0, max_tokens=max_tokens, timeout=60, max_retries=2, extra_body=extra)


def model(tools: list | None = None, max_tokens: int = 700):
    clients = [_client(name, max_tokens) for name in MODELS]
    if tools:
        clients = [c.bind_tools(tools) for c in clients]
    return clients[0].with_fallbacks(clients[1:]) if clients[1:] else clients[0]
