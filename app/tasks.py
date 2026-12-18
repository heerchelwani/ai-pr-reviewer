from celery import Celery

celery_app = Celery("pr_reviewer", broker="redis://localhost:6379/0")


@celery_app.task
def review_pr(repo: str, pr_number: int, sha: str):
    print(f"Reviewing PR #{pr_number} in {repo} at {sha}...")
    # The AI agent will go here later
    return "done"