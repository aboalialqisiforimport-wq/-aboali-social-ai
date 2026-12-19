from typing import Dict, Any, Optional
from datetime import datetime, timezone
import asyncio
import math


class ProviderManager:
    """إدارة مزودي الخدمات المجانية فقط."""

    def __init__(self):
        self.providers: Dict[str, Dict[str, Any]] = {}
        self.active_providers: Dict[str, str] = {}
        self.history = []
        self.lock = asyncio.Lock()

    def register_provider(
        self,
        name: str,
        category: str,
        endpoint: str = "",
        cost: float = 0.0,
        requires_api_key: bool = True,
    ) -> Dict[str, Any]:

        if not name or not category:
            return {
                "success": False,
                "error": "اسم المزود وتصنيفه مطلوبان."
            }

        if (
            isinstance(cost, bool)
            or not isinstance(cost, (int, float))
            or not math.isfinite(cost)
            or cost < 0
        ):
            return {
                "success": False,
                "error": "قيمة التكلفة غير صالحة."
            }

        if cost != 0:
            return {
                "success": False,
                "error": "مرفوض: المنصة تقبل الخدمات المجانية فقط."
            }

        self.providers[name] = {
            "name": name,
            "category": category,
            "endpoint": endpoint,
            "cost": 0.0,
            "available": False,
            "free_verified": False,
            "verified": False,
            "latency": None,
            "quality": 0.0,
            "failures": 0,
            "last_checked": None,
            "requires_api_key": requires_api_key,
        }

        return {
            "success": True,
            "provider": name,
            "message": "تم تسجيل المزود بانتظار التحقق من مجانيته."
        }

    async def update_provider(
        self,
        name: str,
        available: bool,
        latency: Optional[float] = None,
        quality: float = 0.0,
        verified: bool = False,
        free_verified: bool = False,
    ) -> Dict[str, Any]:

        if verified or free_verified:
            return {
                "success": False,
                "error": "مرفوض: لا يمكن اعتماد المزود مباشرة. يلزم مسار مراجعة موثوق."
            }

        async with self.lock:
            provider = self.providers.get(name)

            if provider is None:
                return {
                    "success": False,
                    "error": "المزود غير مسجل."
                }

            if (
                isinstance(quality, bool)
                or not isinstance(quality, (int, float))
                or not math.isfinite(quality)
            ):
                return {
                    "success": False,
                    "error": "قيمة الجودة غير صالحة."
                }

            if latency is not None and (
                isinstance(latency, bool)
                or not isinstance(latency, (int, float))
                or not math.isfinite(latency)
                or latency < 0
            ):
                return {
                    "success": False,
                    "error": "زمن الاستجابة غير صالح."
                }

            provider["available"] = bool(available)
            provider["verified"] = bool(verified)
            provider["free_verified"] = bool(free_verified)
            provider["latency"] = latency
            provider["quality"] = max(
                0.0, min(float(quality), 100.0)
            )
            provider["last_checked"] = datetime.now(
                timezone.utc
            ).isoformat()

            if not available:
                provider["failures"] += 1
            else:
                provider["failures"] = 0

            return {
                "success": True,
                "provider": name,
                "available": provider["available"],
                "free_verified": provider["free_verified"],
            }

    def score_provider(self, provider: Dict[str, Any]) -> float:
        """تقييم الخدمات المجانية الموثوقة فقط."""

        if provider["cost"] != 0:
            return -1.0

        if not provider["free_verified"]:
            return -1.0

        if not provider["available"] or not provider["verified"]:
            return -1.0

        latency = provider["latency"]

        if latency is None or latency < 0:
            return -1.0

        speed_score = 100.0 / (1.0 + latency)
        quality_score = provider["quality"]

        return (
            quality_score * 0.60
            + speed_score * 0.40
        )

    def select_provider(self, category: str) -> Dict[str, Any]:
        """اختيار أفضل مزود مجاني موثوق."""

        candidates = [
            provider
            for provider in self.providers.values()
            if provider["category"] == category
        ]

        ranked = sorted(
            candidates,
            key=self.score_provider,
            reverse=True
        )

        if not ranked or self.score_provider(ranked[0]) < 0:
            self.active_providers.pop(category, None)
            return {
                "success": False,
                "error": "لا يوجد مزود مجاني موثوق ومتاح لهذه المهمة."
            }

        selected = ranked[0]
        previous = self.active_providers.get(category)

        self.active_providers[category] = selected["name"]

        if previous != selected["name"]:
            self.history.append({
                "category": category,
                "previous": previous,
                "selected": selected["name"],
                "changed_at": datetime.now(
                    timezone.utc
                ).isoformat(),
            })

        return {
            "success": True,
            "provider": selected["name"],
            "score": round(self.score_provider(selected), 2),
            "switched": previous != selected["name"],
        }

    def get_status(self) -> Dict[str, Any]:
        return {
            "free_only": True,
            "total_providers": len(self.providers),
            "active_providers": self.active_providers.copy(),
            "providers": self.providers.copy(),
            "switch_history": self.history[-20:],
        }


provider_manager = ProviderManager()
