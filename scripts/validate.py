"""Check that published plot data, fits, media and selection agree."""
from pathlib import Path
import csv, hashlib, json, math, zipfile
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parents[1]
data=json.loads((root/'data/explorer_data.json').read_text())
selected=list(csv.DictReader((root/'data/selected_runs.csv').open()))
cfg=json.loads((root/'analysis/update_config.json').read_text())
ids=[r['run'] for r in data['runs']]
assert len(ids)==len(set(ids))==data['fit']['n']==len(selected)
assert ids==[int(r['run']) for r in selected]
assert not set(ids)&set(cfg['excluded_runs']+cfg['invalid_runs']+cfg['no_loading_runs'])
x=[r['porosity'] for r in data['runs']];y=[r['peak'] for r in data['runs']]
mx=sum(x)/len(x);my=sum(y)/len(y)
slope=sum((a-mx)*(b-my) for a,b in zip(x,y))/sum((a-mx)**2 for a in x)
intercept=my-slope*mx
r2=1-sum((b-intercept-slope*a)**2 for a,b in zip(x,y))/sum((b-my)**2 for b in y)
for actual,key in [(slope,'slope'),(intercept,'intercept'),(r2,'r_squared')]:assert math.isclose(actual,data['fit'][key],rel_tol=1e-11,abs_tol=1e-12),key
for r in data['runs']:
 vals=[v for v in r['cleanY'] if v is not None];assert math.isclose(max(vals),r['peak'],abs_tol=1e-8),r['run']
 assert data['yRange'][0]<=r['peak']<=data['yRange'][1]
 if r['animation']:
  p=root/r['animation']['src'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['animation']['sha256']
 else:
  if r['before']:assert 'pre' in r['before']['source_file'].lower() and 'middle' not in r['before']['source_file'].lower()
  for name in ['before','after']:
   if r[name]:
    for key in ['src','full']:assert (root/r[name][key]).is_file()
r27=next(r for r in data['runs'] if r['run']==27)
assert r27['peak']==cfg['run27_expected_peak'] and r27['peakSourceLine']==5638
records=list(csv.DictReader((root/'data/run_audit.csv').open()))
assert len(records)==40
with (root/'data/all_curve_data.csv').open() as f: assert sum(1 for _ in f)-1==sum(int(r['source_rows']) for r in records)
for path in ['interactive_weld_viewer.html','porosity_vs_UTS.html']:
 text=(root/path).read_text();assert 'UTS vs Porosity' in text
assert 'UTS vs Porosity' in (root/'porosity_linear_fit.svg').read_text()
assert all(p.stat().st_size<100*1024*1024 for p in root.rglob('*') if p.is_file() and '.git' not in p.parts)
print(f'PASS: {len(ids)} selected runs, {len(records)} source runs, independent fit, original media hashes, peak markers and artifact correction.')

with zipfile.ZipFile(root/'consolidated_weld_data.xlsx') as z:
 ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
 sheet=ET.fromstring(z.read('xl/worksheets/sheet1.xml'));cells={e.attrib['r']:e.findtext('m:v',namespaces=ns) for e in sheet.findall('.//m:c',ns)}
 assert int(float(cells['B9']))==len(ids),'Workbook selection is stale'
 assert math.isclose(float(cells['B7']),r2,rel_tol=1e-11),'Workbook fit is stale'
print('Workbook selection and cached fit agree with the published data.')
