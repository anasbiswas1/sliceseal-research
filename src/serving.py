"""Local model serving for the model calls of notebook 07 (plan v2, Section 10; amendment 1).

One model is served by vLLM's OpenAI-compatible server in its own process group; requests go to it from a pool of
threads and the server batches them. A failed request is retried and, if it still fails, returned with an error and
not stored; a chunk in which most requests fail stops the run. Replies are stored by content key on Drive, so a
re-run after a lost session serves every finished call from the store.

Dry run (SLICESEAL_DRY_RUN=1, set only by the offline test of the notebook): no server is started and a stand-in
answers. Nothing it produces is a result.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DRY_RUN = os.environ.get("SLICESEAL_DRY_RUN") == "1"
MODEL = {"tag": "qwen7b", "model": "Qwen/Qwen2.5-7B-Instruct-GPTQ-Int4", "base": "Qwen/Qwen2.5-7B-Instruct"}
SERVE = {"port": 8000, "frac": 0.85, "max_len": 8192, "dtype": "float16"}
CLIENT_THREADS = 96
TEMPERATURE = 0.0


def port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        return s.connect_ex(("127.0.0.1", port)) == 0


def served_model(port: int):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=3) as r:
            data = json.loads(r.read())
            return data["data"][0]["id"] if data.get("data") else None
    except Exception:
        return None


def gpu_info() -> dict:
    try:
        import torch
        if not torch.cuda.is_available():
            return {"gpu": None}
        p = torch.cuda.get_device_properties(0)
        return {"gpu": torch.cuda.get_device_name(0), "capability": f"{p.major}.{p.minor}",
                "memory_gib": round(p.total_memory / 2**30, 2)}
    except Exception as e:
        return {"gpu": None, "why": type(e).__name__}


class Server:
    proc = None

    def __init__(self, log_dir: str = "/content"):
        self.log = Path(log_dir) / "vllm_server.log"

    def tail(self, n=40):
        return "".join(open(self.log, errors="replace").readlines()[-n:]) if self.log.exists() else "(no log)"

    def ensure(self, timeout: int = 2400) -> None:
        if DRY_RUN:
            print("dry run: no server started")
            return
        if served_model(SERVE["port"]) == MODEL["tag"]:
            print("already served")
            return
        self.stop()
        for q in (None, "gptq"):
            cmd = [sys.executable, "-m", "vllm.entrypoints.openai.api_server", "--model", MODEL["model"],
                   "--served-model-name", MODEL["tag"], "--port", str(SERVE["port"]),
                   "--gpu-memory-utilization", str(SERVE["frac"]), "--max-model-len", str(SERVE["max_len"]),
                   "--seed", "0", "--dtype", SERVE["dtype"]]
            if q:
                cmd += ["--quantization", q]
            print("launching:", " ".join(cmd), flush=True)
            env = dict(os.environ)
            env.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
            Server.proc = subprocess.Popen(cmd, stdout=open(self.log, "w"), stderr=subprocess.STDOUT,
                                           start_new_session=True, env=env)
            t0 = time.time()
            while time.time() - t0 < timeout:
                if Server.proc.poll() is not None:
                    break
                if served_model(SERVE["port"]) == MODEL["tag"]:
                    print(f"server up after {time.time() - t0:.0f} s", flush=True)
                    return
                time.sleep(5)
            print(f"start with quantization={q} failed:\n{self.tail(15)}", flush=True)
            self.stop()
        raise RuntimeError(f"vLLM did not start\n{self.tail()}")

    def stop(self) -> None:
        if DRY_RUN:
            return
        p = Server.proc
        if p is not None and p.poll() is None:
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGTERM)
                p.wait(timeout=90)
            except Exception:
                try:
                    os.killpg(os.getpgid(p.pid), signal.SIGKILL)
                except Exception:
                    pass
        elif port_open(SERVE["port"]):
            subprocess.run(["pkill", "-f", "vllm.entrypoints.openai.api_server"], capture_output=True)
        t0 = time.time()
        while port_open(SERVE["port"]) and time.time() - t0 < 120:
            time.sleep(2)
        Server.proc = None


def key_of(messages, max_tokens) -> str:
    return hashlib.sha256(json.dumps({"m": MODEL["model"], "msgs": messages, "max": max_tokens, "t": TEMPERATURE},
                                     sort_keys=True).encode()).hexdigest()


class Store:
    """Replies by content key, appended to a JSON-lines file; loaded at start so finished calls are never repeated."""

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data = {}
        if self.path.exists():
            for line in open(self.path, errors="replace"):
                try:
                    d = json.loads(line)
                    self.data[d["key"]] = d
                except Exception:
                    continue

    def put_many(self, items):
        with open(self.path, "a") as f:
            for d in items:
                self.data[d["key"]] = d
                f.write(json.dumps(d) + "\n")


class StandIn:
    """Offline stand-in for the dry run only: a fixed reply shape, never a result."""

    def one(self, r):
        text = r["messages"][-1]["content"]
        if "ledger" in text.lower() and "Reply with JSON" not in text:
            body = "\n".join(line for line in text.splitlines() if line[:1].isdigit())[:1500]
            return {"text": body or "no actions", "prompt_tokens": len(text) // 4, "completion_tokens": 100}
        if "USED:" in text:
            return {"text": "A short note. USED: A, B", "prompt_tokens": len(text) // 4, "completion_tokens": 20}
        return {"text": '{"verdict": "unknown", "reason": "dry run"}', "prompt_tokens": len(text) // 4,
                "completion_tokens": 12}


class LocalModel:
    def __init__(self):
        from openai import OpenAI
        self.client = OpenAI(base_url=f"http://127.0.0.1:{SERVE['port']}/v1", api_key="local", max_retries=0,
                             timeout=900)

    def one(self, r):
        err = None
        for attempt in range(3):
            try:
                resp = self.client.chat.completions.create(model=MODEL["tag"], messages=r["messages"],
                                                           max_tokens=int(r["max_tokens"]), temperature=TEMPERATURE,
                                                           seed=0)
                ch = resp.choices[0]
                return {"text": ch.message.content or "", "finish": ch.finish_reason,
                        "prompt_tokens": getattr(resp.usage, "prompt_tokens", None),
                        "completion_tokens": getattr(resp.usage, "completion_tokens", None)}
            except Exception as e:
                err = f"{type(e).__name__}: {str(e)[:300]}"
                time.sleep(3 * (attempt + 1))
        return {"text": "", "error": err}


def run_requests(requests, store: Store, chunk: int = 256) -> dict:
    """requests: [{"messages", "max_tokens", "meta"}]; returns key -> reply, serving finished keys from the store."""
    model = StandIn() if DRY_RUN else LocalModel()
    todo = []
    seen = set()
    for r in requests:
        k = key_of(r["messages"], r["max_tokens"])
        r["key"] = k
        if k not in store.data and k not in seen:
            todo.append(r); seen.add(k)
    print(f"{len(requests)} requests, {len(requests) - len(todo)} served from the store, {len(todo)} to run", flush=True)
    for i in range(0, len(todo), chunk):
        part = todo[i:i + chunk]
        t0 = time.time()
        with ThreadPoolExecutor(max_workers=CLIENT_THREADS) as pool:
            outs = list(pool.map(model.one, part))
        bad = sum(1 for o in outs if o.get("error"))
        if bad > 0.5 * len(part):
            raise RuntimeError(f"{bad} of {len(part)} requests failed; first: " + next(o["error"] for o in outs if o.get("error")))
        store.put_many([{"key": r["key"], "meta": r.get("meta", {}), **o, "dry_run": DRY_RUN}
                        for r, o in zip(part, outs) if not o.get("error")])
        print(f"  {min(i + chunk, len(todo))}/{len(todo)} in {time.time() - t0:.0f} s", flush=True)
    return {r["key"]: store.data.get(r["key"]) for r in requests}
