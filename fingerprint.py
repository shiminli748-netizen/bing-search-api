import random
import time
import hashlib
from typing import Dict, List


CHROME_VERSIONS = [
    "120.0.6099.109", "120.0.6099.130", "121.0.6167.85",
    "121.0.6167.139", "122.0.6261.94", "122.0.6261.112",
    "123.0.6312.58", "123.0.6312.105", "124.0.6367.60",
    "124.0.6367.91", "125.0.6422.60", "125.0.6422.112",
    "126.0.6478.55", "126.0.6478.114", "127.0.6533.72",
    "128.0.6613.84", "129.0.6668.70", "130.0.6723.58",
    "131.0.6778.86", "132.0.6834.83",
]

PLATFORMS = [
    "Windows NT 10.0; Win64; x64",
    "Windows NT 10.0; Win64; x64",
    "Macintosh; Intel Mac OS X 10_15_7",
    "Macintosh; Intel Mac OS X 14_0",
    "X11; Linux x86_64",
    "X11; Ubuntu; Linux x86_64",
]

REFERERS = [
    "https://www.bing.com/",
    "https://www.bing.com/?form=QBLH",
    "https://www.bing.com/search?form=QBLH",
    "https://www.google.com/",
    "https://www.baidu.com/",
    "https://www.bing.com/search?q=news",
]

ACCEPT_LANGUAGES = [
    "zh-CN,zh;q=0.9,en;q=0.8",
    "zh-CN,zh;q=0.9",
    "en-US,en;q=0.9",
    "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
    "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7",
]

BIG_COMPANY_COOKIES = {
    "microsoft": {
        "MUID": lambda: _generate_hex(32),
        "MUIDB": lambda: _generate_hex(32),
        "_U": lambda: _generate_u_cookie(),
        "SRCHD": "AF=NOFORM",
        "SRCHUID": lambda: f"V=2&GUID={_generate_hex(32)}&dmnchg=1",
        "SRCHUSR": lambda: f"t={int(time.time())}",
        "SRCHHPGUSR": lambda: f"SRCHLANG=zh-Hans&BRW=XW&BRH=M&CW=1920&CH=1080&SCW=1920&SCH=1080&DPR=1&UTC=480&DM=0",
        "SUID": lambda: _generate_hex(24),
        "_SS": lambda: f"SID={_generate_hex(32)}&bIm={int(time.time())}",
        "RWB": "0",
    },
    "google_bot": {
        "MUID": lambda: _generate_hex(32),
        "MUIDB": lambda: _generate_hex(32),
        "_U": lambda: _generate_u_cookie(),
        "SRCHD": "AF=NOFORM",
        "SRCHUID": lambda: f"V=2&GUID={_generate_hex(32)}",
        "SRCHUSR": lambda: f"t={int(time.time())}",
    },
}


def _generate_hex(length: int) -> str:
    return hashlib.md5(f"{time.time()}{random.random()}".encode()).hexdigest()[:length]


def _generate_u_cookie() -> str:
    parts = [_generate_hex(8) for _ in range(6)]
    return "".join(parts)


def build_user_agent() -> str:
    chrome_ver = random.choice(CHROME_VERSIONS)
    platform = random.choice(PLATFORMS)
    return (
        f"Mozilla/5.0 ({platform}) AppleWebKit/537.36 "
        f"(KHTML, like Gecko) Chrome/{chrome_ver} Safari/537.36"
)


def build_headers(
    persona: str = "microsoft",
    custom_referer: str = None,
) -> Dict[str, str]:
    ua = build_user_agent()
    chrome_ver = ua.split("Chrome/")[1].split(" ")[0]

    headers = {
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": random.choice(ACCEPT_LANGUAGES),
        "Accept-Encoding": "gzip, deflate, br",
        "Referer": custom_referer or random.choice(REFERERS),
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-site",
        "Sec-Fetch-User": "?1",
        "Sec-Ch-Ua": f'"Not_A Brand";v="8", "Chromium";v="{chrome_ver.split(".")[0]}", "Google Chrome";v="{chrome_ver.split(".")[0]}"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": f'"{ua.split("(")[1].split(")")[0]}"',
        "Cache-Control": "max-age=0",
    }
    return headers


def build_cookies(persona: str = "microsoft") -> str:
    cookie_template = BIG_COMPANY_COOKIES.get(persona, BIG_COMPANY_COOKIES["microsoft"])
    cookie_parts = []
    for key, value in cookie_template.items():
        if callable(value):
            cookie_parts.append(f"{key}={value()}")
        else:
            cookie_parts.append(f"{key}={value}")
    return "; ".join(cookie_parts)


def get_full_headers(persona: str = "microsoft", custom_referer: str = None) -> Dict[str, str]:
    headers = build_headers(persona, custom_referer)
    headers["Cookie"] = build_cookies(persona)
    return headers
