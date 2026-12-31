# zhao-skills

个人通用 Agent Skills 合集，适用于 Codex、Claude Code、Gemini / Antigravity、OpenCode、Cursor 等编码智能体。设计原则为**精简、去重、渐进披露**（核心规则保持紧凑，细则按需加载）。

## 收录技能

| Skill | 定位 | 核心内容 |
| --- | --- | --- |
| [`agent-workflow`](skills/agent-workflow/SKILL.md) | 通用多 Agent 工程工作流 | Outcome + Verify 任务契约、执行深度路由、`/goal` 门禁、运行中纠偏、同线程上线自审、并行 worktree A/B 对比、Stacked PRs / AFK 队列 / 共享环境护栏（`references/pr-and-shared-env.md`）与架构术语索引（`references/architecture-terms.md`） |
| [`code-review`](skills/code-review/SKILL.md) | 只读双轴 PR / 变更审查 | Standards（仓内规范 + Fowler 坏味道基线 + 反过度设计 6 问/双轨/威胁模型划界）与 Spec（需求还原度）并行只读子代理审查，含根因去重计数与 `Major > 3` / 3 轮修补止损熔断（`references/gate-checklist.md`） |
| [`decision-record`](skills/decision-record/SKILL.md) | 关键决策记录与入库 | 记录问题背景、备选方案、决策理由与四维后果（收益、代价、风险与回滚路径），保留取代历史，提交前核对索引与脱敏（`scripts/check_decisions.py`） |
| [`diagnosing-bugs`](skills/diagnosing-bugs/SKILL.md) | 疑难缺陷与性能退化诊断循环 | 构建紧凑红灯反馈回路、最小复现、多假设证伪、带标签埋点、回归测试与**失败集合止损**（同失败集合反复且未刷新最好成绩时先查共同依赖）（`scripts/hitl-loop.template.sh`） |
| [`engineering-review`](skills/engineering-review/SKILL.md) | 整项目工程化客观评审 | 凭证据与反例做架构与可靠性评估；默认输出无源码链接的独立问答报告（配 `scripts/check_report.py` 机检），按需启用最严档（`strictest`）、12 项通用工程基线、大仓并行只读取证、开发侧可勾选修复清单（含 `Excluded` 台账）与贡献归因分析（`references/deep-audit.md`、`references/evidence.md`） |
| [`maintain-project-docs`](skills/maintain-project-docs/SKILL.md) | 项目文档维护 | 按读者任务补全文档、精简重复说明，保留业务规则与决策依据，核对实现差异并验证关键约定 |
| [`workbuddy-office`](skills/workbuddy-office/SKILL.md) | WorkBuddy Office 非官方集成 | 在本机创建或编辑 Word、Excel 和 PowerPoint 文件，支持局部修改、公式联动和批量处理（`scripts/Invoke-WorkBuddyOffice.ps1`） |

## 安装使用

使用 `workbuddy-office` 需自行安装 Windows x64 版 [WorkBuddy](https://www.workbuddy.cn/) 和 [PowerShell 7.2+](https://learn.microsoft.com/powershell/scripting/install/installing-powershell-on-windows)。

### 单独安装或下载

复制所需技能的命令，或下载对应的 ZIP。解压后，将同名文件夹整体放入 `~/.agents/skills/` 或工具指定的技能目录，例如 `~/.agents/skills/code-review/SKILL.md`。

| 技能 | 安装命令 | 下载 |
| --- | --- | --- |
| `agent-workflow` | `npx skills add ZhaoJun233/zhao-skills --skill agent-workflow` | [下载 ZIP](https://raw.githubusercontent.com/ZhaoJun233/zhao-skills/main/downloads/agent-workflow.zip) |
| `code-review` | `npx skills add ZhaoJun233/zhao-skills --skill code-review` | [下载 ZIP](https://raw.githubusercontent.com/ZhaoJun233/zhao-skills/main/downloads/code-review.zip) |
| `decision-record` | `npx skills add ZhaoJun233/zhao-skills --skill decision-record` | [下载 ZIP](https://raw.githubusercontent.com/ZhaoJun233/zhao-skills/main/downloads/decision-record.zip) |
| `diagnosing-bugs` | `npx skills add ZhaoJun233/zhao-skills --skill diagnosing-bugs` | [下载 ZIP](https://raw.githubusercontent.com/ZhaoJun233/zhao-skills/main/downloads/diagnosing-bugs.zip) |
| `engineering-review` | `npx skills add ZhaoJun233/zhao-skills --skill engineering-review` | [下载 ZIP](https://raw.githubusercontent.com/ZhaoJun233/zhao-skills/main/downloads/engineering-review.zip) |
| `maintain-project-docs` | `npx skills add ZhaoJun233/zhao-skills --skill maintain-project-docs` | [下载 ZIP](https://raw.githubusercontent.com/ZhaoJun233/zhao-skills/main/downloads/maintain-project-docs.zip) |
| `workbuddy-office` | `npx skills add ZhaoJun233/zhao-skills --skill workbuddy-office` | [下载 ZIP](https://raw.githubusercontent.com/ZhaoJun233/zhao-skills/main/downloads/workbuddy-office.zip) |

### 用 CLI 从列表选择技能

```bash
npx skills add ZhaoJun233/zhao-skills
```

### 手动克隆并链接到全局目录

```bash
git clone https://github.com/ZhaoJun233/zhao-skills.git
```

将 `skills/` 下的目录复制或链接至 `~/.agents/skills/`（及各工具对应的 `skills/` 目录）即可生效。

## 目录结构

```text
skills/
├── agent-workflow/
│   ├── SKILL.md
│   ├── agents/openai.yaml
│   └── references/
│       ├── architecture-terms.md
│       └── pr-and-shared-env.md
├── code-review/
│   ├── SKILL.md
│   ├── agents/openai.yaml
│   └── references/
│       └── gate-checklist.md
├── decision-record/
│   ├── SKILL.md
│   ├── agents/openai.yaml
│   ├── references/
│   │   └── template-and-consequences.md
│   └── scripts/
│       └── check_decisions.py
├── diagnosing-bugs/
│   ├── SKILL.md
│   ├── agents/openai.yaml
│   └── scripts/
│       └── hitl-loop.template.sh
├── engineering-review/
│   ├── SKILL.md
│   ├── agents/openai.yaml
│   ├── references/
│   │   ├── deep-audit.md
│   │   └── evidence.md
│   └── scripts/
│       └── check_report.py
├── maintain-project-docs/
│   └── SKILL.md
└── workbuddy-office/
    ├── SKILL.md
    └── scripts/
        └── Invoke-WorkBuddyOffice.ps1
```

## 更新下载包

在仓库根目录运行以下命令，将 `name` 改为目标技能名。命令从 `HEAD` 读取已提交的技能文件。

```bash
name=code-review
git archive --format=zip --mtime=2000-01-01T00:00:00Z -o "downloads/$name.zip" HEAD:skills "$name"
```
