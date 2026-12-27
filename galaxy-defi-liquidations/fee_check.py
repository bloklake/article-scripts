"""Aave V3 takes a cut of each liquidation bonus that the LiquidationCall event leaves out. If the fee transfers are right,
(event collateral + fee) / debt must equal each token's configured bonus."""

from common import *
import pyarrow.parquet as pq, collections, statistics as st

R = [r for r in pq.read_table("data/liquidations.parquet").to_pylist() if r["app"] == "Aave V3 Core"]
Fz = [r for r in pq.read_table("data/fees.parquet").to_pylist()]
tk = sorted({r["address"].hex() for r in Fz})
mine = {(r["tx"], r["user"]) for r in R}
Fz = [r for r in Fz if (r["transaction_hash"].hex(), r["topic1"][12:].hex()) in mine]
tk = sorted({r["address"].hex() for r in Fz})
s = lambda d: d[64 : 64 + w(d, 1)].decode()
sy = dict(zip(tk, map(s, calls([("0x" + a, sel("symbol()"), END) for a in tk]))))
dec = dict(zip(tk, [w(d, 0) for d in calls([("0x" + a, sel("decimals()"), END) for a in tk])]))
# pair each LiquidationCall with the last fee transfer before it in the same tx and for the same user and token
ev = collections.defaultdict(list)
for r in Fz:
    ev[
        r["transaction_hash"].hex(),
        r["topic1"][12:].hex(),
        sy[r["address"].hex()].removeprefix("aEth").lower(),
    ].append((r["log_index"], w(r["data"], 0) / 10 ** dec[r["address"].hex()]))
tot = collections.Counter()
ra = collections.defaultdict(list)
no = 0
used = 0
for r in sorted(R, key=lambda r: (r["block"], r["li"])):
    c = [x for x in ev[r["tx"], r["user"], r["col"].lower()] if x[0] < r["li"]]
    if not c:
        no += 1
        continue
    x = max(c)
    ev[r["tx"], r["user"], r["col"].lower()].remove(x)
    used += 1
    p = r["col_usd"] / r["col_amt"] if r["col_amt"] else 0
    f = x[1] * p
    tot[r["col"]] += f
    if r["debt_usd"] > 1000:
        ra[r["col"]].append(((r["col_usd"] + f) / r["debt_usd"] - 1, f / (r["col_usd"] + f - r["debt_usd"])))
print("paired", used, "no fee", no, "fee total $", round(sum(tot.values())))
for a, v in sorted(ra.items(), key=lambda x: -len(x[1]))[:8]:
    print(
        a,
        len(v),
        "median bonus",
        round(st.median(x[0] for x in v), 5),
        "median fee share of bonus",
        round(st.median(x[1] for x in v), 4),
        "$",
        round(tot[a]),
    )
cfg = calls(
    [
        ("0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2", sel("getConfiguration(address)") + "0" * 24 + a, END)
        for a in (
            "c02aaa39b223fe8d0a0e5c4f27ead9083c756cc2",
            "2260fac5e5542a773aa44fbcfedf7c193bc2c599",
            "cbb7c0000ab88b473b1f5afd9ef808440eed33bf",
        )
    ]
)
for n, d in zip(("WETH", "WBTC", "cbBTC"), cfg):
    c = w(d, 0)
    print(n, "configured bonus", (c >> 32 & 0xFFFF) / 1e4 - 1, "protocol fee", (c >> 152 & 0xFFFF) / 1e4)
WB = [(r["col_usd"] / r["col_amt"], r["block"]) for r in R if r["col"] == "WBTC" and r["col_amt"] > 0.01]
print("lowest WBTC price at a liquidation", min(WB))
