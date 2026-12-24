#!/usr/bin/env bash
# Runs the whole project from raw data to report. Usage: bash run_all.sh
set -e
cd "$(dirname "$0")"
if [ ! -f data/orders.csv ]; then echo "Put the contest dataset in the data folder first."; exit 1; fi
echo "Installing tools (1-2 minutes)..."
pip install -q -r requirements.txt
mkdir -p data/logs report
for s in 01_profile 02_clean 03_answers 04_experiment 05_margin 06_bonus 07_dashboard_data 08_report; do
  echo "Running $s"
  if ! python "notebooks/$s.py" > "data/logs/$s.txt" 2>&1; then
    echo "STOPPED at $s. Last lines:"; tail -n 15 "data/logs/$s.txt"; exit 1
  fi
done
if grep -q "^FAIL" data/logs/03_answers.txt; then echo "A safety check failed:"; grep "^FAIL" data/logs/03_answers.txt; exit 1; fi
echo
grep "^PASS" data/logs/03_answers.txt
tail -n 1 data/logs/07_dashboard_data.txt
echo "ALL DONE. Open report/Zippto_Night_Owl_Report.pdf"
