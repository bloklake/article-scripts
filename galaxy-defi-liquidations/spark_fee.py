"""SparkLend's cut of each liquidation bonus, from its configured bonus and fee, checked against what liquidators received."""

from common import *
import pyarrow.parquet as pq, collections, statistics as st

R = [r for r in pq.read_table("data/liquidations.parquet").to_pylist() if r["app"] == "SparkLend"]
P = "0xC13e21B648A5Ee794902342038FF3aDAB66BE987"
A = {
    "WETH": "c02aaa39b223fe8d0a0e5c4f27ead9083c756cc2",
    "wstETH": "7f39c581f595b53c5cb19bd0b3f8da6c935e2ca0",
    "WBTC": "2260fac5e5542a773aa44fbcfedf7c193bc2c599",
    "cbBTC": "cbb7c0000ab88b473b1f5afd9ef808440eed33bf",
    "weETH": "cd5fe23c85820f7b72d0926fc9b05b43e359b7ee",
    "rETH": "ae78736cd615f374d3085123a210448e74fc6393",
    "tBTC": "18084fba666a33d37592fa2633fd49a74dd93a88",
    "LBTC": "8236a87084f8b84306f72007f36f2618a5634494",
}
C = dict(
    zip(
        A,
        [
            ((w(d, 0) >> 32 & 0xFFFF) / 1e4 - 1, (w(d, 0) >> 152 & 0xFFFF) / 1e4)
            for d in calls([(P, sel("getConfiguration(address)") + "0" * 24 + a, END) for a in A.values()])
        ],
    )
)
print("configured (bonus, fee share)", C)
tot = 0
miss = 0
G = collections.defaultdict(list)
for r in R:
    if r["col"] not in C:
        miss += r["col_usd"]
        continue
    b, f = C[r["col"]]
    tot += r["debt_usd"] * b * f
    if r["debt_usd"] > 1000:
        G[r["col"]].append(r["col_usd"] / r["debt_usd"] - 1)
print("SparkLend fee $", round(tot), "unpriced collateral $", round(miss))
[
    print(a, len(v), "received median", round(st.median(v), 4), "expected", round(C[a][0] * (1 - C[a][1]), 4))
    for a, v in G.items()
]
D = []
for r in pq.read_table("data/deficit.parquet").to_pylist():
    D.append((r["address"].hex()[:8], (r["topic2"] or b"")[12:16].hex(), w(r["data"], 0)))
print("recorded deficits", D)
