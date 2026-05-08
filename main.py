import time
from collections import defaultdict
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel

from config import settings
from dispatcher import ProxyDispatcher
from scraper import BingScraper


app = FastAPI(
    title="Bing Search API",
    description="通过伪装环境和请求头模拟大厂访问的必应搜索API，支持代理分发",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

dispatcher = ProxyDispatcher(settings)
scraper = BingScraper(dispatcher)

_rate_limit_store: Dict[str, List[float]] = defaultdict(list)


class SearchRequest(BaseModel):
    query: str
    num_results: int = 10
    page: int = 1
    persona: str = "microsoft"
    market: Optional[str] = None
    safe_search: Optional[str] = None


class ProxyUpdateRequest(BaseModel):
    proxies: List[str]
    strategy: Optional[str] = None


def _check_rate_limit(request: Request):
    if not settings.api_key:
        return
    client_ip = request.client.host
    now = time.time()
    timestamps = _rate_limit_store[client_ip]
    _rate_limit_store[client_ip] = [t for t in timestamps if now - t < 60]
    if len(_rate_limit_store[client_ip]) >= settings.rate_limit_per_minute:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    _rate_limit_store[client_ip].append(now)


def _verify_api_key(request: Request):
    if not settings.api_key:
        return
    api_key = request.headers.get("X-API-Key") or request.query_params.get("api_key")
    if api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = f"{process_time:.3f}s"
    return response


@app.get("/", response_class=HTMLResponse)
async def root():
    return DOCS_HTML


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "proxy_count": len(dispatcher.proxies),
        "strategy": dispatcher.strategy,
    }


@app.get("/api/search")
async def search_get(
    request: Request,
    q: str = Query(..., description="搜索关键词"),
    num: int = Query(10, ge=1, le=50, description="返回结果数量"),
    page: int = Query(1, ge=1, description="页码"),
    persona: str = Query("microsoft", description="伪装身份: microsoft, google_bot"),
    market: Optional[str] = Query(None, description="市场区域，如 zh-CN"),
    safe_search: Optional[str] = Query(None, description="安全搜索: Off, Moderate, Strict"),
):
    _verify_api_key(request)
    _check_rate_limit(request)

    result = await scraper.search(
        query=q,
        num_results=num,
        page=page,
        persona=persona,
        market=market,
        safe_search=safe_search,
    )
    return result


@app.post("/api/search")
async def search_post(
    search_request: SearchRequest,
    request: Request,
):
    _verify_api_key(request)
    _check_rate_limit(request)

    result = await scraper.search(
        query=search_request.query,
        num_results=search_request.num_results,
        page=search_request.page,
        persona=search_request.persona,
        market=search_request.market,
        safe_search=search_request.safe_search,
    )
    return result


@app.get("/api/proxies")
async def get_proxies(request: Request):
    _verify_api_key(request)
    return {
        "proxies": dispatcher.proxies,
        "strategy": dispatcher.strategy,
        "weights": dispatcher._weights if dispatcher.proxies else [],
    }


@app.post("/api/proxies")
async def update_proxies(
    proxy_request: ProxyUpdateRequest,
    request: Request,
):
    _verify_api_key(request)
    dispatcher.reload(proxy_request.proxies)
    if proxy_request.strategy:
        dispatcher.strategy = proxy_request.strategy
    return {
        "message": "Proxies updated",
        "proxy_count": len(dispatcher.proxies),
        "strategy": dispatcher.strategy,
    }


@app.get("/api/personas")
async def get_personas():
    from fingerprint import BIG_COMPANY_COOKIES
    return {
        "personas": list(BIG_COMPANY_COOKIES.keys()),
        "descriptions": {
            "microsoft": "模拟微软内部流量，携带完整MUID/_U等Cookie",
            "google_bot": "模拟Google爬虫流量，轻量Cookie",
        },
    }


@app.get("/download")
async def download_binary():
    import os
    binary_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dist", "bing-search-api")
    if not os.path.exists(binary_path):
        binary_path = os.path.join(os.getcwd(), "dist", "bing-search-api")
    if not os.path.exists(binary_path):
        raise HTTPException(status_code=404, detail="Binary file not found")
    return FileResponse(
        path=binary_path,
        filename="bing-search-api",
        media_type="application/octet-stream",
    )


DOCS_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Bing Search API - 文档导航</title>
<style>
:root {
  --bg: #0f1117;
  --surface: #1a1d27;
  --surface2: #242836;
  --border: #2e3347;
  --text: #e4e6f0;
  --text2: #9498ad;
  --accent: #6c8cff;
  --accent2: #4f6ef7;
  --green: #4ade80;
  --orange: #fb923c;
  --red: #f87171;
  --purple: #a78bfa;
  --code-bg: #12141c;
}
* { margin:0; padding:0; box-sizing:border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: var(--bg); color: var(--text); line-height: 1.7; }
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }

.hero { padding: 60px 20px 40px; text-align: center; background: linear-gradient(135deg, #1a1d27 0%, #0f1117 50%, #1a1d27 100%); border-bottom: 1px solid var(--border); }
.hero h1 { font-size: 2.4em; font-weight: 700; margin-bottom: 12px; background: linear-gradient(135deg, #6c8cff, #a78bfa); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.hero p { color: var(--text2); font-size: 1.1em; max-width: 600px; margin: 0 auto; }
.hero .badges { margin-top: 20px; display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; }
.hero .badge { display: inline-block; padding: 4px 14px; border-radius: 20px; font-size: 0.85em; font-weight: 500; }
.badge-blue { background: rgba(108,140,255,0.15); color: var(--accent); border: 1px solid rgba(108,140,255,0.3); }
.badge-green { background: rgba(74,222,128,0.15); color: var(--green); border: 1px solid rgba(74,222,128,0.3); }
.badge-orange { background: rgba(251,146,60,0.15); color: var(--orange); border: 1px solid rgba(251,146,60,0.3); }

.container { max-width: 1100px; margin: 0 auto; padding: 0 20px; }
.nav-tabs { display: flex; gap: 4px; padding: 20px 0 0; border-bottom: 1px solid var(--border); overflow-x: auto; }
.nav-tab { padding: 10px 20px; cursor: pointer; border-radius: 8px 8px 0 0; color: var(--text2); font-size: 0.95em; font-weight: 500; transition: all 0.2s; white-space: nowrap; }
.nav-tab:hover { color: var(--text); background: var(--surface); }
.nav-tab.active { color: var(--accent); background: var(--surface); border-bottom: 2px solid var(--accent); }

.tab-content { display: none; padding: 30px 0; }
.tab-content.active { display: block; }

.section { margin-bottom: 40px; }
.section h2 { font-size: 1.5em; margin-bottom: 16px; padding-bottom: 8px; border-bottom: 1px solid var(--border); }
.section h3 { font-size: 1.2em; margin: 24px 0 12px; color: var(--accent); }

.card { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 24px; margin-bottom: 16px; }
.card-header { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }
.method { padding: 3px 10px; border-radius: 6px; font-size: 0.8em; font-weight: 700; font-family: monospace; }
.method-get { background: rgba(74,222,128,0.15); color: var(--green); }
.method-post { background: rgba(108,140,255,0.15); color: var(--accent); }
.endpoint { font-family: monospace; font-size: 0.95em; color: var(--text); }

table { width: 100%; border-collapse: collapse; margin: 12px 0; }
th, td { padding: 10px 14px; text-align: left; border-bottom: 1px solid var(--border); font-size: 0.9em; }
th { color: var(--text2); font-weight: 600; background: var(--surface2); }
td { color: var(--text); }
code { font-family: 'Fira Code', 'Consolas', monospace; background: var(--code-bg); padding: 2px 8px; border-radius: 4px; font-size: 0.88em; color: var(--accent); }

.code-block { background: var(--code-bg); border: 1px solid var(--border); border-radius: 8px; padding: 16px 20px; margin: 12px 0; overflow-x: auto; position: relative; }
.code-block pre { font-family: 'Fira Code', 'Consolas', monospace; font-size: 0.88em; line-height: 1.6; color: var(--text); white-space: pre; }
.code-block .lang-tag { position: absolute; top: 8px; right: 12px; font-size: 0.75em; color: var(--text2); background: var(--surface2); padding: 2px 8px; border-radius: 4px; }
.copy-btn { position: absolute; top: 8px; right: 70px; background: var(--surface2); border: 1px solid var(--border); color: var(--text2); padding: 2px 10px; border-radius: 4px; cursor: pointer; font-size: 0.75em; }
.copy-btn:hover { color: var(--text); border-color: var(--accent); }

.playground { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 24px; }
.playground .form-row { display: flex; gap: 12px; margin-bottom: 12px; flex-wrap: wrap; align-items: end; }
.form-group { display: flex; flex-direction: column; gap: 4px; }
.form-group label { font-size: 0.85em; color: var(--text2); font-weight: 500; }
.form-group input, .form-group select { background: var(--code-bg); border: 1px solid var(--border); color: var(--text); padding: 8px 12px; border-radius: 6px; font-size: 0.9em; outline: none; }
.form-group input:focus, .form-group select:focus { border-color: var(--accent); }
.btn { padding: 8px 20px; border-radius: 6px; border: none; cursor: pointer; font-size: 0.9em; font-weight: 600; transition: all 0.2s; }
.btn-primary { background: var(--accent2); color: #fff; }
.btn-primary:hover { background: var(--accent); }
.result-box { background: var(--code-bg); border: 1px solid var(--border); border-radius: 8px; padding: 16px; margin-top: 16px; max-height: 500px; overflow: auto; }
.result-box pre { font-family: 'Fira Code', 'Consolas', monospace; font-size: 0.85em; line-height: 1.5; color: var(--text); white-space: pre-wrap; word-break: break-all; }

.status-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; }
.dot-green { background: var(--green); box-shadow: 0 0 6px var(--green); }
.dot-orange { background: var(--orange); box-shadow: 0 0 6px var(--orange); }

.footer { text-align: center; padding: 30px 20px; color: var(--text2); font-size: 0.85em; border-top: 1px solid var(--border); margin-top: 40px; }

@media (max-width: 768px) {
  .hero h1 { font-size: 1.6em; }
  .playground .form-row { flex-direction: column; }
  .form-group { width: 100%; }
  .form-group input, .form-group select { width: 100%; }
}
</style>
</head>
<body>

<div class="hero">
  <h1>Bing Search API</h1>
  <p>通过伪装环境和请求头模拟大厂访问的必应搜索 API，支持代理分发、多身份伪装、在线测试</p>
  <div class="badges">
    <span class="badge badge-blue">FastAPI</span>
    <span class="badge badge-green">Bing Scraper</span>
    <span class="badge badge-orange">Proxy Dispatch</span>
    <span class="badge badge-blue">Fingerprint Spoof</span>
  </div>
</div>

<div class="container">
  <div class="nav-tabs">
    <div class="nav-tab active" onclick="switchTab('overview')">概览</div>
    <div class="nav-tab" onclick="switchTab('api')">API 文档</div>
    <div class="nav-tab" onclick="switchTab('examples')">调用示例</div>
    <div class="nav-tab" onclick="switchTab('playground')">在线测试</div>
    <div class="nav-tab" onclick="switchTab('deploy')">部署指南</div>
  </div>

  <!-- 概览 -->
  <div id="tab-overview" class="tab-content active">
    <div class="section">
      <h2>服务状态</h2>
      <div class="card">
        <div id="health-info">正在检测...</div>
      </div>
    </div>
    <div class="section">
      <h2>核心特性</h2>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;">
        <div class="card">
          <h3>🎭 身份伪装</h3>
          <p style="color:var(--text2);font-size:0.92em;">模拟微软内部流量 / Google 爬虫，携带完整 MUID、_U、SRCHD 等大厂 Cookie，随机化 UA / Sec-Ch-Ua / Referer 等指纹</p>
        </div>
        <div class="card">
          <h3>🔄 代理分发</h3>
          <p style="color:var(--text2);font-size:0.92em;">支持轮询 (round_robin)、随机 (random)、加权随机 (weighted) 三种策略，根据请求成功/失败动态调整权重</p>
        </div>
        <div class="card">
          <h3>🛡️ 安全限流</h3>
          <p style="color:var(--text2);font-size:0.92em;">API Key 认证、按 IP 限流、请求重试 + 429 自动退避，保障服务稳定</p>
        </div>
        <div class="card">
          <h3>📦 单文件部署</h3>
          <p style="color:var(--text2);font-size:0.92em;">PyInstaller 打包为独立二进制，chmod +x 即可运行，无需安装 Python 或任何依赖</p>
        </div>
      </div>
    </div>
    <div class="section">
      <h2>快速开始</h2>
      <div class="code-block">
        <span class="lang-tag">bash</span>
        <button class="copy-btn" onclick="copyCode(this)">复制</button>
<pre># 下载后直接运行
chmod +x bing-search-api
./bing-search-api --port 8000

# 带代理和认证
./bing-search-api --port 8000 --proxy-list "http://p1:8080,http://p2:8080" --strategy weighted --api-key my-secret

# 搜索请求
curl "http://localhost:8000/api/search?q=Python&num=5&persona=microsoft"</pre>
      </div>
    </div>
  </div>

  <!-- API 文档 -->
  <div id="tab-api" class="tab-content">
    <div class="section">
      <h2>搜索接口</h2>

      <div class="card">
        <div class="card-header">
          <span class="method method-get">GET</span>
          <span class="endpoint">/api/search</span>
        </div>
        <p style="color:var(--text2);margin-bottom:12px;">通过 GET 方式搜索，参数通过 URL Query 传递</p>
        <table>
          <tr><th>参数</th><th>类型</th><th>必填</th><th>默认值</th><th>说明</th></tr>
          <tr><td><code>q</code></td><td>string</td><td>✅</td><td>-</td><td>搜索关键词</td></tr>
          <tr><td><code>num</code></td><td>int</td><td>❌</td><td>10</td><td>返回结果数量 (1-50)</td></tr>
          <tr><td><code>page</code></td><td>int</td><td>❌</td><td>1</td><td>页码</td></tr>
          <tr><td><code>persona</code></td><td>string</td><td>❌</td><td>microsoft</td><td>伪装身份: microsoft / google_bot</td></tr>
          <tr><td><code>market</code></td><td>string</td><td>❌</td><td>zh-CN</td><td>市场区域</td></tr>
          <tr><td><code>safe_search</code></td><td>string</td><td>❌</td><td>Off</td><td>安全搜索: Off / Moderate / Strict</td></tr>
          <tr><td><code>api_key</code></td><td>string</td><td>❌</td><td>-</td><td>API 密钥 (如已配置)</td></tr>
        </table>
      </div>

      <div class="card">
        <div class="card-header">
          <span class="method method-post">POST</span>
          <span class="endpoint">/api/search</span>
        </div>
        <p style="color:var(--text2);margin-bottom:12px;">通过 POST 方式搜索，参数通过 JSON Body 传递</p>
        <div class="code-block">
          <span class="lang-tag">json</span>
<pre>{
  "query": "人工智能",
  "num_results": 10,
  "page": 1,
  "persona": "microsoft",
  "market": "zh-CN",
  "safe_search": "Off"
}</pre>
        </div>
      </div>
    </div>

    <div class="section">
      <h2>响应格式</h2>
      <div class="code-block">
        <span class="lang-tag">json</span>
<pre>{
  "query": "Python",
  "page": 1,
  "num_results": 10,
  "results": [
    {
      "title": "Python 官方网站",
      "url": "https://www.python.org/",
      "snippet": "Welcome to Python.org...",
      "position": 1
    }
  ],
  "proxy_used": "http://proxy1:8080",
  "persona": "microsoft",
  "timestamp": 1700000000
}</pre>
      </div>
    </div>

    <div class="section">
      <h2>代理管理</h2>
      <div class="card">
        <div class="card-header">
          <span class="method method-get">GET</span>
          <span class="endpoint">/api/proxies</span>
        </div>
        <p style="color:var(--text2);">查看当前代理池、分发策略和权重</p>
      </div>
      <div class="card">
        <div class="card-header">
          <span class="method method-post">POST</span>
          <span class="endpoint">/api/proxies</span>
        </div>
        <p style="color:var(--text2);margin-bottom:12px;">动态更新代理池和分发策略</p>
        <div class="code-block">
          <span class="lang-tag">json</span>
<pre>{
  "proxies": ["http://proxy1:8080", "http://proxy2:8080"],
  "strategy": "weighted"
}</pre>
        </div>
      </div>
    </div>

    <div class="section">
      <h2>其他接口</h2>
      <div class="card">
        <div class="card-header">
          <span class="method method-get">GET</span>
          <span class="endpoint">/api/personas</span>
        </div>
        <p style="color:var(--text2);">查看可用的伪装身份列表</p>
      </div>
      <div class="card">
        <div class="card-header">
          <span class="method method-get">GET</span>
          <span class="endpoint">/health</span>
        </div>
        <p style="color:var(--text2);">健康检查，返回代理池状态</p>
      </div>
    </div>
  </div>

  <!-- 调用示例 -->
  <div id="tab-examples" class="tab-content">
    <div class="section">
      <h2>cURL 示例</h2>
      <h3>GET 搜索</h3>
      <div class="code-block">
        <span class="lang-tag">bash</span>
        <button class="copy-btn" onclick="copyCode(this)">复制</button>
<pre>curl -X GET "http://localhost:8000/api/search?q=Python+FastAPI&num=5&persona=microsoft"</pre>
      </div>

      <h3>POST 搜索</h3>
      <div class="code-block">
        <span class="lang-tag">bash</span>
        <button class="copy-btn" onclick="copyCode(this)">复制</button>
<pre>curl -X POST "http://localhost:8000/api/search" \\
  -H "Content-Type: application/json" \\
  -d '{"query":"人工智能","num_results":5,"persona":"google_bot"}'</pre>
      </div>

      <h3>带 API Key</h3>
      <div class="code-block">
        <span class="lang-tag">bash</span>
        <button class="copy-btn" onclick="copyCode(this)">复制</button>
<pre>curl -X GET "http://localhost:8000/api/search?q=test" \\
  -H "X-API-Key: your-secret-key"</pre>
      </div>

      <h3>更新代理池</h3>
      <div class="code-block">
        <span class="lang-tag">bash</span>
        <button class="copy-btn" onclick="copyCode(this)">复制</button>
<pre>curl -X POST "http://localhost:8000/api/proxies" \\
  -H "Content-Type: application/json" \\
  -d '{"proxies":["http://proxy1:8080","http://proxy2:8080"],"strategy":"weighted"}'</pre>
      </div>
    </div>

    <div class="section">
      <h2>Python 示例</h2>
      <div class="code-block">
        <span class="lang-tag">python</span>
        <button class="copy-btn" onclick="copyCode(this)">复制</button>
<pre>import requests

BASE_URL = "http://localhost:8000"

# GET 搜索
resp = requests.get(f"{BASE_URL}/api/search", params={
    "q": "Python FastAPI",
    "num": 5,
    "persona": "microsoft"
})
data = resp.json()
for item in data["results"]:
    print(f"[{item['position']}] {item['title']}")
    print(f"    {item['url']}")
    print(f"    {item['snippet'][:80]}...")

# POST 搜索
resp = requests.post(f"{BASE_URL}/api/search", json={
    "query": "人工智能",
    "num_results": 5,
    "persona": "google_bot"
})
print(resp.json())</pre>
      </div>
    </div>

    <div class="section">
      <h2>JavaScript 示例</h2>
      <div class="code-block">
        <span class="lang-tag">javascript</span>
        <button class="copy-btn" onclick="copyCode(this)">复制</button>
<pre>// GET 搜索
const resp = await fetch(
  "http://localhost:8000/api/search?q=Python&num=5&persona=microsoft"
);
const data = await resp.json();
console.log(data.results);

// POST 搜索
const resp2 = await fetch("http://localhost:8000/api/search", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    query: "人工智能",
    num_results: 5,
    persona: "google_bot"
  })
});
const data2 = await resp2.json();
console.log(data2.results);</pre>
      </div>
    </div>

    <div class="section">
      <h2>Go 示例</h2>
      <div class="code-block">
        <span class="lang-tag">go</span>
        <button class="copy-btn" onclick="copyCode(this)">复制</button>
<pre>package main

import (
    "encoding/json"
    "fmt"
    "io"
    "net/http"
    "net/url"
)

func main() {
    params := url.Values{}
    params.Set("q", "Python FastAPI")
    params.Set("num", "5")
    params.Set("persona", "microsoft")

    resp, _ := http.Get("http://localhost:8000/api/search?" + params.Encode())
    defer resp.Body.Close()
    body, _ := io.ReadAll(resp.Body)

    var data map[string]interface{}
    json.Unmarshal(body, &data)

    for _, r := range data["results"].([]interface{}) {
        item := r.(map[string]interface{})
        fmt.Printf("[%v] %s\\n%s\\n", item["position"], item["title"], item["url"])
    }
}</pre>
      </div>
    </div>
  </div>

  <!-- 在线测试 -->
  <div id="tab-playground" class="tab-content">
    <div class="section">
      <h2>在线测试</h2>
      <div class="playground">
        <div class="form-row">
          <div class="form-group" style="flex:2;min-width:200px;">
            <label>搜索关键词</label>
            <input type="text" id="pg-query" value="Python FastAPI" placeholder="输入搜索关键词">
          </div>
          <div class="form-group" style="min-width:80px;">
            <label>数量</label>
            <input type="number" id="pg-num" value="5" min="1" max="50">
          </div>
          <div class="form-group" style="min-width:80px;">
            <label>页码</label>
            <input type="number" id="pg-page" value="1" min="1">
          </div>
          <div class="form-group" style="min-width:120px;">
            <label>伪装身份</label>
            <select id="pg-persona">
              <option value="microsoft">microsoft</option>
              <option value="google_bot">google_bot</option>
            </select>
          </div>
          <div class="form-group" style="min-width:100px;">
            <label>市场区域</label>
            <select id="pg-market">
              <option value="">默认 (zh-CN)</option>
              <option value="zh-CN">zh-CN</option>
              <option value="en-US">en-US</option>
              <option value="ja-JP">ja-JP</option>
              <option value="zh-TW">zh-TW</option>
            </select>
          </div>
        </div>
        <div class="form-row">
          <div class="form-group" style="flex:1;min-width:200px;">
            <label>API Key (可选)</label>
            <input type="text" id="pg-apikey" placeholder="留空则不认证">
          </div>
          <div style="display:flex;gap:8px;align-items:end;">
            <button class="btn btn-primary" onclick="runSearch()">🔍 搜索</button>
            <button class="btn" style="background:var(--surface2);color:var(--text);" onclick="clearResult()">清空</button>
          </div>
        </div>
        <div id="pg-status" style="margin-top:12px;font-size:0.9em;color:var(--text2);"></div>
        <div id="pg-result" class="result-box" style="display:none;">
          <pre id="pg-result-text"></pre>
        </div>
      </div>
    </div>
  </div>

  <!-- 部署指南 -->
  <div id="tab-deploy" class="tab-content">
    <div class="section">
      <h2>命令行参数</h2>
      <div class="card">
        <table>
          <tr><th>参数</th><th>默认值</th><th>说明</th></tr>
          <tr><td><code>--host</code></td><td>0.0.0.0</td><td>监听地址</td></tr>
          <tr><td><code>--port</code></td><td>8000</td><td>监听端口</td></tr>
          <tr><td><code>--workers</code></td><td>1</td><td>工作进程数</td></tr>
          <tr><td><code>--reload</code></td><td>关闭</td><td>热重载 (开发模式)</td></tr>
          <tr><td><code>--proxy-list</code></td><td>空</td><td>代理列表 (逗号分隔)</td></tr>
          <tr><td><code>--strategy</code></td><td>round_robin</td><td>分发策略: round_robin / random / weighted</td></tr>
          <tr><td><code>--api-key</code></td><td>空</td><td>API 密钥 (留空不认证)</td></tr>
          <tr><td><code>--market</code></td><td>zh-CN</td><td>Bing 市场区域</td></tr>
          <tr><td><code>--timeout</code></td><td>15</td><td>请求超时 (秒)</td></tr>
          <tr><td><code>--debug</code></td><td>关闭</td><td>调试模式</td></tr>
        </table>
      </div>
    </div>

    <div class="section">
      <h2>环境变量</h2>
      <div class="card">
        <p style="color:var(--text2);margin-bottom:12px;">也可通过 .env 文件或环境变量配置，前缀为 <code>SEARCH_API_</code></p>
        <table>
          <tr><th>环境变量</th><th>说明</th></tr>
          <tr><td><code>SEARCH_API_PROXY_LIST</code></td><td>代理列表 (逗号分隔)</td></tr>
          <tr><td><code>SEARCH_API_DISPATCH_STRATEGY</code></td><td>分发策略</td></tr>
          <tr><td><code>SEARCH_API_API_KEY</code></td><td>API 密钥</td></tr>
          <tr><td><code>SEARCH_API_RATE_LIMIT_PER_MINUTE</code></td><td>限流 (次/分钟)</td></tr>
          <tr><td><code>SEARCH_API_BING_MARKET</code></td><td>Bing 市场</td></tr>
          <tr><td><code>SEARCH_API_REQUEST_TIMEOUT</code></td><td>超时秒数</td></tr>
          <tr><td><code>SEARCH_API_DEBUG</code></td><td>调试模式</td></tr>
        </table>
      </div>
    </div>

    <div class="section">
      <h2>Systemd 服务</h2>
      <div class="code-block">
        <span class="lang-tag">ini</span>
        <button class="copy-btn" onclick="copyCode(this)">复制</button>
<pre>[Unit]
Description=Bing Search API
After=network.target

[Service]
Type=simple
ExecStart=/opt/bing-search-api/bing-search-api --port 8000 --api-key YOUR_KEY
Restart=always
RestartSec=5
Environment=SEARCH_API_PROXY_LIST=http://proxy1:8080,http://proxy2:8080

[Install]
WantedBy=multi-user.target</pre>
      </div>
    </div>

    <div class="section">
      <h2>Docker 部署</h2>
      <div class="code-block">
        <span class="lang-tag">bash</span>
        <button class="copy-btn" onclick="copyCode(this)">复制</button>
<pre>docker run -d \\
  --name bing-search-api \\
  -p 8000:8000 \\
  -e SEARCH_API_API_KEY=your-secret \\
  -e SEARCH_API_PROXY_LIST=http://proxy1:8080,http://proxy2:8080 \\
  bing-search-api:latest</pre>
      </div>
    </div>
  </div>
</div>

<div class="footer">
  Bing Search API v1.0.0 &middot; 伪装大厂环境 &middot; 代理分发 &middot; 单文件部署
</div>

<script>
function switchTab(name) {
  document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.nav-tab').forEach(el => el.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
  event.target.classList.add('active');
}

function copyCode(btn) {
  const pre = btn.parentElement.querySelector('pre');
  navigator.clipboard.writeText(pre.textContent).then(() => {
    btn.textContent = '已复制!';
    setTimeout(() => btn.textContent = '复制', 1500);
  });
}

async function runSearch() {
  const q = document.getElementById('pg-query').value;
  const num = document.getElementById('pg-num').value;
  const page = document.getElementById('pg-page').value;
  const persona = document.getElementById('pg-persona').value;
  const market = document.getElementById('pg-market').value;
  const apiKey = document.getElementById('pg-apikey').value;

  if (!q) { alert('请输入搜索关键词'); return; }

  const statusEl = document.getElementById('pg-status');
  const resultEl = document.getElementById('pg-result');
  const resultText = document.getElementById('pg-result-text');

  statusEl.innerHTML = '<span class="status-dot dot-orange"></span>请求中...';
  resultEl.style.display = 'none';

  const params = new URLSearchParams({ q, num, page, persona });
  if (market) params.set('market', market);

  const headers = { 'Accept': 'application/json' };
  if (apiKey) headers['X-API-Key'] = apiKey;

  try {
    const t0 = performance.now();
    const resp = await fetch('/api/search?' + params.toString(), { headers });
    const elapsed = ((performance.now() - t0) / 1000).toFixed(2);
    const data = await resp.json();

    resultText.textContent = JSON.stringify(data, null, 2);
    resultEl.style.display = 'block';

    if (resp.ok && data.num_results > 0) {
      statusEl.innerHTML = '<span class="status-dot dot-green"></span>成功 · ' + data.num_results + ' 条结果 · ' + elapsed + 's';
    } else if (resp.ok) {
      statusEl.innerHTML = '<span class="status-dot dot-orange"></span>请求成功但无结果 · ' + elapsed + 's';
    } else {
      statusEl.innerHTML = '<span class="status-dot dot-orange"></span>HTTP ' + resp.status + ' · ' + elapsed + 's';
    }
  } catch (e) {
    statusEl.innerHTML = '<span class="status-dot dot-orange"></span>请求失败: ' + e.message;
    resultText.textContent = 'Error: ' + e.message;
    resultEl.style.display = 'block';
  }
}

async function checkHealth() {
  try {
    const resp = await fetch('/health');
    const data = await resp.json();
    const dot = data.status === 'healthy' ? 'dot-green' : 'dot-orange';
    document.getElementById('health-info').innerHTML =
      '<span class="status-dot ' + dot + '"></span>' +
      '<strong>运行中</strong> &middot; 代理数量: ' + data.proxy_count + ' &middot; 分发策略: ' + data.strategy;
  } catch (e) {
    document.getElementById('health-info').innerHTML =
      '<span class="status-dot dot-orange"></span>无法连接服务';
  }
}

checkHealth();
</script>
</body>
</html>"""
