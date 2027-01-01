#!/usr/bin/env bash
# Text output goes to results/, downloaded data to data/.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data results
python addresses.py | tee results/addresses.txt
