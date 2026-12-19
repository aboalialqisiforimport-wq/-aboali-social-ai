"""
ABOALI SOCIAL AI
Provider Integration Layer

يربط مدقق الخدمات بمدير المزودين المجاني.
لا يعتمد على سعر الكتالوج وحده.
ولا يفعّل أي مزود دون استيفاء شروط التحقق.
"""

import math

from app.providers.manager_free import provider_manager


class ProviderIntegration:

    def __init__(self, manager=None):
        self.manager = manager or provider_manager

    async def register_from_health(
        self,
        name,
        category,
        health_result,
        endpoint="",
        requires_api_key=True,
    ):
        if not isinstance(health_result, dict):
            return {
                "success": False,
                "error": "بيانات الفحص غير صالحة."
            }

        registration = self.manager.register_provider(
            name=name,
            category=category,
            endpoint=endpoint,
            cost=0.0,
            requires_api_key=requires_api_key,
        )

        if not registration["success"]:
            return registration

        required_checks = {
            "source_reachable": True,
            "model_listed": True,
            "api_inference_tested": True,
            "free_usage_verified": True,
            "usage_limits_checked": True,
            "verified": True,
        }

        missing_checks = [
            key
            for key, expected in required_checks.items()
            if health_result.get(key) is not expected
        ]

        terms_url = health_result.get("terms_url")
        evidence_source = health_result.get("evidence_source")
        latency = health_result.get("latency")
        quality = health_result.get("quality")

        if not isinstance(terms_url, str) or not terms_url.startswith("https://"):
            missing_checks.append("terms_url")

        if not isinstance(evidence_source, str) or not evidence_source.startswith("https://"):
            missing_checks.append("evidence_source")

        if (
            isinstance(latency, bool)
            or not isinstance(latency, (int, float))
            or not math.isfinite(latency)
            or latency < 0
        ):
            missing_checks.append("latency")

        if (
            isinstance(quality, bool)
            or not isinstance(quality, (int, float))
            or not math.isfinite(quality)
            or not 0 <= quality <= 100
        ):
            missing_checks.append("quality")

        if missing_checks:
            return {
                "success": True,
                "registered": True,
                "activated": False,
                "provider": name,
                "status": "pending_verification",
                "missing_checks": sorted(set(missing_checks)),
                "message": "تم التسجيل دون تفعيل. لا تتوفر أدلة كافية لاعتماد الخدمة."
            }

        update = await self.manager.update_provider(
            name=name,
            available=True,
            latency=float(latency),
            quality=float(quality),
            verified=True,
            free_verified=True,
        )

        return {
            "success": update["success"],
            "registered": True,
            "activated": update["success"],
            "provider": name,
            "status": "verified" if update["success"] else "pending_verification",
            "message": "تم اجتياز بوابة التحقق." if update["success"]
            else update.get("error", "تعذر التفعيل.")
        }


provider_integration = ProviderIntegration()
