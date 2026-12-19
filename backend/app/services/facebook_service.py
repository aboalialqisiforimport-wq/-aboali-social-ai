import os
import httpx

GRAPH_VERSION = os.getenv("META_GRAPH_VERSION", "v27.0")
GRAPH_BASE_URL = f"https://graph.facebook.com/{GRAPH_VERSION}"


def facebook_is_configured():
    return bool(
        os.getenv("META_APP_ID")
        and os.getenv("META_APP_SECRET")
        and os.getenv("META_REDIRECT_URI")
    )


async def graph_get(endpoint, access_token, params=None):
    if not access_token:
        raise ValueError("Facebook access token is required")

    url = f"{GRAPH_BASE_URL}/{endpoint.lstrip('/')}"

    request_params = dict(params or {})
    request_params["access_token"] = access_token

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url, params=request_params)
        response.raise_for_status()
        return response.json()
