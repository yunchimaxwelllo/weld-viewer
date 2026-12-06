"""Rebuild the weld viewer data and Seaborn figure from original EJS recordings."""
from pathlib import Path
import argparse, csv, hashlib, json, os, re, shutil
os.environ.setdefault('MPLCONFIGDIR', '/tmp/weld_data_matplotlib')
import numpy as np
import pandas as pd
from scipy.stats import linregress, spearmanr, t
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--source',type=Path,required=True)
parser.add_argument('--output',type=Path,default=ROOT)
args=parser.parse_args(); source=args.source; out=args.output
for name in ['assets','data']: (out/name).mkdir(parents=True,exist_ok=True)
cfg=json.loads((ROOT/'analysis/update_config.json').read_text())
baseline=json.loads((ROOT/'analysis/baseline_runs.json').read_text())
old={r['run']:r for r in baseline}
folders={int(re.search(r'\d+',p.name)[0]):p for p in source.iterdir() if p.is_dir() and re.search(r'\d+',p.name)}
labels=cfg['category_labels']; colors=['#28659b','#b47a16','#744ca0','#b44f64','#4b7853']
palette=dict(zip(labels,colors)); records=[]; views=[]; manifests=[]; totals={'raw_rows':0,'nonnegative_rows':0,'analysis_rows':0}; ranges=[];preview=[]
def category(p):
 for i,(lo,hi) in enumerate(zip(cfg['category_edges'],cfg['category_edges'][1:])):
  if lo<=p<hi:return labels[i]
 raise ValueError(f'Porosity outside configured categories: {p}')
def write_csv(path,rows):
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def state(run,kind,p):
 if p is None:return None
 with Image.open(p) as im:
  im=im.convert('RGB');full=out/'assets'/f'run{run:02d}-{kind}-full.png';im.save(full)
  arr=np.asarray(im);r,g,b=[arr[:,:,i].astype(float) for i in range(3)];blue=(b>r*1.3)&(b>g*1.2)&(b>60);ys=np.flatnonzero(blue.sum(axis=1)>max(12,arr.shape[1]*.08));box=None
  if len(ys)>=8:
   y0,y1=int(ys.min()),int(ys.max());hh=y1-y0+1;xx=np.flatnonzero(blue[y0:y1+1].any(axis=0));x0,x1=int(xx.min()),int(xx.max());ww=x1-x0+1;cx=(x0+x1)/2;box=[max(0,round(cx-.255*ww)),max(0,round(y0-1.3*hh)),min(im.width,round(cx+.255*ww)),min(im.height,round(y1+.10*hh))];im=im.crop(box)
  im.thumbnail((1150,750));thumb=out/'assets'/f'run{run:02d}-{kind}-joint.jpg';im.save(thumb,quality=94)
 return {'src':str(thumb.relative_to(out)),'full':str(full.relative_to(out)),'source_file':str(p.relative_to(source)),'frame':None,'crop_box_pixels':box}
curve_file=(out/'data/all_curve_data.csv').open('w',newline='');cw=csv.writer(curve_file)
cw.writerow(['run','source_line','recorded_strain','raw_stress_LJ_units','nonnegative_stress_LJ_units','analysis_stress_LJ_units','row_status'])
for run,folder in sorted(folders.items()):
 candidates=list(folder.rglob('*.txt'));assert len(candidates)==1,(run,candidates)
 f=candidates[0];sha=hashlib.sha256(f.read_bytes()).hexdigest();a=np.loadtxt(f,skiprows=2)
 assert a.ndim==2 and a.shape[1]==2 and np.isfinite(a).all(),f
 if run in old:
  row=dict(old[run]);assert sha==row['source_sha256'],f'Original run {run} changed; review before using old corrections'
 else:
  gif=next(folder.glob('*.gif'));m=re.fullmatch(r'(\d+):(\d+)\+(\d+)',gif.stem);assert m,gif.name
  lead,p1,p2=map(int,m.groups())
  if run==40:removed=cfg['run40_counts']['removed'];remaining=cfg['run40_counts']['remaining']
  else:
   assert lead in (p1,p2),gif.name
   removed=lead;remaining=(p1+p2)-lead
  row={'run':run,'removed_atoms':removed,'remaining_atoms':remaining,'reference_atoms':removed+remaining,'nominal_porosity_percent':100*removed/(removed+remaining),'artifact_note':'','artifact_points_omitted_from_loading':0,'porosity_filename_evidence':gif.name,'old_source_changed':False}
 row.update(source_file=str(f.relative_to(source)),source_sha256=sha,source_rows=len(a))
 loading=a[:,0]>1e-9; artifact=np.zeros(len(a),bool)
 if run==27:lo,hi=cfg['run27_omitted_source_lines'];artifact[lo-3:hi-2]=True
 usable=loading&(a[:,1]>=0)&~artifact
 included=run not in cfg['excluded_runs']+cfg['invalid_runs']+cfg['no_loading_runs'] and usable.any()
 row['included']=bool(included)
 row['status']='included' if included else 'invalid: experimenter marked Run 9 invalid' if run in cfg['invalid_runs'] else 'excluded by experimenter' if run in cfg['excluded_runs'] else 'no changing-strain readings'
 if usable.any():
  ii=np.flatnonzero(usable);peakidx=int(ii[np.argmax(a[ii,1])]);peak=float(a[peakidx,1])
  if run in old and included:assert peak==old[run]['peak_stress'],(run,peak,old[run]['peak_stress'])
  row.update(peak_stress=peak,recorded_strain_at_peak=float(a[peakidx,0]),strain_at_peak_percent=float(a[peakidx,0]*100),selected_source_line=peakidx+3)
 else:row.update(peak_stress=None,recorded_strain_at_peak=None,strain_at_peak_percent=None,selected_source_line=None)
 if run==27:assert row['peak_stress']==cfg['run27_expected_peak']
 pos=np.flatnonzero(loading&(a[:,1]>=0))
 row['uncorrected_changing_strain_peak']=float(a[pos,1].max()) if len(pos) else None
 row['whole_file_peak']=float(a[:,1].max());row['porosity_category']=category(row['nominal_porosity_percent']);row['analysis_group']=labels.index(row['porosity_category'])
 start=totals['raw_rows']+2
 for j,(strain,stress) in enumerate(a):
  nonneg=float(stress) if stress>=0 else None;analysis=float(stress) if included and usable[j] else None
  reason='artifact B' if artifact[j] else 'negative stress' if stress<0 else row['status'] if not included else 'zero strain retained' if not loading[j] else 'usable tensile sample'
  record=[run,j+3,float(strain),float(stress),nonneg,analysis,reason];cw.writerow(record)
  if len(preview)<10:preview.append(record)
  totals['raw_rows']+=1;totals['nonnegative_rows']+=int(nonneg is not None);totals['analysis_rows']+=int(analysis is not None)
 row['curve_sheet_first_row']=start;row['curve_sheet_last_row']=totals['raw_rows']+1
 ranges.append({'run':run,'sheet_first_row':start,'sheet_last_row':totals['raw_rows']+1,'source_rows':len(a)})
 records.append(row)
 if not included:continue
 gifs=list(folder.glob('*.gif'));animation=None;before=after=None
 if gifs:
  g=gifs[0];target=out/'assets'/f'run{run:02d}-recording.gif';shutil.copy2(g,target)
  with Image.open(g) as im:frames=im.n_frames
  animation={'src':str(target.relative_to(out)),'source_file':str(g.relative_to(source)),'frames':frames,'sha256':hashlib.sha256(g.read_bytes()).hexdigest()}
  beforecap='Original GIF recording';aftercap=''
 else:
  images=[p for p in folder.iterdir() if p.suffix.lower() in ['.png','.jpg','.jpeg']]
  pre=next((p for p in images if 'pre' in p.stem.lower() and 'middle' not in p.stem.lower()),None)
  post=next((p for p in images if 'post' in p.stem.lower()),None)
  if run==6:post=folder/'break.png'
  if run==7:post=next(folder.glob('Screenshot*.png'))
  before=state(run,'before',pre);after=state(run,'after',post);assert after is not None,run
  beforecap='Pre-pull source: '+pre.name if pre else 'Initial image was not supplied for this run';aftercap='Post-pull screenshot'
 ii=np.flatnonzero(loading);stress=a[ii,1];mask=artifact[ii];clean=np.where((stress>=0)&~mask,stress,np.nan)
 def values(z):return [None if not np.isfinite(q) else round(float(q),9) for q in z]
 views.append({'run':run,'porosity':row['nominal_porosity_percent'],'peak':row['peak_stress'],'category':row['porosity_category'],'color':palette[row['porosity_category']],'peakStrain':row['strain_at_peak_percent'],'peakSourceLine':row['selected_source_line'],'before':before,'after':after,'animation':animation,'beforeCaption':beforecap,'afterCaption':aftercap,'x':values(a[ii,0]*100),'cleanY':values(clean),'rawY':values(stress),'artifactX':values(a[ii[mask],0]*100),'artifactY':values(stress[mask]),'artifactNote':row['artifact_note'],'source':row['source_file']})
 manifests.append({'run':run,'before':before,'after':after,'animation':animation})
curve_file.close()
x=np.array([r['porosity'] for r in views]);y=np.array([r['peak'] for r in views]);lr=linregress(x,y);rank=spearmanr(x,y);n=len(x);q=t.ppf(.975,n-2)
stats={'n':n,'slope':float(lr.slope),'intercept':float(lr.intercept),'r_squared':float(lr.rvalue**2),'pearson_r':float(lr.rvalue),'ols_p_value':float(lr.pvalue),'spearman_rho':float(rank.statistic),'spearman_p_value':float(rank.pvalue),'slope_standard_error':float(lr.stderr),'slope_ci95_low':float(lr.slope-q*lr.stderr),'slope_ci95_high':float(lr.slope+q*lr.stderr),'residual_rmse':float(np.sqrt(np.mean((y-lr.intercept-lr.slope*x)**2))),'observed_porosity_min':float(x.min()),'observed_porosity_max':float(x.max()),'stress_change_per_10_percentage_points':float(lr.slope*10),'equation':'peak_stress = intercept + slope * porosity_percent','interpretation_scope':f'Descriptive fit conditional on selected {n} runs and confirmed Run 27 artifact correction.'}
assert np.allclose(np.polyfit(x,y,1),[lr.slope,lr.intercept])
data={'fit':stats,'runs':views,'categories':labels,'categoryPositions':[1.5,5.5,10,14,18],'xRange':[0,max(22,float(x.max())+1)],'yRange':[max(0,float(y.min())-.35),float(y.max())+.4],'exclusions':{'invalid':cfg['invalid_runs'],'requested':cfg['excluded_runs'],'noChangingStrain':cfg['no_loading_runs']},'method':'Maximum nonnegative stress in recorded-strain >1e-9 interval; confirmed Run 27 artifact B omitted; corrected A retained.'}
for name,obj in [('fit_statistics.json',stats),('explorer_data.json',data),('media_manifest.json',manifests),('workbook_data.json',{'fit':stats,'runs':records,'selected_ids':[r['run'] for r in views],'totals':totals,'curve_ranges':ranges,'curve_preview_rows':preview})]: (out/'data'/name).write_text(json.dumps(obj,separators=(',',':'),allow_nan=False))
(out/'assets/explorer-data.js').write_text('window.WELD_DATA = '+json.dumps(data,separators=(',',':'),allow_nan=False)+';\n')
# Keep a consistent set of summary columns across old and new records.
keys=list(dict.fromkeys(k for r in records for k in r));records=[{k:r.get(k) for k in keys} for r in records]
write_csv(out/'data/run_audit.csv',records);write_csv(out/'data/selected_runs.csv',[r for r in records if r['included']]);write_csv(out/'data/curve_sheet_ranges.csv',ranges);write_csv(out/'data/fit_statistics.csv',[stats])
sns.set_theme(style='white',context='notebook',rc={'axes.grid':False,'axes.labelcolor':'black','text.color':'black','xtick.color':'black','ytick.color':'black'})
fig,ax=plt.subplots(figsize=(10.5,6.6));fig.subplots_adjust(left=.12,right=.97,top=.82,bottom=.13)
frame=pd.DataFrame({'porosity':x,'peak':y,'category':[r['category'] for r in views]})
sns.scatterplot(data=frame,x='porosity',y='peak',hue='category',hue_order=labels,palette=palette,legend=False,s=65,edgecolor='white',linewidth=.6,ax=ax,zorder=3)
sns.regplot(x=x,y=y,scatter=False,ci=None,color='black',line_kws={'linewidth':1.5},truncate=True,ax=ax)
for label,cx in zip(labels,data['categoryPositions']):ax.text(cx,1.035,label,transform=ax.get_xaxis_transform(),ha='center',va='bottom',fontsize=12,color=palette[label])
sign='−' if lr.slope<0 else '+'
ax.text(.98,.96,f'$\\sigma = {lr.intercept:.3f} {sign} {abs(lr.slope):.4f}P$\n$R^2 = {lr.rvalue**2:.3f}$',transform=ax.transAxes,ha='right',va='top',fontsize=14)
ax.set(xlim=data['xRange'],ylim=data['yRange'],xlabel='Nominal porosity (%)',ylabel='UTS (LJ unit)');ax.tick_params(labelsize=12);sns.despine(ax=ax)
fig.suptitle('UTS vs Porosity',x=.12,ha='left',fontsize=20,y=.96)
plt.rcParams.update({'pdf.fonttype':42,'svg.fonttype':'none'})
for ext in ['png','pdf','svg']:fig.savefig(out/f'porosity_linear_fit.{ext}',dpi=250,bbox_inches='tight',facecolor='white')
plt.close(fig)
print(json.dumps({'runs':len(records),'included':n,'new_runs':list(range(28,max(folders)+1)),'raw_rows':totals['raw_rows'],'fit':stats},indent=2))
