'use strict';
(async function(){
try {
const d=window.WELD_DATA, models=window.WELD_MODELS.models, runs=d.runs, byId=new Map(runs.map(r=>[r.run,r])), $=id=>document.getElementById(id);
const config={displayModeBar:false,responsive:true};
const axis={showgrid:false,zeroline:false,showline:true,linecolor:'#333',ticks:'outside',tickcolor:'#333',fixedrange:true};
const base={paper_bgcolor:'white',plot_bgcolor:'white',font:{family:'Arial, sans-serif',size:14,color:'#17191c'},showlegend:false,hovermode:'closest'};
const traces=d.categories.map(cat=>{const rr=runs.filter(r=>r.category===cat);return {type:'scatter',mode:'markers',name:cat,x:rr.map(r=>r.porosity),y:rr.map(r=>r.peak),customdata:rr.map(r=>r.run),marker:{size:10,color:rr[0].color,line:{width:1,color:'white'}},hovertemplate:'Porosity %{x:.2f}%<br>Peak stress %{y:.3f}<extra></extra>'};});
const lo=d.fit.observed_porosity_min,hi=d.fit.observed_porosity_max;
traces.push({type:'scatter',mode:'lines',name:'Linear fit',x:[lo,hi],y:[lo,hi].map(p=>d.fit.intercept+d.fit.slope*p),line:{color:'#17191c',width:1.6},hoverinfo:'skip'});
const annotations=d.categories.map((cat,i)=>({text:cat,x:[2,4.55,9.25,14.45,18][i],y:1.06,xref:'x',yref:'paper',showarrow:false,font:{size:14,color:traces[i].marker.color},yanchor:'bottom'}));
await Plotly.newPlot($('scatter'),traces,{...base,margin:{l:70,r:22,b:58,t:40},xaxis:{...axis,title:'Nominal porosity (%)',range:[0,22]},yaxis:{...axis,title:'Peak stress (LJ unit)',range:[1.6,4.12]},annotations},config);
for(const r of runs){const o=document.createElement('option');o.value=r.run;o.textContent=`Run ${r.run} · ${r.porosity.toFixed(2)}% porosity`;$('run-select').appendChild(o);}
function accessibleDots(){
 const groups=$('scatter').querySelectorAll('.scatterlayer .trace');
 d.categories.forEach((cat,i)=>{const rr=runs.filter(r=>r.category===cat);groups[i]?.querySelectorAll('.point').forEach((el,j)=>{el.setAttribute('aria-label',`View run ${rr[j].run}`);el.setAttribute('role','button');el.setAttribute('tabindex','0');el.style.cursor='pointer';el.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select(rr[j].run);}};});});
}
function setImage(kind,record,caption,run){const im=$(kind+'-image'),link=$(kind+'-link');link.hidden=!record;if(record){im.src=record.src;im.alt=`Run ${run}: ${kind==='before'?'initial':'after'} recorded state, joint detail`;link.href=record.full;}else{im.removeAttribute('src');im.alt='';link.removeAttribute('href');}if(kind==='before')$('before-missing').hidden=!!record;$(kind+'-caption').textContent=caption;}
let current=4,animationSerial=0;
async function renderCurve(r){
 const raw=$('raw-toggle').checked,tt=[];
 if(raw)tt.push({x:r.x,y:r.rawY,mode:'lines',name:'Excluded / original',line:{color:'#a3a8ae',width:1},connectgaps:false,hovertemplate:'Strain %{x:.4f}%<br>Original stress %{y:.4f}<extra></extra>'});
 tt.push({x:r.x,y:r.cleanY,mode:'lines',name:'Analyzed stress',line:{color:r.color,width:1.8},connectgaps:false,hovertemplate:'Strain %{x:.4f}%<br>Stress %{y:.4f}<extra></extra>'});
 if(raw&&r.artifactX.length)tt.push({x:r.artifactX,y:r.artifactY,mode:'lines',name:'Confirmed artifact B',line:{color:'#c57814',width:2.5},hovertemplate:'Artifact B<br>Strain %{x:.4f}%<br>Stress %{y:.4f}<extra></extra>'});
 tt.push({x:[r.peakStrain],y:[r.peak],mode:'markers',name:'Selected peak',marker:{color:'#b52430',size:11,symbol:'diamond',line:{color:'white',width:1}},hovertemplate:'Selected peak<br>Strain %{x:.4f}%<br>Stress %{y:.4f}<extra></extra>'});
 await Plotly.react($('curve'),tt,{...base,margin:{l:65,r:22,b:58,t:40},xaxis:{...axis,title:'Recorded strain (%)',rangemode:'tozero'},yaxis:{...axis,title:'Tensile stress (LJ unit)',rangemode:raw?'normal':'tozero'},annotations:[{xref:'x',yref:'y',x:r.peakStrain,y:r.peak,text:`Peak ${r.peak.toFixed(3)}`,showarrow:true,arrowhead:0,ax:35,ay:-30,font:{size:14,color:'#a41624'},bgcolor:'white'}]},config);
 $('curve').dataset.run=r.run;$('curve').dataset.peak=r.peak;$('curve').dataset.sourceLine=r.peakSourceLine;
}
async function select(id){
 const r=byId.get(Number(id));if(!r)return;current=r.run;$('run-select').value=r.run;$('selected-title').textContent=`Run ${r.run}`;$('selection-panel').dataset.run=r.run;
 $('selected-stats').textContent=`Porosity ${r.porosity.toFixed(2)}% · Peak ${r.peak.toFixed(3)}`;
 $('artifact-note').textContent=r.run===27?'Confirmed artifacts B/C excluded; selected peak A is marked.':'';
 const beforeArt=$('before-title').closest('article'),afterArt=$('after-title').closest('article'),beforeImg=$('before-image');
 if(r.animation){
  // GIF-only run: one wide panel playing the complete recording once (no duplicate "after" panel)
  const playback=r.animation.src+'?play='+(++animationSerial);
  afterArt.hidden=true;beforeArt.style.gridColumn='1 / -1';beforeImg.style.height='420px';
  $('before-title').textContent='Recording · GIF';
  setImage('before',{src:playback,full:playback},'Original GIF of the complete run, playing from the start of the recording.',r.run);
 }else{
  afterArt.hidden=false;beforeArt.style.gridColumn='';beforeImg.style.height='';
  $('before-title').textContent='Initial state';$('after-title').textContent='After state';
  setImage('before',r.before,r.beforeCaption,r.run);setImage('after',r.after,r.afterCaption,r.run);
 }
 await renderCurve(r);
 const widths=d.categories.map(cat=>runs.filter(q=>q.category===cat).map(q=>q.run===r.run?2.5:1));
 for(let i=0;i<5;i++){const colors=runs.filter(q=>q.category===d.categories[i]).map(q=>q.run===r.run?'#151719':'white');await Plotly.restyle($('scatter'),{'marker.line.width':[widths[i]],'marker.line.color':[colors]},[i]);}
 accessibleDots();
}
const selectable=$('scatter');selectable.on('plotly_click',ev=>{const id=ev.points?.[0]?.customdata;if(id!==undefined)select(id);});
async function changeFit(id){const m=models.find(q=>q.id===id);if(!m)return;$('fit-equation').textContent=`${m.equation} · R² = ${m.r_squared.toFixed(3)} · n = 21`;$('fit-validation').textContent=`Leave-one-run-out RMSE: ${m.loocv_rmse.toFixed(3)} (LJ unit)`;await Plotly.restyle($('scatter'),{x:[m.gridX],y:[m.gridY],name:m.name+' fit'},[5]);accessibleDots();}
$('fit-select').addEventListener('change',e=>changeFit(e.target.value));
$('run-select').addEventListener('change',e=>select(e.target.value));$('raw-toggle').addEventListener('change',()=>renderCurve(byId.get(current)));
for(const kind of ['before','after'])$(kind+'-link').addEventListener('click',e=>{e.preventDefault();$('full-image').src=$(kind+'-link').href;$('image-dialog-title').textContent=`Run ${current} · full recorded ${byId.get(current).animation?'animation':kind+' image'}`;$('image-dialog').showModal();});
$('close-image').addEventListener('click',()=>$('image-dialog').close());
await select(current);await changeFit('linear');accessibleDots();document.body.dataset.ready='true';
}catch(e){document.getElementById('load-error').hidden=false;console.error(e);}
})();
