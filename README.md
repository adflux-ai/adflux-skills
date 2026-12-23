<p align="center">
  <img src="assets/logo.webp" alt="adflux" width="280">
</p>

# adflux-skills

> AI Agent Skills for [adflux](https://adflux.cn/) — 让你的 AI Agent 直接调用 adflux 开放 API 的生图、生视频能力。

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8+-green.svg)](https://python.org)

## ✨ 简介

**adflux-skills** 是一个面向 AI Agent 的技能包，通过 adflux 开放 API 提供 **AI 生图**、**AI 生视频**、**视频画质提升**、**视频拼接**、**爆款复刻** 能力。Agent 可以按用户的自然语言需求选择模型、上传本地参考素材、提交生成任务、轮询进度，并把最终的图片 / 视频下载到本地。

视频侧支持 **视频编辑** 与 **视频延长**：用 `--video-task-type edit|extend` 提交，需模型 `capabilities.videoTaskTypes` 声明该类型，原片先 `upload.py` 上传。已有视频还可以做 **画质提升**：用 `generate_enhance.py` 选择 720p / 1080p / 2k / 4k 输出档位；多段视频可用 `compose_video.py` **拼接**成一条（2~5 段，免费）。**爆款复刻** 用 `replica.py` 提交：输入 1 个参考视频 + 可选产品图，平台按原片拆分镜后逐段生成，按 `clientRequestId` 做幂等。

生成产物会异步转存到平台自有存储；可用 `list_tasks.py` 按日期查看生成记录，用 `list_materials.py` 查看已有素材并复用素材 `id` 继续创作。

本技能遵循 `SKILL.md` 技能规范，可被 `npx skills` 以及支持该规范的 AI Agent 平台（Claude Code、Trae、WorkBuddy、Cursor、Codex 等）直接识别和调用。

## 📦 技能列表

| 技能 | 描述 | 主要脚本 |
|------|------|----------|
| **adflux-skills** | adflux 生图 / 生视频 / 画质提升 / 视频拼接 / 爆款复刻技能 — 查询模型、积分预估、提交任务、轮询进度、下载结果，查询历史记录与素材 | `generate_image.py` `generate_video.py` `generate_enhance.py` `compose_video.py` `replica.py` `task_detail.py` `list_tasks.py` `list_materials.py` |

## 📥 快速安装

通过 `npx skills` 一键安装技能：

```bash
# 安装技能（不指定 -g 时安装到当前项目）
npx skills add adflux-ai/adflux-skills --skill adflux-skills

# 安装到用户级（所有项目共用），并指定宿主
npx skills add adflux-ai/adflux-skills --skill adflux-skills -g -a claude-code -y
```

- 默认安装到当前项目的 `.claude/skills` 等目录；`-g` 安装到用户级
- `-a` 指定宿主，`--copy` 改为复制而不是链接
- 在 Agent、CI 等非交互环境中安装时，加 `-y` 跳过确认：`npx -y skills add adflux-ai/adflux-skills --skill adflux-skills -g -y`
- 没有 Node 时：`git clone https://github.com/adflux-ai/adflux-skills.git`，把 `skills/adflux-skills` 链接或复制到宿主的 skills 目录

### 🔄 更新技能

```bash
# 更新用户级技能
npx skills update adflux-skills -g -y

# 查看已安装的技能
npx skills ls -g
```

如果 `update` 提示已是最新但仓库确实有新提交，重新执行一次 `npx skills add ...` 覆盖本地副本即可。更新只替换技能文件，不影响环境变量；更新后请重启 Agent 或新开会话。

### ⚙️ 配置 API Key

还没有 Key 时，先在 adflux 平台创建：

1. 打开 [adflux](https://adflux.cn)。
2. 登录后进入「开放 API / Key 管理」。
3. 新建 Key，选择一个本团队成员作为计费对象。
4. 创建成功后立即复制（明文只展示一次，关闭后无法再次查看）。

创建完成后，把 Key 设置为环境变量：

```bash
# macOS / Linux
export ADFLUX_API_KEY="adfk_xxxxxxxx"
```

```powershell
# Windows PowerShell（当前会话）
$env:ADFLUX_API_KEY = "adfk_xxxxxxxx"
```

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `ADFLUX_API_KEY` | ✅ | — | 开放 API 鉴权密钥，`adfk_` 开头 |
| `ADFLUX_BASE_URL` | ❌ | 内置 | 仅私有化部署时覆盖，普通用户无需配置（可只填域名） |

> ⚠️ API Key 属于机密信息：请只通过环境变量配置，不要写入项目文件、提交到代码仓库，或粘贴到提示词 / 日志中。

> 🎉 **就这么简单！** 安装后直接在 Agent 里提需求即可，例如：
>
> - “用 adflux-skills 生成一张雨夜霓虹街道的电影感海报。”
> - “把这张图片作为参考，生成一段 5 秒的产品展示视频。”
> - “列出 adflux 当前可用的视频模型。”

## 🧠 支持的模型

模型清单不写死在技能里，运行时从接口读取：

```bash
python3 skills/adflux-skills/scripts/list_models.py --type image
python3 skills/adflux-skills/scripts/list_models.py --type video
python3 skills/adflux-skills/scripts/list_models.py --type video_enhance
```

各模型的分辨率、比例、数量等参数能力以返回的 `capabilities`（JSON Schema）为准；平台新增模型不需要升级技能。

## 🛠️ 手动使用 / 调试

<details>
<summary>点击展开：自检、预估、生成、上传与下载</summary>

### 前置要求

- **Python 3.8+**（仅使用标准库，无需安装依赖；Windows 如无 `python3`，请用 `python` 或 `py -3`）
- **`ADFLUX_API_KEY`** 环境变量已设置

### 自检

```bash
python3 skills/adflux-skills/scripts/check.py
```

### 预估积分（不冻结）

```bash
python3 skills/adflux-skills/scripts/generate_image.py --model <modelCode> --prompt "海边日落" --estimate
```

### 提交生图

```bash
python3 skills/adflux-skills/scripts/generate_image.py --model <modelCode> --prompt "海边日落，电影感" --count 1 --quality 2k
```

### 提交生视频

```bash
python3 skills/adflux-skills/scripts/generate_video.py --model <modelCode> --prompt "镜头缓慢推进" \
  --resolution 720p --duration 5 --generate-type reference --reference https://example.com/a.jpg
```

### 视频编辑 / 视频延长

```bash
# 编辑：--duration 取 upload.py 返回的 duration（服务端会覆盖），可加 --reference 参考图
python3 skills/adflux-skills/scripts/generate_video.py --model <modelCode> --video-task-type edit \
  --resolution 720p --duration 6 --reference-video-id <原片ID> \
  --reference https://example.com/product.jpg \
  --prompt "把 @图片1 中的商品替换到 @视频1 对应位置，保持镜头、节奏、时长和其他画面不变"

# 延长：--duration 是本次新增片段秒数（Seedance 2.5 / 2.6 4~30s / HappyWan 2~45s），产物只含续接片段
python3 skills/adflux-skills/scripts/generate_video.py --model <modelCode> --video-task-type extend \
  --resolution 720p --duration 4 --reference-video-id <原片ID> \
  --prompt "向后延长 @视频1，镜头继续推进，补充第二个卖点"
```

视频参数以 `list_models.py --type video` 返回的 `capabilities` 为准：Seedance 2.6 支持 4~30s 或智能时长 `-1`、720p/1080p/4k（无 480p）、图 30 / 视频 10 / 音频 10 混合参考（可仅音频，合计最多 50 份），首帧必传、尾帧可选，编辑原片 4~30s、延长片段 4~30s，提示词引用 `@图片N` / `@视频N` / `@音频N`；HappyWan 支持 2~45s、480p/720p/1080p、图/视频/音频混合参考（合计最多 70 份）与提示词引用 `@图N` / `@视频N` / `@音频N`，编辑原片 2~45s，延长仅允许参考视频；其余存量模型保持各自原有规则。

### 视频画质提升

```bash
# 输入视频用素材 ID：新文件先 upload.py 上传，历史产物用 list_materials.py 查（也可传 --video-url，必须是当前成员名下素材）
python3 skills/adflux-skills/scripts/generate_enhance.py --video-material-id <ID> --resolution 1080p --estimate
python3 skills/adflux-skills/scripts/generate_enhance.py --video-material-id <ID> --resolution 1080p
```

`--resolution` 支持 720p / 1080p / 2k / 4k；`--variant` 默认 LITE；`--bitrate-level` 支持 low / medium / high（默认 medium）。

### 视频拼接

```bash
# 只接受素材 ID：新文件先 upload.py 上传，历史产物用 list_materials.py 查
python3 skills/adflux-skills/scripts/compose_video.py \
  --segment <ID1>:0:3 --segment <ID2>:0:2 --normalize
```

- `--segment 素材ID:裁剪开始:裁剪结束`，按传入顺序拼接，2~5 段；裁剪结束不能超过素材时长
- 总时长上限 600 秒，单个素材上限 200MB
- 素材分辨率不一致时必须加 `--normalize`；同规格素材默认 stream copy，最快
- 免费，不冻结积分；产物写入成员素材库（`source=TASK_OUTPUT`），可用 `list_materials.py` 查回复用

### 爆款复刻

```bash
# 1) 源视频与产品图先上传（或 list_materials.py 复用已有素材 id）
python3 skills/adflux-skills/scripts/upload.py --file ./source.mp4

# 2) 预估段数与积分（不冻结）
python3 skills/adflux-skills/scripts/replica.py --source-video-id <源视频ID> \
  --model <modelCode> --resolution 720p --target-duration 15 --estimate

# 3) 提交（clientRequestId 省略时自动生成并随结果返回；重试必须复用）
python3 skills/adflux-skills/scripts/replica.py --source-video-id <源视频ID> \
  --product-image-id <产品图ID> --model <modelCode> --resolution 720p \
  --prompt "把原片里的产品换成我的产品，保留原片节奏"

# 4) 轮询父任务并下载已就绪的条目
python3 skills/adflux-skills/scripts/replica.py --detail --task-no <父任务taskNo> \
  --watch --download ./adflux_results/<taskNo>

# 5) 父任务分页
python3 skills/adflux-skills/scripts/replica.py --page --status SUCCESS --start 2026-11-01
```

- 文本（拆分镜）模型由服务端配置，无需传；`--target-duration` 1~60 秒，开放侧最多 10 段
- 父任务状态：`SUCCESS` / `PARTIAL_SUCCESS` / `FAILED`；部分成功只结算成功条目
- 产物转存是异步的，终态瞬间 `videoUrl` 可能为空，过一会儿重新 `--detail` 即可，不要重新提交
- 每成员同时运行父任务最多 2 个，超限返回 HTTP 429；30 分钟内重复提交同一 `clientRequestId` 返回原父任务

### 轮询并下载

```bash
python3 skills/adflux-skills/scripts/task_detail.py --task-no <taskNo> --watch --download ./adflux_results/<taskNo>
```

`status` 变为 `SUCCESS` 后，各结果的 `localPath` 即本地绝对路径。

### 上传本地素材

```bash
python3 skills/adflux-skills/scripts/upload.py --file ./poster.png --tags "海报,产品"
```

上传响应里的 `id` 是长期稳定的素材句柄，生成时优先用素材 ID 引用；`url` 只是约 1 小时的预览地址。参考图也可临时传公网 URL；参考视频 / 参考音频必须来自当前成员名下素材（上传或历史产物）。

站内已有素材（含历史生成产物）无需重新上传：先 `list_materials.py` 查 `id`，生成时直接传 `--reference-*-id` 复用。

所有脚本都支持 `--help` 与 `--dry-run`；`--dry-run` 只打印请求（Key 脱敏），不发网络请求。

</details>

## 📁 项目结构

```text
adflux-skills/
├── README.md
├── LICENSE
├── .gitignore
├── assets/
│   └── logo.webp
└── skills/
    └── adflux-skills/
        ├── SKILL.md                # 技能描述文件
        ├── references/
        │   └── errors.md           # 错误码与处置
        └── scripts/
            ├── _client.py          # 公共请求、鉴权、错误映射
            ├── check.py            # 自检
            ├── list_models.py      # 模型列表
            ├── generate_image.py   # 图片预估 / 提交
            ├── generate_video.py   # 视频预估 / 提交
            ├── generate_enhance.py # 视频画质提升预估 / 提交
            ├── compose_video.py    # 视频拼接（免费）
            ├── replica.py          # 爆款复刻（预估 / 提交 / 父任务详情与分页）
            ├── task_detail.py      # 查询 / 轮询 / 下载
            ├── list_tasks.py       # 分页查询生成记录
            ├── list_materials.py   # 分页查询素材（复用时取素材 ID）
            └── upload.py           # 上传本地素材
```

## 🔧 API 参考

### 鉴权

所有请求通过 HTTP Header 鉴权：

```
Authorization: Bearer <ADFLUX_API_KEY>
```

### 接口列表

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/image/estimate` | 图片积分预估（不冻结） |
| `POST` | `/image/generate` | 提交图片生成任务 |
| `POST` | `/video/estimate` | 视频积分预估（不冻结） |
| `POST` | `/video/generate` | 提交视频生成任务 |
| `POST` | `/video/enhance/estimate` | 视频画质提升积分预估（不冻结） |
| `POST` | `/video/enhance/generate` | 提交视频画质提升任务 |
| `POST` | `/video/compose` | 提交视频拼接任务（免费） |
| `POST` | `/video/replica/estimate` | 爆款复刻费用与段数预估（不冻结） |
| `POST` | `/video/replica/generate` | 提交爆款复刻任务（按 `clientRequestId` 幂等） |
| `GET` | `/video/replica/detail?taskNo=` | 爆款复刻父任务详情（含子任务） |
| `GET` | `/video/replica/page` | 爆款复刻父任务分页 |
| `GET` | `/task/detail?taskNo=` | 查询任务详情与结果 |
| `GET` | `/task/page` | 分页查询生成记录（仅本 Key 成员；默认 `source=open-api` + 开放复刻拆镜文本任务，时间跨度 ≤31 天） |
| `GET` | `/model/simple-list?type=` | 可用模型列表 |
| `POST` | `/material/upload` | 上传图片 / 视频 / 音频素材 |
| `GET` | `/material/page` | 分页查询素材（默认只返回开放任务产物 `source=TASK_OUTPUT`） |

完整字段、错误码与调用限制以平台开放 API 文档为准。

## 🤖 Agent 集成指南

典型工作流：

```text
用户指令 → list_models.py 选择模型
              ↓
   （有本地素材）upload.py → 素材 ID
              ↓
   generate_image.py / generate_video.py → taskNo
              ↓
   task_detail.py --watch --download → 本地文件
              ↓
        向用户展示生成结果
```

### 最佳实践

- **参数不脑补**：用户未指定比例、分辨率、画质、数量时省略对应参数，交给服务端默认值
- **先预估后提交**：需要展示预估积分时用 `--estimate`，不冻结积分
- **结果落盘**：产物转存到平台自有存储，结果 URL 为自有存储签名地址（约 1 小时有效；文件本身长期保存，过期重新查询即可），用 `--download` 保存本地
- **失败不伪造**：任务 `FAILED` / `CANCELLED` 时如实返回 `errorMessage`
- **不自动重试提交**：生成接口无幂等，重复调用会重复冻结积分
- **先 dry-run**：不确定的参数组合先加 `--dry-run` 检查请求

## ⚠️ 使用限制

- **无幂等（爆款复刻除外）**：重复提交会重复冻结积分，重试前先确认上次是否已返回 `taskNo`；爆款复刻按 `clientRequestId` 做 30 分钟幂等，重试时复用同一值（脚本自动生成的会随结果返回）
- **结果 URL 约 1 小时有效**（自有存储签名，文件本身长期保存）：用 `task_detail.py --download` 落盘，或过期后重新查询
- **并发共享**：图片生成与其他业务共用并发额度，高峰可能 `CONCURRENCY_TIMEOUT` 后自动退费
- **字段范围**：仅支持本文档列出的开放字段；上传素材 ID（`reference*MaterialIds` / `firstFrameMaterialId` / `lastFrameMaterialId`）支持，其他内部字段传了会被拒绝或覆盖
- **素材要求**：参考视频 / 参考音频必须来自当前成员名下素材（`upload.py` 上传或 `list_materials.py` 查到的历史产物）；画质提升的输入视频同样如此（素材 ID 或该素材的 URL）；素材 ID 按 Key 绑定成员隔离；内网、回环地址会被拒绝

## 🤝 反馈与支持

- 使用中遇到问题或有建议，请在本仓库提 Issue，我们会按 Issue 跟进
- 本仓库为 adflux 技能发布仓，安装与更新以 README 顶部的命令为准

## 📄 License

本项目采用 [MIT License](LICENSE) 开源。
