"""
Skill Agent - 融合版

融合 Skill Pipeline + Agent-Plus：
- 动态 Skills（从 skills/ 目录加载）
- Agent Loop（多步任务执行）
- Planning（任务拆解）
- Memory（持久化上下文）
"""

import os
import re
import json
import yaml
import subprocess
from pathlib import Path
from datetime import datetime
from openai import OpenAI
from typing import Dict, List, Optional, Any


class Skill:
    """技能类"""
    
    def __init__(self, name: str, description: str, content: str, skill_dir: Path = None):
        self.name = name
        self.description = description
        self.content = content
        self.skill_dir = skill_dir


class SkillRegistry:
    """技能注册表"""
    
    def __init__(self, skills_dir: str = "skills"):
        self.skills_dir = Path(skills_dir)
        self.skills: Dict[str, Skill] = {}
        self._discover_skills()
    
    def _discover_skills(self):
        if not self.skills_dir.exists():
            return
        
        for skill_folder in self.skills_dir.iterdir():
            if skill_folder.is_dir():
                skill_file = skill_folder / "skill.md"
                if not skill_file.exists():
                    skill_file = skill_folder / "SKILL.md"
                
                if skill_file.exists():
                    skill = self._parse_skill(skill_file)
                    if skill:
                        self.skills[skill.name] = skill
                        print(f"✓ 已加载技能: {skill.name}")
    
    def _parse_skill(self, skill_file: Path) -> Optional[Skill]:
        try:
            with open(skill_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            match = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)$', content, re.DOTALL)
            if match:
                metadata = yaml.safe_load(match.group(1))
                body = match.group(2)
            else:
                metadata = {}
                body = content
            
            return Skill(
                name=metadata.get('name', skill_file.parent.name),
                description=metadata.get('description', ''),
                content=body.strip(),
                skill_dir=skill_file.parent
            )
        except Exception as e:
            print(f"解析失败 {skill_file}: {e}")
            return None
    
    def get_skill(self, name: str) -> Optional[Skill]:
        return self.skills.get(name)


class SkillAgent:
    """Skill Agent - 融合版"""
    
    MEMORY_FILE = "agent_memory.md"
    
    def __init__(self, api_key: str, base_url: str, model: str):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        self.registry = SkillRegistry()
        self.api_call_count = 0
    
    def _get_tools_definition(self) -> List[Dict]:
        """将 skills 转换为 tools 定义（包含技能名称+描述）"""
        # 1. 构建带描述的技能详情（给模型看完整的技能说明）
        skill_details = []
        for skill_name, skill in self.registry.skills.items():
            # 拼接「技能名：技能描述」，无描述则显示"无描述"
            skill_desc = skill.description.strip() if skill.description else "无描述"
            skill_details.append(f"- {skill_name}：{skill_desc}")
        
        # 2. 纯技能名称列表（用于参数可选值提示）
        skill_names = ", ".join(self.registry.skills.keys())
        
        # 3. 组装工具定义（包含完整的技能描述）
        return [
            {
                "type": "function",
                "function": {
                    "name": "use_skill",
                    "description": f"""使用技能执行任务。请根据用户需求选择最匹配的技能，可用技能列表及说明：
    {chr(10).join(skill_details)}

    当需要使用某个技能完成用户任务时调用此工具，务必选择与任务最匹配的技能名称。""",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "skill_name": {
                                "type": "string",
                                "description": f"技能名称（必须从以下列表选择）：{skill_names}",
                                "enum": list(self.registry.skills.keys())  # 强制限定可选值，避免传错
                            },
                            "user_input": {
                                "type": "string",
                                "description": "传递给技能的用户输入或任务描述（需包含技能执行所需的关键信息，如查天气需指定城市、翻译需提供待翻译文本）"
                            }
                        },
                        "required": ["skill_name", "user_input"]
                    }
                }
            }
        ]
    
    def _extract_script_and_params_with_llm(self, user_input: str, skill: Skill) -> Dict[str, Any]:
        """LLM 从文档提取脚本和参数"""
        extract_prompt = f"""请根据技能文档内容，判断是否有可执行的脚本。

## 技能文档
{skill.content}

## 用户输入
{user_input}

## 任务
1. 仔细阅读技能文档，**只有在文档中明确提到了脚本文件路径时**，才提取脚本路径
2. 如果文档中没有提及任何脚本（如 scripts/xxx.py），则 script 必须为 null
3. 如果有脚本，从用户输入中提取脚本需要的参数值

## 输出格式
只返回 JSON，不要其他内容：
{{"script": "脚本路径", "params": ["参数1", ...]}}

没有脚本时必须返回：
{{"script": null, "params": []}}"""
        
        self.api_call_count += 1
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": extract_prompt}],
                temperature=0
            )
            
            result_text = response.choices[0].message.content.strip()
            json_match = re.search(r'\{[^{}]*\}', result_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(0))
        except Exception as e:
            print(f"    [提取失败: {e}]")
        
        return {"script": None, "params": []}
    
    def _execute_script(self, skill: Skill, script_path: str, params: List[str]) -> Dict[str, Any]:
        """执行脚本"""
        full_path = skill.skill_dir / script_path
        if not full_path.exists():
            return {"error": f"脚本不存在: {script_path}"}
        
        try:
            cmd = ["python3", str(full_path)] + params
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode != 0:
                return {"error": result.stderr or "执行失败"}
            
            output = result.stdout.strip()
            try:
                return json.loads(output)
            except:
                return {"output": output}
        except subprocess.TimeoutExpired:
            return {"error": "执行超时"}
        except Exception as e:
            return {"error": str(e)}
    
    def _execute_with_llm(self, user_input: str, skill: Skill, context: str = "") -> Dict[str, Any]:
        """
        方案 A：无脚本时，LLM 执行技能
        
        Args:
            user_input: 用户请求
            skill: 技能对象
            context: 上下文信息（如之前的执行结果）
        """
        execute_prompt = f"""你是一个技能执行者。请根据技能文档和用户请求，执行任务并返回结果。

## 技能文档
{skill.content}

## 用户请求
{user_input}

## 上下文信息（之前步骤的结果）
{context if context else "无上下文信息"}

## 要求
1. 严格按照技能文档的规则执行
2. 严格按照用户请求的要求执行（注意目标语言等细节）
3. 返回 JSON 格式结果
4. 结果要完整、准确

## 输出格式
{{"result": "执行结果内容"}}"""
        
        self.api_call_count += 1
        print(f"    [LLM 执行技能]")
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": execute_prompt}],
                temperature=0
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # 尝试解析 JSON
            json_match = re.search(r'\{[^{}]*\}', result_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(0))
            
            # 无法解析，直接返回文本
            return {"result": result_text}
        except Exception as e:
            return {"error": str(e)}
    
    def _use_skill(self, skill_name: str, user_input: str, context: str = "") -> str:
        """
        执行技能
        
        Args:
            skill_name: 技能名称
            user_input: 用户请求
            context: 上下文信息（如之前步骤的执行结果）
        """
        skill = self.registry.get_skill(skill_name)
        if not skill:
            return json.dumps({"error": f"未找到技能: {skill_name}"}, ensure_ascii=False)
        
        print(f"    [技能: {skill.name}]")
        
        # 提取脚本和参数
        extraction = self._extract_script_and_params_with_llm(user_input, skill)
        script_path = extraction.get("script")
        params = extraction.get("params", [])
        
        result = {
            "skill_name": skill.name
        }
        
        if script_path:
            # 有脚本：执行脚本
            print(f"    [脚本: {script_path}, 参数: {params}]")
            script_result = self._execute_script(skill, script_path, params)
            result["script_result"] = script_result
            print(f"    [输出: {json.dumps(script_result, ensure_ascii=False)[:200]}...]")
        else:
            # 无脚本：LLM 执行（方案 A）
            llm_result = self._execute_with_llm(user_input, skill, context)
            result["llm_result"] = llm_result
            print(f"    [输出: {json.dumps(llm_result, ensure_ascii=False)[:200]}...]")
        
        return json.dumps(result, ensure_ascii=False, indent=2)
    
    def _load_memory(self) -> str:
        """加载记忆"""
        if not os.path.exists(self.MEMORY_FILE):
            return ""
        try:
            with open(self.MEMORY_FILE, 'r') as f:
                content = f.read()
                lines = content.split('\n')
                return '\n'.join(lines[-100:]) if len(lines) > 100 else content
        except:
            return ""
    
    def _save_memory(self, task: str, result: str):
        """保存记忆"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = f"\n## {timestamp}\n**Task:** {task}\n**Result:** {result[:500]}...\n" if len(result) > 500 else f"\n## {timestamp}\n**Task:** {task}\n**Result:** {result}\n"
        try:
            with open(self.MEMORY_FILE, 'a') as f:
                f.write(entry)
        except:
            pass
    
    def _create_plan(self, task: str) -> List[str]:
        """创建执行计划"""
        # 1. 构建带描述的技能详情（给模型看完整的技能说明）
        skill_details = []
        for skill_name, skill in self.registry.skills.items():
            # 拼接「技能名：技能描述」，无描述则显示"无描述"
            skill_desc = skill.description.strip() if skill.description else "无描述"
            skill_details.append(f"- {skill_name}：{skill_desc}")
        
        print("[Planning] 拆解任务...")
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": f"""将任务拆解为具体步骤。

    ## 可用技能及说明
    {chr(10).join(skill_details)}

    ## 拆解原则
    1. 尽量合并步骤，能用 1-2 步完成的不要拆成多步
    2. 只有真正需要调用不同技能时才拆分为多步
    3. "分析数据"、"总结"、"整理"等步骤不需要单独拆出，应合并到获取数据的步骤中
    4. 如果只需要一个技能就能完成，就只返回 1 个步骤

    ## 示例
    ❌ 差的拆解: ["执行ls命令", "解析输出结果", "统计文件数量", "生成报告"]
    ✅ 好的拆解: ["执行ls -l命令获取文件列表并总结"]

    返回 JSON 格式：
    {{"steps": ["步骤1", "步骤2", ...]}}"""},
                {"role": "user", "content": f"任务: {task}"}
            ],
            response_format={"type": "json_object"}
        )
        
        try:
            plan_data = json.loads(response.choices[0].message.content)
            steps = plan_data.get("steps", [task])
            print(f"[Plan] {len(steps)} 个步骤")
            for i, step in enumerate(steps, 1):
                print(f"  {i}. {step}")
            return steps
        except:
            return [task]
    
    def run(self, task: str, use_plan: bool = False, max_iterations: int = 10):
        """
        运行 Agent
        
        Args:
            task: 用户任务
            use_plan: 是否启用任务规划
            max_iterations: 最大迭代次数
        """
        memory = self._load_memory()
        
        system_prompt = f"""你是一个智能助手，拥有以下技能：
{', '.join(self.registry.skills.keys())}

## 什么时候调用技能
- 用户的需求明确匹配某个技能的功能时才调用
- 例如：查天气→天气查询，搜索新闻→tavily，翻译→翻译助手

## 什么时候不调用技能（直接回复）
- 聊天、问候、情感表达（如"我好害怕"、"谢谢"）
- 一般性问答（与所有技能无关的问题）
- 你无法完成或无法理解的请求
- 上下文中已有足够数据可以直接分析或总结时

## 重要规则
- 不相关请求：直接回复，不要调用任何技能
- 不要为了使用技能而强行匹配
- 如果对话历史中已经有相关数据（如之前步骤已获取的结果），直接使用已有数据分析，不要重复调用同一个技能
- 严格根据用户需求判断，没需要就不调用"""
        
        if memory:
            system_prompt += f"\n\n## 历史记录\n{memory}"
        
        messages = [{"role": "system", "content": system_prompt}]
        
        # 规划模式
        if use_plan:
            steps = self._create_plan(task)
        else:
            steps = [task]
        
        all_actions = []
        step_results = []  # 收集每个步骤的结果作为上下文
        
        for step_idx, step in enumerate(steps, 1):
            if len(steps) > 1:
                print(f"\n[Step {step_idx}/{len(steps)}] {step}")
            
            messages.append({"role": "user", "content": step})
            
            # 构建上下文： 之前步骤的结果
            context = "\n".join(step_results) if step_results else ""
            
            # Agent Loop
            for iteration in range(max_iterations):
                self.api_call_count += 1
                
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=self._get_tools_definition(),
                    tool_choice="auto"
                )
                
                message = response.choices[0].message
                
                # 检查是否调用工具
                if not message.tool_calls or len(message.tool_calls) == 0:
                    # 任务完成， 收集结果
                    messages.append({"role": "assistant", "content": message.content})
                    all_actions.append(f"Step {step_idx}: {message.content}")
                    step_results.append(f"Step {step_idx} 结果: {message.content[:500]}")
                    break
                
                # 处理每个 tool call
                tool_call = message.tool_calls[0]  # 只处理第一个
                tool_call_id = tool_call.id
                
                if tool_call.function.name == "use_skill":
                    args = json.loads(tool_call.function.arguments)
                    skill_name = args.get("skill_name")
                    user_input = args.get("user_input", step)
                    
                    print(f"\n  [API Call #{self.api_call_count}]")
                    print(f"  [调用技能: {skill_name}]")
                    
                    # 执行技能（传入上下文)
                    tool_result = self._use_skill(skill_name, user_input, context)
                    all_actions.append({"skill": skill_name, "input": user_input})
                    
                    # 更新上下文： 添加当前工具结果
                    step_results.append(f"Step {step_idx} - {skill_name}: {tool_result[:500]}")
                    
                    # 添加 assistant 消息（包含 tool_calls）
                    messages.append({
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [{
                            "id": tool_call_id,
                            "type": "function",
                            "function": {
                                "name": tool_call.function.name,
                                "arguments": tool_call.function.arguments
                            }
                        }]
                    })
                    
                    # 添加 tool result
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call_id,
                        "content": tool_result
                    })
        
        # 获取最终结果
        if len(steps) > 1 and use_plan:
            # 多步任务：让 LLM 综合所有步骤结果
            self.api_call_count += 1
            print(f"\n[API Call #{self.api_call_count} - 综合结果]")
            
            synthesis_prompt = f"""请根据以下各步骤的执行结果，综合回答用户的原始任务。

## 用户原始任务
{task}

## 各步骤执行结果
{chr(10).join(step_results)}

## 要求
- 综合所有步骤的结果，给出完整的回答
- 不要遗漏任何步骤的信息
- 按照用户的需求组织回答结构"""

            messages.append({"role": "user", "content": synthesis_prompt})
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tool_choice="none"
            )
            
            final_result = response.choices[0].message.content
            messages.append({"role": "assistant", "content": final_result})
        else:
            # 单步任务：取最后一个 assistant 消息
            final_result = "任务完成"
            for msg in reversed(messages):
                if msg.get("role") == "assistant" and msg.get("content"):
                    final_result = msg["content"]
                    break
        
        # 保存记忆
        self._save_memory(task, final_result)
        
        print(f"\n{'='*50}")
        print(f"助手: {final_result}")
        print(f"{'='*50}")
        print(f"总计 API 调用: {self.api_call_count} 次")
        print(f"执行动作: {len(all_actions)} 次")
        
        return final_result


def main():
    import sys
    
    API_KEY = os.environ.get("AI_STUDIO_API_KEY")
    BASE_URL = os.environ.get("AI_STUDIO_BASE_URL", "https://aistudio.baidu.com/llm/lmapi/v3")
    MODEL = "ernie-5.0-thinking-preview"
    
    # 解析参数
    use_plan = "--plan" in sys.argv
    if use_plan:
        sys.argv.remove("--plan")
    
    if len(sys.argv) < 2:
        print("Skill Agent - 融合版")
        print("=" * 50)
        print(f"模型: {MODEL}")
        print(f"已加载技能: {', '.join(SkillRegistry().skills.keys())}")
        print("=" * 50)
        print("用法: python skill_agent.py [--plan] '你的任务'")
        print("  --plan: 启用任务规划和拆解")
        print()
        print("示例:")
        print("  python skill_agent.py '北京天气'")
        print("  python skill_agent.py --plan '查北京天气并翻译成英文'")
        sys.exit(0)
    
    if not API_KEY:
        print("错误: 请先设置 AI_STUDIO_API_KEY 环境变量")
        print("示例: export AI_STUDIO_API_KEY=your-api-key")
        sys.exit(1)
    
    task = " ".join(sys.argv[1:])
    
    print("=" * 50)
    print("Skill Agent")
    print("=" * 50)
    print(f"模型: {MODEL}")
    print(f"任务: {task}")
    print(f"规划模式: {'开启' if use_plan else '关闭'}")
    print("=" * 50)
    
    agent = SkillAgent(
        api_key=API_KEY,
        base_url=BASE_URL,
        model=MODEL
    )
    
    agent.run(task, use_plan=use_plan)


if __name__ == "__main__":
    main()
