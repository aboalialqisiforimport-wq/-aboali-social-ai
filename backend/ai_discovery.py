"""
ABOALI SOCIAL AI
AI Discovery Engine - Initial Version

Discovers public AI model catalogs.
Discovery does not automatically execute or trust third-party code.
"""

from datetime import datetime, timezone
import httpx


OPENROUTER_URL = "https://openrouter.ai/api/v1/models"

HUGGINGFACE_URL = (
    "https://huggingface.co/api/models"
    "?pipeline_tag=text-generation"
    "&sort=downloads&direction=-1&limit=30"
)


async def fetch_json(client, url):
    try:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()
    except Exception as error:
        return {"error": str(error)}


async def discover_openrouter(client):
    result = await fetch_json(client, OPENROUTER_URL)

    if "error" in result:
        return []

    discovered = []

    for model in result.get("data", []):
        model_id = model.get("id", "")
        pricing = model.get("pricing", {})

        is_free = (
            model_id.endswith(":free")
            or (
                pricing.get("prompt") == "0"
                and pricing.get("completion") == "0"
            )
        )

        if is_free:
            discovered.append({
                "name": model.get("name", model_id),
                "model_id": model_id,
                "provider": "OpenRouter",
                "category": "language",
                "access": "free",
                "api_available": True,
                "verified": False,
            })

    return discovered


async def discover_huggingface(client):
    result = await fetch_json(client, HUGGINGFACE_URL)

    if not isinstance(result, list):
        return []

    discovered = []

    for model in result:
        discovered.append({
            "name": model.get("id", "Unknown"),
            "model_id": model.get("id", ""),
            "provider": "Hugging Face",
            "category": "language",
            "access": "open_weights",
            "api_available": "not_verified",
            "verified": False,
            "downloads": model.get("downloads", 0),
        })

    return discovered


async def discover_all():
    async with httpx.AsyncClient(
        timeout=20.0,
        follow_redirects=True,
        headers={"User-Agent": "ABOALI-SOCIAL-AI/1.0"}
    ) as client:

        openrouter = await discover_openrouter(client)
        huggingface = await discover_huggingface(client)

    return {
        "project": "ABOALI SOCIAL AI",
        "checked_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "total_discovered": len(openrouter) + len(huggingface),
        "free_api_models": openrouter,
        "open_weight_models": huggingface,
}
  
