import asyncio
from typing import Any, Dict, List

import httpx


CROSSREF_URL = "https://api.crossref.org/works"
EUROPE_PMC_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"


class ResearchSearchEngine:
    """محرك بحث علمي يجمع النتائج من مصادر مفتوحة."""

    def __init__(self):
        self.name = "ABOALI Research Search"
        self.timeout = 20
        self.europe_timeout = 45
        self.europe_retries = 2

    @staticmethod
    def _crossref_date(item):
        for field in ("published-print", "published-online", "created"):
            date = item.get(field, {}).get("date-parts")
            if date and date[0]:
                return "-".join(str(x) for x in date[0])
        return None

    @staticmethod
    def _normalize_crossref(item):
        title = (item.get("title") or [""])[0]

        authors = [
            name
            for author in item.get("author", [])
            if (name := " ".join(
                part for part in (
                    author.get("given"),
                    author.get("family")
                ) if part
            ).strip())
        ]

        return {
            "source": "Crossref",
            "title": title,
            "authors": authors,
            "published": ResearchSearchEngine._crossref_date(item),
            "doi": item.get("DOI"),
            "url": item.get("URL"),
            "abstract": item.get("abstract"),
            "type": item.get("type"),
        }

    @staticmethod
    def _normalize_europe(item):
        doi = item.get("doi")

        return {
            "source": "Europe PMC",
            "title": item.get("title"),
            "authors": item.get("authorString"),
            "published": item.get("firstPublicationDate"),
            "doi": doi,
            "url": f"https://doi.org/{doi}" if doi else None,
            "abstract": item.get("abstractText"),
            "type": item.get("pubType"),
            "pmid": item.get("pmid"),
            "pmcid": item.get("pmcid"),
        }

    async def _search_crossref(self, client, query, limit):
        try:
            response = await client.get(
                CROSSREF_URL,
                params={
                    "query.bibliographic": query,
                    "rows": limit,
                },
            )
            response.raise_for_status()

            items = response.json().get(
                "message", {}
            ).get("items", [])

            return {
                "success": True,
                "results": [
                    self._normalize_crossref(item)
                    for item in items
                ],
            }

        except (httpx.HTTPError, ValueError) as error:
            return {
                "success": False,
                "results": [],
                "error": type(error).__name__,
            }

    async def _search_europe(self, query, limit):
        last_error = "UnknownError"

        timeout = httpx.Timeout(
            self.europe_timeout,
            connect=15,
        )

        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=False,
            trust_env=False,
            headers={
                "User-Agent": "ABOALI-SOCIAL-AI/1.0"
            },
        ) as client:

            for attempt in range(self.europe_retries):
                try:
                    response = await client.get(
                        EUROPE_PMC_URL,
                        params={
                            "query": query,
                            "format": "json",
                            "pageSize": limit,
                        },
                    )
                    response.raise_for_status()

                    items = response.json().get(
                        "resultList", {}
                    ).get("result", [])

                    return {
                        "success": True,
                        "results": [
                            self._normalize_europe(item)
                            for item in items
                        ],
                    }

                except httpx.HTTPStatusError as error:
                    status = error.response.status_code
                    last_error = f"HTTPStatusError:{status}"

                    if status not in (429, 500, 502, 503, 504):
                        break

                except (httpx.TimeoutException, httpx.NetworkError) as error:
                    last_error = type(error).__name__

                except (httpx.HTTPError, ValueError) as error:
                    last_error = type(error).__name__
                    break

                if attempt + 1 < self.europe_retries:
                    await asyncio.sleep(2)

        return {
            "success": False,
            "results": [],
            "error": last_error,
        }

    async def search(self, query: str, limit: int = 10):
        if not isinstance(query, str):
            return {
                "success": False,
                "error": "عبارة البحث غير صالحة.",
                "results": [],
            }

        query = query.strip()

        if not query:
            return {
                "success": False,
                "error": "عبارة البحث مطلوبة.",
                "results": [],
            }

        if len(query) > 500:
            return {
                "success": False,
                "error": "عبارة البحث طويلة جدًا.",
                "results": [],
            }

        try:
            limit = max(1, min(int(limit), 20))
        except (TypeError, ValueError):
            limit = 10

        async with httpx.AsyncClient(
            timeout=self.timeout,
            follow_redirects=False,
            trust_env=False,
            headers={
                "User-Agent": "ABOALI-SOCIAL-AI/1.0"
            },
        ) as client:
            crossref, europe = await asyncio.gather(
                self._search_crossref(client, query, limit),
                self._search_europe(query, limit),
            )

        results = crossref["results"] + europe["results"]

        source_errors = {}
        if crossref.get("error"):
            source_errors["Crossref"] = crossref["error"]
        if europe.get("error"):
            source_errors["Europe PMC"] = europe["error"]

        return {
            "success": bool(results),
            "query": query,
            "total_results": len(results),
            "sources": {
                "Crossref": crossref["success"],
                "Europe PMC": europe["success"],
            },
            "source_errors": source_errors,
            "results": results,
        }


research_search = ResearchSearchEngine()
