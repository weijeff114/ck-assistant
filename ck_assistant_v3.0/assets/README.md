# assets

界面用的图片资源。

| 文件 | 用途 |
|---|---|
| `mascot.png` | 512×512，扁平款猫头鹰（图标来源） |
| `mascot-anime.png` | 512×512，二次元 Q 版（空态大图 / README 头图） |
| `app-icon.png` / `app-icon-64.png` | 应用图标，窗口标题栏、任务栏、系统托盘都用它 |
| `chevron.png` | 下拉框箭头（QSS 里的 `image: url(...)`） |

## 吉祥物是怎么来的

用本地 Stable Diffusion（reForge + animagine-xl-4.0，SDXL）出的草稿，再手工抠图 + 调色，
让配色和 `theme.py` 里的令牌对上（奶白 `#F2F4F8`、主色 `#5B8CFF`、描边 `#1B2130`）。

出图用的提示词（记录在此，方便以后重出同一系列）：

```
masterpiece, best quality, solo, only one character, flat vector illustration,
thick dark navy outline, limited palette of cream white, cornflower blue and dark navy,
no shading, cute, friendly, centered, solid pure white background, no shadow, logo design,
a cute round owl mascot, cream white feathers, cornflower blue scarf around the neck,
big round eyes behind small round glasses, small dark navy beak, little folded wings,
sitting upright, full body, character fills the frame, clean simple lines
```

负面词：`multiple characters, character sheet, human, photorealistic, 3d render,
orange, yellow, gold, salmon, pink, teal, cyan, green, purple, brown, rainbow,
floating dots, sparkles, gradient background, shadow, text, watermark`

参数：1024×1024，Euler a，32 步，CFG 5.5。

调色/抠图流程（一次性脚本，没进仓库）：四角泛洪抠掉白底 → 按 HSV 粗分类成
"奶油白 / 蓝 / 深藏青"三档硬映射到上面三个色值 → 收边 1px → 裁到内容 → 缩放到 512。

## 二次元 Q 版（mascot-anime.png）

去掉了眼镜，瞳色换成猫头鹰式的琥珀金。提示词：

```
masterpiece, best quality, anime style, cel shading, chibi, cute, simple clean lines,
limited palette of cream white, cornflower blue, dark navy and warm amber,
looking at viewer, gentle smile, solid pure white background,
1girl, solo, chibi, wearing an owl hooded cape, the hood has two owl ear tufts
and two big round owl eye markings, cream white hair, big amber eyes, golden iris,
holding a smartphone, upper body, bookish, clever smile
```

负向里必须写：`glasses, eyewear, spectacles, goggles, sunglasses, blue eyes, red eyes, green eyes,`
`multiple characters, character sheet, grid, collage, shadow, gradient background`

处理方式（`postprocess_anime.py` 同逻辑）：
1. 纯白底泛洪抠图 → 收 1px
2. 最外圈像素刷成 `#1B2130`（否则深色界面上有一圈白边）
3. 底部按角色高度做平滑淡出（从 80% 起，高斯模糊 3px），解决半身像底部像被切一刀的问题

因为细节较多，只用于空态大图（190px）；32px 的图标仍用扁平款 `mascot.png`。
