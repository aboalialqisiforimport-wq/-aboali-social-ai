"""
ABOALI SOCIAL AI
Provider Health Checker

يفحص الوصول والبيانات الوصفية فقط.
لا ينفذ طلبات توليد ولا يستهلك أرصدة.
ولا يعتبر وجود النموذج أو الترخيص إثباتًا للمجانية الفعلية.
"""

from datetime import datetime, timezone
import httpx


OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/models"
HUGGINGFACE_API_URL = "https://huggingface.co/api/models"

TIMEOUT = 15.0


class ProviderHealthChecker:

    def __init__(self):
        self.timeout = TIMEOUT

    async def check_openrouter(self, model_id=None):
        result = {
            "provider": "OpenRouter",
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "source_reachable": False,
            "model_listed": False,
            "catalog_price_zero": False,
            "api_inference_tested": False,
            "free_verified": False,
            "verified": False,
            "ready_to_use": False,
        }

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                follow_redirects=True,
            ) as client:
                response = await client.get(OPENROUTER_MODELS_URL)
                response.raise_for_status()
                data = response.json()

            result["source_reachable"] = True

            if not model_id:
                result["model_listed"] = True
                return result

            for model in data.get("data", []):
                if model.get("id") == model_id:
                    pricing = model.get("pricing", {})
                    result["model_listed"] = True
                    result["model_name"] = model.get("name")
                    result["context_length"] = model.get("context_length")

                    try:
                        result["catalog_price_zero"] = (
                            float(pricing.get("prompt")) == 0
                            and float(pricing.get("completion")) == 0
                        )
                    except (TypeError, ValueError):
                        pass
                    break

        except Exception as error:
            result["error"] = type(error).__name__

        return result

    async def check_huggingface(self, model_id):
        result = {
            "provider": "Hugging Face",
            "model_id": model_id,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "source_reachable": False,
            "model_listed": False,
            "api_inference_tested": False,
            "free_verified": False,
            "verified": False,
            "ready_to_use": False,
        }

        if not model_id or "/" not in model_id:
            result["error"] = "invalid_model_id"
            return result

        url = f"{HUGGINGFACE_API_URL}/{model_id}"

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                follow_redirects=True,
            ) as client:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()

            result["source_reachable"] = True
            result["model_listed"] = True
            result["model_name"] = data.get("modelId", model_id)
            result["author"] = data.get("author")
            result["pipeline_tag"] = data.get("pipeline_tag")
            result["private"] = data.get("private")
            result["gated"] = data.get("gated")
            result["downloads"] = data.get("downloads", 0)
            result["likes"] = data.get("likes", 0)
            result["license"] = data.get("cardData", {}).get("license")
            result["model_url"] = f"https://huggingface.co/{model_id}"
            result["license_url"] = (
                f"https://huggingface.co/{model_id}/blob/main/LICENSE"
            )

        except Exception as error:
            result["error"] = type(error).__name__

        return result
