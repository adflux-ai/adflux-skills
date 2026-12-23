# adflux 错误码与处置

## 认证失败（HTTP 401）

| code | 含义 | 用户可执行的动作 |
|---|---|---|
| `1040024000` | Key 不存在（含非 `adfk_` 前缀的任意未知串） | 在 Key 管理页确认 Key 是否已被删除，重新创建 |
| `1040024001` | Key 无效（未携带 / 空值） | 检查 `ADFLUX_API_KEY` 是否为 `adfk_` 开头且完整 |
| `1040024002` | Key 已停用 | 在 Key 管理页重新启用，或新建 Key |
| `1040024003` | Key 已过期 | 新建 Key 并替换环境变量 |
| `1040024004` | 绑定成员不存在 / 已停用 / 不属于该团队 | 联系团队管理员把 Key 改绑到在职成员 |

401 一律先看认证，不要重试；重复调用不会成功。

## 业务失败（HTTP 200，`code != 0`）

| code | 含义 | 处置 |
|---|---|---|
| `400` | 参数不合法 | 按 `msg` 修正后重试，常见原因见下 |
| `1040004002` | 积分不足 | 充值，或把 Key 改绑到有积分的成员 |
| `1040001000` | 模型不存在 | 用 `list_models.py` 重新获取 `modelCode` |
| `1040001001` | 模型已禁用 | 换一个可用模型 |
| `1040001004` | 分辨率不支持 | 按模型 `capabilities.resolution` 选择 |
| `1040001005` | 画面比例不支持 | 按 `capabilities.ratio` 选择 |
| `1040008000` | 任务不存在 | 确认 `taskNo`，且任务属于当前 Key 绑定的成员 |
| `1040006000` ~ `1040006004` | 素材相关失败 | 检查文件格式、大小、素材归属 |
| `1040015008` | 拼接总时长超过限制（默认 600 秒） | 减少片段或缩短裁剪区间 |
| `1040015009` | 素材缺少有效时长 | 重新上传可解析时长的视频后重试 |
| `1040015010` | 素材超过大小上限（默认 200MB） | 压缩或换更小的文件 |
| `1040015011` | 素材分辨率不一致 | 加 `--normalize`，或改用同规格素材 |
| `1040009006` | 无法确定源视频时长（爆款复刻） | 重新上传可解析时长的源视频后重试 |
| `1040014013` | 爆款复刻任务不存在 | 确认父任务 `taskNo`，且任务属于当前 Key 绑定的成员 |
| `1040024005` | 爆款复刻繁忙（同时运行父任务 ≥2 或 QPS 超限） | **HTTP 429**；稍后重试，复用同一 `clientRequestId`，不要换键重复提交 |

> 拼接并发满（30 秒内未拿到许可）不返回业务错误码：提交返回成功，随后任务置 `FAILED`，`task_detail` 的 `errorCode` 为 `COMPOSE_FAILED`、`errorMessage` 为「拼接繁忙，请稍后重试」。稍后重新提交即可，不扣费。
>
> 爆款复刻父任务状态为 `SUCCESS` / `PARTIAL_SUCCESS` / `FAILED`；部分成功只结算成功条目。产物转存是异步的，父任务终态瞬间 `items[].materialId` / `videoUrl` 可能为空，稍后重新查 `replica.py --detail` 即可，不要重新提交。

## `400` 的高频原因

| 原因 | 修正 |
|---|---|
| `prompt` 为空或只有空白 | 提供非空提示词 |
| `text` 模式又传了参考素材 / 首尾帧 | 纯文生视频不要传素材；要带素材时显式加 `--generate-type reference` / `--generate-type frame` |
| `reference` 没传任何参考素材 | 至少一个 `--reference <公网URL>`、`--reference-image-id`、`--reference-video` / `--reference-video-id` 或 `--reference-audio` / `--reference-audio-id`；纯音频或图/视频/音频混合参考仅当模型 `capabilities.allowMixedReferences=true`（如 HappyWan / Seedance 2.6）时支持，其余模型至少需 1 张参考图或 1 段参考视频 |
| 视频编辑 / 延长时模型不支持该任务类型 | 用 `list_models.py --type video` 确认 `capabilities.videoTaskTypes` 含 `edit` / `extend`，换支持该类型的模型 |
| `edit` 的原片不是恰好 1 个 | 只传一个原片；`extend` 的第一个视频即原片，其余是额外参考视频 |
| `edit` / `extend` 传了首尾帧素材 | 去掉 `--first-frame-*` / `--last-frame-*`，原片改用 `--reference-video-id` / `--reference-video` |
| 原片用了外链、未上传或属于他人 | 先 `upload.py` 上传，传当前 Key 绑定成员的素材 `id`（或上传返回的 `url`） |
| 原片或延长片段时长越界 | 按模型能力调整：Seedance 2.5 / 2.6 编辑原片 4~30s、延长原片与额外参考视频 2~30s、延长片段 4~30s；HappyWan 编辑原片与延长片段均为 2~45s；`edit` 的 `--duration` 取 `upload.py` 返回的 `duration` 即可（服务端会覆盖） |
| HappyWan `extend` 带了参考图 / 参考音频 / 首尾帧 | HappyWan 延长仅允许参考视频，去掉 `--reference` / `--reference-*-id`（图片）/ `--reference-audio-*` / 首尾帧参数 |
| `frame` 缺首帧或尾帧 | 至少传首帧或尾帧（URL 或素材 ID）；Seedance 2.5 / 2.6 首帧必传、尾帧可选（仅传尾帧会被拒）；HappyWan 支持单边；其余存量模型（Seedance 2.0 / Wan3 等）要求首尾帧都传 |
| 提示词素材引用编号越界 | `@图N` / `@图片N` / `@视频N` / `@音频N` 的编号不能超过对应参考素材数量（如仅 1 张参考图不能写 `@图2`）；HappyWan 引用写法为 `@图N`，`@图片N` 会自动归一 |
| 传了模型不支持的分辨率（如 4k / 480p） | 按 `capabilities.resolution` 选择；Seedance 2.6 支持 720p / 1080p / 4k 且无 480p；HappyWan 本期仅支持 480p / 720p / 1080p、无 4k |
| 参考视频/音频用了外部直链 | 改用当前成员名下素材：新文件先 `upload.py` 上传，历史产物用 `list_materials.py` 查 `id`，再传 `id`（推荐）或 `url`（服务端需解析时长计费） |
| 参考视频/音频时长超限 | 按 `capabilities.min/maxReferenceVideoDurationSec`、`maxReferenceVideoTotalSec`、`min/maxReferenceAudioDurationSec`、`maxReferenceAudioTotalSec` 调整 |
| 参考素材是内网地址 | 换成公网可访问的 http/https URL |
| 分辨率/比例的大小写与返回值不一致 | 按 `capabilities.resolution` / `capabilities.ratio` 原样传（如 `480P`、`768P`、`2K`） |
| 传了站内素材库 ID 等内部字段 | 不支持，改用 `/material/upload` 返回的 `reference*MaterialIds` 或公网 URL |
| 素材 ID 不存在 / 类型不符 / 跨成员 | 确认 `id` 属于当前 Key 绑定成员（`upload.py` 上传或 `list_materials.py` 历史产物），且媒体类型与字段匹配（图片 / 视频 / 音频） |
| 把素材 ID 传进了 `--reference` / `--first-frame-url` 等 URL 参数 | 会报「需要 http/https URL」；本地素材改用 `--reference-image-id` / `--reference-video-id` / `--reference-audio-id` / `--first-frame-id` / `--last-frame-id` |
| `task/page` 查询的时间跨度超过 31 天 | 缩小 `--start` / `--end` 范围，或按天 / 分批查询 |
| 拼接片段数不在 2~5 | 调整 `--segment` 数量 |
| 拼接 `trimEnd <= trimStart` 或超过素材时长 | 修正裁剪区间（秒），先确认素材 `duration` |
| 拼接素材分辨率不一致 | 加 `--normalize`，或改用同规格素材 |
| 爆款复刻源视频缺 `fileSize` 或超过 512MB | 重新上传源视频；本地素材先 `upload.py` |
| 爆款复刻 `--target-duration` 不在 1~60 秒 | 调整目标时长；不填时默认取源视频时长 |
| 爆款复刻段数超过 10 | 缩短目标时长或换单段上限更大的视频模型 |
| 爆款复刻产品图数量超过模型上限 | 按 `capabilities.maxImageCount` 减少 `--product-image-id` |
| 爆款复刻重复提交 | 复用上次返回的 `clientRequestId`，不要换新值；同一键 30 分钟内返回原父任务 |

## 运行期问题

| 现象 | 排查 |
|---|---|
| 任务一直 `PENDING` / `RUNNING` | 图片任务在服务端异步执行；超过预期时间用 `task_detail.py` 继续查，必要时联系管理员 |
| 轮询超时（退出码 1） | 任务仍在执行，用同一 `taskNo` 继续查询，必要时加大 `--max-wait`；禁止重新提交 |
| `resultUrl` 打不开（403 / 过期） | 开放 API 产物已转存自有存储，签名地址约 1 小时；重新调 `task_detail.py` 或 `list_materials.py` 获取新地址 |
| `CONCURRENCY_TIMEOUT` | 图片并发额度被占满，稍后重试；失败会自动退费 |
| `check.py` 报未配置环境变量 | 设置 `ADFLUX_API_KEY` 后重开终端 |
| `check.py` 网络失败 | 先确认网络 / 代理能访问 adflux.cn；私有化部署时再核对自定义地址（可只填域名） |
| 提示“请更新 adflux” | 执行 `npx skills update adflux-skills` |

## 安全约定

- 不要把 Key 写进仓库、脚本、日志或对话
- 日志与问题反馈只提供 `adfk_` 前缀（前 9 位）+ `****`
- Key 丢失只能停用后重建，平台不会再次展示明文
