# Article scripts

The code behind [Bloklake](https://bloklake.com)'s data articles. Each article has its own folder with the scripts that
fetch the data, the scripts that calculate the figures, and the results we got, so you can check our numbers or build on
them.

## Articles

| Folder | What it does | Chain | Data | Time to run |
|---|---|---|---:|---:|
| [`galaxy-defi-liquidations`](galaxy-defi-liquidations/) | Rebuilds the liquidation figures in Galaxy Research's report on the December 2026 crash, and measures the fees that liquidation events leave out | Ethereum | 5.8 MB | about 30 seconds |
| [`robinhood-chain-2026`](robinhood-chain-2026/) | Follows the addresses that left Robinhood Chain in December 2026 | Robinhood Chain | 1.9 GB | about 7 minutes |

## What you need

- Python 3.12 (the version we tested with)
- A Bloklake API key: sign in at [dashboard.bloklake.com](https://dashboard.bloklake.com), choose a plan under **Billing**
  and copy the key. Data costs $0.50 per GB on pay-as-you-go, prepaid from $5. The table above shows how much each
  article downloads.

Every folder has a README with the steps to run it. The scripts read your key from the `BLOKLAKE_API_KEY` environment
variable. Don't write it into a file in this repo.

API docs: [docs.bloklake.com](https://docs.bloklake.com)

## License

[MIT](LICENSE)
