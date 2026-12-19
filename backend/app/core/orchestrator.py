from app.agents.content_agent import content_agent
from typing import Any, Dict, List
from datetime import datetime, timezone


class AIOrchestrator:
    """
    المدير الذكي المركزي لمنصة ABOALI SOCIAL AI.
    يستقبل الطلبات ويحدد الوكلاء المناسبين لتنفيذها.
    """

    def __init__(self):
        self.name = "ABOALI SOCIAL AI"
        self.version = "2.0.0"
        self.agents: Dict[str, Any] = {}
        self.require_approval = True

    def register_agent(self, name: str, agent: Any) -> None:
        """تسجيل وكيل جديد في النظام."""
        if not name or agent is None:
            raise ValueError("اسم الوكيل ووظيفته مطلوبان")

        self.agents[name] = agent

    def list_agents(self) -> List[str]:
        """عرض الوكلاء المسجلين."""
        return list(self.agents.keys())

    def analyze_request(self, message: str) -> Dict[str, Any]:
        """تحليل أولي للطلب وتحديد نوع المهمة."""
        message = message.strip()

        if not message:
            raise ValueError("الطلب فارغ")

        text = message.lower()

        categories = {
            "research": ["ابحث", "بحث", "معلومات", "مصادر"],
            "content": ["اكتب", "منشور", "مقال", "إعلان", "محتوى"],
            "translation": ["ترجم", "ترجمة"],
            "analytics": ["حلل", "تحليل", "إحصائيات"],
            "images": ["صورة", "تصميم", "صور"],
            "video": ["فيديو", "مونتاج", "مقطع"],
        }

        detected = [
            category
            for category, keywords in categories.items()
            if any(keyword in text for keyword in keywords)
        ]

        return {
            "message": message,
            "categories": detected or ["general"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "approval_required": self.require_approval,
        }

    async def process_request(self, message: str) -> Dict[str, Any]:
        """استقبال الطلب وتجهيزه للتوجيه إلى الوكلاء."""
        analysis = self.analyze_request(message)

        return {
            "success": True,
            "assistant": self.name,
            "analysis": analysis,
            "available_agents": self.list_agents(),
            "status": "analyzed",
            "reply": "تم تحليل طلبك وتجهيزه للمرحلة التالية.",
        }


orchestrator = AIOrchestrator()
