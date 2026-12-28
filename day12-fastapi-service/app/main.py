from fastapi import FastAPI

app = FastAPI(title="Knowledge Bot API")


@app.get("/health")
async def health():
    return {"status": "ok"}