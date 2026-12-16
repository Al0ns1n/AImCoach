"""Informe del modo Entreno: la sesión, tu evolución y qué corregir. Mismo estilo que el de partidas."""
from __future__ import annotations

import html
import json

from . import report as R
from .entreno import METRICS, compare, diagnose, score

E = lambda s: html.escape(str(s), quote=True)


def _css_and_icons() -> tuple[str, str]:
    t = R.TEMPLATE
    css = t[t.index("<style>"):t.index("</style>") + 8]
    i = t.index('<svg width="0"')
    icons = t[i:t.index("</defs></svg>", i) + 13]
    return css, icons


def render(ses: dict, history: list[dict], out_path: str, name: str):
    css, icons = _css_and_icons()
    cmp_ = compare(ses, history)
    issues, good = diagnose(ses)
    data = dict(
        name=name, ses=ses, cmp=cmp_, issues=issues, good=good, score=score(ses),
        history=[{k: s.get(k) for k in ("id", "date", "map", "kind", "label", "minutes", "kills", "deaths",
                                        *[m[0] for m in METRICS])} for s in history],
        metrics=[dict(key=k, name=n, unit=u, up=up, target=t) for k, n, u, up, t in METRICS],
    )
    doc = (TEMPLATE.replace("{{ASSETS}}", R.inline_assets()).replace("{{CSS}}", css).replace("{{ICONS}}", icons)
           .replace("{{NAME}}", E(name)).replace("{{DATA}}", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(doc)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{NAME}}, entreno en AImCoach</title>
{{ASSETS}}
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 24 24%27%3E%3Cpath d=%27M2 2h15.5L22 6.5V22H2z%27 fill=%27%231FCB6A%27/%3E%3Ccircle cx=%2712%27 cy=%2712%27 r=%275.6%27 fill=%27none%27 stroke=%27%230E0E0E%27 stroke-width=%271.9%27/%3E%3C/svg%3E">
{{CSS}}
<style>
.cmp{display:grid;grid-template-columns:minmax(140px,1.6fr) repeat(4,minmax(64px,1fr));column-gap:16px;overflow-x:auto}
.cmp .h{color:var(--dim);font-size:13px;padding-bottom:10px}.cmp .c{padding:13px 0;border-top:1px solid var(--line)}
.dl{font-weight:600;white-space:nowrap}
.charts{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:36px 40px}
.chart h3{margin:0;font-size:15px;font-weight:600}.chart .cv{display:flex;align-items:baseline;gap:10px;margin:4px 0 8px}
.chart .cv b{font-size:26px}.chart .cv span{font-size:13px;color:var(--mut)}
.chart svg{width:100%;height:auto;display:block;overflow:visible}
.next{border-left:3px solid var(--acc);padding:4px 0 4px 16px;margin:10px 0 0;color:var(--sub)}
.next b{display:block;color:var(--text);font-size:13px;font-weight:600;margin-bottom:2px}
.howto{border:1px solid var(--line2);border-radius:6px;padding:18px 20px;margin-bottom:36px}
.howto h3{margin:0 0 8px;font-size:16px}.howto ol{margin:0;padding-left:20px;color:var(--sub)}.howto li{margin:6px 0}
.howto code{cursor:text}
.sess{display:grid;grid-template-columns:minmax(90px,1fr) minmax(120px,1.4fr) repeat(5,minmax(56px,.8fr));column-gap:14px;overflow-x:auto}
.sess .h{color:var(--dim);font-size:13px;padding-bottom:10px}.sess .c{padding:12px 0;border-top:1px solid var(--line)}
.sess .on{color:var(--acc);font-weight:600}
</style>
</head><body>
{{ICONS}}
<header class="top"><div class="wrap">
  <button class="abtn" data-app="home" hidden><svg class="ico"><use href="#i-back"/></svg>Volver</button>
  <span class="brand"><svg aria-hidden="true" width="26" height="26" viewBox="0 0 24 24"><path d="M2 2h15.5L22 6.5V22H2z" fill="#1FCB6A"/><g stroke="#0E0E0E" stroke-width="1.9" fill="none"><circle cx="12" cy="12" r="5.6"/><path d="M12 4v4.2M12 15.8V20M4 12h4.2M15.8 12H20"/></g><circle cx="12" cy="12" r="1.1" fill="#0E0E0E"/></svg>AImCoach</span>
  <span class="grow"></span>
  <button class="abtn" data-app="folder" hidden><svg class="ico"><use href="#i-folder"/></svg>Carpeta</button>
  <button class="abtn primary" data-app="export" hidden><svg class="ico"><use href="#i-save"/></svg>Guardar copia</button>
</div></header>
<div id="root"></div>
<div class="wrap foot">Datos de tu demo de entreno a 64 ticks por segundo. La nota (0–100) mide lo cerca que estás de cada objetivo; es una escala propia y orientativa. En las demos grabadas con <code>record</code> solo se ve lo que tenías cerca, así que algunos datos (como el tiempo hasta dañar) pueden faltar.</div>
<div id="tip"></div>
<script>
const D={{DATA}};
const ACC='#1FCB6A',BAD='#FF5C5C',WARN='#FFB020';
const fmt=(v,s='',d=0)=>v==null||isNaN(v)?'–':(+v).toFixed(d).replace('.',',')+s;
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const sc=v=>v==null?'var(--mut)':v>=70?ACC:v>=50?WARN:BAD;
const S=D.ses,C=D.cmp,MET=Object.fromEntries(D.metrics.map(m=>[m.key,m]));
const day=iso=>new Date(iso).toLocaleDateString('es-ES',{day:'numeric',month:'short'});
const status=(m,v)=>{const t=m.target?.[S.kind];if(v==null||t==null)return 'var(--text)';return (m.up?v>=t:v<=t)?ACC:(m.up?v>=t*.85:v<=t*1.25)?WARN:BAD};
const dec=m=>m.unit===' ms'?0:m.key==='kpm'?2:0;

function ring(ov){const lv=ov==null?0:Math.max(1,Math.min(10,Math.round(ov/10))),c=sc(ov),L=2*Math.PI*27;
  return `<svg role="img" aria-label="Nota ${lv} de 10" width="64" height="64" viewBox="0 0 64 64"><circle cx="32" cy="32" r="27" fill="none" stroke="#2A2A2A" stroke-width="5"/>
  <circle cx="32" cy="32" r="27" fill="none" stroke="${c}" stroke-width="5" stroke-dasharray="${L*lv/10} ${L}" transform="rotate(-90 32 32)"/>
  <text x="32" y="40" text-anchor="middle" font-family="Barlow,sans-serif" font-size="24" font-weight="700" fill="${c}">${lv}</text></svg>`}

function header(){
  const hs=[['Kills/min',fmt(S.kpm,'',2)],['HS',fmt(S.hs,'%')],['1.ª bala',fmt(S.first,'%')],['Sin frenar',fmt(S.moving,'%')]];
  return `<section class="band"><div class="wrap"><div class="prof"><div class="av">${esc(D.name.slice(0,1).toUpperCase())}</div>
    <div class="who"><h1>Entreno</h1><div>${esc(D.name)}: ${esc(S.label)} en ${esc(S.map)}, ${day(S.date)}, ${fmt(S.minutes)} min</div></div>
    <div class="lvl">${ring(D.score)}<div class="hs"><div class="l">Nota de la sesión</div><div class="v n">${D.score==null?'–':Math.round(D.score)} <span style="font-size:14px;color:var(--mut);font-weight:500">/ 100</span></div></div></div>
    <div class="hstats">${hs.map(([l,x])=>`<div class="hs"><div class="l">${l}</div><div class="v n">${x}</div></div>`).join('')}</div></div>
    <nav class="tabs" aria-label="Secciones"><button data-pane="ses" class="on">Sesión</button><button data-pane="prog">Progreso<span class="c">${D.history.length}</span></button><button data-pane="tec">Técnica${D.issues.length?`<span class="c">${D.issues.length}</span>`:''}</button></nav>
  </div></section>`}

function issueRow(i){return `<details class="irow"><summary><span class="bar" style="background:${{alta:BAD,media:WARN,baja:'#4EA1FF'}[i.level]}"></span>
  <span class="it"><b>${esc(i.title)}</b><span>${esc(i.evidence)}</span></span><span class="big n">${esc(i.stat)}</span><span></span><svg class="ico chev"><use href="#i-chev"/></svg></summary>
  <div class="ibody"><p class="why">${esc(i.why)}</p><div class="cols"><div><h4>Cómo corregirlo</h4><ul class="fix">${i.fix.map(f=>`<li>${esc(f)}</li>`).join('')}</ul></div>
  <div><h4>En tu próxima sesión</h4><p class="next" style="margin-top:0">${esc(i.next)}</p></div></div></div></details>`}

function sesion(){
  const keys=['first','hs','moving','head_ready','overshoot','spray_late','ttd','kpm','acc'];
  const rows=keys.map(k=>{const c=C[k];if(!c||c.value==null)return '';const m=MET[k];
    const d=c.delta,arrow=d==null?'':d>0?'▲':d<0?'▼':'',col=c.better==null?'var(--mut)':c.better?ACC:BAD;
    return `<span class="c">${esc(m.name)}</span><span class="c r n" style="font-weight:700;color:${status(m,c.value)}">${fmt(c.value,m.unit,dec(m))}</span>
      <span class="c r n" style="color:var(--mut)">${fmt(c.prev,m.unit,dec(m))}</span><span class="c r n dl" style="color:${col}">${d==null?'–':arrow+' '+fmt(Math.abs(d),m.unit==='%'?(Math.round(Math.abs(d))===1?' pt':' pts'):m.unit,dec(m))}</span>
      <span class="c r n" style="color:var(--dim)">${c.target==null?'–':(m.up?'≥ ':'≤ ')+fmt(c.target,m.unit)}</span>`}).join('');
  const prev=C._prev;
  const cmpBox=`<section><h2>${prev?'Comparado con tu sesión anterior':'Tus números'}</h2>
    <div class="cap">${prev?`${esc(prev.label)} en ${esc(prev.map)}, ${day(prev.date)}. Verde: mejor; rojo: peor.`:'Es tu primera sesión de este tipo: a partir de la próxima verás si mejoras.'}</div>
    <div class="cmp"><span class="h">Métrica</span><span class="h r">Hoy</span><span class="h r">Anterior</span><span class="h r">Cambio</span><span class="h r">Objetivo</span>${rows}</div></section>`;
  const p=S.place||[];
  const place=S.placement_n>=5?`<section><h2>Mira al aparecer el objetivo</h2><div class="split"><span style="flex:${p[0]||0};background:${ACC}"></span><span style="flex:${p[1]||0};background:${WARN}"></span><span style="flex:${p[2]||0};background:${BAD}"></span></div>
    <div class="trio"><div><b class="n">${fmt(p[0],'%')}</b><span>ya en la cabeza</span></div><div><b class="n">${fmt(p[1],'%')}</b><span>ajuste corto</span></div><div><b class="n">${fmt(p[2],'%')}</b><span>flick largo</span></div></div></section>`:'';
  const sp=Object.entries(S.spray||{}).map(([k,v])=>[+k,v[0],v[1]]).sort((a,b)=>a[0]-b[0]).slice(0,12),smax=Math.max(50,...sp.map(r=>r[1]||0));
  const spray=sp.length>=4?`<section><h2>Acierto en el spray, bala a bala</h2><div class="vbars">${sp.map(r=>`<div><span class="n">${fmt(r[1],'%')}</span><i style="height:${Math.max(2,(r[1]||0)/smax*130)}px;background:${r[0]<=4?'#8A8A8A':BAD}"></i></div>`).join('')}</div>
    <div class="vlab">${sp.map(r=>`<span class="n">${r[0]}</span>`).join('')}</div></section>`:'';
  const h=S.hits||{},hg={Cabeza:h.head||0,Pecho:(h.chest||0)+(h.neck||0),'Estómago':h.stomach||0,Brazos:(h.left_arm||0)+(h.right_arm||0),Piernas:(h.left_leg||0)+(h.right_leg||0)};
  const tot=Object.values(hg).reduce((a,b)=>a+b,0)||1,mx=Math.max(...Object.values(hg),1);
  const kv=[['Tipo',S.label+(S.ffa?' (todos contra todos)':'')],['Mapa',S.map],['Duración',fmt(S.minutes,' min')],['Kills – muertes',`${S.kills} – ${S.deaths}`],['Disparos',S.shots],
    ['Arma principal',S.weapon||'–'],['Tiempo entre kills',S.kill_gap==null?'–':fmt(S.kill_gap,' s',1)],['Del primer disparo a la kill',fmt(S.ttk,' ms')],['Disparos por kill',fmt(S.shots_per_kill,'',1)]];
  const next=D.issues.slice(0,2);
  return `<div class="two"><div class="main stack">
     ${next.length?`<section><h2>Qué trabajar en la próxima sesión</h2>${next.map(i=>`<div class="prow"><span class="bar" style="background:${{alta:BAD,media:WARN,baja:'#4EA1FF'}[i.level]}"></span><span class="it"><b>${esc(i.title)}</b><span>${esc(i.next)}</span></span><span class="big n">${esc(i.stat)}</span><span></span></div>`).join('')}</section>`:''}
     ${cmpBox}${place}${spray}</div>
   <aside class="side stack"><section><h2 style="margin-bottom:6px">La sesión</h2>${kv.map(([l,v])=>`<div class="kv"><span>${l}</span><b class="n" style="font-size:15px">${esc(v)}</b></div>`).join('')}</section>
     <section><h2 style="margin-bottom:8px">Impactos por zona</h2>${Object.entries(hg).map(([l,v],i)=>`<div class="srow" style="grid-template-columns:90px minmax(0,1fr) 48px;padding:6px 0"><span>${l}</span><div class="mbar"><i style="width:${v/mx*100}%;background:${i?'#5A5A5A':ACC}"></i></div><b class="n" style="font-size:15px">${Math.round(v/tot*100)}%</b></div>`).join('')}</section>
     ${D.good.length?`<section class="good"><h2 style="margin-bottom:6px">Lo que haces bien</h2><ul>${D.good.map(g=>`<li><svg class="ico"><use href="#i-check"/></svg>${esc(g)}</li>`).join('')}</ul></section>`:''}</aside></div>`}

let kindF='all';
function chart(m,ss){
  const pts=ss.map((s,i)=>[i,s[m.key],s]).filter(p=>p[1]!=null);if(!pts.length)return '';
  const W=300,H=120,pl=34,pr=8,pt=10,pb=22,t=kindF==='all'?null:m.target?.[kindF];
  const vals=pts.map(p=>p[1]).concat(t!=null?[t]:[]);let lo=Math.min(...vals),hi=Math.max(...vals);
  if(hi-lo<(m.unit==='%'?10:m.unit===' ms'?60:.4)){const c=(hi+lo)/2,h=(m.unit==='%'?5:m.unit===' ms'?30:.2);lo=c-h;hi=c+h}
  const pad=(hi-lo)*.12;lo-=pad;hi+=pad;if(m.unit==='%'){lo=Math.max(0,lo);hi=Math.min(100,hi)}
  const n=Math.max(ss.length-1,1),x=i=>pl+(W-pl-pr)*(ss.length===1?.5:i/n),y=v=>pt+(H-pt-pb)*(1-(v-lo)/(hi-lo||1));
  const last=pts[pts.length-1],first=pts[0],delta=last[1]-first[1],good=m.up?delta>0:delta<0;
  const path=pts.map((p,k)=>(k?'L':'M')+x(p[0]).toFixed(1)+' '+y(p[1]).toFixed(1)).join(' ');
  const ticks=[lo+(hi-lo)*.15,hi-(hi-lo)*.15];
  return `<div class="chart"><h3>${esc(m.name)}</h3><div class="cv"><b class="n" style="color:${status(m,last[1])}">${fmt(last[1],m.unit,dec(m))}</b>
    <span>${pts.length>1?`${Math.abs(delta)<.5&&m.unit!==' ms'?'igual':`${delta>0?'+':'−'}${fmt(Math.abs(delta),m.unit==='%'?' pts':m.unit,dec(m))}`} desde tu primera sesión`:'primera sesión'}</span></div>
    <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(m.name)} por sesión">
      ${ticks.map(v=>`<line x1="${pl}" x2="${W-pr}" y1="${y(v)}" y2="${y(v)}" stroke="#222"/><text x="${pl-6}" y="${y(v)+4}" text-anchor="end" font-size="10" fill="#6E6E6E" font-family="Barlow">${fmt(v,'',m.key==='kpm'?1:0)}</text>`).join('')}
      ${t!=null?`<line x1="${pl}" x2="${W-pr}" y1="${y(t)}" y2="${y(t)}" stroke="#8A8A8A" stroke-dasharray="4 4"/><text x="${W-pr}" y="${y(t)-4}" text-anchor="end" font-size="10" fill="#8A8A8A" font-family="Barlow">objetivo</text>`:''}
      <path d="${path}" fill="none" stroke="${pts.length>1?(good?ACC:'#B5B5B5'):'#B5B5B5'}" stroke-width="2" stroke-linejoin="round"/>
      ${pts.map((p,k)=>`<circle cx="${x(p[0])}" cy="${y(p[1])}" r="${k===pts.length-1?5:3.5}" fill="${k===pts.length-1?status(m,p[1]):'#B5B5B5'}" stroke="#121212" stroke-width="2"><title>${day(p[2].date)}, ${esc(p[2].label)} en ${esc(p[2].map)}: ${fmt(p[1],m.unit,dec(m))}</title></circle>`).join('')}
      <text x="${pl}" y="${H-4}" font-size="10" fill="#6E6E6E" font-family="Barlow">${day(ss[0].date)}</text><text x="${W-pr}" y="${H-4}" text-anchor="end" font-size="10" fill="#6E6E6E" font-family="Barlow">${day(ss[ss.length-1].date)}</text>
    </svg></div>`}
function progreso(){
  const kinds=[...new Set(D.history.map(s=>s.kind))];
  const ss=D.history.filter(s=>kindF==='all'||s.kind===kindF);
  const chips=`<div class="chips">${[['all','Todo']].concat(kinds.map(k=>[k,{aim:'Mapas de aim',bots:'Con bots',dm:'Deathmatch'}[k]])).map(([k,l])=>`<button class="chip${k===kindF?' on':''}" data-k="${k}">${l}</button>`).join('')}</div>`;
  const howto=D.history.length<3?`<div class="howto"><h3>Cómo grabar tu entreno</h3><ol>
    <li>Antes de empezar, abre la consola de CS2 y escribe <code>record entreno</code>. En deathmatch, hazlo cuando ya estés dentro del servidor.</li>
    <li>Entrena normal. Al terminar, escribe <code>stop</code>.</li>
    <li>La demo se guarda en la carpeta <code>game\csgo</code> de CS2 y aparece sola en «Demos recientes». Usa un nombre distinto cada día (<code>record entreno_martes</code>) para no sobrescribirla.</li></ol>
    <p class="cap" style="margin:10px 0 0">Con 3 sesiones o más empezarás a ver tu tendencia.</p></div>`:'';
  const charts=D.metrics.map(m=>chart(m,ss)).join('');
  const rows=[...ss].reverse().map(s=>`<span class="c n ${s.id===S.id?'on':''}">${day(s.date)}</span><span class="c">${esc(s.label)} · ${esc(s.map)}</span><span class="c r n">${fmt(s.minutes,' min')}</span><span class="c r n">${fmt(s.kpm,'',2)}</span><span class="c r n">${fmt(s.hs,'%')}</span><span class="c r n">${fmt(s.first,'%')}</span><span class="c r n">${fmt(s.moving,'%')}</span>`).join('');
  return `${howto}${kinds.length>1?chips:''}<div class="charts">${charts}</div>
    <section style="margin-top:48px"><h2>Tus sesiones</h2><div class="sess"><span class="h">Fecha</span><span class="h">Sesión</span><span class="h r">Duración</span><span class="h r">Kills/min</span><span class="h r">HS</span><span class="h r">1.ª bala</span><span class="h r">Sin frenar</span>${rows}</div></section>`}
function tecnica(){return `<section><h2>Fallos de técnica</h2><div class="cap">Pulsa uno para ver cómo corregirlo y qué hacer en tu próxima sesión.</div>${D.issues.map(issueRow).join('')||'<div class="empty">Sin fallos claros en esta sesión. Sube la dificultad.</div>'}</section>
  ${D.good.length?`<section class="good" style="margin-top:44px"><h2 style="margin-bottom:6px">Lo que haces bien</h2><ul>${D.good.map(g=>`<li><svg class="ico"><use href="#i-check"/></svg>${esc(g)}</li>`).join('')}</ul></section>`:''}`}

function draw(){document.getElementById('root').innerHTML=header()+`<main class="wrap"><div class="pane on" data-pane="ses">${sesion()}</div><div class="pane" data-pane="prog">${progreso()}</div><div class="pane" data-pane="tec">${tecnica()}</div></main>`}
draw();
function setPane(id){document.querySelectorAll('.pane').forEach(p=>p.classList.toggle('on',p.dataset.pane===id));document.querySelectorAll('.tabs button').forEach(b=>b.classList.toggle('on',b.dataset.pane===id))}
document.addEventListener('click',e=>{const t=e.target.closest('.tabs button');if(t){setPane(t.dataset.pane);return}
  const c=e.target.closest('.chip');if(c){kindF=c.dataset.k;document.querySelector('.pane[data-pane="prog"]').innerHTML=progreso()}});
function reportDir(){let p=decodeURIComponent(location.pathname);if(/^\/[A-Za-z]:/.test(p))p=p.slice(1);return p.replace(/[\/][^\/]*$/,'')}
function initApp(){if(window.pywebview&&window.pywebview.api)document.querySelectorAll('[data-app]').forEach(b=>b.hidden=false)}
window.addEventListener('pywebviewready',initApp);initApp();
document.querySelector('.top').addEventListener('click',e=>{const b=e.target.closest('[data-app]');if(!b||!window.pywebview)return;const a=window.pywebview.api;
  if(b.dataset.app==='home')a.home();else if(b.dataset.app==='folder')a.open_folder(reportDir());else a.export_report(reportDir())});
</script></body></html>"""
