import asyncio
import random
import time
from typing import Dict, List, Optional
from urllib.parse import urlencode

import httpx
from bs4 import BeautifulSoup

from config import settings
from dispatcher import ProxyDispatcher
from fingerprint import get_full_headers


class BingSearchResult:
    def __init__(
        self,
        title: str,
        url: str,
        snippet: str,
        position: int,
    ):
        self.title = title
        self.url = url
        self.snippet = snippet
        self.position = position

    def to_dict(self) -> Dict:
        return {
            "title": self.title,
            "url": self.url,
            "snippet": self.snippet,
            "position": self.position,
        }


class BingScraper:
    def __init__(self, dispatcher: ProxyDispatcher):
        self.dispatcher = dispatcher

    async def _get_client(self, proxy: Optional[str] = None) -> httpx.AsyncClient:
        client_kwargs = {
            "timeout": httpx.Timeout(settings.request_timeout),
            "follow_redirects": True,
            "http2": False,
        }
        if proxy:
            client_kwargs["proxies"] = proxy
        return httpx.AsyncClient(**client_kwargs)

    async def search(
        self,
        query: str,
        num_results: int = 10,
        page: int = 1,
        persona: str = "microsoft",
        market: str = None,
        safe_search: str = None,
    ) -> Dict:
        market = market or settings.bing_market
        safe_search = safe_search or settings.bing_safe_search
        first = (page - 1) * num_results + 1

        params = {
            "q": query,
            "count": num_results,
            "first": first,
            "mkt": market,
            "safeSearch": safe_search,
            "setlang": market.split("-")[0] if market else "zh",
        }

        url = f"{settings.bing_base_url}?{urlencode(params)}"
        last_error = None

        for attempt in range(settings.max_retries):
            proxy = self.dispatcher.get_proxy()
            headers = get_full_headers(
                persona=persona,
                custom_referer="https://www.bing.com/",
            )
            headers["Accept-Encoding"] = "gzip, deflate"

            try:
                async with await self._get_client(proxy) as client:
                    await asyncio.sleep(random.uniform(0.3, 1.2))
                    response = await client.get(url, headers=headers)

                    if response.status_code == 200:
                        if proxy:
                            self.dispatcher.mark_success(proxy)
                        results = self._parse_html(response.text, first)
                        return {
                            "query": query,
                            "page": page,
                            "num_results": len(results),
                            "results": [r.to_dict() for r in results],
                            "proxy_used": proxy,
                            "persona": persona,
                            "timestamp": int(time.time()),
                        }
                    elif response.status_code == 429:
                        if proxy:
                            self.dispatcher.mark_failure(proxy)
                        wait = (attempt + 1) * 2
                        await asyncio.sleep(wait)
                    else:
                        if proxy:
                            self.dispatcher.mark_failure(proxy)
                        last_error = f"HTTP {response.status_code}"

            except (httpx.TimeoutException, httpx.ConnectError) as e:
                if proxy:
                    self.dispatcher.mark_failure(proxy)
                last_error = str(e)
                await asyncio.sleep(settings.retry_delay * (attempt + 1))

        return {
            "query": query,
            "page": page,
            "num_results": 0,
            "results": [],
            "error": last_error or "Max retries exceeded",
            "timestamp": int(time.time()),
        }

    def _parse_html(self, html: str, start_position: int = 1) -> List[BingSearchResult]:
        soup = BeautifulSoup(html, "lxml")
        results = []

        main_results = soup.select("li.b_algo")
        if not main_results:
            main_results = soup.select("#b_results > li.b_algo")

        for idx, item in enumerate(main_results):
            title_el = item.select_one("h2 a")
            if not title_el:
                continue

            title = title_el.get_text(strip=True)
            url = title_el.get("href", "")

            snippet_el = item.select_one(".b_caption p")
            if not snippet_el:
                snippet_el = item.select_one("p")
            snippet = snippet_el.get_text(strip=True) if snippet_el else ""

            position = start_position + idx
            results.append(BingSearchResult(
                title=title,
                url=url,
                snippet=snippet,
                position=position,
            ))

        return results
