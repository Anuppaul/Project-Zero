#!/usr/bin/env python3
"""Run PZ-001 paired trials or report an existing study."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

from engine import reporting, runner, study

ROOT = Path(__file__).resolve().parents[1]


def fingerprint():
    files = [Path(__file__), *Path(__file__).parent.joinpath("engine").glob("*.py"),
             ROOT / "benchmarks/Dockerfile", ROOT / "tests/cases.py", ROOT / "tests/gui.py",
             ROOT / "verification/decode.py", ROOT / "tests/benchmark_fixture.c"]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}


def lock(directory):
    fd = (directory / ".lock").open("a")
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        fd.close()
        raise RuntimeError("Study is already open in another process") from None
    return fd


def plan(args):
    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError("Set OPENAI_API_KEY in the environment")
    if platform.machine() != "x86_64":
        raise RuntimeError("Use an x86-64 host for comparable measurements")
    if args.output_tokens < 16 or args.tokens < args.output_tokens:
        raise ValueError("Token budget must be at least output-token limit (>=16)")
    if args.temperature is not None and not 0 <= args.temperature <= 2:
        raise ValueError("Temperature must be between zero and two")
    return {"schema": 1, "config": {"model": args.model, "expected_model": args.expected_model or args.model,
            "pairs": args.pairs, "attempts": args.attempts, "tokens": args.tokens,
            "output_tokens": args.output_tokens, "seconds": args.seconds,
            "reasoning": args.reasoning, "temperature": args.temperature,
            "image_id": runner.image_id(args.image)},
            "prompts": study.prompts((ROOT / "prompts/README.md").read_text()),
            "engine_sha256": fingerprint(),
            "environment": {"platform": platform.platform(), "machine": platform.machine(),
                            "python": platform.python_version(),
                            "docker": subprocess.check_output(["docker", "version", "--format",
                                                                "{{.Server.Version}}"], text=True,
                                                               timeout=15).strip(),
                            "cpu": next((line.partition(":")[2].strip() for line in
                                         Path("/proc/cpuinfo").read_text().splitlines()
                                         if line.startswith("model name")), "unknown")}}


def preflight_image(identifier):
    fixtures = {"binary": ROOT / "pz001/calculator.hex",
                "source": ROOT / "tests/benchmark_fixture.c"}
    for arm, path in fixtures.items():
        result = runner.evaluator(identifier, arm, path.read_text(), 180)
        print(f"Preflight {arm}: {json.dumps(result)}", flush=True)
        if not result.get("passed"):
            raise RuntimeError(f"Reference {arm} failed evaluator preflight")


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("Must be positive")
    return number


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build-image", help="Build the isolated evaluator")
    build.add_argument("--image", default="project-zero-bench:local")
    preflight = commands.add_parser("preflight", help="Verify Docker and the pinned evaluator image")
    preflight.add_argument("--image", default="project-zero-bench:local")
    run = commands.add_parser("run", help="Start or resume a paid API experiment")
    run.add_argument("--dir", type=Path, required=True)
    run.add_argument("--model", required=True)
    run.add_argument("--expected-model", help="Exact provider-returned model ID if distinct")
    run.add_argument("--image", default="project-zero-bench:local")
    run.add_argument("--pairs", type=positive, default=30)
    run.add_argument("--attempts", type=positive, default=3)
    run.add_argument("--tokens", type=positive, required=True, help="Observed total-token budget per arm")
    run.add_argument("--output-tokens", type=positive, required=True, help="Maximum output per request")
    run.add_argument("--seconds", type=positive, required=True, help="Wall deadline per arm")
    run.add_argument("--reasoning", choices=["none", "minimal", "low", "medium", "high", "xhigh"])
    run.add_argument("--temperature", type=float)
    report = commands.add_parser("report", help="Recompute report from existing trial records")
    report.add_argument("--dir", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "build-image":
        subprocess.run(["docker", "build", "--platform=linux/amd64", "-f",
                        str(ROOT / "benchmarks/Dockerfile"), "-t", args.image, str(ROOT)], check=True)
        return
    if args.command == "preflight":
        identifier = runner.image_id(args.image)
        preflight_image(identifier)
        return
    directory = args.dir.resolve()
    if args.command == "run":
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with lock(directory):
        if args.command == "run":
            spec = plan(args)
            path = directory / "plan.json"
            if path.exists() and study.load(path) != spec:
                raise ValueError("Study configuration or environment changed; use a new output directory")
            if not path.exists():
                if any(p.name != ".lock" for p in directory.iterdir()):
                    raise ValueError("Use an empty output directory for a new study")
                preflight_image(spec["config"]["image_id"])
                study.save(path, spec)
            try:
                study.run_study(directory, spec["config"], spec["prompts"], runner.provider, runner.evaluator)
            finally:
                reporting.export(directory)
        else:
            reporting.export(directory)
    print(directory / "report.md")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"Benchmark error: {exc}", file=sys.stderr)
        sys.exit(1)
