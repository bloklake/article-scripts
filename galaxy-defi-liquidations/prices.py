"""One row per liquidation, with token amounts, valued at each app's own oracle price in that block, over its USDC price."""

from common import *
import pyarrow.parquet as pq, collections

t0 = time.time()
USDC = "a0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
AAVE = "0x54586bE62E3c3580375aE3723C145253060Ca0C2"
SPARK = "0x8105f69D9C41644c6A0803fDA7D03Aa70996cFD9"
POOL = {
    "87870bca3f3fd6335c3f4ce8392d69350b4fa4e2": ("Aave V3 Core", AAVE),
    "c13e21b648a5ee794902342038ff3adab66be987": ("SparkLend", SPARK),
}
FIVE = {
    "64d65c9a": ("cbBTC", "USDC"),
    "e7e9694b": ("wstETH", "USDT"),
    "3a85e619": ("WBTC", "USDC"),
    "a921ef34": ("WBTC", "USDT"),
    "e51f9aaa": ("kBTC", "PYUSD"),
}
L = pq.read_table("data/liq.parquet").to_pylist()
V = pq.read_table("data/v4.parquet").to_pylist()
rows = []
for r in L:
    a = r["address"].hex()
    d = r["data"]
    b = dict(
        block=r["block_number"], ts=r["block_timestamp"], tx=r["transaction_hash"].hex(), li=r["log_index"]
    )
    if a in POOL:
        rows.append(
            b
            | dict(
                app=POOL[a][0],
                oracle=POOL[a][1],
                col=r["topic1"][12:].hex(),
                debt=r["topic2"][12:].hex(),
                user=r["topic3"][12:].hex(),
                liq=d[76:96].hex(),
                debt_raw=w(d, 0),
                col_raw=w(d, 1),
                bad=0,
            )
        )
    elif a[:8] == "bbbbbbbb" and r["topic1"].hex()[:8] in FIVE:
        rows.append(
            b
            | dict(
                app="Morpho",
                mkt=r["topic1"].hex(),
                user=r["topic3"][12:].hex(),
                liq=r["topic2"][12:].hex(),
                debt_raw=w(d, 0),
                col_raw=w(d, 2),
                bad=w(d, 3),
            )
        )
for r in V:
    d = r["data"]
    rows.append(
        dict(
            app="Aave V4",
            spoke="0x" + r["address"].hex(),
            cid=w(r["topic1"], 0),
            did=w(r["topic2"], 0),
            block=r["block_number"],
            ts=r["block_timestamp"],
            tx="",
            li=r["log_index"],
            user=r["topic3"][12:].hex(),
            liq=d[12:32].hex(),
            debt_raw=w(d, 2),
            col_raw=w(d, 7),
            bad=0,
        )
    )
h = lambda a: "0" * 24 + a.lower().removeprefix("0x")
u = lambda n: "%064x" % n
# V4 reserves -> token, decimals; spoke oracle
S = {r["spoke"] for r in rows if "spoke" in r}
so = dict(zip(S, ["0x" + d[12:].hex() for d in calls([(s, sel("ORACLE()"), END) for s in S])]))
RS = sorted({(r["spoke"], r[x]) for r in rows if "spoke" in r for x in ("cid", "did")})
rt = dict(
    zip(RS, [d[12:32].hex() for d in calls([(x[0], sel("getReserve(uint256)") + u(x[1]), END) for x in RS])])
)
for r in rows:
    if "spoke" in r:
        r["col"] = rt[r["spoke"], r["cid"]]
        r["debt"] = rt[r["spoke"], r["did"]]
# Morpho market params
mk = {}
for m in {r["mkt"] for r in rows if "mkt" in r}:
    d = call("0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb", sel("idToMarketParams(bytes32)") + m, END)
    mk[m] = (d[12:32].hex(), d[44:64].hex(), "0x" + d[76:96].hex())
for r in rows:
    if "mkt" in r:
        r["debt"], r["col"], r["oracle"] = mk[r["mkt"]]
T = sorted({r[x] for r in rows for x in ("col", "debt")} | {USDC})
dec = dict(zip(T, [w(d, 0) for d in calls([("0x" + a, sel("decimals()"), END) for a in T])]))


def sym(d):
    return (d[64 : 64 + w(d, 1)] if len(d) >= 96 else d.rstrip(b"\0")).decode()


sy = dict(zip(T, map(sym, calls([("0x" + a, sel("symbol()"), END) for a in T]))))
# price jobs
need = collections.defaultdict(set)
for r in rows:
    if r["app"] in ("Aave V3 Core", "SparkLend"):
        need[r["oracle"], r["block"]] |= {r["col"], r["debt"], USDC}
    elif r["app"] == "Morpho":
        need["morpho:" + r["oracle"], r["block"]].add("p")
        need[AAVE, r["block"]] |= {r["debt"], USDC}
    else:
        need["v4:" + r["spoke"], r["block"]] |= {r["cid"], r["did"]}
        need[AAVE, r["block"]].add(USDC)
jobs = []
for (o, b), A in need.items():
    A = sorted(A)
    if o.startswith("morpho:"):
        jobs.append((o, b, ["p"], (o[7:], sel("price()"), b)))
    elif o.startswith("v4:"):
        jobs += [(o, b, [i], (so[o[3:]], sel("getReservePrice(uint256)") + u(i), b)) for i in A]
    else:
        jobs.append(
            (
                o,
                b,
                A,
                (o, sel("getAssetsPrices(address[])") + u(32) + u(len(A)) + "".join(h(a) for a in A), b),
            )
        )
P = {}
for (o, b, A, _), d in zip(jobs, calls([j[3] for j in jobs])):
    for i, a in enumerate(A):
        P[o, b, a] = w(d, 0 if len(A) == 1 and not o.startswith("0x") else 2 + i)
print("price calls", len(jobs), round(time.time() - t0), "s")
out = []
for r in rows:
    b = r["block"]
    dc, dd = dec[r["col"]], dec[r["debt"]]
    if r["app"] in ("Aave V3 Core", "SparkLend"):
        q = P[r["oracle"], b, USDC]
        pc = P[r["oracle"], b, r["col"]] / q
        pd = P[r["oracle"], b, r["debt"]] / q
    elif r["app"] == "Aave V4":
        q = P[AAVE, b, USDC]
        pc = P["v4:" + r["spoke"], b, r["cid"]] / q
        pd = P["v4:" + r["spoke"], b, r["did"]] / q
    else:
        pd = P[AAVE, b, r["debt"]] / P[AAVE, b, USDC]
        pc = P["morpho:" + r["oracle"], b, "p"] / 10 ** (36 + dd - dc) * pd
    out.append(
        {k2: r[k2] for k2 in ("app", "block", "ts", "tx", "li", "user", "liq")}
        | dict(
            col=sy[r["col"]],
            debt=sy[r["debt"]],
            col_amt=r["col_raw"] / 10**dc,
            debt_amt=r["debt_raw"] / 10**dd,
            col_usd=r["col_raw"] / 10**dc * pc,
            debt_usd=r["debt_raw"] / 10**dd * pd,
            bad_usd=r["bad"] / 10**dd * pd,
        )
    )
pq.write_table(pa.Table.from_pylist(out), "data/liquidations.parquet")
print(
    len(out),
    "rows, collateral",
    sum(r["col_usd"] for r in out),
    "debt",
    sum(r["debt_usd"] for r in out),
    round(time.time() - t0),
    "s",
)
