from pydantic_settings import BaseSettings
from typing import List, Optional


class Settings(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8321
    debug: bool = False

    proxy_list: List[str] = []
    dispatch_strategy: str = "round_robin"

    request_timeout: int = 15
    max_retries: int = 3
    retry_delay: float = 1.0

    bing_base_url: str = "https://www.bing.com/search"
    bing_market: str = "zh-CN"
    bing_safe_search: str = "Off"

    api_key: Optional[str] = None
    rate_limit_per_minute: int = 60

    model_config = {"env_file": ".env", "env_prefix": "SEARCH_API_"}


settings = Settings()
