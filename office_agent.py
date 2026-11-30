from langchain_core.messages import HumanMessage
from graph_demo import graph

def main() -> None:
    messages = []   # 全程累积 ，负责多轮记忆

    print("本地办公助手已启动，输入“退出”结束。")
    while True:

        try:
            user = input("你：").strip()
        except (EOFError,KeyboardInterrupt):
            print("\n已退出。")
            break
        if not user:
            continue

        if user in ("退出", "exit", "quit"):
            print("已退出。")
            break

        messages.append(HumanMessage(content=user))

        result = graph.invoke({
            "messages":messages
        })

        messages = result["messages"]

        print("助手：",messages[-1].content)

if __name__ == "__main__":
    main()
