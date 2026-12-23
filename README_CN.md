<h1 align="center">
  imini API 集成 Skill
</h1>

<p align="center">
  <em>🚀 imini 开放平台的官方 skill —— 面向 Claude Code、Codex、Cursor、OpenClaw 等 AI Agent，通过开放的 <a href="https://github.com/vercel-labs/skills">skills</a> 生态发布</em>
</p>

<p align="center">
  中文文档 · <a href="./README.md">English</a> · <a href="./INSTALL.md">安装</a>
</p>

<p align="center">
  <a href="https://opensource.org/licenses/MIT"><img alt="License" src="https://img.shields.io/badge/License-MIT-blue.svg" /></a>
  <a href="https://github.com/vercel-labs/skills"><img alt="Agents" src="https://img.shields.io/badge/Agents-compatible-blueviolet.svg" /></a>
  <a href="https://claude.com/claude-code"><img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-supported-8A3FFC.svg" /></a>
  <a href="#"><img alt="Codex" src="https://img.shields.io/badge/Codex-supported-10A37F.svg" /></a>
  <a href="#"><img alt="Cursor" src="https://img.shields.io/badge/Cursor-supported-000000.svg" /></a>
  <a href="https://docs.imini.ai"><img alt="Models" src="https://img.shields.io/badge/Models-dynamic-green.svg" /></a>
  <a href="https://imini.ai"><img alt="Platform" src="https://img.shields.io/badge/Platform-imini.ai-0070F3.svg" /></a>
</p>

## ✨ 这是什么

一个跨 agent 的 skill，**自动**为你的图像/视频生成需求挑对 imini 模型、估算积分成本，并根据使用场景**直接调用预置脚本**（一次性生成）或**生成异步集成代码**（集成进你的项目）。通过统一的提交、轮询和结果提取流程完成生成或集成。

适用于 Claude Code、Codex、Cursor、OpenClaw 等 AI Agent。安装方式见 [INSTALL.md](./INSTALL.md)。

## 🎯 核心能力

- 🧠 **自动选型** — 描述你要生成的内容，skill 挑对 imini 模型
- 🔄 **动态模型清单** — 从 `docs.imini.ai/llms.txt` 获取模型与定价，参数以对应 OpenAPI Spec 为准
- ⚡ **两条路并存** — Path A 一次性生成（直接调脚本）/ Path B 集成代码生成（产出模板）
- 💻 **多语言输出**（Path B） — Python（同步 + 异步）/ Node.js / TypeScript / cURL
- 💰 **成本估算** — 运行前告诉你大约消耗多少积分
- 🛡️ **内置错误处理** — 查询遇到临时限流 / 5xx 时退避重试，保留错误码与请求 ID；提交失败不盲目重试
- 🎨 **按需加载** — Path A 走脚本时不再把代码模板载入对话

## 🤖 支持的模型

### 🖼️ 图像模型

| 模型 ID | 底层 | 特点 |
|---|---|---|
| `google/nano-banana` | Gemini 2.5 Flash Image | 🏃 快速图像生成，分辨率以当前 Spec 为准 |
| `google/nano-banana-pro` | Gemini 3 Pro Image | 🎯 高分辨率图像，支持 asset / style 参考，组合限制以 Spec 为准 |
| `google/nano-banana-2` | Gemini 3.1 Flash Image | 🎚️ 多档分辨率与参考图输入，档位和数量以 Spec 为准 |
| `openai/gpt-image-2` | OpenAI gpt-image-2 | 🎛️ 图像生成与编辑，质量和分辨率组合以 Spec 为准 |
| `mj-v8.2-imagine` | Midjourney V8.2 | Fast / Fast HD，最多 5 张参考图 |
| `mj-v9-imagine` | Midjourney V9 | 1K / 2K 最多 1 张参考图，4K 文生图 |

### 🎬 视频模型

| 模型 ID | 底层 | 特点 |
|---|---|---|
| `kling/kling-v3` | 可灵 3.0 | 🎞️ 文/图生视频、首尾帧，不支持多张 asset 参考图 |
| `kling/kling-v3-omni` | 可灵 3.0 Omni | 🎥 在 v3 基础上新增**参考视频**输入，最高 1080P |
| `doubao/seedance-2.0` | Seedance 2.0 | 🧬 多模态参考（图 + 视频 + 音频），分辨率以 Spec 为准 |
| `doubao/seedance-2.0-fast` | Seedance 2.0 Fast | 💸 多模态视频生成，能力与价格以该变体 Spec 为准 |
| `dashscope/happyhorse-1.0` | HappyHorse 1.0 | ✂️ 文/图/参考生视频 **+ 视频编辑**，一个模型搞定 |

> 📡 以上为部分模型示例；完整清单见 https://docs.imini.ai/llms.txt 。脚本使用 24 小时缓存，可用 `--refresh-cache` 刷新；新增协议能力仍可能需要更新 skill。

## 🚀 快速上手

### 安装

详见 [INSTALL.md](./INSTALL.md) 中四种安装方式。最快的是跨 agent 一行命令：

```bash
npx skills add imini-ai/imini-api-integration-skill
```

可为 Claude Code、Codex、Cursor、OpenClaw 等兼容 Agent 安装 —— `npx skills` 会自动检测你装的是哪个 agent，把 skill 放到对应的 skills 目录里。

或者如果你用 Claude Code、习惯它原生的 plugin 流程：

```
/plugin marketplace add imini-ai/imini-api-integration-skill
/plugin install imini@imini
```

### 验证

两条路径，对应不同使用场景：

**Path A · 🏃 一次性生成（NEW）** —— 直接说：

```
"用 imini nano-banana 帮我生成一张测试图"
"用 kling-v3 生成一段 5 秒 1080P 的无人机航拍山脉视频"
```

Agent 会**直接调用预置的 Python 脚本** —— 不再每次生成新代码、不再每次 burn token 重新推导 submit/poll 逻辑。生成完成后将文件保存到你当前目录，耗时取决于模型和任务。

**Path B · 🛠️ 集成代码** —— 想把 imini 写进你自己的项目时：

```
"我的 Django 应用要调 imini 的 google/nano-banana-pro 生成 4K 图，怎么写？"
"用 TypeScript 写一个批量调 imini 生成 100 张图的脚本，并发 10"
```

Agent 会生成完整的异步 submit/poll 代码模板，语言你来选。

### 基本用法

Skill 会根据你的意图自动路由：

| 你说的话 | 路径 | 实际发生 |
|---|---|---|
| "生成 / 制作 / 画一张 ..." | **A** | 跑 `scripts/generate_image.py` 或 `generate_video.py` |
| "把 imini 加到我项目 / 写代码调 imini" | **B** | 用你指定的语言生成模板 |
| 表达模糊 | Agent 会主动问一句 |

无论走哪条路径，skill 都会：

1. ✅ 检测环境（Path A 需要 Python 3.8+；Path B 视语言而定 Node 18+ / Python / cURL）
2. ✅ 实际生成时从你 shell 的 `$IMINI_API_KEY` 读取密钥 —— **不会让你把 key 贴进对话**
3. ✅ 实时拉取 `docs.imini.ai/llms.txt` 模型清单（24 小时本地缓存兜底）
4. ✅ 推荐模型 + 成本估算，付费生成须得到授权；只写代码或预览请求不提交任务
5. ✅ Path A 跑脚本 / Path B 生成代码 —— 都内置抖动、429 退避、结构化错误处理、多结果迭代

## 💡 使用示例

### 示例 1 · 🎨 Path A 一次性生成 4K 图

**你**：*"用 imini 最好的图像模型生成一张 4K 电影质感的图。"*

**Agent**（装了本 skill 后）：

- 选中 `google/nano-banana-pro` —— 支持 4K + style 参考
- 成本估算：**按当前模型定价和 4K 档位计算**
- **直接调** `python3 skills/imini-generate/scripts/generate_image.py --model google/nano-banana-pro --prompt "..." --resolution 4K --output ./out.png`
- 生成完成后给你文件路径

### 示例 2 · 🎥 Path A 生成 1080P 视频

**你**：*"用一段参考视频引导风格，生成 10 秒 1080P 视频。"*

**Agent**：

- 选中 `kling/kling-v3-omni` —— 支持参考视频，先核对当前 1080P 参数组合
- 成本估算：**按当前 1080P 参考视频档位 × 10 秒计算**
- 直接调 `python3 skills/imini-generate/scripts/generate_video.py --model kling/kling-v3-omni --prompt "..." --reference-video https://example.com/ref.mp4 --duration 10 --resolution 1080P --output ./out.mp4`
- 💡 提示：可让 skill 对比其他兼容模型在相同参数下的价格再决定

### 示例 3 · ⚡ Path B 批量集成代码

**你**：*"用 Python 异步并发生成 100 张图，最多 10 并发，把代码加到我项目里。"*

**Agent**：

- 识别为 Path B（集成进项目）
- 生成异步 Python 代码（标准库 executor + 信号量），按 `references/integration_examples.md` 模板
- 内置 ±20% 抖动、429 退避、结构化错误处理、`images[]` 迭代提取
- 记录每次提交的 `task_id` + 估算积分

## 🛠️ 进阶特性

### 🔍 模型清单脚本

下面命令从仓库根目录执行；安装后请使用实际 Skill 目录中的脚本路径。示例 `https://example.com/ref.mp4` 须替换为你的公网视频 URL，不支持直接传本地视频路径。

直接使用解析器：

```bash
# 列全部
python3 skills/imini-generate/scripts/fetch_imini_catalog.py

# 按类型筛选
python3 skills/imini-generate/scripts/fetch_imini_catalog.py --type video

# 查单个模型（含定价）
python3 skills/imini-generate/scripts/fetch_imini_catalog.py --model google/nano-banana-pro

# JSON 输出给工具链用
python3 skills/imini-generate/scripts/fetch_imini_catalog.py --json
```

Path A 的 generate 脚本内置 `--list-models` 子命令，效果等同。

### 🛡️ --print-request 调试模式

Path A 脚本支持 `--print-request` —— **不打 API、不需要 Key**，先看会发什么 JSON 出去：

```bash
python3 skills/imini-generate/scripts/generate_image.py \
    --model google/nano-banana-pro \
    --prompt "test" --resolution 4K \
    --print-request

# 输出:
# {
#   "model": "google/nano-banana-pro",
#   "prompt": "test",
#   "resolution": "4K"
# }
```

base64 编码的本地图片自动截断显示（不会刷屏）。

### ⏱️ --async + poll 接力

长视频可以 `--async` 提交后立即返回 task_id，关电脑或换会话后再用 `poll_video_task.py` 续：

```bash
TASK_ID=$(python3 skills/imini-generate/scripts/generate_video.py \
    --model doubao/seedance-2.0 \
    --prompt "..." --duration 15 --reference-video https://example.com/ref.mp4 \
    --async)

# 过一会儿...
python3 skills/imini-generate/scripts/poll_video_task.py --task-id "$TASK_ID" --output ./out.mp4
```

### 🔄 版本与更新

`skills/imini-generate/VERSION` 标识安装版本。手动检查：

```bash
python3 skills/imini-generate/scripts/check_update.py --check-update
```

只检查版本，不会自动修改安装文件，也不会提交生成任务。更新方式见 [更新说明](skills/imini-generate/references/updates.md)。

### 📦 零外部依赖

所有脚本仅用 Python 3.8+ 标准库：`urllib` / `json` / `argparse` / `base64` / `mimetypes` / `pathlib`。**无需 `pip install` 任何东西**。

## 📚 目录结构

```
imini-api-integration-skill/
├── .claude-plugin/
│   ├── marketplace.json             # Claude Code marketplace 目录
│   └── plugin.json                  # Claude Code plugin manifest
├── .codex-plugin/plugin.json        # Codex Agent 可读的 manifest
├── .cursor-plugin/plugin.json       # Cursor manifest
├── skills/
│   └── imini-generate/             # skill 本体 —— 装到 ~/.<agent>/skills/imini-generate/
│       ├── VERSION                  # 安装版本
│       ├── SKILL.md                 # 工作流入口（Path A 跑脚本 / Path B 生代码）
│       ├── references/              # 按场景加载
│       │   ├── workflow.md            # 异步任务状态机 + 轮询策略
│       │   ├── model_selection.md     # 选型决策树
│       │   ├── integration_examples.md  # Python / Node.js / TS / cURL 模板
│       │   ├── prompting.md           # 提示词与参考素材
│       │   ├── updates.md             # 检查版本与更新
│       │   └── errors.md              # 超时表 + 错误码 + 重试策略
│       └── scripts/                 # Path A（直接生成）+ catalog 脚本
│           ├── _version.py           # 共享版本读取
│           ├── check_update.py       # 手动检查更新
│           ├── _imini_common.py      # submit/poll/媒体编码/下载/错误处理 共享内核
│           ├── generate_image.py     # CLI：图像生成
│           ├── generate_video.py     # CLI：视频生成
│           ├── poll_image_task.py    # CLI：用 task_id 续 poll 图
│           ├── poll_video_task.py    # CLI：用 task_id 续 poll 视频
│           └── fetch_imini_catalog.py  # 实时拉取并解析 llms.txt（纯标准库）
├── setup                            # 通用 bash 安装脚本
├── INSTALL.md
├── README.md, README_CN.md
├── VERSION
└── LICENSE
```

## 🔑 API Key

到以下地址创建 API Key（所有模型共用一把）：

🔗 https://imini.ai/zh/api-keys

> 🛡️ **安全提示**：在 shell 里 `export IMINI_API_KEY='sk-...'`，**不要把 Key 贴进对话** —— 对话日志会被记录。skill 生成的代码同样始终从环境变量读取，不会硬编码。

## 🎨 Path B 支持的输出语言

- 🐍 **Python** —— 同步（`urllib`，零依赖）+ 异步（标准库 executor + 信号量）
- 📜 **Node.js** —— 原生 `fetch`（**需要 Node 18+**）
- 📘 **TypeScript** —— 原生 `fetch`，带完整类型（需要 Node 18+）
- 🔧 **cURL** —— 两步式提交 + 轮询脚本

## 🌟 为什么用它

<table>
<tr>
<td width="50%" valign="top">

### 😵 以前（手工集成或裸 codegen）

```
1. 在 imini 文档对比图像/视频模型
2. 理解异步任务模式
3. 手写 submit + 轮询循环
4. 处理 429 / 5xx 重试 + 抖动
5. 调试 status enum
   (succeeded vs completed)
6. 调试结果迭代
   (images[] vs images[0])
7. 估算积分预算
🔁 每次会话还要重复 codegen
```

</td>
<td width="50%" valign="top">

### 🎉 现在（使用本 skill）

```
1. 自然语言告诉 agent
2. 一次性生成 → 直接跑预置脚本
   集成进项目 → 拿到异步集成模板
🚀 不再每次会话重写
   submit/poll boilerplate
```

</td>
</tr>
</table>

## ✅ 依赖

- 🐍 Python 3.8+ —— Path A 脚本必备（仅标准库，无需 `pip install`）
- 🤖 AI Agent（需具备 Skill 加载及相应工具执行能力）—— [Claude Code](https://claude.com/claude-code) / Codex / Cursor / OpenCode / OpenClaw / Hermes / [其他兼容 Agent](https://github.com/vercel-labs/skills#supported-agents)
- （Path B 生成 JS/TS 代码时）Node.js 18+ —— 原生 `fetch`

## 🔗 相关链接

- 🌐 **imini 平台**：https://imini.ai
- 📖 **API 文档**：https://docs.imini.ai
- 💰 **价格**：https://docs.imini.ai/zh/guide/pricing
- 📰 **更新公告**：https://docs.imini.ai/zh/changelog

## 💬 技术支持

- 📧 **邮箱**：support@imini.com

## 📝 License

遵循 [MIT License](./LICENSE)。

---

<div align="center">

**⭐ 觉得有用欢迎 Star！**

[快速上手](#-快速上手) · [示例](#-使用示例) · [文档](#-目录结构)

为与 imini 合作的开发者用心打造 ❤️

</div>
