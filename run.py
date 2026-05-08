import argparse
import sys


def main():
    parser = argparse.ArgumentParser(description="Bing Search API - 伪装大厂环境的必应搜索API")
    parser.add_argument("--host", default="0.0.0.0", help="监听地址 (默认: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8321, help="监听端口 (默认: 8321)")
    parser.add_argument("--workers", type=int, default=1, help="工作进程数 (默认: 1)")
    parser.add_argument("--reload", action="store_true", help="启用热重载 (开发模式)")
    parser.add_argument("--proxy-list", default="", help="代理列表，逗号分隔 (如: http://p1:8080,http://p2:8080)")
    parser.add_argument("--strategy", default="round_robin", choices=["round_robin", "random", "weighted"], help="代理分发策略")
    parser.add_argument("--api-key", default="", help="API密钥 (留空则不启用认证)")
    parser.add_argument("--market", default="zh-CN", help="Bing市场区域 (默认: zh-CN)")
    parser.add_argument("--timeout", type=int, default=15, help="请求超时秒数 (默认: 15)")
    parser.add_argument("--debug", action="store_true", help="启用调试模式")

    args = parser.parse_args()

    import os
    if args.proxy_list:
        os.environ["SEARCH_API_PROXY_LIST"] = args.proxy_list
    if args.api_key:
        os.environ["SEARCH_API_API_KEY"] = args.api_key
    if args.strategy:
        os.environ["SEARCH_API_DISPATCH_STRATEGY"] = args.strategy
    if args.market:
        os.environ["SEARCH_API_BING_MARKET"] = args.market
    if args.timeout:
        os.environ["SEARCH_API_REQUEST_TIMEOUT"] = str(args.timeout)
    if args.debug:
        os.environ["SEARCH_API_DEBUG"] = "true"

    import uvicorn
    from main import app

    uvicorn.run(
        "main:app" if args.reload else app,
        host=args.host,
        port=args.port,
        workers=args.workers if not args.reload else 1,
        reload=args.reload,
        log_level="debug" if args.debug else "info",
    )


if __name__ == "__main__":
    main()
