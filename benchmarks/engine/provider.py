"""One Responses API request in a separate process with a parent wall deadline."""
import json
import os
import sys
import urllib.error
import urllib.request

MAX_RESPONSE = 32 * 1024 * 1024


def main():
    request = json.load(sys.stdin)
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise SystemExit("OPENAI_API_KEY is missing")
    http = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(request).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(http, timeout=600) as response:
            data = response.read(MAX_RESPONSE + 1)
        if len(data) > MAX_RESPONSE:
            raise SystemExit("Provider response exceeded size limit")
        value = json.loads(data)
        if not isinstance(value, dict):
            raise ValueError("Expected JSON object")
        json.dump(value, sys.stdout, ensure_ascii=True)
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"Provider HTTP {exc.code}") from None
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Provider transport/format error: {type(exc).__name__}") from None


if __name__ == "__main__":
    main()
