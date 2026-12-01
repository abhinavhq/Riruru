"""Her brain: send the chat so far to Groq and get her reply.

Groq exposes an OpenAI-compatible *Chat Completions* endpoint, so we point the
OpenAI SDK at Groq's base URL and use chat.completions.create. (Groq does NOT
implement OpenAI's newer "Responses" API, so client.responses.create will not work.)

The chat is saved to history_file after every turn, so she remembers it next
time. Delete that file to start fresh.
"""
import json
from functools import lru_cache

from openai import OpenAI

from riko.config import ROOT, need_key

# Groq's OpenAI-compatible endpoint.
# If you ever switch back to real OpenAI: use "https://api.openai.com/v1"
# (or delete base_url= and the default OpenAI endpoint is used).
BASE_URL = "https://api.groq.com/openai/v1"


@lru_cache(maxsize=1)
def _client():
    return OpenAI(base_url=BASE_URL)

# Groq retired these Llama model IDs on 2026-08-16.
# Keep this list so we fail fast with a helpful message instead of a raw 404.
_RETIRED_GROQ_MODELS = {
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "qwen/qwen3-32b",
    "meta-llama/llama-4-scout-17b-16e-instruct",
}


def check(cfg):
    """Fail fast if the key is missing or the model is a known-retired Groq ID."""
    # This project stores the LLM key under OPENAI_API_KEY in .env / config.yaml.
    # With a gsk_... key it's a Groq key — the SDK just passes it through.
    need_key("OPENAI_API_KEY", f"the LLM, model {cfg['model']}")

    model = str(cfg.get("model", "")).strip().lower()
    if model in _RETIRED_GROQ_MODELS:
        raise SystemExit(
            f"[llm] model '{cfg['model']}' was retired by Groq on 2026-08-16.\n"
            f"      Set model: to 'openai/gpt-oss-120b' in config.yaml and try again."
        )


def _extract_answer(message) -> str:
    """Get the spoken reply from a chat message, handling reasoning models.

    For gpt-oss models the final answer is in ``message.content``. If that is
    None (reasoning-only turn) fall back to ``message.reasoning_content`` so we
    never hand an empty string to the TTS engine.
    """
    content = getattr(message, "content", None)
    if content:
        return content
    reasoning = getattr(message, "reasoning_content", None)
    return reasoning or ""


def reply(user_text: str, cfg) -> str:
    history_path = ROOT / cfg["history_file"]
    history = (
        json.loads(history_path.read_text(encoding="utf-8"))
        if history_path.exists()
        else []
    )
    history.append({"role": "user", "content": user_text})

    recent = history[-9:] if cfg.get("lite") else history
    system_prompt = cfg["system_prompt"]
    if cfg.get("lite"):
        system_prompt += "\nUse short, conversational replies unless asked for detail."
    response = _client().chat.completions.create(
        model=cfg["model"],
        messages=[{"role": "system", "content": system_prompt}, *recent],
        # gpt-oss models on Groq are reasoning models. These two params
        # minimise thinking tokens and stop the raw chain-of-thought from
        # appearing in ``content`` (which would otherwise be spoken aloud).
        extra_body={
            "reasoning_effort": "low",
            "reasoning_format": "hidden",
        },
    )

    # Guard against an empty choices list (rare, but possible on some providers).
    if not response.choices:
        raise RuntimeError(f"[llm] Groq returned no choices: {response!r}")

    answer = _extract_answer(response.choices[0].message)
    history.append({"role": "assistant", "content": answer})
    history_path.write_text(
        json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return answer


if __name__ == "__main__":
    # One test message: uv run python -m riko.llm
    from riko.config import load_config

    cfg = load_config()
    check(cfg)
    print("Riruru:", reply("Hi! Say something short.", cfg))
