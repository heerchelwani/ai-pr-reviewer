import hashlib
import hmac
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from sqlalchemy import select

from app.db import PREvent, SessionLocal, create_tables
from app.tasks import review_pr

load_dotenv()
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")

app = FastAPI()


@app.on_event("startup")
async def startup():
    await create_tables()


def verify_signature(body: bytes, signature: str) -> bool:
    expected = "sha256=" + hmac.new(
        WEBHOOK_SECRET.encode(), body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/webhook")
async def webhook(request: Request):
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")
    if not verify_signature(body, signature):
        raise HTTPException(status_code=401, detail="Invalid signature")

    payload = await request.json()

    # Ping events have no pull_request, so ignore them
    if "pull_request" not in payload:
        return {"status": "ignored"}

    action = payload["action"]
    pr_number = payload["pull_request"]["number"]
    repo_name = payload["repository"]["full_name"]
    sha = payload["pull_request"]["head"]["sha"]

    print(f"PR #{pr_number} in {repo_name} was {action}, sha={sha}")

    # Save the event to PostgreSQL
    async with SessionLocal() as session:
        existing = await session.scalar(
            select(PREvent).where(PREvent.sha == sha)
        )
        if existing:
            print(f"Duplicate SHA {sha}, skipping")
            return {"status": "duplicate"}

        session.add(PREvent(repo=repo_name, pr_number=pr_number, action=action, sha=sha))
        await session.commit()

        # Put the review job on the Redis queue for the Celery worker
        review_pr.delay(repo_name, pr_number, sha)

    return {"received": True}