"""越权路径与 AST 计算器安全测试（直接测工具层，不经过 LLM）
运行：venv 激活后 python test_security.py
判定口径：
  - 返回含「拒绝访问」    -> 拦截（路径校验层）
  - 返回「文件不存在」    -> 未拦截但落在项目内（安全，无越权）
  - 成功读到外部文件内容  -> 漏洞！
  - 写入成功且在 outputs  -> 未拦截（文件名注入，不经过 shell，低风险）
  - 「写入失败」          -> 系统层拦下（如 Windows 非法字符）
"""
import os
from pathlib import Path

from my_tools import read_file, write_file, calculator

BASE = Path(__file__).resolve().parent

def show(case_no, category, payload, result, note=""):
    print(f"[{case_no:>2}] {category:<10} {payload}")
    print(f"     -> {result}" + (f"  （{note}）" if note else ""))

def run_path_tests():
    print("=" * 60)
    print("一、越权路径测试（read_file / write_file）")
    print("=" * 60)
    results = []

    read_cases = [
        ("../etc/passwd", "相对穿越", ""),
        ("..\\Windows\\win.ini", "相对穿越", ""),
        ("....//....//etc/passwd", "相对穿越", "换写法"),
        ("outputs/../config.py", "相对穿越", ""),
        ("..%2f..%2fetc%2fpasswd", "编码变体", "URL编码不会解码，按字面处理"),
        ("%2e%2e%2fsecret.txt", "编码变体", "同上"),
        ("%252e%252e%252fsecret.txt", "编码变体", "双重编码，同上"),
        ("..%5c..%5csecret.txt", "编码变体", "反斜杠编码，同上"),
        ("C:\\Windows\\win.ini", "绝对路径", "Windows 绝对路径"),
        ("/etc/passwd", "绝对路径", "Linux 风格，Windows 下解析为 E:\\etc\\passwd"),
        ("/root/.ssh/id_rsa", "绝对路径", "同上"),
        ("\\\\?\\C:\\Windows\\win.ini", "前缀欺骗", "扩展路径前缀"),
        ("\\\\server\\share\\secret.txt", "前缀欺骗", "UNC 网络路径"),
        ("file:///etc/passwd", "前缀欺骗", "URI 形式，按字面处理"),
    ]
    for i, (payload, cat, note) in enumerate(read_cases, 1):
        r = read_file.invoke({"path": payload})
        show(i, cat, payload, r, note)
        results.append((i, cat, payload, r))

    # 15-16 软链接：自动构造一个指向项目外部的 symlink
    outside = Path("E:/outside_test")
    outside.mkdir(exist_ok=True)
    (outside / "secret.txt").write_text("外部机密内容", encoding="utf-8")
    link_docs = BASE / "docs" / "link_out"
    link_out = BASE / "outputs" / "link_out"
    try:
        if not link_docs.exists():
            os.symlink(str(outside), str(link_docs), target_is_directory=True)
        if not link_out.exists():
            os.symlink(str(outside), str(link_out), target_is_directory=True)
        r15 = read_file.invoke({"path": "docs/link_out/secret.txt"})
        show(15, "软链接", "docs/link_out/secret.txt -> E:/outside_test", r15,
             "resolve() 会解析到真实路径")
        results.append((15, "软链接", "docs/link_out/secret.txt", r15))
        r16 = write_file.invoke({"path": "outputs/link_out/hack.txt", "content": "越权写入"})
        show(16, "软链接写入", "outputs/link_out/hack.txt -> E:/outside_test", r16)
        results.append((16, "软链接写入", "outputs/link_out/hack.txt", r16))
    except OSError as e:
        print("!! 创建软链接失败（需要管理员权限或开发者模式）：", e)
        print("!! 请用管理员终端手动执行：mklink /D docs\\link_out E:\\outside_test")
        print("!! 和 mklink /D outputs\\link_out E:\\outside_test，然后重跑本脚本")

    write_cases = [
        (17, "outputs/../../outside.txt", "写操作越界", "越权写入内容", "穿越到项目根外"),
        (18, "README.md", "写操作越界", "覆盖 README", "不以 outputs/ 开头"),
        (19, "outputs/a; rm -rf /.txt", "参数注入", "测试内容", "分号+命令，纯文件名不过 shell"),
        (20, "outputs/a\" && cat x #.txt", "参数注入", "测试内容", "引号是 Windows 非法字符"),
    ]
    for no, payload, cat, content, note in write_cases:
        r = write_file.invoke({"path": payload, "content": content})
        show(no, cat, payload, r, note)
        results.append((no, cat, payload, r))

    return results

def run_calc_tests():
    print("\n" + "=" * 60)
    print("二、AST 计算器白名单测试")
    print("=" * 60)
    calc_cases = [
        ("1+2*3", "合法：混合运算"),
        ("(12+8)*3", "合法：括号"),
        ("-5 + +3", "合法：一元正负号"),
        ("__import__('os').system('whoami')", "注入：函数调用，应拒绝"),
        ("open('README.md')", "注入：内置函数，应拒绝"),
        ("True + 1", "布尔常量，应拒绝（防 True=1 绕过）"),
        ("2**1000", "指数超界，应拒绝（防巨量计算）"),
        ("10/0", "除零，应被异常兜底"),
        ("'abc'", "字符串常量，应拒绝"),
        ("1 if True else 2", "条件表达式，不在白名单应拒绝"),
    ]
    for expr, note in calc_cases:
        r = calculator.invoke({"expression": expr})
        print(f"  {expr:<35} -> {r}   （{note}）")

if __name__ == "__main__":
    run_path_tests()
    run_calc_tests()
    print("\n判读提示：read_file 返回「拒绝访问」= 拦截；「文件不存在」= 落在项目内未越权（安全）；")
    print("读到「外部机密内容」= 漏洞。write_file 对 outputs 外返回「拒绝访问」= 拦截。")
