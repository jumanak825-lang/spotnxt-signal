#!/usr/bin/env bash
# run_all.sh: generate (if needed) -> tag -> analyse -> test.
#
#   bash run_all.sh            generate only if the simulated data is missing
#   bash run_all.sh --fresh    regenerate the simulated data from the seed
#
# Writes JSON into web/public/data/. Set ANTHROPIC_API_KEY to tag competitor
# ads with Claude instead of the rule-based tagger.

set -euo pipefail
cd "$(dirname "$0")"

PY=${PYTHON:-python}
export PYTHONIOENCODING=utf-8

if [ "${1:-}" = "--fresh" ] || [ ! -f ../data/simulated/ads_daily.csv ]; then
  echo "== generating simulated data (seed 42) =="
  "$PY" generate_data.py
else
  echo "== simulated data present, skipping generation (use --fresh to rebuild) =="
fi

echo
echo "== writing the competitor CSV template =="
"$PY" -c "import import_competitors as i; print('  ' + i.write_template())"

echo
echo "== analysing =="
"$PY" analyse.py

echo
echo "== checking the output =="
"$PY" test_outputs.py
