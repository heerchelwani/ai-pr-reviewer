import os
from typing import TypedDict

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph

load_dotenv()
llm = ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))


class ReviewState(TypedDict, total=False):
    diff: str
    static: str
    security: str
    architecture: str
    style: str
    review: str


# What each specialist agent focuses on
FOCUS = {
    "static": "bugs, logic errors, unused variables, missing error handling",
    "security": "security issues based on the OWASP Top 10 (injection, secrets, auth, XSS...)",
    "architecture": "design, structure, separation of concerns, maintainability",
    "style": "naming, readability, formatting, docstrings, type hints",
}


def make_agent(name: str):
    def agent(state: ReviewState):
        prompt = (
            f"You are a code reviewer who ONLY checks for: {FOCUS[name]}. "
            "Review this diff and list findings as short bullet points. "
            "If you find nothing, reply exactly 'No issues found.'\n\n"
            + state["diff"]
        )
        reply = llm.invoke(prompt)
        return {name: reply.text}
    return agent


def merge_node(state: ReviewState):
    parts = []
    for name in FOCUS:
        parts.append(f"## {name.title()}\n{state[name]}")
    return {"review": "\n\n".join(parts)}


graph = StateGraph(ReviewState)
for name in FOCUS:
    graph.add_node(name, make_agent(name))
    graph.add_edge(START, name)          # all 4 start in parallel
graph.add_node("merge", merge_node)
graph.add_edge(list(FOCUS), "merge")     # merge waits for all 4
graph.add_edge("merge", END)
review_graph = graph.compile()


if __name__ == "__main__":
    fake_diff = """
+def login(user, pw):
+    query = "SELECT * FROM users WHERE name='" + user + "' AND pw='" + pw + "'"
+    return db.execute(query)
"""
    result = review_graph.invoke({"diff": fake_diff})
    print(result["review"])