# Cf 助手 / ck-assistant
# Copyright (c) 2026 Wei Qiguang (weijeff114)
# SPDX-License-Identifier: GPL-3.0-only
"""一键自检（不联网、不花钱、不写真实配置）。

用法（在仓库根目录）：
    python tests/smoke.py

它会把工程的真实代码跑一遍，覆盖：语法编译、模块导入、配置脏数据自愈、
会话文件名、历史记录脏数据、引擎 prompt 组装、网页版鉴权与 Key 打码。
任何一项失败都会打印 [FAIL] 并以退出码 1 结束，方便以后改完代码自查。
"""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.join(os.path.dirname(HERE), "ck_assistant_v3.0")
sys.path.insert(0, APP_DIR)

FAILED = []


def check(name, condition, detail=""):
    if condition:
        print(f"[ OK ] {name}")
    else:
        print(f"[FAIL] {name}  {detail}")
        FAILED.append(name)


def main():
    # ---------- 1. 语法 ----------
    import py_compile
    targets = [f for f in sorted(os.listdir(APP_DIR)) if f.endswith(".py")]
    bad = []
    for f in targets:
        try:
            py_compile.compile(os.path.join(APP_DIR, f), doraise=True)
        except Exception as exc:
            bad.append(f"{f}: {exc}")
    check(f"py_compile 通过（{len(targets)} 个文件）", not bad, "; ".join(bad))

    # ---------- 2. 隔离出一个临时配置目录 ----------
    tmp = tempfile.mkdtemp(prefix="cf_smoke_")
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    import engine
    import engine_config

    for mod in (engine_config, engine):
        if hasattr(mod, "CONFIG_DIR"):
            mod.CONFIG_DIR = tmp
        if hasattr(mod, "CONFIG_FILE"):
            mod.CONFIG_FILE = os.path.join(tmp, "config.json")

    # ---------- 3. 导入 ----------
    try:
        import api  # noqa: F401
        import ui
        import ui_settings  # noqa: F401
        import ui_worker  # noqa: F401
        check("模块导入通过", True)
    except Exception as exc:
        check("模块导入通过", False, repr(exc))
        print("\n导入都失败了，后面的检查跳过。")
        return finish()

    # ---------- 4. 配置脏数据自愈 ----------
    dirty = {
        "sessions": None,
        "current_session": "不存在的会话",
        "context_length": "八",
        "current_provider": "不存在的厂商",
        "custom_providers": {"坏数据": "不是字典", "正常的": {"base_url": " https://x/v1 ", "api_key": 123}},
        "selected_lorebooks": "不是列表",
    }
    with open(os.path.join(tmp, "config.json"), "w", encoding="utf-8") as fh:
        json.dump(dirty, fh, ensure_ascii=False)
    cfg = engine_config.load_config()
    check("sessions 被修成非空列表", isinstance(cfg["sessions"], list) and cfg["sessions"])
    check("current_session 落回列表内", cfg["current_session"] in cfg["sessions"])
    check("context_length 被修成整数", isinstance(cfg["context_length"], int))
    check("坏 provider 被丢掉、好 provider 保留", "坏数据" not in cfg["custom_providers"] and "正常的" in cfg["custom_providers"])
    check("provider 的 api_key 被转成字符串", isinstance(cfg["custom_providers"]["正常的"]["api_key"], str))
    check("current_provider 落回已有厂商", cfg["current_provider"] in cfg["custom_providers"])
    check("selected_lorebooks 被修成列表", isinstance(cfg["selected_lorebooks"], list))

    # 根节点不是对象时：备份 + 回默认
    with open(os.path.join(tmp, "config.json"), "w", encoding="utf-8") as fh:
        json.dump([1, 2, 3], fh)
    cfg2 = engine_config.load_config()
    backups = [n for n in os.listdir(tmp) if n.startswith("config.json.bak_")]
    check("配置根节点类型错误时回默认并备份", isinstance(cfg2, dict) and bool(backups))

    # ---------- 5. 会话文件名 ----------
    a = engine_config.get_session_file("测试 1", "history")
    b = engine_config.get_session_file("测试1", "history")
    c = engine_config.get_session_file("😀", "history")
    check("「测试 1」与「测试1」不再共用文件", a != b, f"{a} vs {b}")
    check("纯 emoji 会话名有可用文件名", c.endswith(".json") and os.path.basename(c) != "history_.json")
    check("同名重复调用结果稳定", engine_config.get_session_file("测试 1", "history") == a)

    # ---------- 6. 历史记录脏数据 ----------
    path = engine_config.get_session_file("脏历史", "history")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"不是": "列表"}, fh, ensure_ascii=False)
    check("history 不是列表时返回空列表", engine.load_history("脏历史") == [])
    check("脏 history 被备份", any(n.startswith("history_脏历史.json.bak_") for n in os.listdir(tmp)))

    with open(path, "w", encoding="utf-8") as fh:
        json.dump([{"time": "2026-01-01 00:00", "input": "hi"}, "字符串", {"缺字段": 1}], fh, ensure_ascii=False)
    records = engine.load_history("脏历史")
    check("history 里的坏条目被过滤", len(records) == 1 and records[0]["input"] == "hi")
    check("老记录自动补 full_input/result", records[0]["full_input"] == "hi" and records[0]["result"] == {})

    # ---------- 7. 世界书脏数据 ----------
    book_path = engine.get_lorebook_path("坏书")
    with open(book_path, "w", encoding="utf-8") as fh:
        json.dump({"name": "坏书", "terms": ["不是字典"]}, fh, ensure_ascii=False)
    book = engine.load_lorebook("坏书")
    check("知识包 terms 不是字典时被修成空字典", book["terms"] == {})
    check("坏知识包仍可继续加词条", engine.add_lorebook_term("坏书", "a", "b") and engine.load_lorebook("坏书")["terms"] == {"a": "b"})

    with open(book_path, "w", encoding="utf-8") as fh:
        fh.write("{ 这不是 json")
    check("知识包 JSON 坏掉时返回空书", engine.load_lorebook("坏书")["terms"] == {})
    check("坏知识包被备份", any(n.startswith("坏书.json.bak_") for n in os.listdir(os.path.dirname(book_path))))

    # ---------- 8. 引擎 prompt 组装 ----------
    class FakeClient:
        class chat:
            class completions:
                @staticmethod
                def create(**kwargs):
                    FakeClient.last = kwargs
                    msg = type("M", (), {"content": '{"replies":["a","b"],"reason":"r"}'})()
                    return type("R", (), {"choices": [type("C", (), {"message": msg})()]})()

    engine.get_client = lambda: (FakeClient(), "fake-model")
    engine_config.load_config = lambda: {
        **engine_config.DEFAULT_CONFIG,
        "custom_providers": {"p": {"base_url": "https://x/v1", "api_key": "k", "model": "m"}},
        "current_provider": "p",
        "sessions": ["默认单聊"],
        "current_session": "默认单聊",
    }
    engine_config.get_client = engine.get_client
    engine.web_search = lambda q, max_results=3: [{"title": "梗", "body": "这是梗的解释", "href": "http://x"}]

    result = engine.analyze_chat(
        "对方：在吗", "默认单聊",
        extra_options={"scenario": "初次使用", "use_web_search": True, "selected_lorebooks": []},
    )
    prompt = str(FakeClient.last.get("messages", ""))
    check("analyze_chat 正常返回", isinstance(result, dict) and "replies" in result, repr(result)[:120])
    check("情景模拟被注入 prompt", "初次使用" in prompt)
    check("联网查梗结果被注入 prompt", "这是梗的解释" in prompt)

    # ---------- 9. 网页版鉴权 + Key 打码 ----------
    try:
        from fastapi.testclient import TestClient
        client = TestClient(api.app)

        api.REQUIRE_TOKEN = False
        resp = client.get("/api/config")
        body = resp.json()
        cfg_keys = [p.get("api_key") for p in (body.get("custom_providers") or {}).values()]
        check("本机无需口令即可访问 /api/config", resp.status_code == 200)
        check("返回的 api_key 全部被打码", all(k in ("", api.MASK) for k in cfg_keys), str(cfg_keys))

        api.REQUIRE_TOKEN = True
        api.WEB_TOKEN = "smoke-token"
        check("开鉴权后无 token 返回 401", client.get("/api/config", headers={"X-Auth-Token": ""}).status_code == 401)
        check("开鉴权后错 token 返回 401", client.get("/api/config", headers={"X-Auth-Token": "wrong"}).status_code == 401)
        check("开鉴权后对 token 返回 200", client.get("/api/config", headers={"X-Auth-Token": "smoke-token"}).status_code == 200)
    except Exception as exc:
        check("网页版鉴权与打码", False, repr(exc))

    # ---------- 10. GUI 构建 ----------
    try:
        from PyQt5.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        window = ui.CfWindow()
        opts = set(window.get_extra_options().keys())
        check("主窗口可构建", window.width() > 0)
        check("get_extra_options 只含真实接线的开关", opts == {"scenario", "selected_lorebooks", "use_web_search"}, str(opts))
        check("流式输出控件已移除", not hasattr(window, "stream_check"))
        del window
        del app
    except Exception as exc:
        check("GUI 构建", False, repr(exc))


    # ---------- 11. 测试连接 / 单实例 ----------
    try:
        ok, msg = engine.probe_provider("http://127.0.0.1:9/v1", "sk-test", "m", timeout=1)
        check("测试连接：连不上时给出人话", ok is False and "连不上" in msg, msg)
        ok, msg = engine.probe_provider("api.deepseek.com/v1", "sk-test", "m", timeout=1)
        check("测试连接：地址缺协议头会拦下来", ok is False and "http" in msg, msg)
        ok, msg = engine.probe_provider("https://api.deepseek.com/v1", "", "m", timeout=1)
        check("测试连接：空 Key 会拦下来", ok is False and "Key" in msg, msg)
        src = open(os.path.join(APP_DIR, "main.py"), encoding="utf-8").read()
        check("单实例锁已接入", "QLocalServer" in src and "_SINGLE_KEY" in src)
    except Exception as exc:
        check("测试连接/单实例", False, repr(exc))


    # ---------- 12. 界面缩放 / 字号 ----------
    try:
        import theme

        s100 = theme.build_qss(1.0)
        s130 = theme.build_qss(1.3)
        check("字号倍率会改样式表", "font-size: 13px" in s100 and "font-size: 17px" in s130)
        check("字号倍率超出范围会被夹住", theme.set_font_scale(5) == 1.6)
        theme.set_font_scale(1.0)
        check("默认界面缩放是 1.35", abs(float(engine_config.DEFAULT_CONFIG["ui_scale"]) - 1.35) < 0.01)
    except Exception as exc:
        check("界面缩放/字号", False, repr(exc))

    # ---------- 13. 重试 / 超时 / 流式进度 / 历史单条删除 ----------
    try:
        import inspect

        check("请求超时放宽到 60 秒", float(engine.API_TIMEOUT) >= 60)
        r429 = type("E", (Exception,), {})
        e429 = r429("429 Too Many Requests")
        e401 = r429("401 Unauthorized")

        class _Status(Exception):
            status_code = 429

        class _Auth(Exception):
            status_code = 401

        check("429 会重试", engine._is_retryable(_Status("429")) is True)
        check("401 不重试", engine._is_retryable(_Auth("401")) is False)
        params = inspect.signature(engine.analyze_chat).parameters
        check("analyze_chat 支持进度回调", "on_progress" in params and "on_retry" in params)

        engine.save_history("待删的第一条", {"replies": []}, "删除测试")
        engine.save_history("待删的第二条", {"replies": []}, "删除测试")
        n0 = len(engine.load_history("删除测试"))
        ok = engine.delete_history_item("删除测试", 0)
        after = engine.load_history("删除测试")
        check("单条历史可以删除", ok is True and len(after) == n0 - 1, f"{n0}->{len(after)}")
        check("删除越界返回 False", engine.delete_history_item("删除测试", 99) is False)
    except Exception as exc:
        check("重试/流式/历史删除", False, repr(exc))

    # ---------- token 统计 ----------
    try:
        import usage as usage_stats

        usage_stats.USAGE_FILE = os.path.join(tmp, "usage.json")
        usage_stats.clear()
        d1 = usage_stats.record(100, 20, "m1", "会话A")
        usage_stats.record(300, 40, "m2", "会话B")
        t = usage_stats.today()
        s7 = usage_stats.summary(7)
        check("token 统计按天累计", t.get("p") == 400 and t.get("c") == 60 and t.get("calls") == 2, f"{t}")
        check("token 统计 7 天汇总", s7.get("prompt") == 400 and s7.get("total_calls") == 2, f"{s7}")
        check("token 估算函数可用", usage_stats.estimate_tokens("一二三四五六七八九十") > 0)
        check("token 格式化 1.2k", usage_stats.fmt(1234) == "1.2k" and usage_stats.fmt(999) == "999")
        usage_stats.clear()
        check("token 统计可清空", usage_stats.today().get("calls") == 0)
    except Exception as exc:
        check("token 统计", False, repr(exc))

    # ---------- 世界书智能注入 ----------
    try:
        engine.save_lorebook({
            "name": "冒烟书",
            "description": "冒烟用书",
            "terms": {"源石": "泰拉矿物", "罗德岛": "组织", "冷门词": "不该出现"},
        })
        cfg = engine.load_config()
        cfg["selected_lorebooks"] = ["冒烟书"]
        cfg["lorebook_mode"] = "smart"
        cfg["lorebook_max_chars"] = 1200
        engine.save_config(cfg)
        hit = engine.lorebook_prompt_for("冒烟书", chat_text="源石病发作了，罗德岛很忙")
        miss = engine.lorebook_prompt_for("冒烟书", chat_text="今天天气不错")
        check("世界书命中词条才注入", ("源石" in hit) and ("罗德岛" in hit) and ("冷门词" not in hit))
        check("世界书没命中时只留背景", ("源石" not in miss) and ("冒烟用书" in miss))
        check("词条值能渲染成人话", "泰拉矿物" in hit and "{" not in hit.split("源石")[1][:20])
        cfg["lorebook_mode"] = "full"
        engine.save_config(cfg)
        full = engine.lorebook_prompt_for("冒烟书", max_terms=3)
        check("full 模式注入整本", "冷门词" in full)
        cfg["lorebook_mode"] = "smart"
        cfg["selected_lorebooks"] = []
        engine.save_config(cfg)
    except Exception as exc:
        check("世界书智能注入", False, repr(exc))

    check("配置默认含世界书与选中列表", "selected_lorebooks" in engine.DEFAULT_CONFIG and "lorebook_mode" in engine.DEFAULT_CONFIG)

    # 表情素材（8 张）与文案字典必须一一对应
    _assets = os.path.join(os.path.dirname(os.path.abspath(ui.__file__)), "assets")
    check(
        "八张表情素材齐全，且 MASCOT_TEXT 一一对应",
        sorted(ui.MASCOT_FILES) == sorted(ui.MASCOT_TEXT)
        and len(ui.MASCOT_FILES) == 8
        and all(os.path.exists(os.path.join(_assets, v)) for v in ui.MASCOT_FILES.values()),
        f"{sorted(ui.MASCOT_FILES)}",
    )

    # 桌面小球：能构造、有气泡、配置项齐全
    try:
        import pet as _pet

        from PyQt5.QtCore import Qt as _Qt
        from PyQt5.QtWidgets import QApplication as _QA

        _app = _QA.instance() or _QA([])
        _pw = _pet.PetWindow(state_provider=lambda: "think", scale=1.0)
        _pw.setAttribute(_Qt.WA_DontShowOnScreen, True)
        _pw.show()
        _app.processEvents()
        _pw.set_state("think")
        _pw.show_bubble("分析中…")
        _app.processEvents()
        check(
            "桌宠：窗口高度含气泡区、状态可切换",
            _pw.height() >= _pw.width() and _pw._state == "think" and _pw._tip.text() == "分析中…",
            f"{_pw.width()}x{_pw.height()}",
        )
        _pw.close()
    except Exception as exc:  # noqa: BLE001
        check("桌宠：窗口高度含气泡区、状态可切换", False, repr(exc))

    check(
        "配置默认含桌宠项，且缩放被夹到 0.75~1.5",
        ("pet_enabled" in engine.DEFAULT_CONFIG and "pet_scale" in engine.DEFAULT_CONFIG)
        and __import__("engine_config")._repair_config({"pet_scale": 9.9})["pet_scale"] == 1.5,
    )

    shutil.rmtree(tmp, ignore_errors=True)
    return finish()


def finish():
    print()
    if FAILED:
        print(f"❌ {len(FAILED)} 项失败：{', '.join(FAILED)}")
        return 1
    print("✅ 全部通过")
    return 0


    check(
        "八张表情素材齐全，且 MASCOT_TEXT 一一对应",
        (lambda: (
            sorted(ui.MASCOT_FILES) == sorted(ui.MASCOT_TEXT)
            and len(ui.MASCOT_FILES) == 8
            and all(
                os.path.exists(os.path.join(APP, "assets", v))
                for v in ui.MASCOT_FILES.values()
            )
        ))(),
    )

if __name__ == "__main__":
    sys.exit(main())
