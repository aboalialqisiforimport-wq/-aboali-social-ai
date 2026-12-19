
from typing import Dict, Any, Optional
from datetime import datetime, timezone
import asyncio


class ProviderManager:
    """المدير المركزي لمزودي الخدمات الذكية."""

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

        self.providers[name] = {
            "name": name,
            "category": category,
            "endpoint": endpoint,
            "cost": cost,
            "requires_api_key": requires_api_key,
            "available": False,
            "verified": False,
            "latency": None,
            "quality": 0.0,
            "failures": 0,
            "last_checked": None,
        }

        return {
            "success": True,
            "message": "تم تسجيل المزود.",
            "provider": name,
        }

    async def update_provider(
        self,
        name: str,
        available: bool,
        latency: Optional[float] = None,
        quality: float = 0.0,
        verified: bool = False,
    ) -> Dict[str, Any]:

        async with self.lock:
            provider = self.providers.get(name)

            if provider is None:
                return {
                    "success": False,
                    "error": "المزود غير مسجل."
                }

            provider["available"] = available
            provider["latency"] = latency
            provider["quality"] = max(0.0, min(quality, 100.0))
            provider["verified"] = verified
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
                "available": available,
            }

    def score_provider(self, provider: Dict[str, Any]) -> float:
        """حساب تقييم المزود."""

        if not provider["available"]:
            return -1.0

        if not provider["verified"]:
            return -1.0

        latency = provider["latency"]

        if latency is None or latency < 0:
            return -1.0

        speed_score = max(0.0, 100.0 - latency)

        quality_score = provider["quality"]

        cost_score = 100.0 if provider["cost"] == 0 else (
            100.0 / (1.0 + provider["cost"])
        )

        return (
            quality_score * 0.50
            + speed_score * 0.30
            + cost_score * 0.20
        )

    def select_provider(self, category: str) -> Dict[str, Any]:
        """اختيار أفضل مزود متاح للمهمة."""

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
            return {
                "success": False,
                "error": "لا يوجد مزود موثوق ومتاح لهذه المهمة."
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
        """عرض حالة جميع المزودين."""

        return {
            "total_providers": len(self.providers),
            "active_providers": self.active_providers.copy(),
            "providers": self.providers.copy(),
            "switch_history": self.history[-20:],
        }


provider_manager = ProviderManager()

