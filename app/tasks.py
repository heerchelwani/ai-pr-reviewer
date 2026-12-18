import httpx
from celery import Celery

from app.agent import review_graph

celery_app = Celery("pr_reviewer", broker="redis://localhost:6379/0")


def fetch_diff(repo: str, pr_number: int) -> str:
    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}"
    headers = {"Accept": "application/vnd.github.diff"}
    response = httpx.get(url, headers=headers, follow_redirects=True)
    response.raise_for_status()
    return response.text


@celery_app.task
def review_pr(repo: str, pr_number: int, sha: str):
    print(f"Reviewing PR #{pr_number} in {repo} at {sha}...")
    diff = fetch_diff(repo, pr_number)
    print(f"Got diff with {len(diff)} characters")

    result = review_graph.invoke({"diff": diff})
    print("===== AI REVIEW =====")
    print(result["review"])
    return "done"