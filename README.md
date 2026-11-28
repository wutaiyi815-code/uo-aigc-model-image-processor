# uo-aigc-model-image-processor

版本 **2026.11.28** · 发布日期 2026-11-28 · 入口 [SKILL.md](SKILL.md)

## 用途

读取 Excel 修改意见，逐 SKU 处理补模特图、补视角、改动作、上身、同款换色或保持同一模特等任务。

## 在 Codex 中调用

将仓库中的 Skill 文件夹放入 Codex 的 skills 目录，确认入口为 `SKILL.md`。在新对话中复制下面的指令并替换占位内容。

```text
使用 $uo-aigc-model-image-processor。处理「SKU 根目录」，需求表是「修改需求.xlsx」，按表格逐项分析并生成，模型为「模型名」。
```

## 输入与交付

提供 Excel、SKU 直接子目录、正确产品的模特图及对应平铺图。脚本按表列和完整 SKU 对应。缺模特底图时可按配置使用 Eagle MCP。可明确点名提示词库作为参考。

Python、openpyxl、Pillow、requests；通过 `TOAPIS_API_KEY` 配置。均按实际商品名和已确认的图序生成，交付结果、过程图和任务记录。

## 详细说明

从 Excel `SKU` 和 `修改意见` 列读取服装模特图任务，按 SKU 完成任务筛选、视觉分类、参考图规划、ToAPIs 生成、中间结果管理和日志汇总。

## 基础信息

| 项目 | 内容 |
| --- | --- |
| 名称 | `uo-aigc-model-image-processor` |
| 类型 | Codex Skill 与 Python 批处理脚本 |
| 创建时间 | 2026-07-09（源目录时间） |
| 公开发布整理 | 2026-10-09 |
| 版本 | `2026.11.28` |
| 入口 | [SKILL.md](SKILL.md) |
| 可执行脚本 | [scripts/uo_aigc_batch.py](scripts/uo_aigc_batch.py) |
| 状态 | 已通过本地静态与非付费流程验证 |

## 目标与适用场景

适用于按表格处理服装模特图的缺失角度、动作修改、同款换色、同人替换、平铺图试穿和相关依赖步骤。当 SKU 没有模特图时，可配合 Eagle MCP 选择底图。

不处理单纯的留白、尺寸、分辨率、白底导出或局部裁剪任务。这些项目会被记录为跳过，不会提交给生图接口。

## 严格输入格式

```text
<ROOT>/
  <任务表>.xlsx
  <SKU-1>/
    <原始模特图、平铺图或细节图>
  <SKU-2>/
    ...
```

### 根目录、SKU 和图片

- `<ROOT>` 必须存在；任务表位于根目录。每个 Excel `SKU` 值必须与 `<ROOT>` 下一个直接子文件夹的名称完全一致，否则该行不会进入任务队列。
- 原始图片必须直接放在对应 SKU 文件夹中；当前脚本不会递归读取其子目录。
- 支持 JPG、JPEG、PNG 和 WEBP。不要求固定数字文件名或固定输入像素，但文件名在同一 SKU 内应唯一，图片应清晰显示模特身份、服装前后面、版型及需保留细节。
- 文件名以 `AIGC+` 开头的既有输出不会再次作为原始输入。

### Excel 任务表

- Excel 第一行必须是表头，至少明确提供 `SKU` 和 `修改意见` 两列。脚本优先查找包含 `SKU` 的表头和包含 `修改意见` 的表头；兼容回退位置分别是 B 列和 J 列，不建议依赖回退位置。
- 可选的 `性别` 和 `颜色` 列会参与任务信息；兼容回退位置分别是 E 列和 F 列。
- 一个 SKU 对应一行或多行有内容的修改意见。修改意见可使用换行分隔，或使用 `1.`、`1、`、`1)` 等编号格式；脚本会检查所有项目并保留可执行项目的原顺序。
- 仅处理缺失模特角度、姿势/动作、同款换色、换装/试穿和同人替换。纯留白、裁剪、分辨率、尺寸、白底或导出 JPG 请求会被记录为跳过。

### 人工分类文件

- `classify` 生成 `AIGC视觉识别.json` 和同内容的 `aigc_image_analysis.json`。运行 `plan` 或 `generate` 前，当前 SKU 的 `manual_verified` 必须为 `true`。
- 每张图片应填写 `kind`、`view`、`shot_scope`、`garment_type`、`fit_notes`、`model_gender`、`pose_notes` 等视觉字段；平铺正反面分别写入 `front_flat` 和 `back_flat`。
- 未知任务必须在 `custom_steps` 中明确写出每个原子步骤的 `refs`、可选 `refs_from`、简短 `prompt` 和输出 `sets`；半身任务还必须填写 `target_scope=upper_body|lower_body`。缺少完整计划时应停止生成。
- 复用裤装模特来源时，应在 `source_qc` 中按文件名记录 `manual_verified`、`product_accurate`、`waist_accessory`、`footwear_type` 和裤脚相对鞋筒的位置。带非商品腰带/腰链/外露内裤腰头，或长裤塞进靴筒、高帮鞋筒的来源不能直接用于后续扩图。

### 严格参考图顺序

| 任务 | Figure 顺序 |
| --- | --- |
| 试穿或换色 | Figure 1：待编辑模特图；Figure 2：与可见服装面一致的平铺商品图 |
| 缺失侧面或正面 | Figure 1：产品已经准确的模特图 |
| 缺失背面 | Figure 1：经重新视觉确认、产品准确的正面模特图；Figure 2：背面平铺图；禁止加入正面平铺图 |
| 换成同一个人 | Figure 1：保留动作和构图的目标图；Figure 2：身份参考模特图 |
| 无现成模特图的首次试穿 | Figure 1：人工确认的 Eagle 全身底图；Figure 2：正面平铺图 |
| 上装半身图 | 优先对准确全身图做确定性裁切；必须生成时，Figure 1：准确全身模特图；Figure 2：对应正/背面商品图，`target_scope=upper_body` |
| 下装正面半身图 | Figure 1：准确全身正面模特图；Figure 2：正面商品图，`target_scope=lower_body` |
| 下装背面半身图 | Figure 1：准确全身背面模特图；Figure 2：背面商品图，`target_scope=lower_body` |

- 下游步骤使用 `refs_from` 时，上一生成结果自动成为 Figure 1，`refs` 中列出的原始图片依次成为 Figure 2 及后续图片。
- 背面任务若缺少真正的背面平铺图必须暂停，不能拿正面图代替；不得把正面平铺图作为第三张参考传入背面生成。
- 无模特图时，Eagle 底图必须是全身、纯色背景或无影墙，并完成人工性别、造型和批次唯一性核对。

### 新版来源质量与失败回退

- 旧图片、已完成 API 任务或历史 manifest 不能自动视为准确来源；使用前必须按当前规则重新视觉确认。
- 裤装应记录短裤或长裤属性；长裤输出不得变成短裤，鞋子保持不变，裤脚不得错误塞入或堆叠在靴筒/高帮鞋筒上。
- 主模型仅在明确终态失败后才允许重新提交；网络、轮询或超时不确定时必须优先使用原任务 ID 恢复，避免重复付费。
- 主模型三次尝试耗尽后，脚本会写入 `过程文件/AIGC生图回退请求.json`。回退顺序固定为 Codex 内置 image generation，再到 ToAPI `gemini-3.1-flash-image-official`；提示词和参考图顺序不得改变。

## 环境与依赖

- Python 3.12 已用于本地验证；建议使用 Python 3.10 或更新版本。
- 安装 [requirements.txt](requirements.txt) 中的 Pillow、openpyxl 和 requests。
- 生成端使用 ToAPIs；默认模型名称可通过命令行覆盖，有效性以服务商当前支持为准。
- 无模特图流程可选依赖 Eagle 及其 MCP 插件；Windows 下通常从 `%APPDATA%/Eagle/Plugins/mcp-server/` 解析。
- 远程 API 执行生图，本地不要求专用 GPU。

```powershell
python -m pip install -r requirements.txt
```

API 密钥仅通过 `TOAPIS_API_KEY` 环境变量或 `--api-key` 提供。不要将真实密钥、生成日志或带签名的结果链接提交到仓库。本仓库不包含真实密钥。

## 使用方式

将整个目录放入 Codex `skills` 目录，然后通过对话调用，或按三阶段运行：

```powershell
python "<SKILL_DIR>\scripts\uo_aigc_batch.py" --root "<ROOT>" --excel "<TASKS.xlsx>" --mode classify
python "<SKILL_DIR>\scripts\uo_aigc_batch.py" --root "<ROOT>" --excel "<TASKS.xlsx>" --mode plan --image-model "<MODEL_ID>"
$env:TOAPIS_API_KEY = "<YOUR_API_KEY>"
python "<SKILL_DIR>\scripts\uo_aigc_batch.py" --root "<ROOT>" --excel "<TASKS.xlsx>" --mode generate --image-model "<MODEL_ID>" --archive-old
```

`classify` 可在未提供 API 密钥时生成待人工填写的分类记录。`plan` 在不生图的情况下生成任务计划。`generate` 需要 API 密钥并可产生远程费用。

## 交付物

- `AIGC任务筛选.json`：所有修改项的处理或跳过决策。
- `AIGC视觉识别.json` 及 `aigc_image_analysis.json`：图像分类与人工校正数据。
- `AIGC任务计划.json`：按依赖排序的原子生成步骤。
- `AIGC+修改内容+序号`：各 SKU 最终图片。
- `过程文件/`、`AIGC处理日志_<SKU>.txt` 和 `AIGC批处理汇总.json`：中间过程、恢复及审计记录。
- `过程文件/AIGC生图回退请求.json`：主模型失败后的提示词、严格参考图顺序、输出位置和回退状态。

默认生图参数是 3:4、2K、600 秒请求超时和最多 3 次尝试。请求前会检查提示词，避免把 SKU、路径、模型名或输出位置发给图像模型。

## 验证范围

发布前应运行 Skill 格式校验、Python 语法检查、CLI 帮助检查，并用临时 Excel/SKU 夹验证 `classify` 和 `plan` 的非付费路径。真实生图需要有效账号、模型与可能产生费用，不包含在本地验证中。
