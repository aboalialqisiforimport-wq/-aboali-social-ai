import os
import httpx
from typing import Dict, Any


OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"


class ContentAgent:
    """وكيل متخصص في إعداد المحتوى لمنصة ABOALI SOCIAL AI."""

    def __init__(self):
        self.name = "content_agent"
        self.description = "وكيل كتابة وصناعة المحتوى"

    async def execute(self, message: str) -> Dict[str, Any]:
        message = message.strip() if isinstance(message, str) else ""

        if not message:
            return {
                "success": False,
                "error": "يرجى إدخال طلب صناعة المحتوى."
            }

        api_key = os.getenv("OPENROUTER_API_KEY")

        if not api_key:
            return {
                "success": False,
                "error": "مفتاح الذكاء الاصطناعي غير مضبوط في الخادم."
            }

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://aboali-social-ai.local",
            "X-Title": "ABOALI SOCIAL AI"
        }

        payload = {
            "model": DEFAULT_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "أنت كاتب محتوى محترف في منصة ABOALI SOCIAL AI. "
                        "أنشئ محتوى عربيًا واضحًا وجذابًا وفق طلب المستخدم. "
                        "راعِ الجمهور المستهدف والمنصة والغرض التسويقي. "
                        "لا تختلق أسعارًا أو معلومات أو عروضًا غير مقدمة. "
                        "أخرج المحتوى النهائي بصورة منظمة وجاهزة للمراجعة."
                    )
                },
                {
                    "role": "user",
                    "content": message
                }
            ],
            "temperature": 0.7,
            "max_tokens": 1200
        }

        try:
            async with httpx.AsyncClient(timeout=90.0) as client:
                response = await client.post(
                    OPENROUTER_CHAT_URL,
                    headers=headers,
                    json=payload
                )

            if response.status_code != 200:
                return {
                    "success": False,
                    "error": "تعذر توليد المحتوى بواسطة محرك الذكاء الاصطناعي.",
                    "provider_status": response.status_code
                }

            data = response.json()
            content = data["choices"][0]["message"]["content"]

            if not isinstance(content, str) or not content.strip():
                raise ValueError("Empty content response")

            return {
                "success": True,
                "agent": self.name,
                "status": "generated_pending_user_review",
                "content": content.strip(),
                "provider": "OpenRouter",
                "model": DEFAULT_MODEL,
                "approval_required": True
            }

        except Exception as error:
            print("Content agent diagnostic:", type(error).__name__)
            return {
                "success": False,
                "error": "حدث خطأ أثناء الاتصال بمحرك صناعة المحتوى."
            }


content_agent = ContentAgent()
