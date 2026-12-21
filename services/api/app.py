import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import psycopg
from psycopg.rows import dict_row

app = FastAPI(title="Cloud Tasks API")
DATABASE_URL = os.getenv("DATABASE_URL")


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    completed: bool = False


def get_conn():
    if not DATABASE_URL:
        raise HTTPException(status_code=500, detail="DATABASE_URL is not configured")
    return psycopg.connect(DATABASE_URL, connect_timeout=3, row_factory=dict_row)


@app.on_event("startup")
def init_db() -> None:
    if not DATABASE_URL:
        return
    with psycopg.connect(DATABASE_URL, connect_timeout=3) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id SERIAL PRIMARY KEY,
                    title VARCHAR(255) NOT NULL,
                    completed BOOLEAN NOT NULL DEFAULT FALSE,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );
                """
            )
        conn.commit()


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
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, title, completed, created_at FROM tasks ORDER BY id DESC;")
            return list(cur.fetchall())


@app.post("/tasks", status_code=201)
def create_task(payload: TaskCreate) -> dict:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO tasks (title, completed)
                VALUES (%s, %s)
                RETURNING id, title, completed, created_at;
                """,
                (payload.title.strip(), payload.completed),
            )
            row = cur.fetchone()
        conn.commit()
    return dict(row)

class TaskUpdate(BaseModel):
    completed: bool


@app.patch("/tasks/{task_id}")
def update_task(task_id: int, payload: TaskUpdate) -> dict:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE tasks
                SET completed = %s
                WHERE id = %s
                RETURNING id, title, completed, created_at;
                """,
                (payload.completed, task_id),
            )
            row = cur.fetchone()
        conn.commit()
    if not row:
        raise HTTPException(status_code=404, detail="Task not found")
    return dict(row)


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int) -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM tasks WHERE id = %s RETURNING id;", (task_id,))
            deleted = cur.fetchone()
        conn.commit()
    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")
