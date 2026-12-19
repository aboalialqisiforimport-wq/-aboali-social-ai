"""
ABOALI SOCIAL AI
Free AI Provider Discovery Engine

يكتشف كتالوجات الخدمات والنماذج.
لا يعتبر الخدمة مجانية للاستخدام الفعلي إلا بعد التحقق.
لا ينفذ أي كود خارجي ولا ينشئ اشتراكات.
"""

from datetime import datetime, timezone
import asyncio
import httpx


OPENROUTER_URL = "https://openrouter.ai/api/v1/models"

HUGGINGFACE_URL = (
    "https://huggingface.co/api/models"
    "?pipeline_tag=text-generation"
    "&sort=downloads&direction=-1&limit=30"
)

TIMEOUT = 20.0
USER_AGENT = "ABOALI-SOCIAL-AI/1.0"


async def fetch_json(client, url):
    try:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()
    except Exception as error:
        return {
            "error": type(error).__name__,
            "details": str(error)[:300],
        }


def is_zero_price(value):
    try:
        return float(value) == 0.0
    except (TypeError, ValueError):
        return False


async def discover_openrouter(client):
    result = await fetch_json(client, OPENROUTER_URL)

    if not isinstance(result, dict):
        return []

    if "error" in result:
        return []

    discovered = []

    for model in result.get("data", []):
        if not isinstance(model, dict):
            continue

        model_id = model.get("id", "")
        pricing = model.get("pricing", {})

        if not isinstance(pricing, dict):
            continue

        prompt_free = is_zero_price(pricing.get("prompt"))
        completion_free = is_zero_price(
            pricing.get("completion")
        )

        is_free = (
            model_id.endswith(":free")
            or (prompt_free and completion_free)
        )

        if not is_free:
            continue

        discovered.append({
            "name": model.get("name", model_id),
            "model_id": model_id,
            "provider": "OpenRouter",
            "category": "language",
            "access": "catalog_free",
            "catalog_price_zero": True,
            "api_available": "not_tested",
            "free_verified": False,
            "verified": False,
            "requires_account_or_key": True,
            "usage_limits_checked": False,
        })

    return discovered


async def discover_huggingface(client):
    result = await fetch_json(client, HUGGINGFACE_URL)

    if not isinstance(result, list):
        return []

    discovered = []

    for model in result:
        if not isinstance(model, dict):
            continue

        model_id = model.get("id", "")

        discovered.append({
            "name": model_id,
            "model_id": model_id,
            "provider": "Hugging Face",
            "category": "language",
            "access": "open_weights",
            "api_available": "not_verified",
            "free_verified": False,
            "verified": False,
            "requires_hosting_or_execution": True,
            "downloads": model.get("downloads", 0),
        })

    return discovered


async def discover_all():
    async with httpx.AsyncClient(
        timeout=TIMEOUT,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    ) as client:

        openrouter, huggingface = await asyncio.gather(
            discover_openrouter(client),
            discover_huggingface(client),
        )

    return {
        "project": "ABOALI SOCIAL AI",
        "checked_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "policy": {
            "free_only": True,
            "paid_services_allowed": False,
            "automatic_subscriptions": False,
            "catalog_listing_is_not_usage_verification": True,
        },
        "total_discovered": len(openrouter) + len(huggingface),
        "free_catalog_models": openrouter,
        "open_weight_models": huggingface,
        "ready_to_use": [],
        "verification_required": len(openrouter) + len(huggingface),
    }
