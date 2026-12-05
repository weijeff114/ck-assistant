# Cf 助手 / ck-assistant
# Copyright (c) 2026 Wei Qiguang (weijeff114)
# SPDX-License-Identifier: GPL-3.0-only
"""Web 形态的 HTTP 接口（FastAPI）。

安全默认值：
- 不加参数时只监听 127.0.0.1，只有本机能访问，不需要口令；
- 加 --lan 才监听 0.0.0.0，此时必须带访问口令（?token=... 或 X-Auth-Token 头，
  首次带 token 访问后会种 Cookie），否则一律 401；
- GET /api/config 返回的 api_key 一律打码，POST 回来时若仍是打码值则保留原 Key，
  避免「网页面把 Key 覆盖成点点点」。
"""

import os
import secrets
import sys

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from engine import (
    analyze_chat, load_history, clear_context,
    load_saves, create_save, delete_save, clear_saves,
)
from engine_config import load_config, save_config

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASK = "••••••••"
TOKEN_FILE = os.path.join(os.path.expanduser("~"), ".cf_assistant", "web_token.txt")

# 由 __main__ 里的 --lan 打开；中间件在请求时读这两个全局量。
REQUIRE_TOKEN = False
WEB_TOKEN = ""

app = FastAPI(title="Cf 助手 Web API")

# 只允许同源页面使用（页面本身也是本服务发出的），不再对任意站点开放。
app.add_middleware(
    CORSMiddleware,
    allow_origins=[],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _load_or_create_token() -> str:
    try:
        if os.path.exists(TOKEN_FILE):
            token = open(TOKEN_FILE, "r", encoding="utf-8").read().strip()
            if token:
                return token
        token = secrets.token_urlsafe(16)
        os.makedirs(os.path.dirname(TOKEN_FILE), exist_ok=True)
        with open(TOKEN_FILE, "w", encoding="utf-8") as f:
            f.write(token)
        return token
    except Exception:
        return secrets.token_urlsafe(16)


def _is_local(request: Request) -> bool:
    host = request.client.host if request.client else ""
    return host in ("127.0.0.1", "::1", "localhost")


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    if not REQUIRE_TOKEN or _is_local(request):
        return await call_next(request)

    token = (
        request.query_params.get("token")
        or request.headers.get("x-auth-token")
        or request.cookies.get("cf_token")
        or ""
    )
    if token != WEB_TOKEN:
        return JSONResponse(
            {"detail": "未授权：请在地址后加 ?token=...（令牌见启动日志或 ~/.cf_assistant/web_token.txt）"},
            status_code=401,
        )

    response = await call_next(request)
    if request.query_params.get("token") == WEB_TOKEN:
        response.set_cookie("cf_token", WEB_TOKEN, httponly=True, samesite="lax")
    return response


def _mask_config(cfg: dict) -> dict:
    import copy
    masked = copy.deepcopy(cfg)
    providers = masked.get("custom_providers")
    if isinstance(providers, dict):
        for p in providers.values():
            if isinstance(p, dict) and p.get("api_key"):
                p["api_key"] = MASK
    return masked


class ConfigRequest(BaseModel):
    config_data: dict


class AnalyzeRequest(BaseModel):
    chat_text: str = ""
    session_name: str = "默认单聊"
    user_mood: str = "平静"
    user_context: str = ""
    image_base64: Optional[str] = None


class BackgroundRequest(BaseModel):
    session_name: str
    background: str


class SaveRequest(BaseModel):
    session_name: str
    note: str
    scene: str


@app.get("/")
async def index():
    return FileResponse(os.path.join(BASE_DIR, "index.html"))


@app.get("/galgame")
async def galgame():
    return FileResponse(os.path.join(BASE_DIR, "galgame.html"))


@app.get("/api/config")
async def get_config():
    return _mask_config(load_config())


@app.post("/api/config")
async def update_config(request: ConfigRequest):
    incoming = request.config_data
    if not isinstance(incoming, dict):
        raise HTTPException(status_code=400, detail="config_data 必须是对象")
    # 打码值/空值 → 保留磁盘上已有的 Key，避免网页把 Key 覆盖掉
    providers = incoming.get("custom_providers")
    if isinstance(providers, dict):
        current = load_config().get("custom_providers") or {}
        for name, p in providers.items():
            if not isinstance(p, dict):
                continue
            key = p.get("api_key")
            if key in (MASK, "", None):
                old = current.get(name)
                if isinstance(old, dict) and old.get("api_key"):
                    p["api_key"] = old["api_key"]
    save_config(incoming)
    return {"status": "success"}


@app.get("/api/sessions")
async def get_sessions():
    config = load_config()
    return {
        "sessions": config.get("sessions", ["默认单聊"]),
        "current_session": config.get("current_session", "默认单聊"),
    }


@app.post("/api/background")
async def update_background(request: BackgroundRequest):
    config = load_config()
    config.setdefault("session_backgrounds", {})[request.session_name] = request.background
    save_config(config)
    return {"status": "success"}


@app.post("/api/analyze")
async def analyze(request: AnalyzeRequest):
    try:
        result = analyze_chat(
            request.chat_text, request.session_name, request.image_base64,
            request.user_mood, request.user_context,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/history/{session_name}")
async def get_history(session_name: str):
    return load_history(session_name)


@app.post("/api/clear_context/{session_name}")
async def clear_context_api(session_name: str):
    clear_context(session_name)
    return {"status": "success"}


@app.get("/api/saves/{session_name}")
async def get_saves(session_name: str):
    return load_saves(session_name)


@app.post("/api/saves")
async def save_scene(request: SaveRequest):
    save_id = create_save(request.session_name, request.note, request.scene)
    if save_id:
        return {"status": "success", "id": save_id}
    raise HTTPException(status_code=500, detail="保存失败")


@app.delete("/api/saves/{session_name}/{save_id}")
async def remove_save(session_name: str, save_id: str):
    if delete_save(session_name, save_id):
        return {"status": "success"}
    raise HTTPException(status_code=500, detail="删除失败")


@app.post("/api/saves/{session_name}/clear")
async def clear_all_saves(session_name: str):
    clear_saves(session_name)
    return {"status": "success"}


if __name__ == "__main__":
    import argparse
    import uvicorn

    parser = argparse.ArgumentParser(description="Cf 助手 Web 服务")
    parser.add_argument("--lan", action="store_true",
                        help="允许局域网访问（会要求访问口令，口令见启动日志）")
    parser.add_argument("--host", default=None, help="手动指定监听地址")
    parser.add_argument("--port", type=int, default=8000, help="监听端口，默认 8000")
    args = parser.parse_args()

    host = args.host or ("0.0.0.0" if args.lan else "127.0.0.1")
    if args.lan or host not in ("127.0.0.1", "localhost"):
        REQUIRE_TOKEN = True
        WEB_TOKEN = _load_or_create_token()

    shown_host = "127.0.0.1" if host in ("0.0.0.0", "::", "127.0.0.1", "localhost") else host
    print(f"🌐 Cf 助手 Web 服务已启动：http://{shown_host}:{args.port}/")
    if REQUIRE_TOKEN:
        print("🔐 局域网模式（监听已放开，访问需口令；令牌见 ~/.cf_assistant/web_token.txt）")
        print(f"   本机可直接打开： http://127.0.0.1:{args.port}/")
        print(f"   手机/其他电脑：  http://<本机IP>:{args.port}/?token={WEB_TOKEN}")
    uvicorn.run(app, host=host, port=args.port)
