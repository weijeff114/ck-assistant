# Cf 助手 / ck-assistant
# Copyright (c) 2026 Wei Qiguang (weijeff114)
# SPDX-License-Identifier: GPL-3.0-only
"""Token 用量统计。

只记数字，不记聊天内容：按天累计 prompt / completion，另存最近 200 次调用的
摘要（时间、模型、token 数、会话名、是否估算）。

存到 ~/.cf_assistant/usage.json，失败也不影响主流程（统计只是副产品）。
"""

import json
import os
import time

from engine_config import CONFIG_DIR

USAGE_FILE = os.path.join(CONFIG_DIR, "usage.json")
DAYS_KEEP = 180
RECENT_KEEP = 200

_DEFAULT = {"version": 1, "days": {}, "recent": []}


def _read_raw():
    if not os.path.exists(USAGE_FILE):
        return dict(_DEFAULT, days={}, recent=[])
    try:
        with open(USAGE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return dict(_DEFAULT, days={}, recent=[])
    if not isinstance(data, dict):
        return dict(_DEFAULT, days={}, recent=[])
    days = data.get("days")
    recent = data.get("recent")
    if not isinstance(days, dict):
        days = {}
    if not isinstance(recent, list):
        recent = []
    return {"version": 1, "days": days, "recent": recent}


def _write_raw(data):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        tmp = USAGE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, USAGE_FILE)
        return True
    except Exception:
        return False


def estimate_tokens(text):
    """没有 usage 时的粗估：中文大约 0.7 字符 / token，这里保守取 0.75。"""
    if not text:
        return 0
    return max(1, int(len(str(text)) * 0.75))


def record(prompt_tokens=0, completion_tokens=0, model="", session="", estimated=False):
    """记一次调用。返回当日累计，方便调用方直接用。"""
    prompt_tokens = max(0, int(prompt_tokens or 0))
    completion_tokens = max(0, int(completion_tokens or 0))
    data = _read_raw()
    day = time.strftime("%Y-%m-%d")
    slot = data["days"].get(day) or {"p": 0, "c": 0, "calls": 0}
    slot["p"] = int(slot.get("p") or 0) + prompt_tokens
    slot["c"] = int(slot.get("c") or 0) + completion_tokens
    slot["calls"] = int(slot.get("calls") or 0) + 1
    data["days"][day] = slot

    data["recent"].append(
        {
            "t": time.strftime("%Y-%m-%d %H:%M:%S"),
            "m": str(model or "")[:40],
            "p": prompt_tokens,
            "c": completion_tokens,
            "e": bool(estimated),
            "s": str(session or "")[:24],
        }
    )
    if len(data["recent"]) > RECENT_KEEP:
        data["recent"] = data["recent"][-RECENT_KEEP:]

    # 只保留最近 DAYS_KEEP 天，避免文件无限长
    if len(data["days"]) > DAYS_KEEP:
        keys = sorted(data["days"])[-DAYS_KEEP:]
        data["days"] = {k: data["days"][k] for k in keys}

    _write_raw(data)
    return {"prompt": slot["p"], "completion": slot["c"], "calls": slot["calls"]}


def today():
    data = _read_raw()
    return data["days"].get(time.strftime("%Y-%m-%d")) or {"p": 0, "c": 0, "calls": 0}


def recent(n=20):
    data = _read_raw()
    return list(reversed(data["recent"][-max(1, int(n)):]))


def summary(days=7):
    """最近 N 天（含今天）+ 总计。"""
    data = _read_raw()
    keys = sorted(data["days"])[-max(1, int(days)):]
    p = sum(int(data["days"][k].get("p") or 0) for k in keys)
    c = sum(int(data["days"][k].get("c") or 0) for k in keys)
    calls = sum(int(data["days"][k].get("calls") or 0) for k in keys)
    all_p = sum(int(v.get("p") or 0) for v in data["days"].values())
    all_c = sum(int(v.get("c") or 0) for v in data["days"].values())
    all_calls = sum(int(v.get("calls") or 0) for v in data["days"].values())
    return {
        "days": len(keys),
        "prompt": p,
        "completion": c,
        "calls": calls,
        "total_prompt": all_p,
        "total_completion": all_c,
        "total_calls": all_calls,
        "days_active": len(data["days"]),
    }


def clear():
    """清空统计（不动聊天记录）。"""
    return _write_raw({"version": 1, "days": {}, "recent": []})


def fmt(n):
    """1200 -> 1.2k，980 -> 980。"""
    try:
        n = int(n)
    except Exception:
        return "0"
    if n < 1000:
        return str(n)
    if n < 1000000:
        return "%.1fk" % (n / 1000.0)
    return "%.2fm" % (n / 1000000.0)
