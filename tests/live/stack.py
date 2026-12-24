"""The running system for live tests: a real API, a real worker (fake model), real Supabase, a local Redis.

The test creates one synthetic doctor account and removes it, its rows (cascade) and its checkpoints at the end.
It touches only ids it created. Set LIVE_REDIS_URL (for example a local redis) to run without Upstash.
"""

import os
import secrets
import socket
import subprocess
import sys
import time
import uuid
from collections import Counter
from pathlib import Path

import httpx
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
WORKER = Path(__file__).with_name("fake_worker.py")
LOG_TABLES = ("stage_logs", "hitl_logs", "crag_attempts", "final_reports")
NEEDS = ("SUPABASE_URL", "SUPABASE_SERVICE_KEY", "SUPABASE_ANON_KEY", "SUPABASE_DB_URL")


def settings() -> dict:
    values = {k: v for k, v in dotenv_values(ROOT / ".env").items() if v}
    values["REDIS"] = os.environ.get("LIVE_REDIS_URL") or values.get("UPSTASH_REDIS_URL", "")
    return values


def missing() -> list[str]:
    values = settings()
    return [name for name in (*NEEDS, "REDIS") if not values.get(name)]


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Stack:
    def __init__(self, log_dir: Path, **worker_env: str):
        from supabase import create_client

        values = settings()
        self.env = {**os.environ, **values, "UPSTASH_REDIS_URL": values["REDIS"]}
        self.worker_env = {**self.env, "PYTHONIOENCODING": "utf-8", **worker_env}
        self.log_dir = log_dir
        self.db_url = values["SUPABASE_DB_URL"]
        self.admin = create_client(values["SUPABASE_URL"], values["SUPABASE_SERVICE_KEY"])
        self.anon = create_client(values["SUPABASE_URL"], values["SUPABASE_ANON_KEY"])
        self.processes: dict[str, subprocess.Popen] = {}
        self.threads: list[str] = []
        self.doctor_id = None

    # ── processes ──
    def _spawn(self, name: str, args: list[str], env: dict) -> None:
        log = open(self.log_dir / f"{name}.log", "ab")
        self.processes[name] = subprocess.Popen(args, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)

    def start_worker(self) -> None:
        self._spawn("worker", [sys.executable, str(WORKER)], self.worker_env)

    def kill_worker(self) -> None:
        process = self.processes.pop("worker")
        process.kill()
        process.wait(timeout=30)

    def __enter__(self):
        try:
            port = _free_port()
            self._spawn("api", [sys.executable, str(WORKER), "api", str(port)], self.env)
            self.start_worker()
            self.http = httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=60)
            self._wait(lambda: self._healthy(), 60, "the API to start")
            self._sign_in()
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def __exit__(self, *exc):
        for process in self.processes.values():
            process.kill()
            process.wait(timeout=30)
        self.processes.clear()
        if self.doctor_id:
            self._delete_checkpoints()
            self.admin.auth.admin.delete_user(self.doctor_id)  # cascades to patients, sessions and logs
            self.doctor_id = None
        return False

    def _healthy(self) -> bool:
        try:
            return self.http.get("/health").status_code == 200
        except httpx.TransportError:
            return False

    def _sign_in(self) -> None:
        email, password = f"m01-soak-{uuid.uuid4().hex[:12]}@example.com", secrets.token_urlsafe(24)
        user = self.admin.auth.admin.create_user(
            {
                "email": email,
                "password": password,
                "email_confirm": True,
                "user_metadata": {"full_name": "Synthetic Soak", "hospital": "Synthetic"},
            }
        )
        self.doctor_id = user.user.id
        self._credentials = {"email": email, "password": password}
        self.sign_in_again()

    def sign_in_again(self) -> None:
        """Tokens expire after an hour, so a long soak signs in again before each case."""
        response = self.http.post("/auth/login", json=self._credentials)
        assert response.status_code == 200, f"login failed with {response.status_code}"
        self.http.headers["Authorization"] = f"Bearer {response.json()['access_token']}"

    def _delete_checkpoints(self) -> None:
        import psycopg
        from langgraph.checkpoint.postgres import PostgresSaver

        with psycopg.connect(self.db_url, autocommit=True, prepare_threshold=None) as connection:
            saver = PostgresSaver(connection)
            for thread_id in self.threads:
                saver.delete_thread(thread_id)

    # ── driving a case ──
    def _wait(self, condition, seconds: float, what: str):
        deadline = time.time() + seconds
        while time.time() < deadline:
            result = condition()
            if result:
                return result
            time.sleep(1)
        raise AssertionError(f"timed out waiting for {what}")

    def state(self, thread_id: str) -> dict:
        for _ in range(10):  # the frontend also keeps polling through a 503
            response = self.http.get(f"/pipeline/state/{thread_id}")
            if response.status_code != 503:
                break
            print("state: 503, asking again", flush=True)
            time.sleep(3)
        response.raise_for_status()
        return response.json()

    def wait_for(self, thread_id: str, paused_at: str | None, seconds: float = 180) -> dict:
        """Wait until the case pauses at `paused_at`, or completes when it is None."""

        def reached():
            state = self.state(thread_id)
            assert state["status"] != "failed", f"session failed: {state['session']['current_stage']}"
            done = state["status"] == "complete" if paused_at is None else state["paused_at"] == paused_at
            return state if done else None

        return self._wait(reached, seconds, paused_at or "completion")

    def start(self, complaint: str) -> str:
        response = self.http.post("/pipeline/start", json={"chief_complain": complaint})
        response.raise_for_status()
        self.threads.append(response.json()["thread_id"])
        return self.threads[-1]

    def answer(self, thread_id: str, resume_type: str, payload: dict) -> int:
        body = {"resume_type": resume_type, "payload": payload}
        return self.http.post(f"/pipeline/resume/{thread_id}", json=body).status_code

    def run_case(self, complaint: str, extra_answer: str | None = None) -> str:
        """One case from complaint to final report, answering every pause once and then again (expects 409)."""
        thread_id = self.start(complaint)
        steps = [
            ("hitl_1_recommendation_approval", {"approved": True}),
            ("hitl_2_exam_input", {"exam_text": "synthetic: chest clear, no murmur"}),
            ("hitl_3_diagnosis_approval", {"approved": True}),
        ]
        if extra_answer:
            steps.append(("hitl_3b_crag_missing_data", {"additional_data": extra_answer}))
        steps.append(("hitl_4_crag_confirmation", {"confirmed": True, "doctor_final_note": ""}))
        for pause, payload in steps:
            self.wait_for(thread_id, pause)
            assert self.answer(thread_id, pause, payload) == 202
            assert self.answer(thread_id, pause, payload) == 409
        self.wait_for(thread_id, None)
        return thread_id

    def duplicate_rows(self, thread_id: str) -> dict:
        """Rows per log table that share a natural key, and the number of final reports."""
        session = self.admin.table("sessions").select("id,status").eq("thread_id", thread_id).single().execute().data
        keys = {
            "stage_logs": ("stage_name",),
            "hitl_logs": ("hitl_type", "displayed_data"),
            "crag_attempts": ("attempt_number",),
            "final_reports": ("session_id",),
        }
        duplicates, counts = {}, {}
        for table in LOG_TABLES:
            rows = self.admin.table(table).select("*").eq("session_id", session["id"]).execute().data
            counts[table] = len(rows)
            seen = Counter(tuple(str(row[k]) for k in keys[table]) for row in rows)
            duplicates[table] = sum(n - 1 for n in seen.values())
        return {"status": session["status"], "duplicates": duplicates, "counts": counts}
