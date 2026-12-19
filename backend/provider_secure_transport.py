
"""
ABOALI SOCIAL AI
Secure Provider Transport

يثبت عنوان IP بعد التحقق من DNS،
مع الحفاظ على TLS hostname verification.
"""

import ipaddress
import socket

import anyio
import httpx
import httpcore

from httpcore._backends.anyio import AnyIOBackend, AnyIOStream


class PinnedIPBackend(AnyIOBackend):
    """اتصال TCP بعنوان IP تم التحقق منه مسبقًا."""

    def __init__(self):
        self._pinned = {}

    async def connect_tcp(
        self,
        host,
        port,
        timeout=None,
        local_address=None,
        socket_options=None,
    ):
        key = (host.lower().rstrip("."), port)

        if key not in self._pinned:
            raise OSError("النطاق لم يخضع للتحقق من DNS.")

        addresses = self._pinned[key]

        last_error = None

        for ip in addresses:
            try:
                with anyio.fail_after(timeout):
                    stream = await anyio.connect_tcp(
                        remote_host=ip,
                        remote_port=port,
                        local_host=local_address,
                    )
                    for option in socket_options or ():
                        stream._raw_socket.setsockopt(*option)
                return AnyIOStream(stream)
            except (OSError, TimeoutError) as error:
                last_error = error

        raise OSError(
            "تعذر الاتصال بعنوان IP المثبت."
        ) from last_error

    async def pin_host(self, host, port=443):
        host = host.lower().rstrip(".")

        try:
            literal_ip = ipaddress.ip_address(host)
            addresses = [str(literal_ip)]
        except ValueError:
            try:
                records = await anyio.getaddrinfo(
                    host,
                    port,
                    type=socket.SOCK_STREAM,
                )
            except OSError:
                return False, "تعذر حل اسم النطاق."

            addresses = list({
                str(ipaddress.ip_address(record[4][0]))
                for record in records
            })

        if not addresses:
            return False, "لم يتم العثور على عنوان IP."

        for address in addresses:
            ip = ipaddress.ip_address(address)

            if not ip.is_global:
                return False, "النطاق يشير إلى عنوان IP غير عام."

        self._pinned[(host, port)] = addresses

        return True, "تم التحقق من عناوين IP وتثبيتها."

    def clear_pins(self):
        self._pinned.clear()


class SecureAsyncHTTPTransport(httpx.AsyncHTTPTransport):
    """HTTPX transport يستخدم محرك IP المثبت."""

    def __init__(self, **kwargs):
        super().__init__(
            verify=True,
            trust_env=False,
            **kwargs,
        )

        self.secure_backend = PinnedIPBackend()
        self._pool._network_backend = self.secure_backend

    async def pin_host(self, host, port=443):
        return await self.secure_backend.pin_host(
            host, port
        )

    def clear_pins(self):
        self.secure_backend.clear_pins()

