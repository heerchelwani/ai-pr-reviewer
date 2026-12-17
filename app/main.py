from fastapi import FastAPI, Request

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/webhook")
async def webhook(request: Request):
    payload = await request.json()

    # Ping events have no pull_request, so ignore them
    if "pull_request" not in payload:
        return {"status": "ignored"}

    action = payload["action"]
    pr_number = payload["pull_request"]["number"]
    repo_name = payload["repository"]["full_name"]
    sha = payload["pull_request"]["head"]["sha"]

    print(f"PR #{pr_number} in {repo_name} was {action}, sha={sha}")
    return {"received": True}