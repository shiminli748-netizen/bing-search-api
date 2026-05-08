#!/bin/bash
set -e

PYTHON=/root/.pyenv/versions/3.12.13/bin/python

echo "==> 开始打包 Bing Search API ..."
echo "    Python: $($PYTHON --version)"

$PYTHON -m PyInstaller \
    --onefile \
    --name bing-search-api \
    --clean \
    --strip \
    --noconfirm \
    --hidden-import=uvicorn.logging \
    --hidden-import=uvicorn.loops \
    --hidden-import=uvicorn.loops.auto \
    --hidden-import=uvicorn.protocols \
    --hidden-import=uvicorn.protocols.http \
    --hidden-import=uvicorn.protocols.http.auto \
    --hidden-import=uvicorn.protocols.websockets \
    --hidden-import=uvicorn.protocols.websockets.auto \
    --hidden-import=uvicorn.lifespan \
    --hidden-import=uvicorn.lifespan.on \
    --hidden-import=uvicorn.lifespan.off \
    --hidden-import=httpx \
    --hidden-import=httpx._transports \
    --hidden-import=httpx._transports.default \
    --hidden-import=h11 \
    --hidden-import=h2 \
    --hidden-import=hpack \
    --hidden-import=hyperframe \
    --hidden-import=fastapi \
    --hidden-import=pydantic \
    --hidden-import=pydantic.deprecated \
    --hidden-import=pydantic.deprecated.decorator \
    --hidden-import=pydantic_settings \
    --hidden-import=bs4 \
    --hidden-import=lxml \
    --hidden-import=lxml._elementpath \
    --hidden-import=lxml.etree \
    --hidden-import=dotenv \
    --hidden-import=config \
    --hidden-import=fingerprint \
    --hidden-import=dispatcher \
    --hidden-import=scraper \
    --hidden-import=main \
    --exclude-module=tkinter \
    --exclude-module=matplotlib \
    --exclude-module=numpy \
    --exclude-module=scipy \
    --exclude-module=pandas \
    --exclude-module=PIL \
    --exclude-module=pytest \
    run.py

if [ -f dist/bing-search-api ]; then
    chmod +x dist/bing-search-api
    SIZE=$(du -h dist/bing-search-api | cut -f1)
    echo ""
    echo "==> 打包成功！"
    echo "    输出文件: dist/bing-search-api"
    echo "    文件大小: $SIZE"
    echo ""
    echo "    使用方法:"
    echo "      chmod +x dist/bing-search-api"
    echo "      ./dist/bing-search-api --port 8000"
    echo "      ./dist/bing-search-api --help"
else
    echo "==> 打包失败！"
    exit 1
fi
