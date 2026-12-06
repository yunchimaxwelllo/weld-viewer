from pathlib import Path
import base64,json,re,copy,sys
omit_run11='--exclude-run11' in sys.argv
p=Path(__file__).resolve().parents[1];data=json.loads((p/'data/explorer_data.json').read_text());models=json.loads((p/('data/model_comparison_without_run11.json' if omit_run11 else 'data/model_comparison.json')).read_text())
if omit_run11:
 data['runs']=[r for r in data['runs'] if r['run']!=11]
 linear=next(m for m in models['models'] if m['id']=='linear')
 data['fit'].update(n=len(data['runs']),slope=linear['coefficients'][0],intercept=linear['coefficients'][1],r_squared=linear['r_squared'])
cache={}
def embed(path):
 if path not in cache:
  f=p/path;mime='image/jpeg' if f.suffix=='.jpg' else 'image/png'
  cache[path]='data:'+mime+';base64,'+base64.b64encode(f.read_bytes()).decode()
 return cache[path]
for r in data['runs']:
 for state in ['before','after']:
  if r[state]:
   r[state]['src']=embed(r[state]['src']);r[state]['full']=embed(r[state]['full'])
def safe_script(text):return re.sub('</script',r'<\/script',text,flags=re.I)
html=(p/'porosity_vs_UTS.html').read_text()
scripts={
 'assets/plotly.min.js':(p/'assets/plotly.min.js').read_text(),
 'assets/explorer-data.js':'window.WELD_DATA = '+json.dumps(data,separators=(',',':'))+';',
 'assets/model-comparison.js':'window.WELD_MODELS = '+json.dumps(models,separators=(',',':'))+';',
 'assets/explorer.js':(p/'assets/explorer.js').read_text()
}
for key,code in scripts.items():
 tag=f'<script src="{key}"></script>';assert tag in html
 html=html.replace(tag,'<script>'+safe_script(code)+'</script>')
html=html.replace('The viewer could not load. Keep this HTML file together with its assets folder.','The viewer could not load. Please open this HTML in Safari, Chrome or Firefox with JavaScript enabled.')
assert 'script src=' not in html
assert all(r.get('animation') is None or r['animation']['src'].endswith('.gif') for r in data['runs'])
if omit_run11:
 html=html.replace('<h1>UTS vs Porosity</h1>','<h1>UTS vs Porosity · without the 9.35% run</h1>')
 html=html.replace('<title>UTS vs Porosity</title>','<title>What-if: exclude 9.35% porosity run</title>')
 html=html.replace('>Seaborn figure</a>','>Full-dataset figure</a>').replace('>Data workbook</a>','>Full data workbook</a>')
target=p/('interactive_without_9_35.html' if omit_run11 else 'interactive_weld_viewer.html');target.write_text(html)
print(f'Interactive HTML: {target}, {target.stat().st_size/1e6:.1f} MB; charts and {len(cache)} screenshot assets embedded. Original GIFs remain alongside in assets/.')
