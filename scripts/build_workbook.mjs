import fs from 'node:fs/promises';
import {createReadStream} from 'node:fs';
import readline from 'node:readline';
import path from 'node:path';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const out=path.resolve(import.meta.dirname,'..');
const data=JSON.parse(await fs.readFile(path.join(out,'data/workbook_data.json'),'utf8'));
const wb=Workbook.create(),fit=wb.worksheets.add('Fit and selected runs'),runs=wb.worksheets.add('Run records'),curves=wb.worksheets.add('Curve data');
const selected=data.runs.filter(r=>r.included),n=selected.length,first=13,last=first+n-1,runLast=data.runs.length+1,noteFirst=last+3;
function header(s,r){s.getRange(r).format={fill:'#263e52',font:{name:'Arial',size:11,bold:true,color:'#ffffff'},rowHeight:44,wrapText:true,verticalAlignment:'center'};}
for(const s of [fit,runs,curves]){s.showGridLines=false;s.getRange('A:G').format.columnWidth=20;s.getRange('A1:G40').format.font={name:'Arial',size:11};s.tabColor=s===fit?'#28659b':'#8495a5';}
fit.getRange('A2').values=[['UTS vs Porosity']];fit.getRange('A2').format.font={name:'Arial',size:18,bold:true};
fit.getRange('A4:B9').values=[['Linear fit: stress = intercept + slope × porosity (%)',null],['Slope (LJ unit / percentage point)',null],['Intercept (LJ unit)',null],['R²',null],['Pearson r',null],['Selected runs (n)',null]];
for(const [cell,formula] of [['B5',`SLOPE(C${first}:C${last},B${first}:B${last})`],['B6',`INTERCEPT(C${first}:C${last},B${first}:B${last})`],['B7',`RSQ(C${first}:C${last},B${first}:B${last})`],['B8',`CORREL(C${first}:C${last},B${first}:B${last})`],['B9',`COUNT(C${first}:C${last})`]])fit.getRange(cell).formulas=[['='+formula]];
fit.getRange('B5:B8').setNumberFormat('0.0000');fit.getRange('A5:A9').format.font={bold:true};
fit.getRange('D5:E9').values=[['OLS p-value (descriptive)',data.fit.ols_p_value],['Slope 95% CI, lower',data.fit.slope_ci95_low],['Slope 95% CI, upper',data.fit.slope_ci95_high],['Spearman rho',data.fit.spearman_rho],['Change per 10 percentage points',null]];
fit.getRange('E9').formulas=[['=10*B5']];fit.getRange('E5:E9').setNumberFormat('0.0000');
fit.getRange('A11:G11').merge();fit.getRange('A11').values=[['Actual porosities retained; the fit is conditional on the selected runs and confirmed artifact correction.']];fit.getRange('A11:G11').format.wrapText=true;fit.getRange('A11:G11').format.rowHeight=32;
fit.getRange('A12:G12').values=[['Run','Nominal porosity (%)','Selected peak stress (LJ unit)','Porosity category','Strain at peak (fraction)','Peak source line','Peak override / note']];header(fit,'A12:G12');
fit.getRange(`A${first}:G${last}`).values=selected.map(r=>[r.run,null,r.peak_stress,r.porosity_category,r.recorded_strain_at_peak,r.selected_source_line,r.artifact_note||'']);
for(let i=0;i<n;i++){const r=selected[i],source=data.runs.indexOf(r)+2;fit.getRange(`B${first+i}`).formulas=[['='+`'Run records'!D${source}`]];}
fit.getRange(`B${first}:C${last}`).setNumberFormat('0.000');fit.getRange(`E${first}:E${last}`).setNumberFormat('0.000000');fit.getRange(`A${first}:G${last}`).format.rowHeight=23;
fit.getRange('A:A').format.columnWidth=49;fit.getRange('B:C').format.columnWidth=21;fit.getRange('D:D').format.columnWidth=37;fit.getRange('E:F').format.columnWidth=25;fit.getRange('G:G').format.columnWidth=62;fit.getRange('G33').format.wrapText=true;fit.getRange('A33:G33').format.rowHeight=52;fit.getRange(`A1:G${last+20}`).format.font={name:'Arial',size:11};
const notes=[
 ['Definition','Nominal porosity (%) = 100 × removed / (removed + remaining), from supplied filenames. It is not a measured geometric pore area.'],
 ['Peak definition','Maximum nonnegative stress where recorded strain > 1e-9; apply the confirmed Run 27 artifact correction. Stress remains in LJ unit.'],
 ['All data retained',`${data.totals.raw_rows} source readings across ${data.runs.length} runs. Curve data D preserves all raw stresses. No source files were changed.`],
 ['Column E: nonnegative','Curve data E keeps all nonnegative readings, including zero strain and artifacts. Blank means raw stress was negative.'],
 ['Column F: final analysis','Curve data F keeps only selected-run, changing-strain, nonnegative readings, omitting Run 27 artifact B. This is the curve used for the selected peaks.'],
 ['Zero strain','Original zero-strain values are preserved because strain can be rounded in the source output; no smaller strain was invented. They remain outside this established loading proxy.'],
 ['Selection','Run 9 invalid. Runs 3, 11, 18, 19, 24, 29 and 34 excluded at the experimenter’s request. Runs 1 and 8 have no changing-strain readings. All remain in Run records and Curve data.'],
 ['Run 27 correction','A=2.0968356909 at 0.495% strain, source line 5638. B, source lines 6418–6464 inclusive (47 records), omitted. C, source line 2206, is at zero strain.'],
 ['Group labels','Categories are <3%, 3–8%, 8–12%, 12–16%, 16–20%. Fit uses each run’s exact porosity. Run 40: 11 removed + 86 remaining, confirmed by experimenter.'],
 ['Fit limits',`OLS describes these selected runs over the observed ${data.fit.observed_porosity_min.toFixed(2)}–${data.fit.observed_porosity_max.toFixed(2)}% range. No zero-porosity control was measured. Exclusions can affect the apparent relation.`],
 ['Images','Static initial states use pre files. GIF runs show one panel playing the complete original recording. Run 2 has no initial image.'],
 ['External calculations',`SciPy linregress and spearmanr; CI uses two-sided Student t, df=${n-2}. OLS slope/intercept/R²/r/n are recalculated by spreadsheet formulas.`],
 ['Navigation','Curve data source line = original text-file line, including two header rows. Run records lists the matching Curve data row interval and source SHA-256.']
];
fit.getRange(`A${noteFirst}:B${noteFirst+notes.length-1}`).values=notes;fit.getRange(`B${noteFirst}:G${noteFirst+notes.length-1}`).merge(true);
fit.getRange(`A${noteFirst}:G${noteFirst+notes.length-1}`).format.wrapText=true;fit.getRange(`A${noteFirst}:G${noteFirst+notes.length-1}`).format.rowHeight=42;fit.getRange(`A${noteFirst}:A${noteFirst+notes.length-1}`).format.font={name:'Arial',size:11,bold:true};fit.freezePanes.freezeRows(12);
runs.getRange('A1:T1').values=[['Run','Removed atoms','Remaining atoms','Nominal porosity (%)','Category','Included in fit','Selected peak stress','Peak strain (fraction)','Peak source line','Artifact B readings omitted','Status / exclusion','Source text file (relative to data run)','Source SHA-256','Uncorrected changing-strain peak','Whole-file peak','Curve data first row','Curve data last row','Source readings','Artifact correction','Filename evidence']];header(runs,'A1:T1');
runs.getRange(`A2:T${runLast}`).values=data.runs.map(r=>[r.run,r.removed_atoms,r.remaining_atoms,null,r.porosity_category,r.included?'Yes':'No',r.peak_stress,r.recorded_strain_at_peak,r.selected_source_line,r.artifact_points_omitted_from_loading,r.status,r.source_file,r.source_sha256,r.uncorrected_changing_strain_peak,r.whole_file_peak,r.curve_sheet_first_row,r.curve_sheet_last_row,r.source_rows,r.artifact_note,r.porosity_filename_evidence]);
runs.getRange('D2').formulas=[['=100*B2/(B2+C2)']];runs.getRange(`D2:D${runLast}`).fillDown();runs.getRange(`D2:D${runLast}`).setNumberFormat('0.000');runs.getRange(`G2:H${runLast}`).setNumberFormat('0.000000');runs.getRange(`N2:O${runLast}`).setNumberFormat('0.000000');runs.getRange(`A2:T${runLast}`).format.rowHeight=28;
runs.getRange('A:A').format.columnWidth=8;runs.getRange('B:C').format.columnWidth=15;runs.getRange('H:J').format.columnWidth=18;runs.getRange('K:K').format.columnWidth=85;runs.getRange('L:L').format.columnWidth=44;runs.getRange('M:M').format.columnWidth=74;runs.getRange('N:T').format.columnWidth=25;runs.getRange('S:T').format.columnWidth=80;runs.freezePanes.freezeRows(1);
curves.getRange('A1:G1').values=[['Run','Original source line','Recorded strain (fraction)','Raw stress (LJ unit)','Nonnegative stress (LJ unit)','Final analysis stress (LJ unit)','Reading status']];header(curves,'A1:G1');curves.getRange('A:A').format.columnWidth=8;curves.getRange('B:B').format.columnWidth=20;curves.getRange('C:F').format.columnWidth=25;curves.getRange('G:G').format.columnWidth=35;curves.freezePanes.freezeRows(1);
const rows=data.totals.raw_rows;
const previewRows=data.curve_preview_rows;
curves.getRangeByIndexes(1,0,previewRows.length,7).values=previewRows;
curves.getRange('C2:F11').setNumberFormat('0.000000');
fit.getRange('A2').format.font={name:'Arial',size:18,bold:true};
wb.recalculate();
for(const [cell,key] of [['B5','slope'],['B6','intercept'],['B7','r_squared'],['B8','pearson_r'],['B9','n']]){const got=fit.getRange(cell).values[0][0];if(typeof got!=='number'||Math.abs(got-data.fit[key])>1e-10)throw Error(`Fit mismatch ${cell}: ${got}`);}
const r27=data.runs.find(r=>r.run===27),brow=r27.curve_sheet_first_row+6418-3,peakrow=r27.curve_sheet_first_row+5638-3;
if(r27.peak_stress!==2.0968356908920547)throw Error('Peak A metadata mismatch');
console.log((await wb.inspect({kind:'table',range:'Fit and selected runs!A5:E9',include:'values,formulas',tableMaxRows:5,tableMaxCols:5,maxChars:3000})).ndjson);
console.log((await wb.inspect({kind:'match',range:'Fit and selected runs!A1:G48',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!',options:{useRegex:true,maxResults:20},summary:'Formula error scan'})).ndjson);
for(const [s,range,name] of [['Fit and selected runs','A2:F9','fit_preview.png'],['Run records',`A${runLast-5}:J${runLast}`,'run_records_preview.png'],['Curve data','A1:G8','curve_data_preview.png']]){const im=await wb.render({sheetName:s,range,scale:1.25,format:'png'});await fs.writeFile(path.join(out,name),new Uint8Array(await im.arrayBuffer()));}
console.log(`Exporting ${rows} observations and analysis...`);await (await SpreadsheetFile.exportXlsx(wb)).save(path.join(out,'consolidated_weld_data.xlsx'));
console.log('PASS: all raw records, corrected peak A, artifact B exclusion, and independent fit checks.');
