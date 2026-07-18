"""GLM-5.2 client via NVIDIA's free OpenAI-compatible API (build.nvidia.com)."""

# AI assistance citation: Claude Code was used only to help implement the
# GLM-5.2 API integration in this file. All other project design and
# implementation were completed by me.
import json
import os
import re

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

BASE_URL = "https://integrate.api.nvidia.com/v1"
MODEL = os.getenv("GLM_MODEL", "z-ai/glm-5.2")


class LLMError(Exception):
    """Raised when the LLM call or JSON parsing fails after retries."""


def _client():
    key = os.getenv("NVIDIA_API_KEY")
    if not key or key.startswith("nvapi-your"):
        raise LLMError(
            "Missing NVIDIA_API_KEY. Get a free key at "
            "https://build.nvidia.com/z-ai/glm-5.2 and put it in a .env file."
        )
    return OpenAI(base_url=BASE_URL, api_key=key)


def resolve_model():
    """Confirm the model id exists on the endpoint; suggest close matches if not."""
    client = _client()
    ids = [m.id for m in client.models.list().data]
    if MODEL in ids:
        return MODEL
    matches = [i for i in ids if "glm" in i.lower()]
    if matches:
        return matches[0]
    raise LLMError(f"Model '{MODEL}' not found. Available GLM models: none. "
                   f"Sample ids: {ids[:10]}")


def _extract_json(text):
    """Pull the first JSON object out of a response that may include prose/fences."""
    text = re.sub(r"```(?:json)?", "", text)
    start = text.find("{")
    if start == -1:
        raise ValueError("no JSON object found")
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start : i + 1])
    raise ValueError("unbalanced JSON object")


def chat_json(system, user, temperature=0.4, max_tokens=8192):
    """One chat call that must return a JSON object. Retries once on bad JSON."""
    client = _client()
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    last_err = None
    for attempt in range(2):
        resp = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        content = resp.choices[0].message.content or ""
        try:
            return _extract_json(content)
        except (ValueError, json.JSONDecodeError) as e:
            last_err = e
            messages.append({"role": "assistant", "content": content})
            messages.append({
                "role": "user",
                "content": "That was not valid JSON. Respond again with ONLY the "
                           "JSON object, no prose, no code fences.",
            })
    raise LLMError(f"GLM-5.2 did not return valid JSON after retry: {last_err}")
