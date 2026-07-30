"""
llm_client.py
-------------
General LLM client for the student categorization lab.

Uses a single .env shape that works for:
  - OpenAI
  - Ollama (OpenAI-compatible local server)
  - Most school / enterprise gateways that expose an OpenAI-compatible URL
  - Anthropic (when LLM_PROVIDER=anthropic)

Empty LLM_API_KEY means "no auth" (common for local Ollama and some gateways).
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent  # pe_student/
ENV_PATH = ROOT / ".env"

OPENAI_COMPAT_PROVIDERS = {
    "openai",
    "openai_compatible",
    "azure_openai",
    "ollama",
    "gateway",
    "local",
}


class LLMConfigError(RuntimeError):
    """Raised when LLM settings are missing or incomplete."""


def _setup_hint(missing: list[str]) -> str:
    missing_txt = ", ".join(missing) if missing else "LLM_API_BASE, LLM_MODEL"
    return f"""
LLM is not configured.

1) Copy the example env file:
     copy .env.example .env          (Windows)
     cp .env.example .env            (macOS/Linux)

2) Edit pe_student/.env and set at least:
     LLM_PROVIDER=openai
     LLM_API_BASE=https://api.openai.com/v1
     LLM_API_KEY=your-key-here          # leave empty if your endpoint needs no auth
     LLM_MODEL=gpt-4o-mini

Ollama example:
     LLM_PROVIDER=ollama
     LLM_API_BASE=http://localhost:11434/v1
     LLM_API_KEY=
     LLM_MODEL=llama3.2

Missing / empty required values: {missing_txt}
Expected .env path: {ENV_PATH}
""".strip()


def _load_env() -> None:
    # Load pe_student/.env if present; existing OS env vars still win.
    load_dotenv(ENV_PATH, override=False)


def load_llm_config() -> dict:
    """
    Read and validate LLM settings.

    Required:
      - LLM_API_BASE  (for OpenAI-compatible providers)
      - LLM_MODEL

    Optional:
      - LLM_PROVIDER   (default: openai)
      - LLM_API_KEY    (empty => send no auth / placeholder key)
      - TEMPERATURE    (default: 0)
    """
    _load_env()

    provider = (os.getenv("LLM_PROVIDER") or "").strip().lower()
    api_base = (os.getenv("LLM_API_BASE") or "").strip()
    api_key = (os.getenv("LLM_API_KEY") or "").strip()
    model = (os.getenv("LLM_MODEL") or "").strip()
    temperature_raw = (os.getenv("TEMPERATURE") or "0").strip()

    # Nothing configured at all
    if not provider and not api_base and not model and not api_key:
        raise LLMConfigError(_setup_hint(["LLM_PROVIDER", "LLM_API_BASE", "LLM_MODEL"]))

    if not provider:
        provider = "openai"

    missing: list[str] = []
    if provider in OPENAI_COMPAT_PROVIDERS and not api_base:
        missing.append("LLM_API_BASE")
    if not model:
        missing.append("LLM_MODEL")
    if provider == "anthropic" and not api_key:
        missing.append("LLM_API_KEY")

    if missing:
        raise LLMConfigError(_setup_hint(missing))

    try:
        temperature = float(temperature_raw)
    except ValueError as exc:
        raise LLMConfigError(
            f"TEMPERATURE must be a number, got {temperature_raw!r}"
        ) from exc

    return {
        "provider": provider,
        "api_base": api_base,
        "api_key": api_key,
        "model": model,
        "temperature": temperature,
    }


class LLMClient:
    """Thin wrapper around OpenAI-compatible and Anthropic chat APIs."""

    def __init__(self, config: dict | None = None):
        self.config = config or load_llm_config()
        self.provider = self.config["provider"]
        self.model = self.config["model"]
        self.temperature = self.config["temperature"]

        if self.provider in OPENAI_COMPAT_PROVIDERS:
            from openai import OpenAI

            # Empty key => no auth. OpenAI SDK still wants a string, so use a placeholder.
            key = self.config["api_key"] or "no-key"
            self._client = OpenAI(
                api_key=key,
                base_url=self.config["api_base"] or None,
            )
            self._mode = "openai_compatible"

        elif self.provider == "anthropic":
            import anthropic

            self._client = anthropic.Anthropic(api_key=self.config["api_key"])
            self._mode = "anthropic"

        else:
            raise LLMConfigError(
                f"Unsupported LLM_PROVIDER {self.provider!r}. "
                "Use openai / ollama / openai_compatible / gateway / local / anthropic."
            )

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        if self._mode == "openai_compatible":
            response = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=self.temperature,
            )
            content = response.choices[0].message.content or ""
            return content.strip()

        response = self._client.messages.create(
            model=self.model,
            max_tokens=200,
            temperature=self.temperature,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return "".join(
            block.text for block in response.content if hasattr(block, "text")
        ).strip()


def llm(system_prompt: str, user_prompt: str) -> str:
    """Convenience helper used by run.py."""
    return LLMClient().complete(system_prompt, user_prompt)
