# Cf 助手 / ck-assistant
# Copyright (c) 2026 Wei Qiguang (weijeff114)
# SPDX-License-Identifier: GPL-3.0-only
"""规则层单元测试（pytest）。

这些函数全是纯逻辑（文本清洗、解析、世界书挑选、用量格式化），不联网、不碰 GUI，
跑一遍只要几十毫秒：

    pip install pytest
    python -m pytest tests -q

也可以不装 pytest 直接跑：

    python tests/test_engine.py
"""

import json
import os
import sys

import pytest

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ck_assistant_v3.0")
if APP not in sys.path:
    sys.path.insert(0, APP)

import engine  # noqa: E402


# ---------------------------------------------------------------- clean_json

def test_clean_json_fenced():
    raw = '```json\n{"a": 1}\n```'
    assert engine.clean_json(raw) == '{"a": 1}'


def test_clean_json_with_explanation():
    raw = '好的，这是结果：\n{"a": [1, 2], "b": "x"}\n以上。'
    assert engine.clean_json(raw) == '{"a": [1, 2], "b": "x"}'


def test_clean_json_empty_and_garbage():
    assert engine.clean_json("") == ""
    assert engine.clean_json(None) == ""
    assert engine.clean_json("完全没有大括号的一句话") == ""


def test_clean_json_fenced_without_language():
    assert engine.clean_json("```\n{\"k\": true}\n```") == '{"k": true}'


# ---------------------------------------------------------------- truncate_context

def test_truncate_context_short_untouched():
    text = "第一行\n第二行"
    assert engine.truncate_context(text, max_lines=5) == text


def test_truncate_context_keeps_tail():
    text = "\n".join("第%d行" % i for i in range(1, 11))
    out = engine.truncate_context(text, max_lines=3)
    assert out.startswith("……（前文省略）")
    assert out.endswith("第10行")
    assert "第9行" in out
    assert "第1行" not in out


# ---------------------------------------------------------------- parse_plain_text_replies

def test_parse_three_styles():
    raw = "【稳妥型】行啊，周六下午？\n【幽默型】我先看看钱包\n【高冷型】嗯，可以"
    replies = engine.parse_plain_text_replies(raw)
    styles = [r["style"] for r in replies]
    assert styles[:3] == ["稳妥型", "幽默型", "高冷型"]
    assert replies[0]["text"].startswith("行啊")
    assert all("prediction" in r for r in replies)


def test_parse_skips_meta_labels():
    raw = "【好感度】72\n【稳妥型】可以啊\n【危险等级】3"
    replies = engine.parse_plain_text_replies(raw)
    styles = [r["style"] for r in replies]
    assert "好感度" not in styles
    assert "危险等级" not in styles
    assert "稳妥型" in styles


def test_parse_single_block_fallback():
    raw = "就一句话，没有任何标签"
    replies = engine.parse_plain_text_replies(raw)
    assert len(replies) == 1
    assert replies[0]["text"] == raw


def test_parse_empty():
    replies = engine.parse_plain_text_replies("")
    assert isinstance(replies, list) and replies


# ---------------------------------------------------------------- stable_json_loads

def test_stable_json_loads_ok():
    assert engine.stable_json_loads('```json\n{"x": 2}\n```') == {"x": 2}


def test_stable_json_loads_bad():
    assert engine.stable_json_loads("不是 JSON") is None


# ---------------------------------------------------------------- 其他小工具

def test_known_scenarios_non_empty():
    items = engine.known_scenarios()
    assert isinstance(items, (list, tuple)) and len(items) > 0


def test_join_search_text_truncates():
    results = [{"title": "t", "body": "x" * 5000} for _ in range(3)]
    out = engine._join_search_text(results, max_chars=200)
    assert len(out) <= 260  # 允许尾部省略号


def test_usage_fmt_and_estimate():
    import usage

    assert usage.fmt(0) == "0"
    assert usage.fmt(980) == "980"
    assert usage.fmt(1200) == "1.2k"
    assert usage.fmt(1500000) == "1.50m"
    assert usage.estimate_tokens("") == 0
    assert usage.estimate_tokens("中文四字") == 3


# ---------------------------------------------------------------- 世界书挑选

@pytest.fixture()
def book_env(tmp_path, monkeypatch):
    """把知识包目录指到临时目录，并假装配置里是 smart 模式。"""
    monkeypatch.setattr(engine, "CONFIG_DIR", str(tmp_path))
    monkeypatch.setattr(engine, "load_config", lambda: {"lorebook_mode": "smart", "lorebook_max_chars": 1200})
    os.makedirs(os.path.join(str(tmp_path), "lorebooks"), exist_ok=True)
    book = {
        "name": "测试",
        "description": "测试用世界观",
        "terms": {
            "阿米娅": {"meaning": "罗德岛领袖", "source": "明日方舟"},
            "罗德岛": {"meaning": "制药公司", "source": "明日方舟"},
            "博士": "玩家的角色",
            "完全不会出现": "冷门词条",
        },
    }
    with open(os.path.join(str(tmp_path), "lorebooks", "测试.json"), "w", encoding="utf-8") as f:
        json.dump(book, f, ensure_ascii=False)
    return book


def test_lorebook_smart_only_hits(book_env):
    out = engine.lorebook_prompt_for("测试", chat_text="阿米娅今天又在罗德岛加班")
    assert "阿米娅" in out and "罗德岛" in out
    assert "博士" not in out
    assert "完全不会出现" not in out


def test_lorebook_smart_no_hit_keeps_desc_only(book_env):
    out = engine.lorebook_prompt_for("测试", chat_text="今天天气不错")
    assert "测试用世界观" in out
    assert "世界书词条" not in out


def test_lorebook_full_mode_includes_all(book_env, monkeypatch):
    monkeypatch.setattr(engine, "load_config", lambda: {"lorebook_mode": "full"})
    out = engine.lorebook_prompt_for("测试")
    for k in ("阿米娅", "罗德岛", "博士", "完全不会出现"):
        assert k in out


def test_lorebook_budget_truncates(book_env):
    out = engine.lorebook_prompt_for("测试", chat_text="阿米娅 罗德岛 博士", max_chars=60)
    assert len(out) < 200


def test_lorebook_dict_value_renders_meaning():
    assert "罗德岛领袖" in engine._term_text({"meaning": "罗德岛领袖", "source": "x"})


# ---------------------------------------------------------------- 词条表格 <-> 字典

def test_lorebook_rows_keeps_order_and_unwraps_dict():
    data = {"name": "x", "terms": {"甲": "一", "乙": {"meaning": "二", "source": "s"}, "丙": "{'meaning': '三'}"}}
    rows = engine.lorebook_rows(data)
    assert [r[0] for r in rows] == ["甲", "乙", "丙"]
    assert rows[0][1] == "一"
    assert "二" in rows[1][1]
    assert "三" in rows[2][1]


def test_lorebook_rows_tolerates_bad_input():
    assert engine.lorebook_rows(None) == []
    assert engine.lorebook_rows({"terms": "不是字典"}) == []


def test_lorebook_from_rows_skips_blank_and_dedups():
    rows = [("甲", "一"), ("  ", "空词条应跳过"), ("甲", "覆盖值"), ("乙", "二")]
    data = engine.lorebook_from_rows(rows, "  测试书  ", "背景")
    assert data["name"] == "测试书"
    assert list(data["terms"].keys()) == ["甲", "乙"]
    assert data["terms"]["甲"] == "覆盖值"


def test_lorebook_from_rows_empty_name_falls_back():
    assert engine.lorebook_from_rows([], "", "")["name"] == "默认"


if __name__ == "__main__":
    # 不装 pytest 时的极简 runner
    failed = 0
    for name, fn in sorted(globals().items()):
        if not name.startswith("test_") or not callable(fn):
            continue
        try:
            fn()
            print("[ OK ]", name)
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print("[FAIL]", name, type(exc).__name__, exc)
    print("失败", failed)
    sys.exit(0 if failed == 0 else 1)
