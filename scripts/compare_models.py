from pathlib import Path
import os,json,csv,sys
os.environ.setdefault('MPLCONFIGDIR','/tmp/weld_data_matplotlib')
import numpy as np
from scipy.optimize import curve_fit
from scipy.stats import spearmanr
p=Path(__file__).resolve().parents[1];d=json.loads((p/'data/explorer_data.json').read_text())
omit_run11='--exclude-run11' in sys.argv
if omit_run11:d['runs']=[r for r in d['runs'] if r['run']!=11]
x=np.array([r['porosity'] for r in d['runs']]);y=np.array([r['peak'] for r in d['runs']]);n=len(x)
models={
 'linear':dict(name='Linear',k=2,fit=lambda xx,yy:np.polyfit(xx,yy,1),predict=lambda xx,c:np.polyval(c,xx),equation=lambda c:f'σ = {c[1]:.4f} − {abs(c[0]):.5f}P'),
 'exponential':dict(name='Exponential',k=2,fit=lambda xx,yy:curve_fit(lambda z,a,b:a*np.exp(-b*z),xx,yy,p0=[3.5,.025],bounds=([0,-1],[np.inf,1]),maxfev=20000)[0],predict=lambda xx,c:c[0]*np.exp(-c[1]*xx),equation=lambda c:f'σ = {c[0]:.4f} exp(−{c[1]:.5f}P)'),
 'power':dict(name='Relative-density power law',k=2,fit=lambda xx,yy:curve_fit(lambda z,a,b:a*(1-z/100)**b,xx,yy,p0=[3.5,2.5],bounds=([0,-30],[np.inf,30]),maxfev=20000)[0],predict=lambda xx,c:c[0]*(1-xx/100)**c[1],equation=lambda c:f'σ = {c[0]:.4f}(1 − P/100)^{c[1]:.4f}'),
 'quadratic':dict(name='Quadratic',k=3,fit=lambda xx,yy:np.polyfit(xx,yy,2),predict=lambda xx,c:np.polyval(c,xx),equation=lambda c:f'σ = {c[2]:.4f} {c[1]:+.5f}P {c[0]:+.6f}P²'),
 'constant':dict(name='Constant baseline',k=1,fit=lambda xx,yy:np.array([yy.mean()]),predict=lambda xx,c:np.full_like(xx,c[0]),equation=lambda c:f'σ = {c[0]:.4f}')
}
grid=np.linspace(float(x.min()),float(x.max()),200);out=[]
for key,m in models.items():
 c=m['fit'](x,y);pred=m['predict'](x,c);sse=np.sum((y-pred)**2);loo=[]
 for i in range(n):
  keep=np.arange(n)!=i;co=m['fit'](x[keep],y[keep]);loo.append(float(m['predict'](x[i:i+1],co)[0]))
 loo=np.array(loo);err=y-loo
 # Variance estimated from residuals is an additional likelihood parameter.
 K=m['k']+1;aic=n*np.log(sse/n)+2*K;aicc=aic+2*K*(K+1)/(n-K-1)
 out.append({'id':key,'name':m['name'],'coefficients':c.tolist(),'parameters':m['k'],'equation':m['equation'](c),'r_squared':float(1-sse/np.sum((y-y.mean())**2)),
  'training_rmse':float(np.sqrt(sse/n)),'loocv_rmse':float(np.sqrt(np.mean(err**2))),'loocv_mae':float(np.mean(abs(err))),'aicc':float(aicc),
  'gridX':grid.tolist(),'gridY':m['predict'](grid,c).tolist(),'loo_predictions':loo.tolist()})
out.sort(key=lambda m:m['loocv_rmse']);best=out[0]['loocv_rmse']
for m in out:m['loocv_rmse_improvement_vs_linear_percent']=100*(1-m['loocv_rmse']/next(v for v in out if v['id']=='linear')['loocv_rmse'])
result={'n':n,'porosity_unit':'percent (P), not fraction','stress_unit':'LJ unit','scenario':'Hypothetical exclusion of Run 11 (9.35%)' if omit_run11 else 'Current selected dataset','method':f'Fit all models by untransformed-stress least squares. Leave-one-run-out cross-validation refits on {n-1} runs and predicts the held-out run, repeated {n} times. AICc counts fitted variance as one parameter.',
 'caveat':'Comparison is conditional on previously selected runs and artifact correction. CV differences are model-selection evidence on this small selected sample, not independent validation or a material law.',
 'runs':[r['run'] for r in d['runs']],'models':out}
stem='model_comparison_without_run11' if omit_run11 else 'model_comparison'
(p/'data'/f'{stem}.json').write_text(json.dumps(result,indent=2))
with (p/'data'/f'{stem}.csv').open('w',newline='') as f:
 keys=['name','parameters','equation','r_squared','training_rmse','loocv_rmse','loocv_mae','aicc','loocv_rmse_improvement_vs_linear_percent'];w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');w.writeheader();w.writerows(out)
jsname='model-comparison-without-run11.js' if omit_run11 else 'model-comparison.js'
(p/'assets'/jsname).write_text('window.WELD_MODELS = '+json.dumps(result,separators=(',',':'))+';\n')
for m in out:print(f"{m['name']}: R2={m['r_squared']:.5f}; CV RMSE={m['loocv_rmse']:.5f}; AICc={m['aicc']:.3f}; {m['equation']}")
