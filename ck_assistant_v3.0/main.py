# Cf 助手 / ck-assistant
# Copyright (c) 2026 Wei Qiguang (weijeff114)
# SPDX-License-Identifier: GPL-3.0-only

# ================= 【终极护盾】强制屏蔽终端崩溃 =================
import sys
from _debug_logger import install_global_logging
import os
os.environ['PYTHONIOENCODING'] = 'utf-8'

class SafeWriter:
    """安全的输出流，防止终端不支持中文导致崩溃"""
    def __init__(self, filename):
        self.f = open(filename, 'a', encoding='utf-8')
    def write(self, text):
        try:
            if text.strip():
                self.f.write(text + "\n")
                self.f.flush()
        except Exception:
            pass
    def flush(self):
        try:
            self.f.flush()
        except Exception:
            pass
    @property
    def encoding(self):
        return 'utf-8'

# 将 print 的内容写入 cf_app_log.txt，不再输出到终端
# 用脚本所在目录的绝对路径，从别的目录启动也不会把日志写到奇怪的地方
# 打包成 exe 后 __file__ 指向临时解包目录，日志要落到 LOCALAPPDATA 才不会丢
if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.join(
        os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "CfAssistant"
    )
    try:
        os.makedirs(_BASE_DIR, exist_ok=True)
    except Exception:
        _BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    _BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_LOG_PATH = os.path.join(_BASE_DIR, "cf_app_log.txt")
_ICON_PATH = os.path.join(_BASE_DIR, "assets", "app-icon-64.png")
sys.stdout = SafeWriter(_LOG_PATH)
sys.stderr = SafeWriter(_LOG_PATH)
# ===============================================================

import pyperclip
import keyboard
import threading
import base64
import io
from PIL import ImageGrab, Image
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QApplication, QInputDialog
from PyQt5.QtCore import QObject, pyqtSignal, Qt
from ui import CfWindow, SettingsDialog
from engine import analyze_chat, load_config, save_history, clear_context, detect_missing_context

class ThreadBridge(QObject):
    open_settings = pyqtSignal()
    trigger_analysis = pyqtSignal()
    ask_context = pyqtSignal(str)
    update_ui = pyqtSignal(dict)
    stream_progress = pyqtSignal(int)

bridge = ThreadBridge()

install_global_logging()

# 高 DPI 屏（笔记本 2K/4K、Windows 缩放 125%/150%）上，默认的 1:1 渲染会让
# 界面显得很小。这两行必须在 QApplication 创建之前设置，Qt 才会按系统缩放
# 把 QSS 里的 px 当成「逻辑像素」放大。
try:
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
except Exception:
    pass

# 界面整体放大倍数：笔记本 2K 屏上 13px 的字太小，默认放大 1.35 倍。
# 想更大/更小：改 config.json 的 "ui_scale"，或设环境变量 CF_UI_SCALE=1.5
# （必须在 QApplication 创建之前写进环境，Qt 只会读一次）
try:
    _ui_scale = float(os.environ.get("CF_UI_SCALE") or
                      (load_config().get("ui_scale") or 1.35))
except Exception:
    _ui_scale = 1.35
_ui_scale = max(1.0, min(2.0, _ui_scale))
os.environ["QT_SCALE_FACTOR"] = ("%g" % _ui_scale)

# 字号倍率：只缩放文字，不改变控件尺寸（设置页拖动即时生效，这里管开局）
try:
    import theme as _theme

    _boot_cfg = load_config()
    _theme.set_font_scale(float(_boot_cfg.get("font_scale") or 1.0))
    _theme.set_theme(_boot_cfg.get("ui_theme", "midnight"))
except Exception:
    pass

app = QApplication(sys.argv)
if os.path.exists(_ICON_PATH):
    app.setWindowIcon(QIcon(_ICON_PATH))


def _mark_started():
    """写启动成功标记，脚本靠它判断窗口有没有起来。"""
    try:
        with open(os.path.join(_BASE_DIR, ".cf_started"), "w", encoding="utf-8") as _f:
            _f.write("ok")
    except Exception:
        pass


# ---------------- 单实例：已经有窗口在跑就把它叫到前台，自己退出 ----------------
_SINGLE_KEY = "cf-assistant-" + (os.environ.get("USERNAME") or "default")
from PyQt5.QtNetwork import QLocalSocket, QLocalServer

_probe = QLocalSocket()
_probe.connectToServer(_SINGLE_KEY)
if _probe.waitForConnected(300):
    _probe.write(b"show")
    _probe.flush()
    _probe.waitForBytesWritten(300)
    _probe.disconnectFromServer()
    _mark_started()          # 视为启动成功：已有实例在跑，脚本不用报错
    try:
        from _debug_logger import log
        log("检测到已有实例在运行，本次启动已退出，并把窗口叫到前台")
    except Exception:
        pass
    sys.exit(0)

_local_server = QLocalServer()
try:
    QLocalServer.removeServer(_SINGLE_KEY)   # 清掉上次异常退出留下的名字
except Exception:
    pass
_local_server.listen(_SINGLE_KEY)
window = CfWindow()
# 小屏 / 高缩放下别让窗口超出屏幕（超出的部分会被裁掉，看起来像界面坏了）
try:
    _avail = app.primaryScreen().availableGeometry()
    _w = min(window.width(), _avail.width() - 40)
    _h = min(window.height(), _avail.height() - 40)
    if _w != window.width() or _h != window.height():
        window.resize(_w, _h)
except Exception:
    pass
window.show()
_mark_started()

# 刚启动先打个招呼，3.5 秒后回到平常脸
try:
    from PyQt5.QtCore import QTimer as _QTimer

    window.set_mascot("greet")
    _QTimer.singleShot(
        3500,
        lambda: window.set_mascot("idle") if window._mascot_state == "greet" else None,
    )
except Exception:
    pass


def _focus_existing():
    """第二个实例点开时，把已有窗口叫到前台。"""
    try:
        while _local_server.hasPendingConnections():
            conn = _local_server.nextPendingConnection()
            try:
                conn.close()
            except Exception:
                pass
        window.showNormal()
        window.raise_()
        window.activateWindow()
    except Exception:
        pass


_local_server.newConnection.connect(_focus_existing)

# ===================== 桌面悬浮小球（桌宠） =====================
pet = None


def _pet_state():
    return getattr(window, "_mascot_state", "idle")


def _toggle_window():
    try:
        if window.isVisible() and not window.isMinimized():
            window.hide()
        else:
            window.showNormal()
            window.raise_()
            window.activateWindow()
    except Exception:
        pass


def _open_window():
    try:
        # 窗口如果被拖到比最小尺寸还小，布局会被压变形（边缘出现没画到的缝），先纠正
        try:
            mw, mh = window.minimumWidth(), window.minimumHeight()
            if window.width() < mw or window.height() < mh:
                window.resize(max(mw, window.width()), max(mh, window.height()))
        except Exception:
            pass
        window.showNormal()
        window.raise_()
        window.activateWindow()
        window.input_box.setFocus()
    except Exception:
        pass


def _analyze_clipboard():
    """小球右键：直接把剪贴板内容丢进输入框并开始分析。"""
    try:
        text = QApplication.clipboard().text().strip()
    except Exception:
        text = ""
    if not text:
        try:
            window.show_toast("剪贴板里没东西", "sorry", 1600)
        except Exception:
            pass
        return
    try:
        _open_window()
        window.input_box.setPlainText(text)
        trigger_analysis()
    except Exception:
        pass


def _hide_pet():
    global pet
    try:
        if pet is not None:
            pet.hide()
        from engine_config import load_config as _lc, save_config as _sc

        cfg = _lc()
        cfg["pet_enabled"] = False
        _sc(cfg)
    except Exception:
        pass


def _quit_from_pet():
    quit_app()


def _build_pet():
    from pet import PetWindow
    from engine_config import load_config as _load

    cfg = _load()
    w = PetWindow(
        state_provider=_pet_state,
        scale=cfg.get("pet_scale") or 1.0,
        pos=cfg.get("pet_pos") or None,
    )
    w.clicked.connect(_toggle_window)
    w.opened.connect(_open_window)
    w.analyze_requested.connect(_analyze_clipboard)
    w.hidden.connect(_hide_pet)
    w.quit_requested.connect(_quit_from_pet)
    try:
        from _debug_logger import log as _log

        _log('桌宠已创建 scale=%s pos=%s' % (cfg.get('pet_scale'), cfg.get('pet_pos')), level='info')
    except Exception:
        pass
    return w


def _main_window_hidden():
    """主窗口是不是处于「最小化 / 隐藏」状态。"""
    try:
        w = window
        if w is None:
            return True
        if not w.isVisible():
            return True
        return bool(w.isMinimized())
    except Exception:
        return False


def _apply_pet_enabled():
    """小球只在主窗口最小化/隐藏时出现；设置开关 1 秒内跟着生效。"""
    global pet
    try:
        from engine_config import load_config as _lc

        cfg = _lc()
        want = bool(cfg.get("pet_enabled", True))
        if not want:
            if pet is not None and pet.isVisible():
                pet.hide()
            return
        if not _main_window_hidden():
            if pet is not None and pet.isVisible():
                pet.hide()
            return
        if pet is None:
            pet = _build_pet()
        if not pet.isVisible():
            pet.show()
            pet.raise_()
    except Exception:
        try:
            from _debug_logger import log as _log

            _log('桌宠显示失败: %s' % traceback.format_exc(), level='warning')
        except Exception:
            pass


try:
    from PyQt5.QtCore import QTimer as _PetTimer

    _pet_timer = _PetTimer()
    _pet_timer.timeout.connect(_apply_pet_enabled)
    _pet_timer.start(400)
except Exception:
    pass


is_analyzing = False
current_chat_text = "" 
current_image_base64 = None


def _emit_progress(full_text):
    """模型边生成边回调：只把「已收到多少字」转给界面，JSON 原文不往外贴。"""
    try:
        bridge.stream_progress.emit(len(full_text or ""))
    except Exception:
        pass


def _emit_retry(attempt, delay, reason):
    """重试提示：临时把副标题换成「第 N 次重试」。"""
    try:
        bridge.stream_progress.emit(-attempt)
        from _debug_logger import log as _log
        _log("请求失败将重试第 %d 次（%.1fs 后）：%s" % (attempt, delay, reason))
    except Exception:
        pass


def open_settings():
    dialog = SettingsDialog(window)
    dialog.exec_()

def handle_ask_context(question):
    global is_analyzing
    text, ok = QInputDialog.getText(window, "补充情报", 
        f"军师提问：{question}\n\n请补充简短背景（直接回车可跳过）：")
    additional_info = text.strip() if ok and text.strip() else ""
    window.show_status("情报已补充，正在生成回复...")
    start_stage2(additional_info)

def update_ui_after_analysis(result):
    global current_chat_text, is_analyzing
    window.update_data(result)
    if "失败" not in result.get("surface_answer", "") and "检查" not in result.get("best_action", ""):
        save_history(current_chat_text, result, window.session_combo.currentText())
        if window.is_history_open:
            window.refresh_history_list()
        _u = result.get("_usage") or {}
        _tok = int(_u.get("total") or 0)
        if _tok:
            try:
                from usage import fmt as _fmt_tok

                _tok_txt = " · %s tokens%s" % (_fmt_tok(_tok), "（估算）" if _u.get("estimated") else "")
            except Exception:
                _tok_txt = ""
        else:
            _tok_txt = ""
        window.show_status("分析完成" + _tok_txt)
        # 按结果挑表情：危险高 → 担心；好感高 → 得意；其它 → 高兴
        try:
            _danger = int(result.get("danger_level") or 0)
        except Exception:
            _danger = 0
        try:
            _aff = int(result.get("affinity_score") or 0)
        except Exception:
            _aff = 0
        if _danger >= 7:
            _state = "worried"
            toast_text = "分析完成 · 这话有点危险，先降火"
        elif _aff >= 80:
            _state = "smug"
            toast_text = "分析完成 · 把握挺大，按第一条回"
        else:
            _state = "happy"
            toast_text = "重新生成完成 · 已存进历史" if result.get("_regenerated") else "分析完成 · 已存进历史"
        window.show_toast(toast_text, _state, 2000)
        window.clear_image()
    else:
        window.set_mascot("sorry")
        window.show_error_dialog(result.get("best_action", "未知错误"))
    is_analyzing = False

def start_stage2(additional_info):
    global is_analyzing, current_chat_text, current_image_base64
    config = load_config()
    session_name = window.session_combo.currentText()
    user_mood = window.mood_combo.currentText().strip()
    user_context = config.get("session_backgrounds", {}).get(session_name, "")
    # 界面控件只能在主线程读，先取出来再进子线程
    try:
        extra_options = window.get_extra_options()
    except Exception:
        extra_options = {}

    window.set_mascot("think")

    def stage2_run():
        global is_analyzing
        try:
            result = analyze_chat(current_chat_text, session_name, current_image_base64,
                                  user_mood, user_context, additional_info, feedback="",
                                  extra_options=extra_options,
                                  on_progress=_emit_progress,
                                  on_retry=_emit_retry)
            bridge.update_ui.emit(result)
        except Exception as e:
            bridge.update_ui.emit({"surface_answer": "分析失败", "replies": [], "best_action": str(e)})
        finally:
            is_analyzing = False

    threading.Thread(target=stage2_run).start()

def trigger_analysis():
    try:
        _trigger_analysis_impl()
    except Exception:
        import traceback
        try:
            from _debug_logger import log
            log('=== trigger_analysis 完整traceback ===', level='critical')
            log(traceback.format_exc(), level='critical')
        except Exception:
            pass
        window.show_status("分析异常，详情见 debug_log.txt", is_error=True)


def _trigger_analysis_impl():
    global is_analyzing, current_chat_image_base64
    try:
        from _debug_logger import log
        log('trigger_analysis_impl 被调用', level='debug')
        log('attempt1', level='debug')
        # 调用原实现
        _impl_body()
    except Exception:
        import traceback
        try:
            from _debug_logger import log
            log(traceback.format_exc(), level='critical')
        except Exception:
            pass
def _impl_body():
    global is_analyzing, current_chat_text, current_image_base64
    if is_analyzing:
        window.show_status("⏳ 正在分析中，请稍候...", is_error=True)
        return

    config = load_config()
    provider_name = config.get("current_provider", "DeepSeek-官方")
    providers = config.get("custom_providers", {})
    
    if provider_name not in providers:
        window.show_status("⚠️ API 配置不存在，请点击 ⚙️ 重新添加！", is_error=True)
        return
        
    cfg = providers[provider_name]
    if not cfg.get("base_url") or (not cfg.get("api_key") and "localhost" not in cfg.get("base_url", "") and "127.0.0.1" not in cfg.get("base_url", "")):
        window.show_status("⚠️ API 配置不完整，请点击 ⚙️ 补全地址或密钥！", is_error=True)
        return

    session_name = window.session_combo.currentText()
    chat_text = window.input_box.toPlainText().strip()
    
    current_image_base64 = None
    if window.current_image_base64:
        current_image_base64 = window.current_image_base64
    else:
        try:
            img = ImageGrab.grabclipboard()
            if isinstance(img, Image.Image):
                img.thumbnail((800, 800))
                buffered = io.BytesIO()
                if img.mode in ("RGBA", "P"): img = img.convert("RGB")
                img.save(buffered, format="JPEG", quality=75)
                current_image_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')
                window.set_image_preview(current_image_base64)
        except Exception as e:
            pass

    if not chat_text and not current_image_base64:
        chat_text = pyperclip.paste().strip()
    
    if not chat_text and not current_image_base64:
        window.show_status("⚠️ 请粘贴或输入聊天记录，或复制到剪贴板！", is_error=True)
        return

    current_chat_text = chat_text or "[图片分析]"
    user_mood = window.mood_combo.currentText().strip()
    
    is_analyzing = True
    window.show_status("🧠 军师正在评估局势...")

    window.set_mascot("think")

    def stage1_run():
        try:
            check_result = detect_missing_context(current_chat_text, session_name)
            if check_result.get("need_context"):
                bridge.ask_context.emit(check_result['question'])
            else:
                start_stage2("")
        except Exception as e:
            try:
                import traceback as _tb
                from _debug_logger import log
                log('=== detect_missing_context 异常(完整栈) ===', level='critical')
                log(_tb.format_exc(), level='critical')
            except Exception:
                pass
            start_stage2("")

    threading.Thread(target=stage1_run).start()

def handle_regenerate(reason):
    """🔄 重新生成：基于上次分析的聊天记录/图片 + 用户反馈，重跑一次分析。"""
    global is_analyzing
    if is_analyzing:
        window.show_status("⏳ 正在分析中，请稍候...", is_error=True)
        return
    if not current_chat_text and not current_image_base64:
        window.show_status("⚠️ 请先进行首次分析，再使用重新生成！", is_error=True)
        return

    is_analyzing = True
    window.show_status("🧠 正在根据您的反馈重写...")
    try:
        extra_options = window.get_extra_options()
    except Exception:
        extra_options = {}
    # 子线程里不能碰 QWidget，先在主线程取好
    config = load_config()
    session_name = window.session_combo.currentText()
    user_mood = window.mood_combo.currentText().strip()
    user_context = config.get("session_backgrounds", {}).get(session_name, "")

    window.set_mascot("think", "正在重写…", "同样的聊天，换个说法")

    def regen_run():
        global is_analyzing
        try:
            # 复用上次分析的聊天记录和图片，只替换 feedback
            result = analyze_chat(current_chat_text, session_name, current_image_base64,
                                  user_mood, user_context, additional_info="", feedback=reason,
                                  extra_options=extra_options,
                                  on_progress=_emit_progress,
                                  on_retry=_emit_retry)
            if isinstance(result, dict):
                result["_regenerated"] = True
            bridge.update_ui.emit(result)
        except Exception as e:
            bridge.update_ui.emit({"surface_answer": "重写失败", "replies": [],
                                   "best_action": "重写时出错：" + str(e)})
        finally:
            is_analyzing = False

    threading.Thread(target=regen_run, daemon=True).start()

window.regenerate_requested.connect(handle_regenerate)
window.analyze_requested.connect(trigger_analysis)
bridge.open_settings.connect(open_settings)
bridge.trigger_analysis.connect(trigger_analysis)
bridge.ask_context.connect(handle_ask_context)
bridge.update_ui.connect(update_ui_after_analysis)


def _on_stream_progress(value):
    if value >= 0:
        window.update_progress(value)
    else:
        window.update_progress(0, "第 %d 次重试中…" % (-value))


bridge.stream_progress.connect(_on_stream_progress)

def quit_app():
    """全局热键的钩子跑在 keyboard 的线程里，不能在那里 sys.exit()（只杀得掉那个线程）。
    交给 Qt 主线程退出；再用一个看门狗兜底，避免有模态框时退不干净。"""
    import os as _os
    import threading as _threading
    _threading.Timer(2.0, lambda: _os._exit(0)).start()
    app.quit()

keyboard.add_hotkey('ctrl+shift+j', lambda: bridge.trigger_analysis.emit())
keyboard.add_hotkey('ctrl+shift+s', lambda: bridge.open_settings.emit())
keyboard.add_hotkey('ctrl+shift+q', quit_app)

sys.exit(app.exec_())
