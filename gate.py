"""Minimal synthetic gate used only by this public GitHub acceptance fixture."""
import base64
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
repo, pr, base, head = (os.environ[key] for key in ("GITHUB_REPOSITORY", "PR", "BASE", "HEAD"))
expected = {"repository": repo, "pr": pr, "base": base, "head": head, "scope": "fixture/mapper.py"}
digest = hashlib.sha256(json.dumps(expected, sort_keys=True).encode()).hexdigest()
print(json.dumps({"head": head, "digest": digest, "scope": expected["scope"]}), flush=True)

def block(reason):
    print(f"BLOCKED {reason}", flush=True)
    sys.exit(4)

path = Path(os.environ["RUNNER_TEMP"]) / "ledger" / "review.sqlite"
with sqlite3.connect(path) as db:
    db.execute("CREATE TABLE IF NOT EXISTS used (id TEXT PRIMARY KEY, digest TEXT NOT NULL)")
    db.commit()
    changed = subprocess.check_output(
        ["git", "diff", "--no-ext-diff", "--no-textconv", "--no-renames", "--name-only",
         base, head, "--", expected["scope"]], text=True)
    if not changed.strip():
        print("PASS no watched changes")
        sys.exit(0)
    try:
        package = json.loads(os.environ.get("TEST_REVIEW_APPROVAL") or "null")
        if package is None:
            block("APPROVAL_MISSING")
        payload = package["payload"]
        signature = base64.b64decode(package["signature"], validate=True)
        if set(payload) != {"digest", "id"} or not isinstance(payload["id"], str):
            block("APPROVAL_FORMAT")
    except (TypeError, ValueError, KeyError):
        block("APPROVAL_FORMAT")
    with tempfile.TemporaryDirectory() as tmp:
        message = Path(tmp) / "message"
        signed = Path(tmp) / "signature"
        message.write_bytes(json.dumps(payload, sort_keys=True).encode())
        signed.write_bytes(signature)
        verified = subprocess.run(["openssl", "pkeyutl", "-verify", "-pubin",
                                  "-inkey", str(ROOT / "synthetic-reviewer-public.pem"),
                                  "-rawin", "-in", str(message), "-sigfile", str(signed)],
                                  capture_output=True)
        if verified.returncode:
            block("APPROVAL_SIGNATURE")
    if payload["digest"] != digest:
        block("APPROVAL_CHANGE_MISMATCH")
    try:
        db.execute("INSERT INTO used VALUES (?, ?)", (payload["id"], digest))
        db.commit()
    except sqlite3.IntegrityError:
        block("APPROVAL_ALREADY_CONSUMED")
    print("PASS signed review consumed")
