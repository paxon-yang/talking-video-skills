# 素材生成配方（2026-12-05 v1）

`xiaolin-expressions.md` 里标了 R 号的表达方式，素材照这里做。这些配方都在做积木（第五到第九批）时实际跑过，价钱是实扣的。

**花钱规矩**：做片流程里调用前，先把内容和预计花费报给用户，他同意了再调（项目铁律）。「小Lin 积木沉淀」那条线已经拿到长期授权，生图和视频都可以直接生成、事后报花费；其他线不适用。生图前可以先免费查价：`POST https://api.higgsfield.ai/estimate/<slug>`。

## 接口（Higgsfield 按量付费）

- 鉴权：`Authorization: Key <KEY_ID>:<KEY_SECRET>`（云端代理会自动注入，命令里写占位符就行）。
- 提交：`POST https://api.higgsfield.ai/<slug>`，JSON body；返回 `request_id`。
- 轮询：`GET https://api.higgsfield.ai/requests/<id>/status`，直到 `completed`；图在 `images[0].url`，视频在 `video.url`。偶尔会报 `model temporarily unavailable`，重试一次就好。

| 用途 | slug | 价钱 | 参数 |
|---|---|---|---|
| 生图（默认） | `alibaba/qwen-image-3/text-to-image` | $0.04 / 张 | `prompt`、`aspect_ratio`（`16:9` 出 1280×720，`9:16` 出 720×1280） |
| 改图（同一人物 / 同一只手换姿势） | `alibaba/qwen-image-3/edit` | $0.04 / 张 | `prompt` + `image_urls: [上一张的结果链接]` |
| 最便宜生图 | `z-image/turbo` | $0.015 / 张 | 质量一般，只做草图 |
| 贵的生图（别默认用） | Seedream 5.0 Pro | $0.108 / 张 | |
| 文生视频（默认） | `kling-video/v3.0/std/text-to-video` | 约 $0.0714 / 秒，5 秒约 $0.36 | `prompt`、`duration: 5`、`aspect_ratio: "16:9"`；出 1280×720、24fps |

Higgsfield 没有上传接口，所以**图生视频要用公网可访问的图片链接**（例如上一步生图返回的链接）；自己的本地图传不上去，就用文生视频。

## 配方

### R1 同一只手换物（一刀换一样东西）
用在：F3「从原料到成品」。
1. 文生第一张：`Photorealistic close-up of a hand holding <物件1> up against a clear blue sky, ..., no text`（16:9）。
2. 改图：把第一张的链接放进 `image_urls`，prompt 写「same hand, same angle, now holding <物件2>」。每换一样 $0.04，同一只手很稳。
3. rembg `isnet-general-use` 抠出手和物件，天空大字压在中间层（被手挡住下半）。

### R2 同画风卡通角色（多姿势）
用在：E1 卡通机柜、E3、F11 招式卡、D2 美漫崩溃人、H4 插画人物。
1. 文生：`Pixar-style 3D cartoon character of <主体，例：a server rack with big eyes and small arms>, <性格动作>, plain light background, full body, no text`（1:1）。
2. 每多一个姿势用改图：同一张图的链接 + 「same character, now <新动作>」。
3. 两家对比时第二个角色单独文生，但 prompt 的画风那一句一字不改。
4. isnet 抠图；抠完按 alpha>60 重新裁边，alpha<25 清零（不然留一圈灰边）。

### R3 品牌拟人角色
用在：E2「谁也不服谁」。和 R2 一样，但写成「a businessman whose head is <品牌标志的形状>」或「a grey-haired Chinese executive」，每人 2 个姿势（防守 / 摊手、抱臂 / 发火），姿势卡在词上硬换。**人物默认中国人面孔。**

### R4 真人反应短片（可灵文生 5 秒）
用在：C10「我吗？」、H6 人站在车身前、需要人做一个具体动作的镜头。
- 模板：`Medium shot of a Chinese <人物> wearing <衣着>, standing against a plain flat medium grey studio wall, evenly lit, <动作分两步写：先…然后…>, realistic, static camera`。
- 实例（C10）：`... he looks left and right confused, then raises his eyebrows and points at his own chest with his index finger as if saying 'who, me?'`。实测指自己的动作在第 4.1 秒左右，用 2.6–5.0 秒这段。
- 实例（H6）：`Static camera, a Chinese female railway attendant in a light blue uniform and cap stands still with her back half turned to the camera, in front of the long smooth plain white side of a high-speed train ...`。
- 背景写成纯色墙，方便抠像；之后按 R10 抠。

### R5 前推 / 行走空镜
用在：A7、B4、B5、F1、F16。
- 可灵文生：`Handheld documentary camera walking fast down a long <场所> corridor, ... <两侧要出现的同类物件>, realistic, no people, no text`。实测可灵出的是匀速前推，不会自己甩镜头；甩镜头在积木里用定格 + 横向动态模糊做。
- 免费备选：Mixkit 的后拉镜头用 ffmpeg `-vf reverse` 倒放成前推；开头几秒常有黑边，要裁或跳过。
- 要把字或牌子贴在实景上：前推镜头里一个点的轨迹用 `y(i) = yh + C/(Z0 − i)` 拟合（比逐帧光流稳，能外推）。

### R6 航拍黄昏转夜（灯一排排亮）
用在：A4。可灵文生 5 秒：`Aerial drone shot slowly gliding over <园区/城市>, dusk turning into night, building lights switching on row by row, cinematic, no text`。

### R7 场景大图（推拉、穿云、特写拉远用）
用在：A1、A8、C11、F13、H1。Qwen 文生，一张 $0.04。
- 要往上抬头 / 往下低头的，出 **9:16 竖图**，横屏里按宽铺满再上下移动（A8 数据中心航拍、风电场）。
- 特写拉远（H1）出两张：同一套东西的特写和全景，交接处藏在叠化 + 模糊里；全景最多放大 4 倍，再大就糊。
- 实例：`Photorealistic dark cinematic close-up of a semiconductor lithography machine interior, a cone of violet-blue light beam shining down onto a silicon wafer stage, tiny sparks, ...`（A1）；`Photorealistic flat open plain at dusk with a row of distant white wind turbines on the horizon, dark blue-grey moody sky, ..., empty center of frame`（C11）。
- 文生图出来是 1280×720，满屏用够了，不要再放大很多倍。

### R8 捧手机空屏
用在：F2。Qwen 文生：`... a person's two hands holding a black smartphone upright in front of the camera, the phone screen is pure flat white and fills the center of the frame, ...`。然后量屏幕四角（找亮度 >235 的区域，四角往圆角外推一点），屏幕内容用 `quadMatrix(w, h, 四角)` 透视贴进去。

### R9 产品 / 主体物抠图
用官网图或已有成品图，rembg `isnet-general-use` 抠；同样按 alpha 阈值重裁边。

### R10 人物逐帧抠像
- 默认 rembg `u2net_human_seg`：约 0.5 秒/帧，不爆内存。先用 ffmpeg 按 30fps 拆帧（和合成帧率对齐），再逐帧抠成 `0.png…N.png`。
- 别用 BiRefNet：每帧吃约 14G 内存，同一进程跑第 2 帧就被杀。
- 用法两种：人压在字上面（H6，整帧蒙版叠在视频上）；人单独放进新场景（A7、C10，配一个偏移、变黑、模糊的影子）。

### R11 会动的丝绸 / 背景
用在：A2。`scripts/gen_silk.py`（combo-remotion）程序生成，免费。

### R12 官方 logo / 产品图
官方 og 图、lobe-icons 图标；单色标转白用 `brightness(0) invert(1)`。

### R13 真数据
Yahoo Finance 图表接口在云端能直接取：`query1.finance.yahoo.com/v8/finance/chart/<代码>`。写数字必须有来源，片里带出处小字。

### R14 梗
暂停。以后做梗，必须用现成梗的原画面 + 它的固定台词，不许自己生成。
