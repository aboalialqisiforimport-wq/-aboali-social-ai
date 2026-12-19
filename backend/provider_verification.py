"""
ABOALI SOCIAL AI
Provider Verification Gate

بوابة اعتماد مغلقة افتراضيًا.
لا تعتمد الخدمات بناءً على علامات يرسلها المستدعي.
"""

from datetime import datetime, timezone
from urllib.parse import urlparse


class ProviderVerification:

    def __init__(self):
        self.reviews = {}

    def review_evidence(self, provider_name, evidence):
        if not isinstance(evidence, dict):
            return {
                "approved": False,
                "error": "بيانات الأدلة غير صالحة."
            }

        required_urls = (
            "official_pricing_url",
            "official_terms_url",
            "official_api_docs_url",
        )

        missing = []

        for field in required_urls:
            value = evidence.get(field)

            if not isinstance(value, str):
                missing.append(field)
                continue

            parsed = urlparse(value)

            if parsed.scheme != "https" or not parsed.netloc:
                missing.append(field)

        required_facts = (
            "permanent_free",
            "no_payment_method_required",
            "no_paid_credit_required",
            "usage_limits_documented",
            "api_access_documented",
            "terms_reviewed",
        )

        for field in required_facts:
            if evidence.get(field) is not True:
                missing.append(field)

        if missing:
            return {
                "approved": False,
                "status": "pending_review",
                "provider": provider_name,
                "missing_evidence": missing,
                "message": "الأدلة غير مكتملة. التفعيل ممنوع."
            }

        record = {
            "provider": provider_name,
            "status": "evidence_submitted",
            "approved": False,
            "reviewed_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "evidence": evidence.copy(),
        }

        self.reviews[provider_name] = record

        return {
            "approved": False,
            "status": "awaiting_manual_review",
            "provider": provider_name,
            "message": "اكتملت البيانات المقدمة، لكن الاعتماد النهائي يحتاج مراجعة مستقلة."
        }


provider_verification = ProviderVerification()
