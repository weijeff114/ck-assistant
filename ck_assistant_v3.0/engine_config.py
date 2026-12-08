# Cf 助手 / ck-assistant
# Copyright (c) 2026 Wei Qiguang (weijeff114)
# SPDX-License-Identifier: GPL-3.0-only

import sys
import io
import json
import os
import copy
import hashlib
import shutil
import traceback
import time
from datetime import datetime

# Windows 中文控制台默认是 GBK(cp936)，一 print emoji（❌🔄✅）就抛
# UnicodeEncodeError，而且常常正好发生在 except 分支里，把"优雅降级"变成整程序崩溃。
# 这里把标准输出/错误的编码错误策略改成 replace，打不出的字符变成 '?'，不再抛异常。
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(errors="replace")
    except Exception:
        pass


USER_HOME = os.path.expanduser("~")
CONFIG_DIR = os.path.join(USER_HOME, ".cf_assistant")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")

DEFAULT_CONFIG = {
    "current_provider": "DeepSeek-官方",
    "custom_providers": {
        "DeepSeek-官方": {
            "base_url": "https://api.deepseek.com/v1",
            "api_key": "",
            "model": "deepseek-chat"
        }
    },
    "background_image": "",
    "chat_mode": "single",
    "context_length": 4,
    "input_height": 120,
    "ui_scale": 1.35,
    "font_scale": 1.0,
    "lorebook_mode": "smart",
    "lorebook_max_chars": 1200,
    "selected_lorebooks": [],
    "ui_theme": "midnight",
    "bg_preset": "theme",
    "pet_enabled": True,      # 桌面悬浮小球
    "pet_scale": 1.0,         # 小球大小（0.75 ~ 1.5）
    "pet_pos": [],            # 上次停在屏幕哪儿
    "unlimited_memory": False,
    "enable_mad_style": True,
    "enable_madder_style": True,
    "enable_offend_style": True,
    "sessions": ["默认单聊"],
    "current_session": "默认单聊",
    "session_profiles": {
        "默认单聊": "未知，普通朋友，语气适中"
    },
    "session_backgrounds": {
        "默认单聊": ""
    },
    "personal_style": ""
}
def _repair_config(cfg):
    """把配置里类型不对的字段拉回默认值。

    配置文件是用户能手改的，UI 又假定 sessions 一定是列表、context_length 一定是数字；
    一个 {"sessions": null} 就能让界面启动即崩，所以这里统一兜住。
    """
    defaults = DEFAULT_CONFIG

    def want_str(key):
        if not isinstance(cfg.get(key), str):
            cfg[key] = defaults.get(key, "")

    def want_bool(key):
        if not isinstance(cfg.get(key), bool):
            cfg[key] = bool(defaults.get(key, False))

    def want_int(key, low, high):
        value = cfg.get(key)
        if isinstance(value, bool) or not isinstance(value, int):
            value = defaults.get(key, low)
        cfg[key] = max(low, min(high, value))

    # 会话列表：必须是「非空字符串」的列表
    sessions = cfg.get("sessions")
    if not isinstance(sessions, list):
        sessions = []
    cleaned = [s.strip() for s in sessions if isinstance(s, str) and s.strip()]
    seen = set()
    unique = []
    for s in cleaned:
        if s not in seen:
            seen.add(s)
            unique.append(s)
    cfg["sessions"] = unique or list(defaults["sessions"])

    want_str("current_session")
    if cfg["current_session"] not in cfg["sessions"]:
        cfg["current_session"] = cfg["sessions"][0]

    want_str("current_provider")
    want_str("personal_style")
    want_str("chat_mode")
    want_str("ui_theme")
    if cfg["ui_theme"] not in ("midnight", "graphite", "warm", "plum"):
        cfg["ui_theme"] = defaults.get("ui_theme", "midnight")
    want_str("bg_preset")
    if cfg["bg_preset"] not in ("theme", "navy", "graphite", "warm", "black"):
        cfg["bg_preset"] = defaults.get("bg_preset", "theme")
    want_int("context_length", 0, 50)
    want_int("input_height", 60, 600)
    want_int("lorebook_max_chars", 200, 6000)
    if str(cfg.get("lorebook_mode") or "smart").lower() not in ("smart", "full"):
        cfg["lorebook_mode"] = "smart"
    else:
        cfg["lorebook_mode"] = str(cfg.get("lorebook_mode")).lower()
    try:
        cfg["ui_scale"] = max(1.0, min(2.0, float(cfg.get("ui_scale") or 1.35)))
    except Exception:
        cfg["ui_scale"] = 1.35
    try:
        cfg["font_scale"] = max(0.85, min(1.4, float(cfg.get("font_scale") or 1.0)))
    except Exception:
        cfg["font_scale"] = 1.0
    for key in ("unlimited_memory", "enable_mad_style", "enable_madder_style",
                "enable_offend_style", "enable_web_search", "pet_enabled"):
        want_bool(key)

    # 桌面小球：大小夹在 0.75~1.5，位置必须是两个数字（也允许空表示还没摆过）
    try:
        cfg["pet_scale"] = max(0.75, min(1.5, float(cfg.get("pet_scale") or 1.0)))
    except Exception:
        cfg["pet_scale"] = 1.0
    pos = cfg.get("pet_pos")
    if not (isinstance(pos, list) and len(pos) == 2
            and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in pos)):
        cfg["pet_pos"] = []

    # provider 表：每项必须是含 base_url/api_key/model 的字典
    providers = cfg.get("custom_providers")
    fixed_providers = {}
    if isinstance(providers, dict):
        for name, p in providers.items():
            if not isinstance(name, str) or not name.strip() or not isinstance(p, dict):
                continue
            fixed_providers[name] = {
                "base_url": str(p.get("base_url") or ""),
                "api_key": str(p.get("api_key") or ""),
                "model": str(p.get("model") or ""),
            }
    cfg["custom_providers"] = fixed_providers or copy.deepcopy(defaults["custom_providers"])
    if cfg["current_provider"] not in cfg["custom_providers"]:
        cfg["current_provider"] = next(iter(cfg["custom_providers"]))

    # 两张 str→str 的表
    for key in ("session_profiles", "session_backgrounds"):
        table = cfg.get(key)
        if not isinstance(table, dict):
            table = {}
        cfg[key] = {str(k): str(v) for k, v in table.items() if isinstance(k, str)}

    # 勾选的世界书列表
    books = cfg.get("selected_lorebooks")
    if not isinstance(books, list):
        books = []
    cfg["selected_lorebooks"] = [b for b in books if isinstance(b, str) and b.strip()]

    return cfg


def load_config():
    try:
        if not os.path.exists(CONFIG_DIR):
            os.makedirs(CONFIG_DIR)
        if not os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(DEFAULT_CONFIG, f, indent=4, ensure_ascii=False)
            return copy.deepcopy(DEFAULT_CONFIG)
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            user_config = json.load(f)
        if not isinstance(user_config, dict):
            raise ValueError("配置根节点不是 JSON 对象")
            
        if "cloud" in user_config or "campus" in user_config or "local" in user_config:
            print("🔄 检测到旧版配置，正在自动迁移...")
            new_config = copy.deepcopy(DEFAULT_CONFIG)
            if "cloud" in user_config and user_config["cloud"].get("api_key"):
                new_config["custom_providers"]["DeepSeek-官方"] = user_config["cloud"]
            if "campus" in user_config and user_config["campus"].get("api_key"):
                new_config["custom_providers"]["交大校园-视觉"] = user_config["campus"]
            if "local" in user_config:
                new_config["custom_providers"]["本地-Ollama"] = user_config["local"]
            for key in ["background_image", "chat_mode", "context_length", "unlimited_memory", 
                        "enable_mad_style", "enable_madder_style", "enable_offend_style", 
                        "sessions", "current_session", "session_profiles", "personal_style"]:
                if key in user_config:
                    new_config[key] = user_config[key]
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(new_config, f, indent=4, ensure_ascii=False)
            return _repair_config(new_config)

        merged_config = copy.deepcopy(DEFAULT_CONFIG)
        for key in merged_config:
            if key in user_config:
                if isinstance(merged_config[key], dict) and isinstance(user_config[key], dict):
                    merged_config[key].update(user_config[key])
                else:
                    merged_config[key] = user_config[key]
        return _repair_config(merged_config)
    except Exception as e:
        print(f"❌ 读取配置失败: {e}")
        # 先把损坏的配置备份下来，否则下一次保存会用默认值把它整个覆盖掉
        try:
            backup_corrupt_file(CONFIG_FILE)
        except Exception:
            pass
        return copy.deepcopy(DEFAULT_CONFIG)

def save_config(new_config):
    try:
        if not os.path.exists(CONFIG_DIR):
            os.makedirs(CONFIG_DIR)
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(new_config, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"❌ 保存配置失败: {e}")

_ILLEGAL_CHARS = '<>:"/\\|?*'


def _session_slug(session_name):
    """把会话名变成安全的文件名主干。

    规则：空白 → 下划线（否则「测试 1」和「测试1」会撞同一个文件）；
    非法字符/控制字符直接丢掉；一旦发生过替换或丢弃，就补 6 位哈希，
    保证不同会话名不会映射到同一个文件。
    """
    raw = str(session_name or "")
    chars = []
    changed = False
    for c in raw:
        if c.isspace():
            chars.append("_")
            changed = True
        elif c in _ILLEGAL_CHARS or ord(c) < 32:
            changed = True
        else:
            chars.append(c)
    base = "".join(chars).strip(" .")
    if not base:
        base = "default"
        changed = True
    if changed:
        base = f"{base}_{hashlib.sha1(raw.encode('utf-8')).hexdigest()[:6]}"
    return base


def _legacy_session_slug(session_name):
    """v3.1 之前的取名方式（空白会被吞掉），只用于迁移老文件。"""
    clean = "".join([c for c in str(session_name or "") if c.isalnum() or c in ['_', '-', '\u4e00-\u9fa5']])
    return clean or "default"


def get_session_file(session_name, file_type):
    slug = _session_slug(session_name)
    path = os.path.join(CONFIG_DIR, f"{file_type}_{slug}.json")
    # 老版本文件名没有哈希后缀：第一次访问时复制一份过来，老文件保持不动，
    # 这样即使两个会话以前共用一个文件，也不会有人突然丢记录。
    legacy = os.path.join(CONFIG_DIR, f"{file_type}_{_legacy_session_slug(session_name)}.json")
    if not os.path.exists(path) and legacy != path and os.path.exists(legacy):
        try:
            shutil.copy2(legacy, path)
            print(f"📄 已迁移旧记录：{os.path.basename(legacy)} → {os.path.basename(path)}")
        except Exception as e:
            print(f"⚠️ 迁移旧记录失败：{e}")
    return path

def backup_corrupt_file(file_path):
    """文件损坏时，先把损坏的文件备份为 原名.bak_时间戳，避免数据直接丢光。"""
    try:
        if os.path.exists(file_path):
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            backup_path = f"{file_path}.bak_{timestamp}"
            os.rename(file_path, backup_path)
            print(f"⚠️ 检测到损坏的 JSON 文件，已备份为：{backup_path}")
    except Exception as e:
        print(f"⚠️ 备份损坏文件失败: {e}")

