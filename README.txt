UTS vs Porosity

Updated 2026-12-06: 40 recorded runs, 30 included in the scatter plot.
Includes new runs 28–40. Earlier exclusions remain: Run 9 invalid; Runs 3,
11, 18, 19, 24, 29, 34 excluded by the experimenter; Runs 1 and 8 have no changing-strain data.
Run 27 retains peak A, with confirmed artifacts B/C excluded as before.
Run 40 uses 11 removed + 86 remaining atoms, confirmed by the experimenter.

Linear fit: UTS = 3.6629628281 - 0.0902073225 * porosity_percent
R squared = 0.5710120676. Stress axes use LJ unit.

Open interactive_weld_viewer.html. Click a point or select a run to inspect
its stress–strain curve and specimen. Static initial states always use the
pre file. GIF runs use one panel playing the complete original recording.
Keep assets/ alongside the HTML for GIF playback. porosity_vs_UTS.html is
the lightweight equivalent. index.html forwards to the interactive viewer.
The plots have no gridlines, no error bars, and no per-dot text labels.

The CSV exports preserve all 343,720 original curve readings,
including negative stress and zero strain, in raw columns. The established
analysis selects nonnegative stress where recorded strain >1e-9, with the
confirmed Run 27 correction. Runs 11, 19, 29 and 34 are additionally excluded at the experimenter’s request on 2026-12-06.
Porosity = removed/(removed+remaining). It is a nominal atom-count fraction.
The current fit already excludes Run 11. The older what-if URL uses the same current selection.

Rebuild numerical data and Seaborn plot (Python dependencies in requirements.txt):
  python scripts/rebuild.py --source "/path/to/data run"
  python scripts/compare_models.py
  python scripts/compare_models.py --exclude-run11
  python scripts/make_single_html.py
  python scripts/make_single_html.py --exclude-run11
Optional local-only workbook (excluded from Git publishing):
To rebuild it with the Artifact Tool JavaScript runtime:
  node scripts/build_workbook.mjs
  python scripts/finalize_workbook.py
The workbook is not linked or published.
Then rebuild the HTML and publish.
Use scripts/publish.sh after reviewing the regenerated files.

No original experiment files were modified.
