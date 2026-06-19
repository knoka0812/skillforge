# SkillForge

> A minimal Skill Pipeline + Agent Loop framework for document-driven AI agents.

SkillForge 是一个最小化 Skill Pipeline + Agent Loop 框架，用 Markdown 定义可执行 AI 技能。

它展示了如何构建一个文档驱动的 AI Agent：技能以 Markdown 文件定义，运行时动态发现，由 LLM 自动选择，并通过脚本或 LLM 自身执行。本项目适合用来理解 Skill Pipeline、渐进式披露、Tool Calling、Agent Loop 和技能执行机制。

---

## 一、核心理念

**LLM 模型对 Skill 这个概念一无所知。Skill Pipeline 是 100% 的应用层魔法。**

模型只做一件事：**读 prompt、写回复**。它不知道自己在"调用 Skill"。

### 关键洞察

> "The skill selection mechanism has no algorithmic routing or intent classification at the code level. Claude Code doesn't use embeddings, classifiers, or pattern matching... The decision happens inside Claude's forward pass through the transformer, not in the application code."

**Skill 选择靠的是 LLM 通用推理能力，不是应用层的定制路由。**

### 为什么融合？

**Skill Pipeline** 提供了优雅的技能管理：
- 动态加载，无需改代码
- 文档驱动，自然语言定义
- 渐进式披露，按需加载

**Agent** 提供了强大的执行能力：
- 多步任务自动执行
- 任务规划和拆解
- 历史记忆持久化

融合后，我们得到一个既能**灵活扩展技能**，又能**自主完成复杂任务**的 AI Agent。

### 核心特性

```
┌─────────────────────────────────────────────────────────────┐ 
│                    Skill Agent 融合版                        │ 
├─────────────────────────────────────────────────────────────┤
│  ✅ 动态技能加载     从 skills/ 目录自动发现和加载               │
│  ✅ 文档驱动定义     skill.md 自然语言描述,无需改代码             │
│  ✅ 智能脚本提取     LLM 从文档自动提取脚本路径和参数              │
│  ✅ 双执行模式       有脚本→应用层执行,无脚本→LLM 执行            │
│  ✅ 多步任务执行     Agent Loop 自动处理多技能协作               │
│  ✅ 任务规划拆解     可选的任务分解,智能合并步骤                  │
│  ✅ 智能路由判断     不相关请求直接回复,不强制调用技能             │
│  ✅ 结果综合         多步任务自动综合所有步骤结果                 │
│  ✅ 记忆持久化       跨会话保留上下文,支持连续对话                 │
└─────────────────────────────────────────────────────────────┘
```

---

## 二、架构设计

### 整体架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                         用户任务                                     │
│     python skill_agent.py --plan "查北京天气并翻译成英文"               │
└─────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      1. 初始化阶段                                    │
│                                                                     │
│  SkillRegistry 扫描 skills/ 目录                                     │
│  加载所有 skill.md / SKILL.md 文件                                    │
│  构建 system prompt（包含技能列表和路由规则）                            │
└─────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      2. 路由判断（API Call）                          │
│                                                                     │
│  LLM 判断用户请求是否匹配某个技能：                                      │
│  - 匹配 → 调用 use_skill 工具                                         │
│  - 不匹配 → 直接回复用户（不调用任何工具）                                │
└─────────────────────────────────────────────────────────────────────┘
                          │                    │
                    匹配技能              不匹配
                          │                    │
                          ▼                    ▼
┌──────────────────────────┐    ┌─────────────────────────┐
│  3. 规划阶段（可选）        │    │  直接回复                │
│                          │    │  LLM 用自身知识回答       │
│  LLM 拆解任务为步骤         │   └─────────────────────────┘
│  ["查天气", "翻译成英文"]   │
└──────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      4. Agent Loop                                  │
│                                                                     │
│  for step in steps:                                                 │
│    while 任务未完成:                                                  │
│      LLM 选择技能 → 执行技能 → 返回结果 → LLM 判断下一步                  │
│                                                                     │
│  技能执行流程：                                                        │
│    1. LLM 从文档提取脚本路径（仅文档明确提到时）                           │
│    2. 有脚本 → 应用层 subprocess.run() 执行                            │
│       无脚本 → LLM 根据 skill.md 直接执行                              │
│    3. 返回执行结果给 LLM                                               │
│                                                                      │
│  ⚠️ 如果上下文中已有相关数据，LLM 会直接使用，不重复调用                    │
└─────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      5. 结果综合（多步任务）                           │
│                                                                     │
│  多步任务完成后，LLM 综合所有步骤结果生成最终回答                           │
│  确保不遗漏任何步骤的信息                                               │
└─────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      6. 记忆持久化                                    │
│                                                                     │
│  保存任务和结果到 agent_memory.md                                      │
│  下次对话时可加载历史上下文                                             │
└─────────────────────────────────────────────────────────────────────┘

```

---

## 三、处理流程详解

### 三种请求类型

```
┌─────────────────────────────────────────────────────────────────────┐
│  类型 1: 无技能需求                                                    │
│                                                                     │
│  用户: "我好害怕" / "上海到郑州怎么走"                                   │
│  → LLM 直接回复，不调用任何工具                                         │
│  → API 调用: 1 次                                                    │
├─────────────────────────────────────────────────────────────────────┤
│  类型 2: 单技能需求                                                    │
│                                                                     │
│  用户: "北京天气" / "你好翻译成英文"                                     │
│  → LLM 选择技能 → 执行 → 生成回复                                       │
│  → API 调用: 3-4 次                                                  │
├─────────────────────────────────────────────────────────────────────┤
│  类型 3: 多技能需求（--plan模式更为精细）                                │
│                                                                     │
│  用户: --plan "查北京天气并翻译成英文"                                  │
│  → 规划拆解 → 逐步执行多个技能 → 整合结果                                │
│  → API 调用: 6+ 次                                                   │
└─────────────────────────────────────────────────────────────────────┘
```

### API 调用次数分析

**无技能需求**:
```
用户: "我好害怕"
└── API Call #1: LLM 判断不匹配 → 直接回复
总计: 1 次
```

**单步任务（有脚本）**:
```
用户: "北京天气"
├── API Call #1: LLM 选择技能 "天气查询"
├── API Call #2: LLM 提取脚本路径和参数
└── API Call #3: LLM 生成最终回复
总计: 3 次
```

**单步任务（无脚本）**:
```
用户: "我好害怕，翻译为英文"
├── API Call #1: LLM 选择技能 "翻译助手"
├── API Call #2: LLM 判断无脚本 → script: null
├── API Call #3: LLM 执行翻译
└── API Call #4: LLM 生成最终回复
总计: 4 次
```

**多步任务（有规划）**:
```
用户: --plan "查北京天气并翻译成英文"
├── API Call #1: 规划 - 拆解任务
├── Step 1: 查询北京天气（有脚本）
│   ├── API Call #2: 选择技能
│   └── API Call #3: 提取脚本参数 + 执行脚本
├── Step 2: 翻译成英文（无脚本）
│   ├── API Call #4: 选择技能
│   ├── API Call #5: 判断无脚本
│   └── API Call #6: LLM 执行翻译
├── API Call #N: 综合所有步骤结果，生成最终回复
总计: 6+ 次
```

---

## 四、技能执行模式

Skill Agent 支持两种技能执行模式，根据技能文档是否有脚本**自动选择**：

### 模式 A：脚本执行

适用于需要外部数据或 API 调用的技能（如：天气查询、终端执行、Tavily 搜索）。

```
┌─────────────────────────────────────────────────────────────────────┐
│  1. LLM 读取 skill.md，发现文档中提到了 scripts/xxx.py                  │
│     ↓                                                               │
│  2. LLM 提取脚本路径和参数                                             │
│     输出: {"script": "scripts/get_weather.py", "params": ["北京"]}   │
│     ↓                                                               │
│  3. 应用层执行脚本                                                     │
│     subprocess.run(["python3", "scripts/get_weather.py", "北京"])    │
│     ↓                                                               │
│  4. 返回执行结果                                                      │
│     {"script_result": {"city": "北京", "weather": "多云"}}            │
└─────────────────────────────────────────────────────────────────────┘
```

**示例输出**:
```
[技能: 天气查询]
[脚本: scripts/get_weather.py, 参数: ['北京']]
[输出: {"city": "北京", "weather": "多云", "temperature": 17, ...}]
```

### 模式 B：LLM 执行

适用于纯文本处理类技能（如：翻译助手、计算器），无需外部脚本。

```
┌─────────────────────────────────────────────────────────────────────┐
│  1. LLM 读取 skill.md，发现文档中没有提到任何脚本                         │
│     ↓                                                               │
│  2. LLM 提取脚本路径 → script: null                                   │
│     ↓                                                               │
│  3. LLM 根据 skill.md 的规则直接执行任务                                │
│     输入: skill.md 内容 + 用户请求 + 上下文                             │
│     ↓                                                               │
│  4. 返回执行结果                                                      │
│     {"llm_result": {"result": "I'm so scared."}}                    │
└─────────────────────────────────────────────────────────────────────┘
```

**示例输出**:
```
[技能: 翻译助手]
[LLM 执行技能]
[输出: {"result": "I'm so scared."}]
```

### 对比

| | 脚本执行 | LLM 执行 |
|---|---|---|
| **适用场景** | 需要外部数据、API 调用 | 纯文本处理、翻译、计算 |
| **执行位置** | 应用层（subprocess） | 模型层（LLM） |
| **结果确定性** | ✅ 确定性强 | ⚠️ 依赖 prompt |
| **扩展方式** | 编写 Python 脚本 | 只需 skill.md 文档 |
| **API 调用** | 1 次（提取脚本） | 1 次（提取） + 1 次（执行） |

### 关键设计点

#### 1. 每种技能都有"执行结果"

```
无脚本技能返回 → {"skill_name": "翻译助手", "llm_result": {"result": "I'm so scared."}}
LLM 收到结果 → 任务完成 → 停止循环
```

#### 2. 脚本幻觉防护

LLM 可能会幻觉出不存在的脚本路径。通过 prompt 设计防止：

```
❌ 弱 prompt（会幻觉）:
  "找出脚本路径（通常是 scripts/xxx.py）"
  → LLM 为翻译助手幻觉出 scripts/translate.py

✅ 强 prompt（不幻觉）:
  "只有在文档中明确提到了脚本文件路径时，才提取脚本路径"
  "如果文档中没有提及任何脚本，则 script 必须为 null"
  → LLM 正确返回 script: null
```

#### 3. 智能路由

不是所有请求都需要调用技能。System prompt 明确区分：

```
## 什么时候调用技能
- 用户的需求明确匹配某个技能的功能时才调用

## 什么时候不调用技能（直接回复）
- 聊天、问候、情感表达（如"我好害怕"、"谢谢"）
- 一般性问答（与所有技能无关的问题）

## 规则
- 不相关请求：直接回复，不要调用任何技能
- 不要为了使用技能而强行匹配
```

---

## 五、项目结构

```
skillforge/
├── skill_agent.py              # Skill Agent 主程序（融合版）
├── requirements.txt            # Python 依赖
├── README.md                   # 项目文档
├── LICENSE                     # MIT License
└── skills/                     # 技能目录
    ├── weather/                # 天气查询技能（脚本执行）
    │   ├── skill.md
    │   └── scripts/
    │       └── get_weather.py
    ├── calculator/             # 计算器技能（LLM 执行）
    │   └── skill.md
    ├── translator/             # 翻译助手技能（LLM 执行）
    │   └── skill.md
    ├── terminal/               # 终端执行技能（脚本执行）
    │   ├── skill.md
    │   └── scripts/
    │       └── run_terminal.py
    └── tavily-1.0.0/           # Tavily 搜索技能（脚本执行）
        ├── SKILL.md
        └── scripts/
            └── tavily_search.py
```

---

## 六、核心类设计

### 6.1 Skill 类

```python
class Skill:
    """技能类 - 表示一个可执行的技能"""
    
    name: str              # 技能名称（唯一标识）
    description: str       # 技能描述（用于 LLM 选择）
    content: str           # skill.md 正文（包含脚本说明和执行规则）
    skill_dir: Path        # 技能目录（定位脚本路径）
```

### 6.2 SkillRegistry 类

```python
class SkillRegistry:
    """技能注册表 - 管理所有可用技能"""
    
    skills: Dict[str, Skill]  # 技能字典
    
    def _discover_skills():
        """扫描 skills/ 目录，支持 skill.md 和 SKILL.md"""
    
    def _parse_skill(skill_file: Path):
        """解析 skill.md，提取 name, description, content"""
    
    def get_skill(name: str):
        """根据名称获取技能"""
```

### 6.3 SkillAgent 类

```python
class SkillAgent:
    """Skill Agent - 融合版主类"""
    
    MEMORY_FILE = "agent_memory.md"
    
    # 核心方法
    
    def run(task, use_plan=False, max_iterations=10):
        """运行 Agent：路由判断 → 技能执行 / 直接回复"""
    
    def _create_plan(task):
        """LLM 拆解任务为步骤（--plan 模式）"""
    
    def _get_tools_definition():
        """将 skills 转换为 use_skill tool 定义"""
    
    def _use_skill(skill_name, user_input, context):
        """执行单个技能（自动选择脚本/LLM 模式）"""
    
    def _extract_script_and_params_with_llm():
        """LLM 从文档提取脚本路径（有防幻觉设计）"""
    
    def _execute_script():
        """应用层执行脚本（subprocess.run）"""
    
    def _execute_with_llm():
        """LLM 执行无脚本技能"""
    
    def _load_memory() / _save_memory():
        """记忆持久化"""
```

---

## 七、skill.md 格式

### 有脚本的技能

```markdown
---
name: "天气查询"
description: "查询指定城市的实时天气信息。当用户询问天气、温度、下雨等情况时使用。"
---

# 天气查询技能

查询指定城市的实时天气，数据来自 uapis.cn API。

## 脚本调用

```bash
scripts/get_weather.py 北京
scripts/get_weather.py Shanghai

## 输出格式

🌤️ **{城市}** 天气预报
...
```

### 无脚本的技能

```
---
name: "翻译助手"
description: "中英文互译。当用户需要翻译内容时使用。"
---

# 翻译助手技能

## 翻译规则
- 中文→英文：使用地道英语表达
- 英文→中文：使用自然流畅的中文
- 保留专有名词原样
```

### 关键要点

1. **frontmatter 中的 description 是关键**，这是 LLM 选择技能的主要依据
2. **有脚本时**：在正文中用代码块明确标明脚本调用方式
3. **无脚本时**：正文只需描述执行规则，不要提及脚本
4. **LLM 会严格按文档内容判断**：文档中提到了脚本路径才提取，不会幻觉

### 如何写好 description？

```yaml
# ❌ 差
description: "搜索"

# ✅ 好
description: "AI-optimized web search. Use when you need web research, 
current events lookup, domain-specific search, or fact-checking."
```

写 description 三原则：

1. **列举具体场景**：什么时候用这个 skill
2. **包含触发关键词**：search、news、翻译、天气 等
3. **说明能力边界**：支持什么，不支持什么

---

## 八、完整交互示例

### 示例 1：无技能需求

```bash
$ python skill_agent.py "我好害怕"
```

```
==================================================
Skill Agent - 融合版
==================================================
模型: ernie-5.0-thinking-preview
任务: 我好害怕
==================================================
✓ 已加载技能: 计算器, 终端执行, 翻译助手, tavily, 天气查询

助手: 我理解你现在的感受，如果你愿意具体说说害怕的原因，我会尽力陪你一起面对或提供支持。
==================================================
总计 API 调用: 1 次
执行动作: 0 次
```

### 示例 2：单步任务（有脚本）

```bash
$ python skill_agent.py "北京天气"
```

```
  [API Call #1]
  [调用技能: 天气查询]
    [技能: 天气查询]
    [脚本: scripts/get_weather.py, 参数: ['北京']]
    [输出: {"city": "北京", "weather": "多云", ...}]

助手: 北京当前天气为多云，气温17℃，湿度22%，南风2级...
总计 API 调用: 3 次
```

### 示例 3：单步任务（无脚本 - LLM 执行）

```bash
$ python skill_agent.py "我好害怕，翻译为英文"
```

```
  [API Call #1]
  [调用技能: 翻译助手]
    [技能: 翻译助手]
    [LLM 执行技能]
    [输出: {"result": "I'm so scared."}]

助手: "我好害怕"翻译为英文是"I'm so scared."。
总计 API 调用: 4 次
```

### 示例 4：多步任务（规划模式 - 含结果综合）

```bash
$ python skill_agent.py --plan "我从郑州要去上海，给我查下怎么走，另外看下上海明天天气"
```

```
[Planning] 拆解任务...
[Plan] 2 个步骤
  1. 使用tavily查询郑州到上海的交通路线方案
  2. 调用天气查询获取上海明天天气情况

[Step 1/2] 使用tavily查询郑州到上海的交通路线方案
  [调用技能: tavily]
    [脚本: scripts/tavily_search.py, 参数: ['郑州到上海的交通路线方案']]
    [输出: 郑州到上海有高铁，最快约3小时43分钟...]

[Step 2/2] 调用天气查询获取上海明天天气情况
  [调用技能: 天气查询]
    [脚本: scripts/get_weather.py, 参数: ['上海']]
    [输出: {"city": "上海", "weather": "多云", "temperature": 15, ...}]

[API Call #5 - 综合结果]

助手: ### 郑州到上海交通路线及上海明日天气综合信息

#### 一、郑州至上海交通路线方案
**高铁**: G3146次，耗时3小时43分钟，二等座约565.5元...
**普速**: K736次，耗时约12小时，硬座128.5元起...

#### 二、上海明日天气（2026年3月24日）
- 天气状况：小雨，最高13℃，最低11℃
- 建议：出行请携带雨具...

#### 三、综合建议
- 优先选择高铁出行，可减少雨天暴露时间
- 携带雨具，注意防雨保暖

总计 API 调用: 5 次
执行动作: 3 次
```

---

## 九、快速开始

### 1. 环境准备

```bash
cd skill_demo
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. 配置 API

```bash
export AI_STUDIO_API_KEY="your-api-key"
export AI_STUDIO_BASE_URL="https://aistudio.baidu.com/llm/lmapi/v3"
```

### 3. 运行

```bash
# 单步任务
python skill_agent.py "北京天气"

# 多步任务（启用规划）
python skill_agent.py --plan "查北京天气并翻译成英文"

# 查看帮助
python skill_agent.py
```

---

## 十、如何添加新技能

### 步骤 1：创建技能目录

```bash
mkdir -p skills/joke/scripts
```

### 步骤 2：创建 skill.md

**有脚本的版本**（需要 Python 脚本执行）:

```markdown
---
name: "笑话生成"
description: "生成各种类型的笑话。当用户想听笑话、幽默内容时使用。"
---

# 笑话生成技能

## 脚本调用

```bash
scripts/get_joke.py "冷笑话"
scripts/get_joke.py "谐音梗"


## 参数说明

- type: 笑话类型（可选）：冷笑话、谐音梗等
```

**无脚本的版本**（LLM 直接执行）:

```
---
name: "笑话生成"
description: "生成各种类型的笑话。当用户想听笑话、幽默内容时使用。"
---

# 笑话生成技能

根据用户请求生成幽默、健康的笑话内容。

## 规则
- 优先使用经典的冷笑话和谐音梗
- 笑话内容要健康、积极
- 可以根据用户指定的类型生成
```

### 步骤 3：创建脚本（可选，仅脚本模式需要）

```python
# skills/joke/scripts/get_joke.py
import json, random, sys

jokes = {
    "冷笑话": ["为什么程序员总是分不清万圣节和圣诞节？因为 Oct 31 = Dec 25"]
}

joke_type = sys.argv[1] if len(sys.argv) > 1 else "冷笑话"
joke_list = jokes.get(joke_type, jokes["冷笑话"])

print(json.dumps({"type": joke_type, "joke": random.choice(joke_list)}, ensure_ascii=False))
```

### 步骤 4：自动生效

重新运行程序，新技能自动加载！

---

## 十一、踩坑记录

### 坑 1：Agent Loop 无限循环

**问题**：无脚本技能只返回说明书，LLM 看不到执行结果，一直重复调用。
**解决**：无脚本技能增加 LLM 执行模式，确保每次技能调用都有明确的执行结果。

### 坑 2：脚本幻觉

**问题**：LLM 为没有脚本的技能幻觉出不存在的脚本路径（如 scripts/translate.py）。
**解决**：修改提取 prompt，要求"只有在文档中明确提到了脚本文件路径时"才提取。

### 坑 3：不相关请求强制调用技能

**问题**："我好害怕"这种情感表达也被路由到翻译技能。
**解决**：System prompt 明确区分"什么时候调用"和"什么时候不调用"，避免强行匹配。

### 坑 4：最终结果丢失

**问题**：`messages[-1]` 取到的是 tool message 而非 assistant 回复，导致输出"任务完成"。
**解决**：反向遍历 messages 查找最后一个 assistant 消息。

### 坑 5：多步任务结果不完整

**问题**：多步任务（--plan）最终只返回最后一步的结果，前面的步骤信息丢失。
**解决**：所有步骤执行完后，增加一次"综合结果" API 调用，让 LLM 基于所有步骤数据生成完整回答。

### 坑 6：规划粒度过细导致重复调用

**问题**："查看目录文件并总结"被拆成 3 步（执行 ls、解析输出、生成报告），导致 `ls` 被执行 3 次。
**解决**：优化规划 prompt，要求"尽量合并步骤，分析/总结类任务不单独拆出"。

---

## 十二、技术要点

### 12.1 Progressive Disclosure（渐进式披露）

```
初始状态:
  只注入 skill descriptions → 几百 token
  LLM 可以快速了解可用技能
  
     ↓ 触发时
     
完整加载:
  加载 skill.md 全文 → 几千 token
  LLM 提取脚本路径 / 执行翻译任务
```

### 12.2 应用层 vs 模型层分工

| 任务 | 执行者 | 说明 |
|------|--------|------|
| 文件扫描 | 应用层 | 文件系统操作 |
| YAML 解析 | 应用层 | 结构化数据处理 |
| 技能路由 | **模型层** | 语义理解（匹配/不匹配） |
| 脚本提取 | **模型层** | 从文档理解（防幻觉） |
| 参数提取 | **模型层** | 语义理解 |
| 脚本执行 | 应用层 | subprocess.run() |
| 技能执行（无脚本） | **模型层** | 按规则生成结果 |
| 任务规划 | **模型层** | 推理能力 |
| 结果生成 | **模型层** | 自然语言生成 |
| 记忆存储 | 应用层 | 文件 I/O |

### 12.3 Memory 设计

```markdown
## 2026-03-23 13:26:10
**Task:** 查北京天气并翻译成英文
**Result:** Beijing Weather Forecast...

## 2026-03-23 13:30:00
**Task:** 上海天气
**Result:** 上海天气预报...
```

- 自动追加任务记录
- 只保留最近 100 行（防止 context 膨胀）
- 新对话时可加载历史上下文

---

## 十三、参考资料

- [拆解 Skill Pipeline：AI 编程工具的「技能注入」到底是怎么实现的？](https://polly.wang/skill-pipeline-deep-dive/)
- [Claude Agent Skills 官方文档](https://docs.anthropic.com/en/docs/agents-and-tools/agent-skills)
- [Agent Skills 开放标准](https://agentskills.io/)
- [OpenAI Function Calling](https://platform.openai.com/docs/guides/function-calling)

---

## License

MIT
