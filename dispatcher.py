import random
import itertools
from typing import List, Optional
from config import Settings


class ProxyDispatcher:
    def __init__(self, settings: Settings):
        self.proxies: List[str] = settings.proxy_list
        self.strategy = settings.dispatch_strategy
        self._round_robin_cycle = itertools.cycle(self.proxies) if self.proxies else None
        self._weights = [random.randint(1, 10) for _ in self.proxies]

    def get_proxy(self) -> Optional[str]:
        if not self.proxies:
            return None
        if self.strategy == "round_robin":
            return self._dispatch_round_robin()
        elif self.strategy == "random":
            return self._dispatch_random()
        elif self.strategy == "weighted":
            return self._dispatch_weighted()
        return self._dispatch_round_robin()

    def _dispatch_round_robin(self) -> str:
        return next(self._round_robin_cycle)

    def _dispatch_random(self) -> str:
        return random.choice(self.proxies)

    def _dispatch_weighted(self) -> str:
        return random.choices(self.proxies, weights=self._weights, k=1)[0]

    def mark_failure(self, proxy: str):
        if proxy in self.proxies:
            idx = self.proxies.index(proxy)
            self._weights[idx] = max(1, self._weights[idx] - 1)

    def mark_success(self, proxy: str):
        if proxy in self.proxies:
            idx = self.proxies.index(proxy)
            self._weights[idx] = min(10, self._weights[idx] + 1)

    def reload(self, proxy_list: List[str]):
        self.proxies = proxy_list
        self._round_robin_cycle = itertools.cycle(self.proxies) if self.proxies else None
        self._weights = [random.randint(1, 10) for _ in self.proxies]
