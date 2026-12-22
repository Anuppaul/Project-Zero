"""Verify that a live provider is reachable and freeze its returned model ID.

This single capability probe is separate from the prospective study. It never
receives the calculator task or reference code and is excluded from trial totals.
"""
import os
import re

from engine import runner, study


def main():
    model = os.environ["PZ_MODEL"]
    response, elapsed, error = runner.provider(
        {"model": model, "input": "Reply with the single word OK.", "store": False,
         "max_output_tokens": 32, "reasoning": {"effort": "medium"}}, 90)
    if response is None:
        raise SystemExit(f"Live API probe failed: {error}")
    identifier = response.get("model")
    if not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,200}", identifier):
        raise SystemExit("Provider did not return a valid model identifier")
    usage = study.usage(response)
    if usage is None:
        raise SystemExit("Provider did not return valid token accounting")
    # A reasoning model may consume the 32 tokens before emitting any text.
    # The probe only establishes endpoint availability and usage accounting.
    if response.get("status") not in ("completed", "incomplete"):
        raise SystemExit("Provider returned unexpected status")
    if response.get("status") == "incomplete" and (response.get("incomplete_details") or {}).get("reason") != "max_output_tokens":
        raise SystemExit("Provider probe was incomplete for a reason other than its output cap")
    print(f"Model confirmed: {identifier}. Probe tokens: {usage['total']}. "
          f"Probe latency: {elapsed:.3f} ms. Excluded from all study totals.")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
        stream.write(f"model={identifier}\n")


if __name__ == "__main__":
    main()
