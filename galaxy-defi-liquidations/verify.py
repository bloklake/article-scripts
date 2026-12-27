"""Second pass. Prices come from Chainlink update events in Bloklake logs, not from oracle calls. Also bad debt and the daily mix."""

from common import *
import pyarrow.parquet as pq, bisect, collections, datetime as dt

R = pq.read_table("data/liquidations.parquet").to_pylist()
sg = lambda b: int.from_bytes(b, "big", signed=True)
F = collections.defaultdict(list)
for r in pq.read_table("data/feeds.parquet").to_pylist():
    F[r["address"].hex()[:4]].append(
        (r["block_number"], r["log_index"], sg(r["topic1"]) / 1e8, r["block_timestamp"])
    )
u = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%b %d %H:%M")
for f, n in (("dc71", "BTC"), ("7c7f", "ETH")):
    F[f].sort()
    lo = min(F[f], key=lambda x: x[2])
    hi = max((x for x in F[f] if x[0] <= lo[0]), key=lambda x: x[2])
    print(
        n,
        "updates",
        len(F[f]),
        "high",
        hi[2],
        u(hi[3]),
        "low",
        lo[2],
        u(lo[3]),
        "fall",
        round(1 - lo[2] / hi[2], 4),
    )
STB = {"USDT", "USDC", "USDS", "DAI", "GHO", "PYUSD", "USDe", "RLUSD", "USDtb"}
tot = collections.Counter()
for r in R:
    f = {"WETH": "7c7f", "cbBTC": "dc71"}.get(r["col"])
    if r["app"] != "Aave V3 Core" or not f:
        continue
    i = bisect.bisect_right(F[f], (r["block"], 1 << 60)) - 1
    tot[r["col"], "feed"] += r["col_amt"] * F[f][i][2]
    tot[r["col"], "oracle"] += r["col_usd"]
print({k2: round(v / 1e6, 3) for k2, v in tot.items()})
print(
    "debt repaid in stablecoins at face value $M",
    sum(r["debt_amt"] for r in R if r["debt"] in STB | {"USDG", "frxUSD", "LUSD", "mUSD", "crvUSD"}) / 1e6,
    "EURC usd",
    sum(r["debt_usd"] for r in R if r["debt"] == "EURC") / 1e6,
)
# day mix
for d in ("Dec 03", "Dec 04", "Dec 05"):
    g = [r for r in R if u(r["ts"])[:6] == d]
    s = sum(r["col_usd"] for r in g)
    b = sum(r["col_usd"] for r in g if "BTC" in r["col"])
    e = sum(r["col_usd"] for r in g if "ETH" in r["col"])
    print(
        d,
        "btc",
        b,
        "eth",
        e,
        "tot",
        s,
        "stable repaid",
        sum(r["debt_usd"] for r in g if "ETH" not in r["debt"] and "BTC" not in r["debt"]),
    )
print(
    "outside three days $",
    sum(r["col_usd"] for r in R if u(r["ts"])[:6] not in ("Dec 03", "Dec 04", "Dec 05")),
)
# bad debt
B = []
six = {"a0b8", "dac1"}
for r in pq.read_table("data/deficit.parquet").to_pylist():
    a = r["address"].hex()[:8]
    if a == "87870bca":
        B.append(("v3", w(r["data"], 0) / 10 ** (6 if r["topic2"][12:14].hex() in six else 18)))
    elif a == "973a023a":
        B.append(("v4", w(r["data"], 0) / 1e18))
B += [("morpho", r["bad_usd"]) for r in R if r["bad_usd"] > 0]
print("bad debt", collections.Counter(x[0] for x in B), "events", len(B), "$", sum(x[1] for x in B))
