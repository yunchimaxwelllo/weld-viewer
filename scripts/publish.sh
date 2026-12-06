#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
remote_url="$(git remote get-url origin)"
case "$remote_url" in
  https://github.com/yunchimaxwelllo/weld-viewer.git|git@github.com:yunchimaxwelllo/weld-viewer.git) ;;
  *) echo 'Unexpected publishing repository. Check origin before publishing.' >&2; exit 1 ;;
esac
python3 scripts/validate.py
git add -- .gitignore README.txt requirements.txt index.html porosity_vs_UTS.html \
  interactive_weld_viewer.html interactive_without_9_35.html \
  porosity_linear_fit.png porosity_linear_fit.pdf porosity_linear_fit.svg \
  consolidated_weld_data.xlsx assets data analysis scripts
if ! git diff --cached --quiet; then
  git commit -m "${1:-Update UTS vs Porosity data and viewer}"
fi
git push origin HEAD:main
