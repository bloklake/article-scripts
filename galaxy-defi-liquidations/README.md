# Recreating Galaxy's DeFi liquidation report

In the crash of December 2026, lending apps on Ethereum liquidated thousands of loans. Galaxy Research
[rebuilt what happened block by block](https://www.galaxy.com/insights/research/defi-lending-resilience-mathpocalypse-aave-morpho-sparklend-liquidations-december-2026).
These scripts rebuild the report's liquidation figures from raw event logs, for Aave V3 Core, Aave V4, SparkLend and five
Morpho markets.

**Window:** Ethereum blocks 26,493,252 to 26,593,676 (Nov 25 to Dec 9, 2026).

| Number | Galaxy | These scripts |
|---|---:|---:|
| Liquidations | 7,427 | 7,427 |
| Addresses liquidated | 4,393 | 4,393 |
| Collateral seized | $759.0M | $759.0M |
| Debt repaid | $726.5M | $726.5M |
| Fees taken by Aave V3 Core and SparkLend | not included | $6.3M |

## Run it

You need Python 3.12 and a Bloklake API key ([how to get one](../README.md#what-you-need)). On Linux or macOS:

```bash
git clone https://github.com/bloklake/article-scripts.git
cd article-scripts/galaxy-defi-liquidations

python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export BLOKLAKE_API_KEY=bl_live_...
./run.sh
```

It took us about 30 seconds and downloaded 5.8 MB, which is about a third of a cent at $0.50 per GB. Your figures replace
the ones in `results/`, so `git diff results/` shows whether anything changed. Differences in the last decimals, or in the
order of very small amounts, are normal.

## What each script does

`run.sh` runs these in order:

| Script | What it does |
|---|---|
| `pull.py` | Downloads the liquidations, bad debt, fee transfers and Chainlink price updates from the Bloklake API |
| `prices.py` | Values each liquidation at the app's own oracle price in that block |
| `stats.py` | Totals by app, day, hour, token, borrower and liquidator |
| `verify.py` | Checks the ether and cbBTC values again with Chainlink's price updates, and adds up the bad debt |
| `fee_check.py` | Matches Aave V3 liquidations to the fee transfers that the liquidation event leaves out |
| `spark_fee.py` | Calculates SparkLend's fee from the settings in its contract |
| `charts.py` | Draws the chart of collateral seized per hour |

`bl.py` is a small API client and `common.py` holds shared helpers. Downloads go to `data/`, which isn't committed.

## If something fails

- **"batches failed, rerun to resume":** `prices.py` reads about 1,900 past prices from free public Ethereum nodes, which
  sometimes refuse requests. Run `./run.sh` again: prices it already has are kept in `data/calls.json`.
- **It keeps failing:** use your own Ethereum node or provider. It must serve past blocks (an archive node) and accept
  10 calls per request:

  ```bash
  export ETH_RPC=https://your-archive-node
  ```

- **`401` or `402` from the API:** check that `BLOKLAKE_API_KEY` is set and that your plan has balance left.

## Limits

- The scripts use Galaxy's window, Morpho markets and pricing rule. A match shows that its figures can be reproduced, not
  that another method would give the same ones.
- They cover the liquidation figures only, not the report's sections on leverage, borrowing rates or Uniswap prices.
- Fees are measured for Aave V3 Core and SparkLend. We did not check whether Aave V4 charges one.

*Galaxy Research was not involved in this work.*
