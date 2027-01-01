# Robinhood Chain: where the December addresses went

In mid-December 2026, more than 400,000 addresses used Robinhood Chain every day. By the end of the month it was about
100,000. This script follows the addresses that left. It covers one finding of our article
[Six months of Robinhood Chain](https://www.bloklake.com/blog/robinhood-chain-six-months), not the whole article.

| Number | Result |
|---|---:|
| Addresses that sent a transaction on Dec 16 | 402,971 |
| Of which used only the same ten destinations | 265,234 |
| Of those, sent their ether away on Dec 17 to 20 | 260,592 (98%) |
| Of those, active on Dec 23 or Dec 30 | 2 |

## Run it

You need Python 3.12 and a Bloklake API key ([how to get one](../README.md#what-you-need)). On Linux or macOS:

```bash
git clone https://github.com/bloklake/article-scripts.git
cd article-scripts/robinhood-chain-2026

python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export BLOKLAKE_API_KEY=bl_live_...
./run.sh
```

**It downloads about 1.9 GB, which costs about $0.95 at $0.50 per GB.** It took us 7 minutes. Days it has already
downloaded are kept in `data/`, so a second run costs nothing. `git diff results/` shows whether anything changed. Only the
last line should, because it reads today's balances.

## What it does

`addresses.py`:

1. Downloads the sender, destination and type of every transaction on seven days (Dec 16 to 20, 23 and 30). For Dec 17 to
   20 it also takes the amount and the function called.
2. Finds the ten destinations that had the most senders on Dec 16 and received nothing on Dec 30.
3. Takes the addresses that used only those ten on Dec 16, and checks whether they sent their ether away and whether they were
   active again.
4. Reads how much ether is left in a random 1,000 of them, from Robinhood Chain's public node.

`days.json` holds the first and last block of each day (UTC). `bl.py` is a small API client.

## If something fails

- **"the public node refused":** run `./run.sh` again, or use your own node with `export RH_RPC=https://your-node`.
- **`401` or `402` from the API:** check that `BLOKLAKE_API_KEY` is set and that your plan has balance left.

## Limits

- An address is not a person. One person can control many.
- The chain does not show who runs these addresses. We did not work out what the contracts do.
- We checked two later days, not every day since.
