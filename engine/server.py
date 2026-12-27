"""kube-play dashboard server: stdlib-only JSON API + single-page UI on 127.0.0.1."""
from __future__ import annotations

import hmac
import json
import os
import re
import secrets
import sys
import threading
import time
import traceback
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import core
import report
import term

WEB_DIR = Path(__file__).resolve().parent / "web"
PASS_PCT = 66
VENDOR_DIR = WEB_DIR / "vendor"
VENDOR_TYPES = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8"}
TERM_TOKEN = secrets.token_urlsafe(32)   # per-process; only ever embedded in the served index.html
TERM_ENABLED = True
HOST_SHELL = f"{'macOS' if sys.platform == 'darwin' else 'This computer'} {os.path.basename(os.environ.get('SHELL') or 'bash')}"

_jobs: dict[str, dict] = {}
_jobs_lock = threading.Lock()
_busy: set[str] = set()          # keys: "q:<id>" for setup/reset, "exam" for exam start/submit
_busy_lock = threading.Lock()
_setup_cache: dict = {"ts": 0.0, "data": {}}
_cache_lock = threading.Lock()


class ApiError(Exception):
    def __init__(self, code: int, msg: str):
        super().__init__(msg)
        self.code, self.msg = code, msg


# --------------------------------------------------------------------------- jobs

def _start_job(fn, busy_key: str | None = None) -> str:
    """Run fn(log) in a thread. fn returns a JSON-able result. busy_key allows one at a time."""
    if busy_key:
        with _busy_lock:
            if busy_key in _busy:
                raise ApiError(409, "another operation is already running for this item")
            _busy.add(busy_key)
    jid = uuid.uuid4().hex[:12]
    job = {"id": jid, "status": "running", "log": [], "result": None, "started": time.time()}
    with _jobs_lock:
        _jobs[jid] = job
        for k in [k for k, j in _jobs.items() if j["status"] != "running" and time.time() - j["started"] > 3600]:
            del _jobs[k]

    def log(line):
        job["log"].append(str(line))

    def run():
        try:
            job["result"] = fn(log)
            job["status"] = "done"
        except Exception as e:  # noqa: BLE001
            log(f"!! {type(e).__name__}: {e}")
            log(traceback.format_exc())
            job["status"] = "error"
        finally:
            _invalidate_setup_cache()
            if busy_key:
                with _busy_lock:
                    _busy.discard(busy_key)

    threading.Thread(target=run, daemon=True).start()
    return jid


def _invalidate_setup_cache() -> None:
    with _cache_lock:
        _setup_cache["ts"] = 0.0


def _setup_flags(qs: dict, cluster_ok: bool) -> dict:
    with _cache_lock:
        if time.time() - _setup_cache["ts"] < 5 and _setup_cache["data"]:
            return _setup_cache["data"]
    data = {}
    if cluster_ok:
        try:
            data = core.setup_flags(qs)
        except Exception:  # noqa: BLE001
            data = {qid: False for qid in qs}
    else:
        data = {qid: False for qid in qs}
    with _cache_lock:
        _setup_cache.update(ts=time.time(), data=data)
    return data


# --------------------------------------------------------------------------- helpers

def _question(qid: str):
    qs = core.load_questions()
    if qid not in qs:
        raise ApiError(404, f"unknown question '{qid}'")
    return qs[qid]


def _exam_active_for(qid: str) -> bool:
    ex = core.session().get("exam")
    return bool(ex and qid in ex.get("questions", []))


def _no_exam(qid: str) -> None:
    if _exam_active_for(qid):
        raise ApiError(403, "not available for a question that is part of the running exam")


def _exam_set(name: str) -> dict:
    sets = core.load_exam_sets()
    if name not in sets:
        raise ApiError(404, f"unknown exam set '{name}'")
    return sets[name]


def api_state() -> dict:
    qs = core.load_questions()
    st = core.stats()
    cluster = core.cluster_status()
    flags = _setup_flags(qs, bool(cluster.get("ok")))
    saved = set(core.saved())
    questions = []
    for q in qs.values():
        s = q.summary()
        s["is_setup"] = flags.get(q.id, False)
        s["saved"] = q.id in saved
        s["best"] = st["best"].get(q.id)
        s["latest"] = st["latest"].get(q.id)
        questions.append(s)
    sets = []
    best_exams = core.best_exams()
    for e in core.load_exam_sets().values():
        present = [x for x in e["questions"] if x in qs]
        sets.append({**e, "best": best_exams.get(e["id"]), "available": present, "missing": [x for x in e["questions"] if x not in qs]})
    return {"cluster": cluster, "questions": questions, "exam_sets": sets,
            "exam": core.session().get("exam"), "kube_context": core.kube_context_status(), "term_types": ["linux", "mac"], "host_shell": HOST_SHELL, "domains": core.domains_info(), "pass_pct": PASS_PCT, "now": time.time()}


def api_question(qid: str) -> dict:
    q = _question(qid)
    exam = _exam_active_for(qid)
    sess = core.session()
    n = 0 if exam else sess.get("hints", {}).get(qid, 0)
    hints = q.hints
    return {
        **q.summary(), "task": q.task, "exam_mode": exam, "saved": qid in core.saved(),
        "hint_count": 0 if exam else len(hints),
        "hints_revealed": hints[:n],
        "solution_viewed": (not exam) and qid in sess.get("solution", []),
        "solved": (not exam) and core.solved_since_setup(qid),
        "course_dir": str(q.course_dir),
        "attempts": [] if exam else [a for a in core.attempts() if a["qid"] == qid][-20:][::-1],
    }


def api_hint(qid: str) -> dict:
    q = _question(qid)
    _no_exam(qid)
    hints = q.hints
    n = core.session().get("hints", {}).get(qid, 0)
    if n >= len(hints):
        return {"done": True, "hint_count": len(hints), "hints_revealed": hints}
    core.note_hint(qid, n + 1)
    return {"done": n + 1 >= len(hints), "hint_count": len(hints), "hints_revealed": hints[:n + 1]}


def api_solution(qid: str) -> dict:
    q = _question(qid)
    _no_exam(qid)
    recorded = core.note_solution(qid)
    return {"solution": q.solution, "recorded": recorded}


def _no_cleanup() -> None:
    with _busy_lock:
        if "cleanup" in _busy:
            raise ApiError(409, "a clean up is still running")


def job_setup(qid: str) -> str:
    q = _question(qid)
    _no_exam(qid)
    _no_cleanup()
    return _start_job(lambda log: {"ok": core.setup(q, log)}, f"q:{qid}")


def job_reset(qid: str) -> str:
    q = _question(qid)
    _no_exam(qid)
    return _start_job(lambda log: (core.reset(q, log), {"ok": True})[1], f"q:{qid}")


def job_verify(qid: str) -> str:
    q = _question(qid)
    _no_exam(qid)
    return _start_job(lambda log: core.verify(q, log))


def job_exam_start(body: dict) -> str:
    e = _exam_set(str(body.get("set", "")))
    if core.session().get("exam"):
        raise ApiError(409, "an exam is already running; abandon or submit it first")
    _no_cleanup()
    qs = core.load_questions()
    ids = [x for x in e["questions"] if x in qs]
    if not ids:
        raise ApiError(400, "none of this set's questions exist yet")

    def run(log):
        for i, qid in enumerate(ids, 1):
            log(f"=== [{i}/{len(ids)}] setting up {qid}")
            if not core.setup(qs[qid], log):
                raise RuntimeError(f"setup of {qid} failed")
        exam_id = f"{e['id']}-{int(time.time())}"
        log("=== recording the starting state (used for your exam report)")
        try:
            report.save_baseline(exam_id, [qs[x] for x in ids])
        except Exception as ex:  # noqa: BLE001  the exam itself does not depend on it
            log(f"!! could not record it ({ex}); the report will be less precise")
        started = time.time()
        exam = {"set": e["id"], "title": e["title"], "started": started, "minutes": e["minutes"],
                "questions": ids, "exam_id": exam_id, "flags": []}
        core.set_exam(exam)
        log("=== exam started")
        return exam

    return _start_job(run, "exam")


def job_exam_submit() -> str:
    ex = core.session().get("exam")
    if not ex:
        raise ApiError(409, "no exam is running")
    qs = core.load_questions()

    def run(log):
        rows, got, tot, results = [], 0, 0, {}
        log("=== saving your answers")
        after, note = None, ""
        try:   # before grading: verifiers may take a while and jobs may expire
            after = report.capture([qs[x] for x in ex["questions"] if x in qs])
        except Exception as err:  # noqa: BLE001  never block grading
            note = "Your answers could not be captured, so only the grading results are shown."
            log(f"!! {note} ({err})")
        # the clock stops at submit, not when grading ends
        submitted = time.time()
        for qid in ex["questions"]:
            if qid not in qs:
                continue
            log(f"=== grading {qid}")
            r = results[qid] = core.verify(qs[qid], log, mode="exam", exam_id=ex["exam_id"])
            rows.append({"qid": qid, "title": r["title"], "pct": r["pct"], "score": r["score"],
                         "max": r["max"], "checks": r["checks"]})
            got += r["score"]
            tot += r["max"]
        pct = round(100 * got / tot) if tot else 0
        rec = {"ts": time.time(), "exam_id": ex["exam_id"], "set": ex["set"], "title": ex.get("title"),
               "started": ex["started"], "minutes": ex["minutes"],
               "elapsed_s": round(submitted - ex["started"]), "score": got, "max": tot, "pct": pct,
               "passed": pct >= PASS_PCT, "questions": {r["qid"]: r["pct"] for r in rows}}
        core.record_exam(rec)
        try:
            before = report.load_baseline(ex["exam_id"])
            if after and before is None:
                note = "The starting state was not recorded, so changed objects are shown in full."
            report.save(report.build(rec, results, qs, after, before, note, ex.get("flags")))
            report.drop_baseline(ex["exam_id"])
        except Exception as err:  # noqa: BLE001  the score is already recorded
            log(f"!! could not write the detailed report: {err}")
        core.set_exam(None)
        log(f"=== exam total {got}/{tot} ({pct}%) {'PASS' if pct >= PASS_PCT else 'FAIL'}")
        return {**rec, "rows": rows}

    return _start_job(run, "exam")


def api_exam_abandon() -> dict:
    with _busy_lock:
        if "exam" in _busy:
            raise ApiError(409, "exam setup/submit in progress")
    ex = core.session().get("exam")
    core.set_exam(None)
    if ex:
        report.drop_baseline(ex["exam_id"])
    return {"ok": True}


_flag_lock = threading.Lock()


def api_exam_flag(body: dict) -> dict:
    qid, on = str(body.get("qid", "")), bool(body.get("on"))
    with _busy_lock:
        if "exam" in _busy:
            raise ApiError(409, "exam setup/submit in progress")
    with _flag_lock:
        ex = core.session().get("exam")
        if not ex or qid not in ex["questions"]:
            raise ApiError(409, "that question is not part of a running exam")
        ex["flags"] = [x for x in ex.get("flags", []) if x != qid] + ([qid] if on else [])
        core.set_exam(ex)
    return {"flags": ex["flags"]}


def api_exam_report(exam_id: str) -> dict:
    rep = report.load(exam_id)     # only ids listed in the exam history are ever opened
    if rep is None:
        raise ApiError(404, "unknown exam")
    return {**rep, "pass_pct": PASS_PCT}


def job_cleanup(body: dict) -> str:
    ids = body.get("questions")
    if ids is not None and (not isinstance(ids, list) or not all(isinstance(x, str) for x in ids)):
        raise ApiError(400, "questions must be a list of ids")
    if core.session().get("exam"):
        raise ApiError(409, "an exam is running; submit or abandon it first")
    with _busy_lock:
        if any(k == "exam" or k.startswith("q:") for k in _busy):
            raise ApiError(409, "a setup, reset or exam operation is still running")
    return _start_job(lambda log: core.cleanup(ids, log), "cleanup")


# --------------------------------------------------------------------------- HTTP

class Handler(BaseHTTPRequestHandler):
    server_version = "kube-play"

    def log_message(self, fmt, *args):  # quiet
        pass

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        # the page embeds the terminal token: never let another site frame it
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200) -> None:
        self._send(code, json.dumps(obj).encode(), "application/json; charset=utf-8")

    def _term_forbidden(self, why: str) -> None:
        self._json({"error": "forbidden"}, 403)

    def _term(self) -> None:
        """WebSocket upgrade for the live shell. Every check must pass before the 101."""
        if not TERM_ENABLED:
            return self._json({"error": "terminal disabled"}, 404)
        port = self.server.server_address[1]
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return self._term_forbidden("host")
        if self.headers.get("Origin") not in (f"http://127.0.0.1:{port}", f"http://localhost:{port}"):
            return self._term_forbidden("origin")   # also rejects a missing Origin (None)
        qs = parse_qs(urlsplit(self.path).query)
        tok = (qs.get("token") or [""])[0]
        if not hmac.compare_digest(tok.encode("utf-8"), TERM_TOKEN.encode("utf-8")):
            return self._term_forbidden("token")
        key = self.headers.get("Sec-WebSocket-Key", "")
        if ("websocket" not in self.headers.get("Upgrade", "").lower()
                or "upgrade" not in self.headers.get("Connection", "").lower()
                or self.headers.get("Sec-WebSocket-Version") != "13" or not key):
            return self._json({"error": "websocket upgrade required"}, 400)
        if not term.acquire_session():
            return self._json({"error": "too many terminal sessions"}, 429)
        try:
            self.send_response(101, "Switching Protocols")
            self.send_header("Upgrade", "websocket")
            self.send_header("Connection", "Upgrade")
            self.send_header("Sec-WebSocket-Accept", term.accept_key(key))
            self.end_headers()
            self.wfile.flush()
            self.close_connection = True
            ws = term.WebSocket(self.connection, self.rfile)
            term.run_terminal(ws, str(core.ROOT), linux=(qs.get("type") or ["mac"])[0] == "linux")
        finally:
            term.release_session()

    def _dispatch(self, method: str) -> None:
        path = self.path.split("?", 1)[0].rstrip("/") or "/"
        if method == "GET" and path == "/api/term":
            return self._term()
        try:
            # reject foreign Host / Origin (CSRF and DNS rebinding against localhost)
            host = self.headers.get("Host", "")
            origin = self.headers.get("Origin")
            if not re.match(r"^(127\.0\.0\.1|localhost)(:\d+)?$", host) or (
                    origin and not re.match(r"^https?://(127\.0\.0\.1|localhost)(:\d+)?$", origin)):
                raise ApiError(403, "forbidden origin")
            body: dict = {}
            n = int(self.headers.get("Content-Length") or 0)
            if n:
                try:
                    body = json.loads(self.rfile.read(n) or b"{}")
                except ValueError:
                    raise ApiError(400, "invalid JSON")
                if not isinstance(body, dict):
                    raise ApiError(400, "JSON object expected")
            res = self._route(method, path, body)
            if isinstance(res, tuple):
                self._send(200, res[0], res[1])
            else:
                self._json(res)
        except ApiError as e:
            self._json({"error": e.msg}, e.code)
        except Exception as e:  # noqa: BLE001
            self._json({"error": f"{type(e).__name__}: {e}"}, 500)

    def _route(self, method: str, path: str, body: dict):
        if method == "GET" and path == "/":
            html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
            html = html.replace("__KP_TERM_TOKEN__", TERM_TOKEN if TERM_ENABLED else "")
            return html.encode("utf-8"), "text/html; charset=utf-8"
        m = re.fullmatch(r"/vendor/([\w.-]+)", path)
        if method == "GET" and m and not m.group(1).startswith("."):
            f = (VENDOR_DIR / m.group(1)).resolve()
            if f.parent != VENDOR_DIR.resolve() or not f.is_file() or f.suffix not in VENDOR_TYPES:
                raise ApiError(404, "not found")
            return f.read_bytes(), VENDOR_TYPES[f.suffix]
        if path.startswith("/vendor/"):
            raise ApiError(403 if ".." in path else 404, "not found")
        if method == "GET" and path == "/api/state":
            return api_state()
        if method == "GET" and path == "/api/stats":
            return core.stats()
        if method == "GET" and path == "/api/exams":
            return core.exam_history()
        m = re.fullmatch(r"/api/exams/([\w.-]+)", path)
        if method == "GET" and m:
            return api_exam_report(m.group(1))
        if method == "GET" and path == "/api/usage":
            return core.usage()
        if method == "POST" and path == "/api/cleanup":
            return {"job": job_cleanup(body)}
        if method == "POST" and path == "/api/exam/flag":
            return api_exam_flag(body)
        m = re.fullmatch(r"/api/jobs/([0-9a-f]+)", path)
        if method == "GET" and m:
            j = _jobs.get(m.group(1))
            if not j:
                raise ApiError(404, "unknown job")
            mm = re.search(r"(?:^|&)since=(\d+)", self.path.partition("?")[2])
            since = int(mm.group(1)) if mm else 0
            log = list(j["log"])
            return {"id": j["id"], "status": j["status"], "log": log[since:], "log_total": len(log),
                    "result": j["result"]}
        m = re.fullmatch(r"/api/questions/([\w.-]+)", path)
        if method == "GET" and m:
            return api_question(m.group(1))
        m = re.fullmatch(r"/api/questions/([\w.-]+)/(\w+)", path)
        if m:
            qid, act = m.groups()
            if method == "GET" and act == "solution":
                return api_solution(qid)
            if method == "POST" and act == "save":
                _question(qid)
                return {"saved": core.set_saved(qid, bool(body.get("on")))}
            if method == "POST" and act == "hint":
                return api_hint(qid)
            if method == "POST" and act in ("setup", "verify", "reset"):
                return {"job": {"setup": job_setup, "verify": job_verify, "reset": job_reset}[act](qid)}
        if method == "POST" and path == "/api/exam/start":
            return {"job": job_exam_start(body)}
        if method == "POST" and path == "/api/exam/submit":
            return {"job": job_exam_submit()}
        if method == "POST" and path == "/api/exam/abandon":
            return api_exam_abandon()
        raise ApiError(404, "not found")

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")


def serve(port: int = 8800, terminal: bool = True) -> None:
    global TERM_ENABLED
    TERM_ENABLED = terminal
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    httpd.daemon_threads = True
    print(f"kube-play dashboard: http://127.0.0.1:{port}/  (Ctrl-C to stop)", flush=True)
    if terminal:
        term.remove_leftovers(f"port-{port}")
    if not terminal:
        print("embedded terminal disabled (--no-terminal)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")
    finally:
        httpd.server_close()
        if terminal:
            term.remove_leftovers(f"port-{port}")
