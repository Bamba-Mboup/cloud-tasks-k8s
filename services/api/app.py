import os
from fastapi import FastAPI
import psycopg

app = FastAPI(title="Cloud Tasks API")
DATABASE_URL = os.getenv("DATABASE_URL")


@app.get("/health")
def health() -> dict[str, str]:
    if DATABASE_URL:
        try:
            with psycopg.connect(DATABASE_URL, connect_timeout=2) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1;")
        except Exception as exc:
            return {"status": "degraded", "db": str(exc)}
    return {"status": "ok"}


@app.get("/tasks")
def list_tasks() -> list[dict]:
    return []