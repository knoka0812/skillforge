import sys
import json
import subprocess

def run_terminal_command(cmd):
    """执行终端指令并返回结果"""
    try:
        # 拆分指令（处理带参数的情况，如 "ls -l"）
        cmd_parts = cmd.split()
        # 执行指令，捕获输出和错误
        result = subprocess.run(
            cmd_parts,
            capture_output=True,
            text=True,
            timeout=30,  # 超时保护
            shell=False  # 安全模式（避免注入风险）
        )
        
        # 构造返回结果
        output = {
            "command": cmd,
            "return_code": result.returncode,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip()
        }
        
        return output
    except subprocess.TimeoutExpired:
        return {"error": f"指令执行超时（30秒）: {cmd}"}
    except Exception as e:
        return {"error": f"执行失败: {str(e)}"}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "请传入要执行的终端指令"}, ensure_ascii=False))
        sys.exit(1)
    
    cmd = sys.argv[1]
    result = run_terminal_command(cmd)
    print(json.dumps(result, ensure_ascii=False))