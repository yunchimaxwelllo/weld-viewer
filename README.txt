WELD POROSITY AND STRENGTH

Open interactive_weld_viewer.html in a web browser. It embeds the chart code,
numerical data and screenshots. Keep assets beside it for the original GIFs.
index.html is the smaller equivalent viewer that uses the companion assets.
Both viewers work offline. The ZIP includes all required local files.
Click a scatter point, or choose a run from the dropdown, to inspect its curve
and available initial/after state images. A red diamond marks the selected peak.
Click a state image to open its complete recorded frame.

porosity_linear_fit.pdf / .png / .svg: clean Seaborn figure.
consolidated_weld_data.xlsx: selected-run fit, all 27 run records, and all
231,847 original curve readings with separate nonnegative and analysis columns.
data/all_curve_data.csv: the same original/cleaned curve readings as a flat table.

Fit: peak stress = 3.4395237757 - 0.0701890153 * porosity_percent
R squared = 0.5214907586; n = 21 selected runs.
The plot y-axes use (LJ unit). The numerical stress values have not changed.

Fit model selector: linear, exponential, relative-density power law, quadratic.
All fits minimize untransformed-stress squared errors on the same 21 runs.
Leave-one-run-out RMSE (LJ unit), lower is better:
  Exponential: 0.43723; R2 0.52697
  Relative-density power: 0.43854; R2 0.52510
  Linear: 0.44170; R2 0.52149
  Quadratic: 0.46958; R2 0.52970
Exponential improves the linear prediction error by only about 1%. Linear
remains a reasonable primary fit. Quadratic has worse held-out prediction.
Full coefficients and statistics: data/model_comparison.csv and .json.

Porosity is removed/(removed+remaining), not image-derived geometric pore area.
The peak definition and all previous run exclusions remain unchanged.
The fit is descriptive and conditional on the chosen exclusions/artifact correction.
See the workbook notes for the complete rules. The viewer has no data-definitions
section, as requested.

Images: the initial screenshot always comes from the supplied pre file, never a
middle image. GIF-only runs play the original complete animation in both panels,
restarting when selected. These are the same recording, not separate pre/post
snapshots; no exact cooled pre-pull image was supplied for those runs. Run 2 has
no initial image. Screenshot crops link to their complete frames in a dialog.

Validation: original numerical file hashes verified; every selected peak checked
against the cleaned readings; independent OLS calculations agree. All 21 point
selection handlers, image links, peak markers and the Run 27 artifact toggle
were checked with local controller tests and actual browser clicks on all 21
dots. Model selection, both LJ axes, GIF loading/restarting, pre-file provenance,
and the Run 27 artifact toggle were also checked in the live browser preview.

No original experiment files were modified.
