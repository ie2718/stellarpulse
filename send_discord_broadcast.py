#!/usr/bin/env python3
"""Send a markdown broadcast to a Discord channel via REST API through the local proxy."""
import json
import sys
import time
import urllib.error
import urllib.request

CONFIG = "/Users/yujie/.openclaw/openclaw.json"
CHANNEL = "1464919052714774552"
API = f"https://discord.com/api/v10/channels/{CHANNEL}/messages"
PROXY = "http://127.0.0.1:10808"
LIMIT = 1900


def load_token():
    with open(CONFIG, encoding="utf-8") as fh:
        return json.load(fh)["channels"]["discord"]["token"]


def split_chunks(text, limit=LIMIT):
    lines = text.split("\n")
    chunks, cur = [], ""
    for line in lines:
        candidate = line if not cur else cur + "\n" + line
        if len(candidate) <= limit:
            cur = candidate
            continue
        if cur:
            chunks.append(cur)
        while len(line) > limit:
            chunks.append(line[:limit])
            line = line[limit:]
        cur = line
    if cur.strip():
        chunks.append(cur)
    return chunks


def send(token, content, attempt=0):
    payload = json.dumps({"content": content}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        API,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bot {token}",
            "Content-Type": "application/json",
            "User-Agent": "DiscordBot (https://openclaw.local, 1.0)",
        },
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}))
    try:
        with opener.open(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            print(f"  OK id={body.get('id')} chars={len(content)}")
            return True
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        if exc.code == 429 and attempt < 5:
            retry = float(json.loads(detail).get("retry_after", 2))
            print(f"  429 rate limited, waiting {retry:.1f}s")
            time.sleep(retry + 0.5)
            return send(token, content, attempt + 1)
        print(f"  HTTP {exc.code}: {detail}")
        return False
    except Exception as exc:  # noqa: BLE001
        print(f"  ERR: {exc}")
        return False


def main():
    path = sys.argv[1]
    with open(path, encoding="utf-8") as fh:
        text = fh.read().strip()
    token = load_token()
    chunks = split_chunks(text)
    print(f"split into {len(chunks)} chunk(s)")
    ok = True
    for i, chunk in enumerate(chunks, 1):
        print(f"[{i}/{len(chunks)}] sending {len(chunk)} chars")
        if not send(token, chunk):
            ok = False
            break
        time.sleep(1.2)
    print("RESULT:", "SUCCESS" if ok else "FAILED")


if __name__ == "__main__":
    main()
