import json
import re

import httpx
from fastapi import HTTPException

from app.config import get_settings


async def generate_json(system_prompt: str, user_prompt: str) -> dict:
    settings = get_settings()
    if not settings.ai_api_key or settings.ai_provider.lower() == "disabled":
        raise HTTPException(status_code=503, detail="AI is not configured. Set AI_PROVIDER, AI_API_KEY and AI_MODEL in the API environment.")
    base = settings.ai_base_url.rstrip("/")
    if not base.endswith("/v1"):
        base += "/v1"
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                f"{base}/chat/completions",
                headers={"Authorization": f"Bearer {settings.ai_api_key}"},
                json={
                    "model": settings.ai_model,
                    "temperature": 0.2,
                    "response_format": {"type": "json_object"},
                    "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                },
            )
            response.raise_for_status()
            payload = response.json()
            content = payload["choices"][0]["message"]["content"]
            if isinstance(content, list):
                content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
            match = re.search(r"\{.*\}", content, flags=re.S)
            return json.loads(match.group(0) if match else content)
    except HTTPException:
        raise
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="The configured AI provider could not complete this request.") from exc
