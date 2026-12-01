from fastapi import FastAPI
from pydantic import BaseModel
from langchain_core.messages import HumanMessage

from graph_demo import graph

app = FastAPI(title="本地办公助手 Agent API")

class QuestionRequest(BaseModel):
    question: str

@app.get("/")
def home():
    return {"message": "本地办公助手 Agent API 已启动"}

@app.post("/agent")
def agent_chat(req: QuestionRequest):
    result = graph.invoke({
        "messages": [HumanMessage(content=req.question)]
    })
    return {
        "question": req.question,
        "answer": result["messages"][-1].content,
    }