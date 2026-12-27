"""Shared helpers: event queries, contract reads at past blocks, and the block window from Galaxy's method section."""

import json, os, time, requests, threading

import bl, pyarrow as pa
from Crypto.Hash import keccak

END = 26593676
START = END - 100425 + 1
k = lambda s: keccak.new(digest_bits=256, data=s.encode()).hexdigest()
sel = lambda s: "0x" + k(s)[:8]
w = lambda d, i: int.from_bytes(d[32 * i : 32 * i + 32], "big")
# Ethereum nodes that serve past blocks: (address, most calls per request). ETH_RPC replaces both.
RPCS = [("https://eth-mainnet.public.blastapi.io", 10), ("https://eth.drpc.org", 3)]
if os.environ.get("ETH_RPC"):
    RPCS = [(os.environ["ETH_RPC"], 10)] * 2
os.makedirs("data", exist_ok=True)
os.makedirs("results", exist_ok=True)
CACHE = "data/calls.json"
_L = threading.Lock()
try:
    _C = json.load(open(CACHE))
except FileNotFoundError:
    _C = {}


def _batch(cs):
    """eth_call batch; retries only the calls that did not return."""
    left = {i: c for i, c in enumerate(cs)}
    out = {}
    err = None
    for t in range(8):
        u, size = RPCS[0] if t % 3 < 2 else RPCS[1]
        ids = list(left)[:size]
        try:
            r = requests.post(
                u,
                json=[
                    {
                        "jsonrpc": "2.0",
                        "id": i,
                        "method": "eth_call",
                        "params": [{"to": left[i][0], "data": left[i][1]}, hex(left[i][2])],
                    }
                    for i in ids
                ],
                timeout=10,
            ).json()
            for y in r:
                if y.get("result") not in (None, "0x"):
                    out[y["id"]] = y["result"]
                    left.pop(y["id"], None)
                else:
                    err = str(y)[:200]
        except Exception as e:
            err = repr(e)[:200]
        if not left:
            return [out[i] for i in range(len(cs))]
        time.sleep(0.4 * (t + 1))
    raise RuntimeError((err, list(left.values())[:1]))


def calls(cs):
    """[(to,data,block)] -> [bytes], cached on disk."""
    from concurrent.futures import ThreadPoolExecutor

    key = lambda c: f"{c[0].lower()}|{c[1]}|{c[2]}"
    todo = list({key(c): c for c in cs if key(c) not in _C}.values())
    err = []

    def go(b):
        try:
            r = _batch(b)
            with _L:
                for c, x in zip(b, r):
                    _C[key(c)] = x
        except Exception as e:
            err.append(e)

    with ThreadPoolExecutor(4) as ex:
        list(ex.map(go, [todo[i : i + 10] for i in range(0, len(todo), 10)]))
    json.dump(_C, open(CACHE, "w"))
    if err:
        raise RuntimeError(f"{len(err)} batches failed, rerun to resume: {err[0]}")
    return [bytes.fromhex(_C[key(c)][2:]) for c in cs]


def call(to, data, block):
    return calls([(to, data, block)])[0]


def logs(flt, fields, a=START, b=END):
    return pa.concat_tables(
        [x.replace_schema_metadata(None) for x in bl.query_logs(a, b, flt, fields)]
    ).to_pylist()
