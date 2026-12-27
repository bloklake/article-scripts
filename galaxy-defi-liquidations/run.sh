#!/usr/bin/env bash
# Runs every step in order. Text output goes to results/, downloaded data to data/.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data results
python pull.py
python prices.py
python stats.py | tee results/stats.txt
python verify.py | tee results/verify.txt
python fee_check.py | tee results/fee_check.txt
python spark_fee.py | tee results/spark_fee.txt
python charts.py
