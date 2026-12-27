"""Pull every event the article needs from the Bloklake API, for Galaxy's block window. Writes data/*.parquet."""

from common import *
import pyarrow.parquet as pq

A3, SP = "0x87870bca3f3fd6335c3f4ce8392d69350b4fa4e2", "0xc13e21b648a5ee794902342038ff3adab66be987"
MORPHO = "0xbbbbbbbbbb9cc5e90e3b3af64bdaf62c37eeffcb"
TREASURY = "0x464c71f6c2f760dda6093dcb91c24c39e5d6e18c"
FEEDS = [
    "0x7c7fdfca295a787ded12bb5c1a49a8d2cc20e3f8",
    "0xdc715c751f1cc129a6b47fedc87d9918a4580502",
]  # ETH/USD, BTC/USD used by Aave
t = lambda s: "0x" + k(s)
F = [
    "blockNumber",
    "blockTimestamp",
    "logIndex",
    "transactionHash",
    "address",
    "topic0",
    "topic1",
    "topic2",
    "topic3",
    "data",
]
PD = "(int256,int256,uint256)"
Q = {
    "liq": {
        "address": [A3, SP, MORPHO],
        "topic0": [
            t("LiquidationCall(address,address,address,uint256,uint256,address,bool)"),
            t("Liquidate(bytes32,address,address,uint256,uint256,uint256,uint256,uint256)"),
        ],
    },
    "v4": {
        "topic0": [
            t(
                f"LiquidationCall(uint256,uint256,address,address,bool,uint256,uint256,{PD},uint256,uint256,uint256)"
            )
        ]
    },
    "deficit": {
        "topic0": [
            t("DeficitCreated(address,address,uint256)"),
            t(f"ReportDeficit(uint256,address,uint256,{PD})"),
        ]
    },
    "fees": {"topic0": [t("Transfer(address,address,uint256)")], "topic2": ["0x" + "0" * 24 + TREASURY[2:]]},
    "feeds": {"address": FEEDS, "topic0": [t("AnswerUpdated(int256,uint256,uint256)")]},
}
t0 = time.time()
for n, f in Q.items():
    b0 = bl.BYTES
    T = pa.concat_tables([x.replace_schema_metadata(None) for x in bl.query_logs(START, END, f, F)])
    pq.write_table(T, f"data/{n}.parquet")
    print(n, T.num_rows, "rows", round((bl.BYTES - b0) / 1e6, 2), "MB")
print("total", round(bl.BYTES / 1e6, 2), "MB", bl.REQUESTS, "requests", round(time.time() - t0, 1), "s")
