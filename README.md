# english-flow

面向 25–35 岁成年人的**零压力每日英语语块练习 Skill**。不刷题、不建库、不起服务，只用纯文件 + 3 个 `uv run` 单文件脚本 + Markdown/MP3，陪你把「能看懂但说不出口」的现代英美口语变成肌肉记忆。

## 核心理念

- **Lexical Approach（词块法）**：学 25–35 岁母语者脱口而出的高频短语和搭配（如 `read the room`、`mixed signals`、`play it cool`），不孤立背单词表。
- **三级词库路线**：
  1. **基础骨架**：NGSL-S（口语 721）+ NGSL（核心 2809）
  2. **现代高频**：COCA spoken 5000（通过 `--csv` 按需灌入）
  3. **成人表达与野词**：内置 50 颗现代英美口语种子词块（`seed_chunks.json`），加日常故事里顺手攒下的 `wild` 野词
- **FSRS-6 + i+1 短故事**：每天按预算抽词，待复习积压满预算时自动停发新词；用 250–300 词现代短故事把词块自然串成一场戏，生词率控制在 5%–10%。
- **豆包 ASR 边界**：语音输入法（如豆包输入法）会自动纠正轻微发音瑕疵，因此口述批改**绝不打分评价发音**，只死磕词块复现与母语者地道表达。

## 目录结构

```text
english-flow/
├── SKILL.md                   # Agent 技能主指令（首次配置 + 4 步每日闭环）
├── README.md
├── .gitignore
├── references/
│   └── style_guide.md         # 20 组中式/老派避雷表 + 分级校准 + 2 篇美/英标杆范文
├── scripts/
│   ├── fsrs_cli.py            # FSRS-6 调度 CLI（pull/review/add/skip/stats/list）
│   ├── import_vocab.py        # 种子词块与 NGSL/COCA CSV 导入（幂等去重）
│   └── tts_gen.py             # Edge-TTS 音频合成（预留 Qwen3-TTS 钩子）
└── data/
    ├── seed_chunks.json       # 50 颗内置现代口语种子词块（入库）
    ├── deck.json              # 个人复习状态（gitignore）
    ├── profile.json           # 个人水平/口音/预算配置（gitignore）
    └── daily_notes/           # 每日 YYYY-MM-DD.md 与 .mp3（gitignore，保留 .gitkeep）
```

## 快速上手（依赖 `uv`）

脚本均内置 PEP 723 元数据，无需手工建 venv 或 `pip install`：

```bash
cd english-flow

# 1. 初始化词库（幂等，重复执行不会产生重复词条）
uv run scripts/import_vocab.py --seed

# 2. 按需导入 NGSL-S / NGSL / COCA 词表 CSV
uv run scripts/import_vocab.py --csv /path/to/ngsl_spoken.csv --source ngsl

# 3. 抽取今日预算（默认总预算 10，新词上限 4）
uv run scripts/fsrs_cli.py pull --budget 10 --max-new 4

# 4. 查看进度与检索词库
uv run scripts/fsrs_cli.py stats
uv run scripts/fsrs_cli.py list --status new --level B1-B2

# 5. 生成故事朗读音频（自动剥离 **加粗** 等 Markdown 符号）
uv run scripts/tts_gen.py \
  --text "Don't **read too much into it**, I'm just messing with you." \
  --voice en-US-AndrewMultilingualNeural \
  --out data/daily_notes/demo.mp3
```

## macOS Obsidian 同步（Google Drive Vault）

默认推荐**仅软链 `data/daily_notes/`** 到你 Google Drive 里的 Obsidian Vault，这样每日笔记与 `![[YYYY-MM-DD.mp3]]` 音频自动进库、多端可听，同时 `deck.json` 和 `profile.json` 留在本地避免云盘冲突：

```bash
# 先备份已有笔记；新仓库目录内含占位文件 .gitkeep，需先移除再 rmdir（若含其他文件，rmdir 会安全报错）
rm -f /path/to/english-flow/data/daily_notes/.gitkeep && rmdir /path/to/english-flow/data/daily_notes
ln -s "$HOME/Library/CloudStorage/GoogleDrive-<your-account>/My Drive/<YourVault>/EnglishFlow" \
  /path/to/english-flow/data/daily_notes
```

> 若你希望跨设备通过 Google Drive 一并同步 `deck.json` / `profile.json`，也可改用整目录软链 `data/`，但注意避免两台机器同时回写导致 `.json` 冲突；更推荐仅通过环境变量 `ENGLISH_FLOW_DATA_DIR` 指定独立数据目录。

## 多 Agent 挂载

将整个 `english-flow/` 目录放进对应工具的 Skills 目录即可零改动复用（脚本通过 `<skill_dir>/scripts/` 自定位）：

- **Hermes / Claude Code / Codex / Antigravity**：放入各自 skills 目录（例如 `~/.claude/skills/english-flow` 或项目 `.agents/skills/english-flow`），直接说「开始今天的英语练习」。
- 如需把个人数据与技能仓库解耦，设置环境变量即可：
  ```bash
  export ENGLISH_FLOW_DATA_DIR="$HOME/.english-flow-data"
  ```

## 重置学习配置

首次对话时 Agent 会询问并生成 `data/profile.json`。想随时切换水平（`A2-B1` / `B1-B2` / `B2-C1`）、口音（美音/英音/交替）、题材或每日预算，直接对 Agent 说 **「修改我的配置」**，或删除 `data/profile.json` 后重新触发练习即可。

## 本地 TTS 扩展预留（Apple Silicon 48GB）

`scripts/tts_gen.py` 已把合成入口拆为 `synthesize_edge` 与 `synthesize_local_qwen3`。默认走免密钥的 Edge-TTS（`en-US-AndrewMultilingualNeural`、`en-US-AvaNeural`、`en-GB-SoniaNeural`）；后续在 M 系 48GB 机器上接入本地 **Qwen3-TTS / CosyVoice**（MLX 或本地 HTTP 推理服务）时，只需实现 `synthesize_local_qwen3()`，即可通过 `--engine qwen3` 无缝切换，无需改动 `SKILL.md` 或任何调度逻辑。
