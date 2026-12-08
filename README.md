# Cf 助手 · ck-assistant

把一段聊天记录（或聊天截图）丢进去，让模型告诉你**局势、对方真实意图、好感度、危险等级、以及下一句该怎么回**——一个给自己用的"聊天军师"。

桌面悬浮窗、网页、Galgame 三种界面，共用同一颗大脑（`engine.py`）。

当前版本：**v3.1**（代码目录仍叫 `ck_assistant_v3.0`，沿用旧路径，免得桌面快捷方式和 bat 失效）。

> **下载**：不想 clone 整个仓库的话，直接去 [Releases](https://github.com/weijeff114/ck-assistant/releases/latest) 下 `cf-assistant-v3.1.zip`（1.4 MB，只含当前版本 + 启动脚本 + 说明书，解压即用）。
>
> 连 Python 都不想装？下 `cf-assistant-v3.1-exe.zip`（约 70 MB，单文件 `Cf助手.exe`，双击即用，无需任何环境）。这是 PyInstaller 打的未签名包，Windows 首次运行会弹「已保护你的电脑」——点「更多信息 → 仍要运行」即可；这是未签名程序的通用提示，不是报毒。介意的话用源码版。

<p align="center">
<img src="ck_assistant_v3.0/assets/mascot-anime.png" width="210" alt="吉祥物">
</p>

> 吉祥物：穿着猫头鹰连帽衫的 Q 版小助手（抱着手机，随时帮你看聊天）。配色跟界面同一套：奶白 / 矢车菊蓝 / 深藏青。

![主界面](ck_assistant_v3.0/docs/main-window.png)

> 主界面：贴聊天记录 → 开始分析。结果区可以滚动，回复按风格分色，右下角可拉伸窗口。

![分析结果](ck_assistant_v3.0/docs/main-window-result.png)

> 分析结果：局势判断 / 好感度 / 危险等级 / 最佳动作 / 三种回法（各带一句"对方会怎么回"的预测）。

<p>
<img src="ck_assistant_v3.0/docs/settings-dialog.png" width="70%" alt="设置页">
</p>

> 设置页：API 配置 / 个人风格克隆 / 外观 / 高级 / 会话与角色。

![吉祥物表情](ck_assistant_v3.0/docs/mascot-states.png)

> 八种表情：启动打招呼、分析时思考、完成时按「好感度 / 危险等级」切高兴 / 得意 / 担心，复制成功眨眼、出错抱歉。

![Token 用量](ck_assistant_v3.0/docs/usage-panel.png)

> 每次分析花了多少 Token：今天 / 7 天 / 累计，明细带模型与会话。

![世界书预算](ck_assistant_v3.0/docs/settings-advanced.png)

![世界书表格](ck_assistant_v3.0/docs/lorebook-dialog.png)

![桌面小球](ck_assistant_v3.0/docs/pet-window.png)

## 它能做什么

| 功能 | 说明 |
|---|---|
| **战况分析** | 输入聊天记录或截图，输出「局势 / 真实意图 / 好感度 0–100 / 危险等级 / 最佳动作」 |
| **多风格回复** | 稳妥、幽默、高冷、发疯四档，可叠"发疯/更疯/攻击性"开关 |
| **对象设定** | 给每个人设写人设与关系，分析时自动注入 |
| **风格克隆** | 贴一段你以前的话，提取说话风格；也能填"个人风格"影响所有输出 |
| **世界书** | 多本知识包（词条 / 热度 / 关系 / 剧情），支持勾选启用、AI 编书、联网查梗 |
| **情景模拟** | 常见场景模板 + 自定义情景 |
| **存档** | 会话内多存档，随时回到某个节点 |
| **Token 用量** | 每次分析记下输入/输出 Token，「设置 → 用量」按天汇总 + 最近 30 次明细，可清空 |
| **四套主题 + 五种背景** | 午夜蓝 / 石墨灰 / 暖夜 / 暗紫，背景可选跟随主题、深蓝、石墨、暖夜、纯黑，切完即时预览 |
| **表格化的世界书** | 一条词条一行，直接改、加减行、上下移；想批量改还能切到 JSON 页，两边自动同步 |
| **省 Token 的世界书** | 默认只注入聊天里命中的词条（按出现次数排序），没命中就只给背景，还可设字数上限 |
| **桌面悬浮小球** | 108px 的小球常驻桌面：单击开合主窗口、双击进输入框、右键菜单能直接分析剪贴板，滚轮调大小 |
| **表情与提示** | 小助手有 **8 种表情**：平常 / 打招呼 / 思考 / 高兴 / 得意 / 担心 / 抱歉 / 眨眼，按场景自动切换；复制成功、分析完成会弹底部浮层 |

## 快速开始

要求：Windows + Python 3.10 以上（开发环境 3.14）。

```bash
cd ck_assistant_v3.0
pip install -r requirements.txt
python main.py          # 或双击 "2-日常启动（静默版）.bat"
```

首次运行会在 `~/.cf_assistant/config.json` 生成配置，默认 provider 是 DeepSeek（`https://api.deepseek.com/v1`，模型 `deepseek-chat`）。在界面右上角的设置里填自己的 API Key 即可，也可以直接改 JSON 里的 `custom_providers`。

## 三种形态

| 形态 | 启动 | 地址 / 入口 |
|---|---|---|
| 桌面悬浮窗 | `python main.py` | 无边框窗口 + 托盘，全局热键 |
| 网页版 | `python api.py` | <http://127.0.0.1:8000>（默认只听本机） |
| 网页版（局域网） | `python api.py --lan` | `http://电脑IP:8000/?token=...`（口令见启动日志） |
| Galgame 版 | `python api.py` | <http://127.0.0.1:8000/galgame> |

桌面版快捷键：`Ctrl+Shift+J` 分析剪贴板、`Ctrl+Shift+S` 截图分析、`Ctrl+Shift+Q` 退出。

> 网页版必须在 `ck_assistant_v3.0` 目录下启动（`api.py` 用 `__file__` 定位 `index.html` / `galgame.html`）。
> 默认只监听 `127.0.0.1`，别人的电脑连不上；要让手机访问就加 `--lan`，
> 启动日志会打印带 `?token=...` 的完整地址，第一次打开后浏览器会用 Cookie 记住口令。
> 网页里看到的 API Key 是打码的，改设置也不会把真实 Key 覆盖掉。

### 测试

```bash
python tests/smoke.py        # 56 项不联网自检（配置/GUI/接口）
pip install pytest && python -m pytest tests -q   # 20 个规则层单元测试
```

## 目录结构

```
ck_assistant_v3.0/     ← 当前版本（内含 v3.1），唯一在维护的目录
ck_assistant_v2.4/     ┐
ck_assistant_v2.3_sp/  │ 历史快照，仅作存档：每个版本是当时的一次
ck_assistant_v2.3/     │ 完整拷贝，互相之间没有共享代码
ck_assistant_v2.2/     │
ck_assistant_v2.1/     │
ck_assistant_v2.0/     │
ck_assistant_v1.0/     ┘
```

`ck_assistant_v3.0/` 里的文件：

| 文件 | 作用 |
|---|---|
| `engine.py` | 全部业务逻辑：调模型、解析 JSON、世界书、联网搜索、存档 |
| `engine_config.py` | 配置读写与迁移（`~/.cf_assistant/config.json`） |
| `main.py` | 桌面版入口（热键、托盘、单实例） |
| `ui.py` | 桌面版界面（PyQt5 无边框窗口 + 各弹窗） |
| `ui_settings.py` | 设置面板 |
| `ui_worker.py` | 子线程封装（联网查梗、AI 编书、提取风格不再卡界面） |
| `api.py` | FastAPI 后端，给网页版 / Galgame 版用 |
| `index.html` / `galgame.html` | 网页版 / Galgame 版前端 |
| `theme.py` | 配色令牌 + 全局 QSS（改配色只动这里） |
| `assets/` | 吉祥物四表情（`mascot*.png`）、窗口图标、下拉箭头 |
| `docs/` | 界面截图（`tests/screenshots.py` 生成，README 引用） |
| `_debug_logger.py` | 全局日志（`engine.py`、`main.py` 都依赖） |
| `requirements.txt` | 依赖清单 |
| `README.txt` | 面向使用者的详细中文说明（十二节，含排错与界面自定义） |
| `../tests/` | `smoke.py` 自检、`screenshots.py` 重出截图 |

## 数据存在哪

| 路径 | 内容 |
|---|---|
| `~/.cf_assistant/config.json` | provider、Key、模型、界面偏好（**明文 Key**） |
| `~/.cf_assistant/history_<会话>.json` | 每个会话的真实聊天记录 |
| `~/.cf_assistant/context_<会话>.json` | 前情提要 / 上下文 |
| `~/.cf_assistant/lorebooks/*.json` | 世界书 |

这些都在用户目录下，**不在仓库里**（`.gitignore` 已排除）。要备份就整个拷走 `~/.cf_assistant`；要分享代码注意别把 `config.json` 带上。

## 已知限制

- **代理不生效**：`engine.get_client()` 用 `trust_env=False` 的 httpx，系统代理 / `HTTP_PROXY` 环境变量对它无效。要过代理得改这一处或让 `base_url` 直连。
- **联网搜索靠兜底**：优先走 `duckduckgo_search` 库，部分网络（如校园网）会因 TLS 失败，自动落到 Bing 抓取；兜底拿到的是标题 + 摘要，链接未必能打开。
- **仅 Windows**：依赖 PyQt5 托盘与 `keyboard` 全局热键，没有跨平台适配。
- **世界书是 JSON 编辑器**：勾选、新建、AI 编书都能点，但词条内容要手写 JSON，没有表单界面。
- **没有流式输出**：界面是一次性出三个选项按钮，没有逐字渲染的位置；`engine.stream_reply` 留着没用。
- **网页版默认只对本机开放**：要手机访问必须 `--lan` 且带口令，口令存在 `~/.cf_assistant/web_token.txt`。
- **自检脚本覆盖有限**：`python tests/smoke.py` 能查语法/导入/配置自愈/会话名/历史脏数据/prompt 组装/网页鉴权/GUI 构建，但涉及真实模型的链路仍要手工冒烟。
- **单一权威**：桌面版把状态放在内存里，进程挂了未保存的分析就没了。

## 更新日志

- **Token 统计**：新增 `usage.py`，每次调用记录输入/输出 Token（优先取 API usage，无则按字符估算），「设置 → 用量」按天汇总并列出最近 30 次；分析完成的状态栏显示本次花费。
- **世界书省 Token**：`lorebook_prompt_for` 改为默认只注入聊天里命中的词条（按命中次数排序）+ 字数上限（默认 1200 字），没命中只给背景；高级设置里可切回整本注入。
- **修配置丢字段**：`selected_lorebooks` 之前不在默认配置里，导致「挂载到会话」的选择存了也读不回来，已补上。

- **表情扩充到 8 种**：新增打招呼（启动 3.5 秒）、得意（好感度 ≥ 80）、担心（危险等级 ≥ 7）、眨眼（复制成功）；完成浮层的文案和表情一起变。

- **错误分级与自动重试**：限流(429)、5xx、超时自动重试 3 次（1.5s / 3s 退避）；401/404 不重试，直接把原因翻译成中文返回。
- **流式进度**：nalyze_chat(..., on_progress=...) 用 stream=True 收流，界面实时显示「已收到 N 字」，重试时显示「第 N 次重试中…」。
- **历史记录可搜索、可删单条**：关键词/日期过滤，engine.delete_history_item() 支持按条删除。

### 2026-12 小步改进
- **外观设置新增「界面缩放 / 字号」**：界面缩放 1.00–2.00×（整窗放大，保存后点「立即重启」）；字号 0.85–1.40×（只放大文字，拖动即时生效）。也可改 `config.json` 的 `ui_scale` / `font_scale`，或设 `CF_UI_SCALE`。
- **设置页「测试连接」**：填完地址/Key/模型先测一发（1 token），几秒内给出人话结论——Key 无效(401)、模型名或地址不对(404)、限流或余额不足(429)、连不上服务器、地址缺协议头。不用保存也不用真分析一次。
- **单实例**：用 `QLocalServer` 做进程锁，重复双击只会把已有窗口叫到前台（以前会开多个、互相抢 `Ctrl+Shift+J/S/Q`）。
- **去掉 `ui <-> ui_settings` 的循环导入**：`hi_dpi_pixmap()` 移到 `theme.py`，两个对话框现在可以单独 import。
- `tests/smoke.py` 补 4 项（测试连接的报错映射、单实例是否在位），共 39 项。


### v3.1 修补（2026-12-06）

按一次独立代码审查（P0=0，P1 若干）修的，都是"用着用着会出事"的地方：

- **网页版安全默认**：`api.py` 默认只监听 `127.0.0.1`；要局域网访问加 `--lan`，此时强制口令（`?token=` / `X-Auth-Token` / Cookie）。`GET /api/config` 的 Key 一律打码，打码值写回时自动保留原 Key。CORS 从 `["*"]+credentials` 收紧到不开放跨域。
- **界面不再假死**：`ui_worker.Worker` 把「联网查梗」「AI 编书」「提取风格」三个同步网络调用挪到子线程，异常也会回到主线程弹提示（原来槽里一抛异常整个进程就 abort）。
- **`name is not defined`**：`ui_settings.py` 补 `extract_style_from_sample` 的 import —— 原来点「一键提取风格」必崩。
- **世界书路径穿越**：`engine.get_lorebook_path` 清洗文件名并校验 `realpath` 必须落在 `lorebooks/` 内。
- **配置不再被默认值污染**：`engine_config` 三处深拷贝（原来 `DEFAULT_CONFIG.copy()` 是浅拷贝，删掉的 provider 会复活）；损坏配置先备份成 `config.json.bak_时间戳` 再回退。
- **GBK 控制台不再炸**：`engine_config` 启动时把 stdout/stderr 的 `errors` 设为 `replace`，避免异常分支里 `print("❌…")` 再抛 `UnicodeEncodeError` 把错误吞掉。
- **会话名不再互相覆盖**：`get_session_file` 把空格转下划线并补 6 位哈希，「测试 1」和「测试1」不再共用 `history_测试1.json`；老文件自动复制迁移，原文件保留。
- **工具行三个开关**：`联网查梗` / `情景` 真正接进 `analyze_chat(extra_options=...)`（原来 `get_extra_options()` 没人调用）；`流式输出` 因界面无增量渲染位置而移除，`engine.stream_reply` 保留待用。
- **依赖封顶**：`requirements.txt` 每项加上界，避免 `pip install` 哪天装到破坏性大版本。
- **启动脚本**：`1-启动（自动检查环境）.bat` 改为直接 `pip install -r requirements.txt`（原来手写的依赖清单漏了 bs4 / duckduckgo_search）。
- **脏数据不再让界面崩**：新增 `engine_config._repair_config()`，`sessions: null`、`context_length: "八"`、provider 不是字典这些都会修回合法值（原来界面启动即 `TypeError`）；`engine._load_json_list()` 校验 history/context 形状，坏条目过滤、整份坏文件先备份再用空列表顶上。
- **`main.py` 三处收拾**：日志固定写到脚本同目录（原来跟着 cwd 跑）；重写任务在主线程先取好会话/心情（原来子线程里读 `QWidget`）；全局热键的退出改为 `app.quit()` + 2 秒看门狗，不再在 keyboard 线程里 `sys.exit()`。
- **启动脚本失败即停**：依赖装不上直接 `exit /b 1`，并加官方源重试，不再带着 ImportError 硬启动。
- **加了自检脚本**：`python tests/smoke.py`，39 项不联网检查，改完代码跑一遍就知道有没有砸东西。
- **界面重做**：新增 `theme.py`（一套颜色令牌 + 全局 QSS），主窗口和三张贴图对话框统一成深色中性 + 单一蓝色强调；去掉满屏 emoji 与七种荧光色，结果区改成可滚动（回复多了不再互相压叠），两行回复按钮不再被裁字，下拉框箭头换成自绘图标。截图脚本 `python tests/screenshots.py` 可重新生成 `docs/` 里的图。
- **吉祥物**：两只——扁平款猫头鹰（`assets/mascot.png`，用作窗口/任务栏/托盘图标，32px 也清晰）和二次元 Q 版（`assets/mascot-anime.png`，空态大图与 README 头图）；配色都从 `theme.py` 的令牌取值。
- **四张表情**：`mascot-anime/think/happy/sorry.png` 用同一张底图做脸部局部重绘（img2img + 椭圆 mask，denoise 0.62）得到，角色外形不会跑；接线在 `ui.py` 的 `MASCOT_FILES` / `MASCOT_TEXT` 与 `set_mascot(state)`，分析中切"思考"、失败切"抱歉"。
- **底部浮层**：`show_toast(text, state, msec)` 从下往上滑 12px 出现（160ms），1.6–2 秒后消失；复制成功、分析完成、重新生成完成三处触发。注意别用 `QGraphicsOpacityEffect` 做淡入——带图形特效的子控件在父窗口合成时会漏渲染（连 `grab()` 都截不到）。

### v3.1（2026-11-24）

- 清理：删掉 8 个 `*.bak_*` 备份、10 个临时补丁脚本，`.gitignore` 补规则
- 补回 Web 版：`api.py` + `index.html` + `galgame.html`（此前 README 教人跑 `python api.py`，但文件只存在于 v2.4）
- 世界书面板新增 **🔍 联网查梗** 按钮（只查不改书）
- 修 Bing 兜底正则：`<p class=...>` 导致摘要恒为空
- 新增 `requirements.txt`，补上缺失的 `beautifulsoup4` / `duckduckgo_search`
- `README.txt` 与代码对齐（安装、启动、世界书、查梗、代理说明）
- 界面版本号统一为 v3.1（窗口标题 / 托盘 / 就绪页 / 设置窗口 / 启动脚本）
- 移除内部交接文档（`HANDOVER.md`、`HANDOVER_DEV.md`、`WORK.txt`、`第三阶段转交说明书.txt`），仓库转为公开
- 以 **GPL-3.0** 开源，源码文件加 SPDX 头

### v3.0（2026-10）

- 三形态统一到一颗 `engine.py`；世界书、情景模拟、存档、风格克隆

## 许可

以 **GNU General Public License v3.0** 发布，完整条款见 [LICENSE](LICENSE)。

- **可以**：自由使用、修改、分发，包括商业用途
- **要求**：分发（含修改版）时必须以同样的 GPL-3.0 开源并附上源代码，保留版权与许可声明
- **不提供担保**：软件按"现状"提供

> 为什么是 GPL-3.0 而不是 MIT：本项目依赖 PyQt5，PyQt5 本身以 GPL v3 授权（商用需另购 Riverbank 商业许可）。选 GPL-3.0 与依赖的许可保持一致，不用在许可上打补丁。

Copyright (c) 2026 Wei Qiguang (weijeff114)
