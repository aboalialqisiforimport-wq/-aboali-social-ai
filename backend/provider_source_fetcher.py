"""
ABOALI SOCIAL AI
Secure Provider Source Fetcher

جلب صفحات المصادر الرسمية عبر اتصال HTTPS
مع تثبيت DNS والتحقق من التحويلات.
"""

from urllib.parse import urlparse, urljoin

import httpx

from provider_secure_transport import SecureAsyncHTTPTransport


class ProviderSourceFetcher:

    MAX_BYTES = 1_000_000
    TIMEOUT = 15.0
    MAX_REDIRECTS = 3

    HEADERS = {
        "User-Agent": "ABOALI-SOCIAL-AI-Source-Research/1.0",
        "Accept": "text/html,text/plain,application/json",
    }

    def _validate_url(self, url):
        try:
            parsed = urlparse(url)

            if parsed.scheme != "https":
                return False, None, "يُسمح بروابط HTTPS فقط."

            if not parsed.hostname:
                return False, None, "اسم النطاق غير صالح."

            if parsed.username or parsed.password:
                return False, None, "بيانات الدخول داخل الرابط ممنوعة."

            if parsed.port not in (None, 443):
                return False, None, "المنفذ غير مسموح."

            host = parsed.hostname.lower().rstrip(".")

            if host in ("localhost", "localhost.localdomain"):
                return False, None, "النطاق المحلي ممنوع."

            return True, host, "الرابط صالح مبدئيًا."

        except (ValueError, TypeError):
            return False, None, "صيغة الرابط غير صالحة."

    async def fetch(self, url):
        current_url = url
        transport = SecureAsyncHTTPTransport()

        try:
            async with httpx.AsyncClient(
                transport=transport,
                timeout=httpx.Timeout(self.TIMEOUT),
                follow_redirects=False,
                trust_env=False,
                limits=httpx.Limits(
                    max_connections=5,
                    max_keepalive_connections=2,
                ),
                headers=self.HEADERS,
            ) as client:

                for redirect_number in range(self.MAX_REDIRECTS + 1):
                    valid, host, message = self._validate_url(current_url)

                    if not valid:
                        return {"success": False, "error": message}

                    pinned, pin_message = await transport.pin_host(host, 443)

                    if not pinned:
                        return {"success": False, "error": pin_message}

                    async with client.stream("GET", current_url) as response:

                        if response.status_code in (301, 302, 303, 307, 308):
                            location = response.headers.get("location")

                            if not location:
                                return {
                                    "success": False,
                                    "error": "تحويل دون عنوان.",
                                }

                            if redirect_number >= self.MAX_REDIRECTS:
                                return {
                                    "success": False,
                                    "error": "تجاوز الحد الأقصى للتحويلات.",
                                }

                            current_url = urljoin(current_url, location)
                            continue

                        if response.status_code != 200:
                            return {
                                "success": False,
                                "status_code": response.status_code,
                                "error": "المصدر لم يُرجع استجابة ناجحة.",
                            }

                        content_type = response.headers.get(
                            "content-type", ""
                        ).lower()

                        allowed_types = (
                            "text/html",
                            "text/plain",
                            "application/json",
                        )

                        if not any(x in content_type for x in allowed_types):
                            return {
                                "success": False,
                                "error": "نوع محتوى غير مسموح.",
                            }

                        content = bytearray()

                        async for chunk in response.aiter_bytes():
                            content.extend(chunk)

                            if len(content) > self.MAX_BYTES:
                                return {
                                    "success": False,
                                    "error": "حجم الصفحة يتجاوز الحد المسموح.",
                                }

                        encoding = response.encoding or "utf-8"

                        return {
                            "success": True,
                            "url": current_url,
                            "status_code": response.status_code,
                            "content_type": content_type,
                            "content": bytes(content).decode(
                                encoding, errors="replace"
                            ),
                            "bytes": len(content),
                            "verified": False,
                            "approved": False,
                        }

            return {
                "success": False,
                "error": "تعذر إكمال جلب المصدر.",
            }

        except (httpx.HTTPError, OSError, ValueError):
            return {
                "success": False,
                "error": "تعذر الاتصال بالمصدر بصورة آمنة.",
            }


provider_source_fetcher = ProviderSourceFetcher()
