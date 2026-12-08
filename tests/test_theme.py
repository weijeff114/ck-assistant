# -*- coding: utf-8 -*-
"""主题与背景预设的单元测试（不需要 GUI）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ck_assistant_v3.0"))

import theme


def test_theme_key_accepts_key_and_label():
    assert theme.theme_key("warm") == "warm"
    assert theme.theme_key("暖夜") == "warm"
    assert theme.theme_key("不存在的主题") == "midnight"
    assert theme.theme_key(None) == "midnight"


def test_set_theme_normalizes():
    assert theme.set_theme("石墨灰") == "graphite"
    assert theme.current_theme() == "graphite"
    theme.set_theme("midnight")


def test_each_theme_has_full_palette():
    for key in theme.THEME_ORDER:
        c = theme.colors(key)
        for field in ("bg_top", "bg_bottom", "panel", "border", "text", "muted", "accent"):
            assert c.get(field), (key, field)


def test_bg_gradient_follows_theme_or_preset():
    theme.set_theme("warm")
    assert theme.bg_gradient("theme") == (theme.colors("warm")["bg_top"], theme.colors("warm")["bg_bottom"])
    assert theme.bg_gradient("navy") == ("#0E1626", "#070B12")
    assert theme.bg_gradient("不存在") == theme.bg_gradient("theme")
    theme.set_theme("midnight")


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("全部通过")
