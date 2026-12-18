import os
from typing import TypedDict

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph

load_dotenv()
llm = ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))


class ReviewState(TypedDict):
    diff: str
    review: str


def review_node(state: ReviewState):
    prompt = (
        "You are a senior code reviewer. Review this diff. "
        "List bugs, security issues and style problems as short bullet points.\n\n"
        + state["diff"]
    )
    reply = llm.invoke(prompt)
    return {"review": reply.text}


graph = StateGraph(ReviewState)
graph.add_node("review", review_node)
graph.add_edge(START, "review")
graph.add_edge("review", END)
review_graph = graph.compile()


if __name__ == "__main__":
    fake_diff = """
+def login(user, pw):
+    query = "SELECT * FROM users WHERE name='" + user + "' AND pw='" + pw + "'"
+    return db.execute(query)
"""
    result = review_graph.invoke({"diff": fake_diff})
    print(result["review"])