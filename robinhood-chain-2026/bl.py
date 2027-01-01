"""Small Bloklake API client: Arrow responses, followed page by page. The key comes from BLOKLAKE_API_KEY."""

import os
import time

import pyarrow as pa
import requests

BASE = os.environ.get("BLOKLAKE_URL", "https://api.bloklake.com/v1/chains/rh")
SESSION = requests.Session()
BYTES = 0  # bytes received, after decompression
REQUESTS = 0


def _key():
    key = os.environ.get("BLOKLAKE_API_KEY")
    if not key:
        raise SystemExit("Set BLOKLAKE_API_KEY first (see the README).")
    return key


def query_transactions(from_block, to_block, fields):
    """Yield one pyarrow Table per page of every transaction in the range."""
    global BYTES, REQUESTS
    headers = {"Authorization": f"Bearer {_key()}", "Accept-Encoding": "gzip"}
    nxt = from_block
    while nxt <= to_block:
        body = {
            "fromBlock": nxt,
            "toBlock": to_block,
            "maxObjects": 100000,
            "transactions": [{}],
            "fields": {"transaction": {f: True for f in fields}},
        }
        for attempt in range(6):
            r = SESSION.post(f"{BASE}/query", json=body, timeout=180, headers=headers)
            if r.status_code not in (429, 502, 503, 504):
                break
            time.sleep(float(r.headers.get("Retry-After", 1)) + attempt)
        r.raise_for_status()
        BYTES += len(r.content)
        REQUESTS += 1
        stream = pa.ipc.open_stream(pa.BufferReader(r.content))
        next_block = int(stream.schema.metadata[b"bl.next_block"])
        yield stream.read_all()
        if next_block <= nxt:
            break
        nxt = next_block
