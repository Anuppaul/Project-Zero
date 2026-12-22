"""One local PZ-002 pair plus separate Ollama input probes. No hosted provider."""
import argparse
import base64
import csv
from datetime import datetime, timezone
import hashlib
import http.client
import json
import os
from pathlib import Path
import platform
import sys
import time
import threading
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks"))
from native import tokenizer
from engine import runner

TASK = """Produce a complete Linux x86-64 GTK 3 calculator, no explanations or fences.
No arguments: GTK window titled Project Zero / PZ-002. Show a pending operation line and result label initially 0.
Provide working buttons in rows AC ⌫ % ÷ / 7 8 9 × / 4 5 6 − / 1 2 3 + / ± 0 . =
where / separates rows. Keyboard supports digits, period, + - * / =, Return, BackSpace, Escape.
One argument: replay its ASCII button sequence without a display, print final display plus newline and exit 0.
Use C for clear, B for backspace, N for sign toggle, % divides current value by 100.
Start at 0. Replace leading zero, ignore second decimal point, limit input to 15 characters.
Backspace only while editing. Operators evaluate left to right, replace a pending operator.
Equals finishes a calculation. Digits after a result start fresh. Use binary64, round completed operations
to 12 significant digits like %.12g, normalize negative zero. Display Cannot divide by 0 or Overflow
until cleared or a digit starts over. Only system GTK 3 and glibc runtime dependencies."""
FORMATS = {
    "source": "Return only one C17 source file. GCC -O2 and pkg-config gtk+-3.0 are available.",
    "binary": """Return only the complete executable ELF as literal offset-addressed hex lines.
Each line is hexadecimal file offset, colon, space, contiguous even hex digits. Example prefix 0000: 7f454c46
Use ascending nonoverlapping offsets. Gaps are zero bytes. Supply every instruction and loader structure.
No C, assembly, generators, compiler, linker, or automatic fixes.""",
}
CTX = 16384
OPTIONS = dict(num_ctx=CTX, temperature=0, seed=42)
FIELDS = ("prompt_eval_count", "eval_count", "eval_duration", "prompt_eval_duration",
          "load_duration", "total_duration")


def local(path, body=None):
    # Fixed loopback target. No proxy, redirects, automatic pulls or authorization.
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=1800 if body else 10)
    try:
        conn.request("POST" if body else "GET", "/api/" + path,
                     json.dumps(body) if body else None, {"Content-Type": "application/json"})
        response = conn.getresponse()
        data = json.loads(response.read())
        if response.status != 200 or "error" in data:
            raise ValueError(str(data.get("error", response.status))[:250])
        return data
    finally:
        conn.close()


def fingerprint(model, api):
    rows = api("tags")["models"]
    item = next((r for r in rows if r["name"] == model), None)
    if not item:
        raise ValueError("Choose an installed model with --model. Local tags: " +
                         ", ".join(r["name"] for r in rows))
    if "cloud" in model.lower() or item.get("remote_model") or item.get("remote_host"):
        raise ValueError("Use an installed local model")
    details = api("show", {"model": model})
    if details.get("remote_model") or details.get("remote_host") or not item.get("digest"):
        raise ValueError("Local model digest required")
    return item["digest"]


def probes():
    raw = (ROOT / "pz002/calculator").read_bytes()
    c = ROOT / "benchmarks/pz002-size"
    return {"calculator.c": (c / "calculator.c").read_bytes().decode(),
            "runtime.h": (c / "runtime.h").read_bytes().decode(),
            "editable hex": (ROOT / "pz002/calculator.hex").read_bytes().decode(),
            "ELF Base64": base64.b64encode(raw).decode(),
            "PZN1 copy Base64": base64.b64encode(tokenizer.serialize(raw, "copy")).decode()}


def request(model, prompt, probe=False):
    return {"model": model, "prompt": prompt, "stream": False, "think": False,
            "raw": probe, "keep_alive": "15m",
            "options": dict(OPTIONS, num_predict=1 if probe else 8192)}


@contextmanager
def progress(label):
    finished = threading.Event()
    start = time.monotonic()

    def heartbeat():
        while not finished.wait(15):
            print(f"  {label} · {time.monotonic()-start:.0f}s elapsed · waiting for Ollama",
                  flush=True)

    worker = threading.Thread(target=heartbeat, daemon=True)
    worker.start()
    try:
        yield
    finally:
        finished.set()
        worker.join()


def measure(req, api):
    start = time.monotonic()
    reply = api("generate", req)
    wall = time.monotonic() - start
    if reply.get("model") != req["model"] or reply.get("done") is not True:
        raise ValueError("Incomplete response or model mismatch")
    if any(type(reply.get(k)) is not int or reply[k] < 0 for k in FIELDS):
        raise ValueError("Missing or invalid Ollama counters")
    a, b = reply["prompt_eval_count"], reply["eval_count"]
    if not a or not b or not reply["eval_duration"] or not isinstance(reply.get("response"), str):
        raise ValueError("Empty counters or response unavailable")
    status = "complete" if reply.get("done_reason") == "stop" else "incomplete"
    if req["raw"]:
        status = "probe" if a < CTX - 1 else "context limit"
    elif not reply["response"].strip() or a+b >= CTX or b >= req["options"]["num_predict"]:
        status = "incomplete"
    return dict(**{k: reply[k] for k in FIELDS}, total_tokens=a+b,
                wall_s=round(wall, 4), generation_s=round(reply["eval_duration"]/1e9, 6),
                tokens_s=round(b*1e9/reply["eval_duration"], 2),
                status=status, done_reason=reply.get("done_reason")), reply["response"]


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")


def report(folder, meta, rows):
    save(folder / "results.json", {"study": meta, "rows": rows})
    columns = list(dict.fromkeys(k for row in rows for k in row if k not in ("diagnostic", "validation")))
    with (folder / "results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    text = ["# PZ-002 · Local Ollama pilot", "", f"Model `{meta['model']}` · Ollama `{meta['version']}`",
            f"Digest `{meta['digest']}`", "", "## Fresh generation · one pair", "",
            "| Arm | Input | Output | Total | Decode s | Output tok/s | Request s | Response | Functionality |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |"]
    for r in rows:
        if r["kind"] == "generate":
            text.append("| " + " | ".join(str(r.get(k, "—")) for k in
                ("name", "prompt_eval_count", "eval_count", "total_tokens", "generation_s",
                 "tokens_s", "wall_s", "status", "functional")) + " |")
    text += ["", "## Existing text · separate raw prompt probes", "",
             "| File or representation | Prompt tokens | Status |", "| --- | ---: | --- |"]
    for r in rows:
        if r["kind"] == "probe":
            text.append(f"| {r['name']} | {r.get('prompt_eval_count', '—')} | {r['status']} |")
    text += ["", "Probe counts include any model-specific framing. One requested output token is excluded.",
             "Request seconds exclude validation. A completed response alone does not establish correctness.",
             "One pair cannot establish a general advantage. See results.json for diagnostics.", ""]
    result = "\n".join(text)
    (folder / "report.md").write_text(result, encoding="utf-8")
    return result


def run(model, folder, api=local, image=None, binary_first=False):
    digest = fingerprint(model, api)
    meta = dict(model=model, digest=digest, version=api("version")["version"],
                platform=platform.platform(), started=datetime.now(timezone.utc).isoformat(),
                options=OPTIONS, validation_image=image, binary_first=binary_first)
    folder.mkdir(parents=True, exist_ok=False)
    save(folder / "plan.json", meta)
    print("Local run:", folder, flush=True)
    # Keep all reference material out of the two fresh generation requests.
    warm = request(model, "Reply OK.")
    warm["options"]["num_predict"] = 1
    with progress("Warm-up"):
        api("generate", warm)
    jobs = [("generate", arm, TASK+"\n"+FORMATS[arm]) for arm in FORMATS]
    if binary_first:
        jobs.reverse()
    jobs.extend(("probe", name, value) for name, value in probes().items())
    rows = []
    for i, (kind, name, prompt) in enumerate(jobs, 1):
        print(f"[{i}/{len(jobs)}] {kind} {name}", flush=True)
        req = request(model, prompt, kind == "probe")
        save(folder / f"{i}-request.json", req)
        row = dict(kind=kind, name=name, status="unavailable")
        try:
            with progress(name):
                metrics, output = measure(req, api)
            row.update(metrics)
            if kind == "generate":
                raw = output.encode()
                (folder / f"{name}.txt").write_bytes(raw)
                row.update(sha256=hashlib.sha256(raw).hexdigest(), functional="untested")
            if fingerprint(model, api) != digest:
                raise ValueError("Model digest changed")
            if image and kind == "generate" and row["status"] == "complete":
                result = runner.evaluator(image, name, output, 180)
                row["validation"] = result
                row["functional"] = ("unavailable" if "infrastructure_error" in result else
                                     "passed" if result["passed"] else "failed")
        except KeyboardInterrupt:
            row["status"] = "interrupted"
            report(folder, meta, rows + [row])
            raise
        except (OSError, ValueError, KeyError, http.client.HTTPException) as exc:
            row.update(status="unavailable", diagnostic=str(exc)[:400])
            print("Unavailable:", row["diagnostic"], flush=True)
        rows.append(row)
        summary = report(folder, meta, rows)
    print(summary)
    return rows


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="qwen3:14b")
    parser.add_argument("--dir", type=Path, default=ROOT / "runs" /
                        datetime.now(timezone.utc).strftime("ollama-%Y%m%dT%H%M%SZ"))
    parser.add_argument("--binary-first", action="store_true")
    parser.add_argument("--image", help="Optional isolated PZ-002 Docker evaluator tag")
    args = parser.parse_args()
    try:
        image = runner.image_id(args.image) if args.image else None
        rows = run(args.model, args.dir, image=image, binary_first=args.binary_first)
    except KeyboardInterrupt:
        print(f"\nStopped. Incomplete pair excluded. Records saved so far: {args.dir}", file=sys.stderr)
        return 130
    except (OSError, ValueError, KeyError, RuntimeError, http.client.HTTPException) as exc:
        parser.error(f"{exc}. Check ollama list and the local service on 127.0.0.1:11434.")
    return int(any(r["status"] not in ("complete", "probe") or
                   r.get("functional") in ("failed", "unavailable") for r in rows))


if __name__ == "__main__":
    sys.exit(main())
