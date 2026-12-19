/* Reproductor 2D de jugadas (pizarra táctica). Datos: RP (jugadas) y MAPL (mapas generados). */
(function(){
const TCOL={T:'#e8a33d',CT:'#5aa2f0'}, ME='#ffffff', RED='#ff5a5f';
const CATC_={Aim:'#1FCB6A',Movimiento:'#4EA1FF',Decisiones:'#A78BFA'};
const TXT={
 placement_low:['Fíjate en hacia dónde apunta tu mira (línea blanca) mientras caminas.','Aparece el rival y tu mira está demasiado baja: tienes que subirla antes de disparar.','Lleva la mira siempre a la altura de la cabeza, también al moverte.'],
 placement_side:['Fíjate en hacia dónde apuntas antes de que aparezca el rival.','El rival sale lejos de tu mira: tienes que girar mucho (el ángulo marcado) para llegar.','Pre-apunta al borde por el que va a salir: así el flick es mínimo.'],
 moving:['Mira tu rastro: verde es ir parado o lento, rojo es ir rápido.','Disparas sin haber frenado: a esa velocidad la bala no va donde apuntas.','Counter-strafe: pulsa la tecla contraria para frenar en seco y dispara justo al pararte.'],
 overshoot:['Sigue la línea de tu mira cuando aparece el rival.','Tu mira pasa de largo al rival y tienes que volver antes de disparar.','Flicks más cortos y frenando con la muñeca; mejor quedarte corto que pasarte.'],
 early:['Sigue la línea de tu mira cuando aparece el rival.','Disparas antes de tener la mira encima del rival: la primera bala se pierde.','Llega, para y dispara. El clic va después de que la mira esté quieta.'],
 spray:['Fíjate en cuántas balas disparas (líneas amarillas).','Vacías el cargador y casi ninguna bala impacta.','Ráfagas cortas a distancia y tira hacia abajo desde las primeras balas.'],
 duel_lost:['Fíjate en el duelo entre tú (punto blanco) y el rival marcado en rojo.','Disparas, pero no le haces daño, y él a ti sí.','Revisa este duelo a cámara lenta: ¿estabas parado? ¿dónde estaba tu mira?'],
 wpeek:['Mira cómo te mueves al asomar: las teclas que pulsas salen arriba a la izquierda.','Asomas caminando hacia delante (W): te expones de frente y no puedes frenar rápido.','Asoma de lado (A/D) y frena con la tecla contraria al ver al rival.'],
 repeek:['Mira dónde consigues la kill (marca naranja).','Vuelves a asomar por el mismo sitio y el siguiente rival ya te está esperando.','Tras una kill, cambia de posición o espera a tu equipo antes de volver a asomar.'],
 caught_running:['Mira tu rastro: rojo es ir a toda velocidad.','Te encuentras a un rival mientras corres y no puedes ni disparar.','Cerca de zonas con rivales, camina (Shift) y despeja los ángulos uno a uno.'],
 flank:['El cono blanco es hacia dónde miras.','Te disparan desde un lado o desde la espalda, fuera de donde estabas mirando.','Colócate para que solo puedan llegarte desde un ángulo, o pide que te cubran el otro.'],
 alone:['Fíjate en dónde están tus compañeros (puntos de tu color).','Cuando mueres, no hay ningún compañero a menos de ~25 m (círculo): nadie puede devolver la kill.','Juega a 1–2 segundos de un compañero para que tu muerte no salga gratis.'],
 flashed:['Fíjate en las flashes (destellos blancos).','Te ciegan y te matan mientras no ves.','Date la vuelta o cúbrete al oír una flash; no asomes cegado.'],
 reload:['Fíjate en cuándo recargas.','Empiezas a recargar con el rival cerca y te mata mientras no puedes disparar.','Recarga solo cubierto; si quedan rivales, cambia a pistola.'],
 nades:['Fíjate en cuántas granadas llevas.','Mueres con granadas sin usar que podían haberte dado el duelo.','Antes de un duelo preparado, usa algo: flash para ti, molotov a la esquina o HE.'],
};
const KCAT={placement_low:'Aim',placement_side:'Aim',overshoot:'Aim',early:'Aim',spray:'Aim',duel_lost:'Aim',moving:'Movimiento',wpeek:'Movimiento',repeek:'Movimiento',caught_running:'Movimiento',reload:'Movimiento',flank:'Decisiones',alone:'Decisiones',flashed:'Decisiones',nades:'Decisiones'};
const pnice=p=>String(p).replace(/([a-z])of([A-Z])/g,'$1 of $2').replace(/([a-z])([A-Z])/g,'$1 $2').replace(/([A-Z])([A-Z][a-z])/g,'$1 $2').replace('Bombsite','Sitio ');
const esc_=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const mapCache={};

function mapCanvas(name){
  if(mapCache[name])return mapCache[name].ready?mapCache[name]:null;
  const L=MAPL[name];if(!L)return null;
  const img=new Image();mapCache[name]={c:img,L,ready:false};
  img.onload=()=>{mapCache[name].ready=true};
  img.src='data:image/png;base64,'+L.png;
  return null;
}

let S=null; // estado del reproductor
let VOD=null;const vodData=()=>{if(!VOD){const el=document.getElementById('vod-data');try{VOD=el?JSON.parse(el.textContent):{}}catch(e){VOD={}}}return VOD};
const VPREF={follow:true,stop:true};
// rondas del VOD: posiciones en deltas y muerte como fotograma -> mismo formato que una jugada
function decode(R){if(R._dec)return R;
  R.p.forEach(p=>{let x=0,y=0;p.x=p.x.map(d=>x+=d);p.y=p.y.map(d=>y+=d);const d=p.d;p.al=Array.from({length:R.n},(_,i)=>d<0||i<d?1:0);if(d===0)p.al.fill(0)});
  const me=R.p.find(p=>p.me);R.tl=R.marks.map(m=>({f:m[0],kind:m[1],title:m[2],cat:m[3],rp:m[4],t:'fallo'}));
  R.ev.forEach(e=>{if(e[0]!=='k')return;if(e[2]===R.me&&e[3]!==R.me){const v=R.p.find(p=>p.id===e[3]);R.tl.push({f:e[1],t:'kill',title:`Matas a ${v?v.n:'un rival'}${e[5]?' (HS)':''}`})}
    else if(e[3]===R.me){const a=R.p.find(p=>p.id===e[2]);R.tl.push({f:e[1],t:'death',title:`Te mata ${a&&a.id!==R.me?a.n:'el mapa'}`})}});
  R.tl.sort((a,b)=>a.f-b.f);R.me_=me;R._dec=true;return R}
const mmss=s=>`${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,'0')}`;
function open(id,list,auto){
  let R=RP[id],vod=false;
  if(!R){const V=vodData();R=V[id];if(!R)return;decode(R);vod=true}
  const box=document.getElementById('rp');box.hidden=false;box.classList.toggle('rv',vod);document.body.style.overflow='hidden';
  S={R,id,vod,auto:!!auto,list:list||[id],f:0,playing:true,speed:1,froze:false,frozeUntil:0,passedKey:false,passed:new Set(),mark:null,last:performance.now()};
  setupCamera();sidebar();resize();
  document.getElementById('rp-scrub').max=R.n-1;
  const kpos=R.key/(R.n-1)*100;document.getElementById('rp-keymark').style.left=kpos+'%';
  const mk=document.getElementById('rv-marks');if(mk)mk.innerHTML=vod?R.tl.map(m=>`<i style="left:${m.f/(R.n-1)*100}%;background:${m.t==='kill'?'#fff':m.t==='death'?RED:CATC_[m.cat]||'#888'}" title="${esc_(m.title)}"></i>`).join(''):'';
  toggles();speedBtns();setPlay(true);requestAnimationFrame(loop);
}
function toggles(){[['rv-follow','follow'],['rv-stop','stop']].forEach(([i,k])=>{const b=document.getElementById(i);if(b){b.classList.toggle('on',VPREF[k]);b.setAttribute('aria-pressed',VPREF[k])}})}
function vsidebar(){
  const R=S.R,i=S.list.indexOf(S.id),V=vodData();
  const res=R.res==='W'?'Ganada':R.res==='L'?'Perdida':'';
  const nf=R.tl.filter(m=>m.t==='fallo').length,nk=R.tl.filter(m=>m.t==='kill').length,dead=R.tl.find(m=>m.t==='death');
  const icon=m=>m.t==='kill'?'#fff':m.t==='death'?RED:CATC_[m.cat]||'#888';
  document.getElementById('rp-side').innerHTML=`
   <div class="rp-cat" style="--cc:${R.res==='W'?'#1FCB6A':R.res==='L'?'#ff5a5f':'#888'}">${res||'Ronda'}</div>
   <h3>Ronda ${R.round} · ${R.side}</h3>
   <div class="rp-where">${esc_(R.map.replace(/^(de|cs)_/,'').replace(/^./,c=>c.toUpperCase()))} · ${mmss((R.n-1)/R.fps)} de ronda</div>
   <div class="rv-sum">${nk} kill${nk===1?'':'s'}, ${dead?`mueres en el ${mmss(dead.f/R.fps)}`:'sobrevives'} y ${nf?`${nf} fallo${nf===1?'':'s'} marcado${nf===1?'':'s'}`:'ningún fallo marcado'}.</div>
   <ul class="rv-list">${R.tl.map(m=>`<li><i style="background:${icon(m)}"></i><button data-rv-seek="${m.f}"><span class="tm">${mmss(m.f/R.fps)}</span><b>${esc_(m.title)}</b></button>${m.rp&&RP[m.rp]?`<button class="ex" data-rv-ex="${esc_(m.rp)}">Ver explicado</button>`:''}</li>`).join('')||'<li>Ronda sin incidencias.</li>'}</ul>
   <div class="rv-chips" aria-label="Rondas">${S.list.map(id=>{const r=V[id];return r?`<button class="${r.res}${id===S.id?' on':''}" data-rv-go="${id}" title="Ronda ${r.round}">${r.round}</button>`:''}).join('')}</div>
   <div class="rp-nav"><button data-rp-nav="-1" ${i<=0?'disabled':''}>← Ronda anterior</button><span>${i+1} / ${S.list.length}</span><button data-rp-nav="1" ${i>=S.list.length-1?'disabled':''}>Siguiente →</button></div>`;
}
function close(){document.getElementById('rp').hidden=true;document.body.style.overflow='';S=null}
function sidebar(){
  if(S.vod)return vsidebar();
  const R=S.R,cat=KCAT[R.kind]||'Aim',t=TXT[R.kind]||['','',''];
  const i=S.list.indexOf(S.id);
  document.getElementById('rp-side').innerHTML=`
   <div class="rp-cat" style="--cc:${CATC_[cat]}">${cat}</div>
   <h3>${esc_(R.title)}</h3>
   <div class="rp-where">${esc_(R.map.replace(/^(de|cs)_/,'').replace(/^./,c=>c.toUpperCase()))} · Ronda ${R.round}</div>
   <ol class="rp-steps"><li data-s="0"><b>Mira</b>${t[0]}</li><li data-s="1"><b>El fallo</b>${t[1]}<span class="rp-detail">${esc_(R.detail)}</span></li><li data-s="2"><b>Qué hacer</b>${t[2]}</li></ol>
   <div class="rp-legend"><span><i style="background:#fff"></i>Tú</span><span><i style="background:${TCOL.T}"></i>T</span><span><i style="background:${TCOL.CT}"></i>CT</span><span><i style="background:transparent;border:2px solid ${RED}"></i>Rival clave</span><span><i style="background:#9aa3ad;opacity:.6;border-radius:50%"></i>Smoke</span><span><i style="background:#ff6e28;opacity:.6;border-radius:50%"></i>Molotov</span></div>
   <div class="rp-nav">${S.list.length>1?`<button data-rp-nav="-1" ${i<=0?'disabled':''}>← Anterior</button><span>${i+1} / ${S.list.length}</span><button data-rp-nav="1" ${i>=S.list.length-1?'disabled':''}>Siguiente →</button>`:''}</div>`;
}
function setStep(k){document.querySelectorAll('#rp-side .rp-steps li').forEach(li=>li.classList.toggle('on',+li.dataset.s===k))}

function pos(p,f){const i=Math.floor(f),j=Math.min(i+1,p.x.length-1),u=f-i;return[p.x[i]+(p.x[j]-p.x[i])*u,p.y[i]+(p.y[j]-p.y[i])*u]}
function ang(p,f){const i=Math.floor(f),j=Math.min(i+1,p.a.length-1),u=f-i;let d=((p.a[j]-p.a[i]+540)%360)-180;return p.a[i]+d*u}
function alive(p,f){return p.al[Math.min(Math.round(f),p.al.length-1)]===1}

function setupCamera(){
  if(S.vod){const M=MAPL[S.R.map];
    if(!VPREF.follow&&M){S.cam={cx:M.x0+M.size/2,cy:M.y0+M.size/2,span:M.size*0.92};return}
    const me=S.R.me_,k=Math.round(Math.min(S.f,S.R.n-1));let i=me.al.lastIndexOf(1,k);if(i<0)i=0;
    const tx=me.x[i],ty=me.y[i];
    if(!S.cam||!S.cam.follow)S.cam={cx:tx,cy:ty,span:2300,follow:true};
    else{S.cam.cx+=(tx-S.cam.cx)*0.08;S.cam.cy+=(ty-S.cam.cy)*0.08}
    if(!VPREF.follow&&!M){const xs=S.R.p.flatMap(p=>p.x),ys=S.R.p.flatMap(p=>p.y);S.cam={cx:(Math.min(...xs)+Math.max(...xs))/2,cy:(Math.min(...ys)+Math.max(...ys))/2,span:Math.max(Math.max(...xs)-Math.min(...xs),Math.max(...ys)-Math.min(...ys))+600}}
    return}
  const R=S.R,me=R.p.find(p=>p.me),en=R.p.find(p=>p.id===R.enemy);
  const pts=[];const add=p=>{for(let i=0;i<R.n;i+=2)if(p.al[i])pts.push([p.x[i],p.y[i]])};
  add(me);if(en)add(en);
  const k=Math.round(R.key),[mx,my]=[me.x[k],me.y[k]];
  R.p.forEach(p=>{if(p===me||p===en)return;const d=Math.hypot(p.x[k]-mx,p.y[k]-my);if(d<(R.kind==='alone'?1700:1100)&&p.al[k])pts.push([p.x[k],p.y[k]])});
  if(R.extra&&R.extra.kill_xy)pts.push(R.extra.kill_xy);
  let x0=Math.min(...pts.map(q=>q[0])),x1=Math.max(...pts.map(q=>q[0])),y0=Math.min(...pts.map(q=>q[1])),y1=Math.max(...pts.map(q=>q[1]));
  let span=Math.max(x1-x0,y1-y0)+700;span=Math.max(span,R.kind==='alone'?2600:1500);
  S.cam={cx:(x0+x1)/2,cy:(y0+y1)/2,span};
}
function resize(){if(!S)return;const cv=document.getElementById('rp-cv'),w=cv.parentNode.clientWidth,h=Math.min(w,window.innerHeight*0.72);
  const d=window.devicePixelRatio||1;cv.width=w*d;cv.height=h*d;cv.style.height=h+'px';S.W=w;S.H=h;S.dpr=d}
window.addEventListener('resize',resize);

function loop(now){
  if(!S)return;
  const dt=Math.min(0.1,(now-S.last)/1000);S.last=now;
  const R=S.R;
  if(S.vod){
    if(S.playing){
      if(S.froze){if(now>S.frozeUntil){S.froze=false;S.mark=null}}
      else{const nf=S.f+dt*R.fps*S.speed;
        const m=VPREF.stop&&R.tl.find(m=>m.t==='fallo'&&!S.passed.has(m)&&m.f>S.f-0.01&&m.f<=nf);
        if(m){S.f=m.f;S.passed.add(m);S.froze=true;S.mark=m;S.frozeUntil=now+3200}else S.f=nf;
        if(S.f>=R.n-1){S.f=R.n-1;setPlay(false);
          if(S.auto){const i=S.list.indexOf(S.id),nx=S.list[i+1];if(nx){const cur=S;setTimeout(()=>{if(S===cur)open(nx,cur.list,true)},1400)}}}}
    }
    if(VPREF.follow||!S.cam)setupCamera();
    document.getElementById('rp-scrub').value=S.f;draw();requestAnimationFrame(loop);return}
  if(S.playing){
    if(S.froze){if(now>S.frozeUntil){S.froze=false}}
    else{
      const nf=S.f+dt*R.fps*S.speed;
      if(!S.passedKey&&S.f<R.key&&nf>=R.key){S.f=R.key;S.passedKey=true;S.froze=true;S.frozeUntil=now+2600}
      else S.f=nf;
      if(S.f>=R.n-1){S.f=R.n-1;setPlay(false)}
    }
  }
  document.getElementById('rp-scrub').value=S.f;
  setStep(S.f<R.key-0.5?0:S.f<R.key+10?1:2);
  draw();
  requestAnimationFrame(loop);
}
function setPlay(v){if(!S)return;S.playing=v;if(v&&S.f>=S.R.n-1){S.f=0;S.passedKey=false;if(S.passed)S.passed.clear()}document.getElementById('rp-play').innerHTML=v?'❚❚':'▶'}

function draw(){
  const R=S.R,cv=document.getElementById('rp-cv'),ctx=cv.getContext('2d'),f=S.f;
  ctx.setTransform(S.dpr,0,0,S.dpr,0,0);
  const W=S.W,H=S.H,sc=Math.min(W,H)/S.cam.span;
  const X=x=>W/2+(x-S.cam.cx)*sc,Y=y=>H/2-(y-S.cam.cy)*sc;
  ctx.fillStyle='#1A1A1A';ctx.fillRect(0,0,W,H);
  // rejilla
  ctx.strokeStyle='rgba(255,255,255,.03)';ctx.lineWidth=1;
  for(let g=-20;g<=20;g++){const gx=X(Math.round(S.cam.cx/250)*250+g*250);ctx.beginPath();ctx.moveTo(gx,0);ctx.lineTo(gx,H);ctx.stroke();const gy=Y(Math.round(S.cam.cy/250)*250+g*250);ctx.beginPath();ctx.moveTo(0,gy);ctx.lineTo(W,gy);ctx.stroke()}
  // mapa
  const M=mapCanvas(R.map);
  if(M){ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';ctx.drawImage(M.c,X(M.L.x0),Y(M.L.y0+M.L.size),M.L.size*sc,M.L.size*sc);
    ctx.font='700 12px Barlow,Arial Narrow,sans-serif';ctx.textAlign='center';ctx.lineJoin='round';
    M.L.labels.forEach(l=>{const lx=X(l.x),ly=Y(l.y);if(lx<-80||lx>W+80||ly<-40||ly>H+40)return;
      ctx.save();ctx.textBaseline='middle';ctx.lineJoin='round';
      if(l.k==='A'||l.k==='B'){ctx.fillStyle='rgba(20,20,20,.55)';ctx.beginPath();ctx.arc(lx,ly,22,0,7);ctx.fill();
        ctx.font='700 34px Barlow,Arial Narrow,sans-serif';ctx.fillStyle='#fff';ctx.fillText(l.k,lx,ly+1);ctx.restore();return}
      if(l.k==='CT'||l.k==='T'){ctx.font='700 14px Barlow,Arial Narrow,sans-serif';const t=l.k==='CT'?'BASE CT':'BASE T';
        ctx.lineWidth=3;ctx.strokeStyle='rgba(0,0,0,.45)';ctx.strokeText(t,lx,ly);ctx.fillStyle='#fff';ctx.fillText(t,lx,ly);ctx.restore();return}
      const t=pnice(l.n).toUpperCase();ctx.font='700 13px Barlow,Arial Narrow,sans-serif';
      if('letterSpacing' in ctx)ctx.letterSpacing='0.5px';
      ctx.lineWidth=3;ctx.strokeStyle='rgba(0,0,0,.5)';ctx.strokeText(t,lx,ly);
      ctx.fillStyle=l.s==='t'?'#F2E83A':l.s==='ct'?'#33E4F2':'#F2F2F2';ctx.fillText(t,lx,ly);ctx.restore()})}
  // granadas
  R.nades.forEach(([k,a,b,x,y])=>{if(f<a||f>b)return;const px=X(x),py=Y(y);
    if(k==='smoke'){const r=144*sc;ctx.fillStyle='rgba(225,230,236,.45)';ctx.strokeStyle='rgba(255,255,255,.9)';ctx.lineWidth=2;ctx.beginPath();ctx.arc(px,py,r,0,7);ctx.fill();ctx.stroke()}
    else if(k==='fire'){const r=115*sc;ctx.fillStyle='rgba(255,110,40,.38)';ctx.strokeStyle='rgba(255,140,70,.95)';ctx.lineWidth=2;ctx.beginPath();ctx.arc(px,py,r,0,7);ctx.fill();ctx.stroke()}
    else{const u=(f-a)/(b-a+0.01),r=(40+u*220)*sc;ctx.fillStyle=k==='flash'?`rgba(255,255,255,${.7*(1-u)})`:`rgba(255,140,60,${.7*(1-u)})`;ctx.beginPath();ctx.arc(px,py,r,0,7);ctx.fill()}});
  const me=R.p.find(p=>p.me),en=R.p.find(p=>p.id===R.enemy),key=R.key;
  const near=Math.abs(f-key)<14||(f>=key&&f<key+14);
  // rastro propio
  for(let i=Math.max(1,Math.floor(f)-(S.vod?24:40));i<=Math.floor(f);i++){if(!me.al[i])continue;const s=R.spd[i];
    ctx.strokeStyle=s<80?'rgba(10,172,35,.85)':s<150?'rgba(242,166,0,.85)':'rgba(235,98,99,.9)';ctx.lineWidth=3;
    ctx.beginPath();ctx.moveTo(X(me.x[i-1]),Y(me.y[i-1]));ctx.lineTo(X(me.x[i]),Y(me.y[i]));ctx.stroke()}
  // anotaciones (debajo de los jugadores)
  const k=Math.round(Math.min(f,R.n-1));
  if(!S.vod&&f>=key-0.01&&f<key+16) annotate(ctx,R,me,en,X,Y,sc,key);
  // trazadoras
  R.ev.forEach(e=>{if(e[0]!=='f'||f<e[1]||f>e[1]+3)return;const p=R.p.find(q=>q.id===e[2]);if(!p)return;
    const [sx,sy]=pos(p,e[1]);const a=ang(p,e[1])*Math.PI/180;
    const hit=R.ev.find(h=>h[0]==='h'&&h[2]===e[2]&&Math.abs(h[1]-e[1])<0.6);
    let ex=sx+Math.cos(a)*1100,ey=sy+Math.sin(a)*1100;
    if(hit){const v=R.p.find(q=>q.id===hit[3]);if(v){[ex,ey]=pos(v,hit[1])}}
    const al=1-(f-e[1])/3;ctx.strokeStyle=p.me?`rgba(255,240,170,${al})`:`rgba(255,215,120,${al*.75})`;ctx.lineWidth=p.me?2:1.3;
    ctx.beginPath();ctx.moveTo(X(sx),Y(sy));ctx.lineTo(X(ex),Y(ey));ctx.stroke()});
  // jugadores
  const dead=[];
  R.p.forEach(p=>{const [x,y]=pos(p,f),px=X(x),py=Y(y);
    if(!alive(p,f)){dead.push(p);return}
    const col=p.me?ME:TCOL[p.t],a=ang(p,f)*Math.PI/180,rr=p.me?8:7;
    // cono de visión
    if(p.me||p===en){ctx.fillStyle=p.me?'rgba(255,255,255,.10)':'rgba(255,90,95,.10)';ctx.beginPath();ctx.moveTo(px,py);ctx.arc(px,py,110,-a-0.35,-a+0.35);ctx.closePath();ctx.fill()}
    ctx.strokeStyle=p.me?'rgba(255,255,255,.95)':col;ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(px,py);ctx.lineTo(px+Math.cos(-a)*(rr+14),py+Math.sin(-a)*(rr+14));ctx.stroke();
    // cegado
    const bl=R.ev.find(e=>e[0]==='b'&&e[2]===p.id&&f>=e[1]&&f<=e[1]+e[3]*R.fps);
    if(bl){ctx.fillStyle='rgba(255,255,255,.35)';ctx.beginPath();ctx.arc(px,py,rr+9,0,7);ctx.fill()}
    // daño recibido
    const hh=R.ev.find(e=>e[0]==='h'&&e[3]===p.id&&f>=e[1]&&f<=e[1]+4);
    if(hh){ctx.strokeStyle=`rgba(255,70,70,${1-(f-hh[1])/4})`;ctx.lineWidth=3;ctx.beginPath();ctx.arc(px,py,rr+5+(f-hh[1])*2,0,7);ctx.stroke();
      ctx.fillStyle='#ff8a80';ctx.font='700 12px Barlow,sans-serif';ctx.textAlign='center';ctx.fillText('-'+hh[4],px,py-rr-10-(f-hh[1])*2)}
    ctx.fillStyle=col;ctx.beginPath();ctx.arc(px,py,rr,0,7);ctx.fill();
    ctx.lineWidth=p.me?3:2.5;ctx.strokeStyle=p.me?TCOL[p.t]:'#0b0c0e';ctx.stroke();
    if(p===en){ctx.strokeStyle=RED;ctx.lineWidth=2.5;ctx.beginPath();ctx.arc(px,py,rr+5+(near?Math.sin(performance.now()/150)*2:0),0,7);ctx.stroke()}
    ctx.font=p.me?'700 13px Barlow,sans-serif':'700 12px Barlow,sans-serif';ctx.textAlign='center';ctx.lineJoin='round';
    ctx.lineWidth=4;ctx.strokeStyle='rgba(11,12,14,.9)';ctx.strokeText(p.me?'TÚ':p.n,px,py+rr+15);
    ctx.fillStyle=p.me?'#fff':p===en?'#ff8a80':'#e6eaf0';ctx.fillText(p.me?'TÚ':p.n,px,py+rr+15);
    if(p.me){const rl=R.ev.find(e=>e[0]==='r'&&f>=e[1]&&f<=e[1]+20);if(rl)tag(ctx,px,py-rr-20,'RECARGANDO','#d28e05')}
  });
  dead.forEach(p=>{const i=p.al.lastIndexOf(1,Math.floor(f));if(i<0)return;const px=X(p.x[i]),py=Y(p.y[i]);
    ctx.beginPath();ctx.moveTo(px-7,py-7);ctx.lineTo(px+7,py+7);ctx.moveTo(px+7,py-7);ctx.lineTo(px-7,py+7);
    ctx.strokeStyle='rgba(11,12,14,.9)';ctx.lineWidth=p.me?7:6;ctx.stroke();ctx.strokeStyle=p.me?'#fff':TCOL[p.t];ctx.lineWidth=p.me?3.5:3;ctx.stroke();
    if(p.me){ctx.font='700 13px Barlow,sans-serif';ctx.fillStyle='#fff';ctx.textAlign='center';ctx.fillText('TÚ',px,py+22)}});
  hud(ctx,R,f,k,W,H);
  if(S.vod){const act=R.tl.filter(m=>f>=m.f-0.3&&f<=m.f+10);
    act.forEach((m,j)=>{const mp=R.me_,i=Math.max(0,mp.al.lastIndexOf(1,Math.round(m.f))),px=X(mp.x[i]),py=Y(mp.y[i]);
      const col=m.t==='kill'?'#1FCB6A':m.t==='death'?'#ff8a80':CATC_[m.cat]||'#fff';
      ctx.font='700 13px Barlow,sans-serif';const t=m.title.toUpperCase(),w=ctx.measureText(t).width+14,ly=py-30-j*24;
      ctx.fillStyle='rgba(11,12,14,.92)';ctx.fillRect(px-w/2,ly-13,w,20);ctx.strokeStyle=col;ctx.lineWidth=1.5;ctx.strokeRect(px-w/2,ly-13,w,20);ctx.fillStyle=col;ctx.textAlign='center';ctx.fillText(t,px,ly+2)});
    if(R.end!=null&&f>=R.end){const t=R.res==='W'?'RONDA GANADA':R.res==='L'?'RONDA PERDIDA':'FIN DE LA RONDA';ctx.font='700 18px Barlow,sans-serif';const w=ctx.measureText(t).width+28;
      ctx.fillStyle=R.res==='W'?'rgba(31,203,106,.95)':R.res==='L'?'rgba(255,90,95,.95)':'rgba(80,80,80,.95)';ctx.fillRect(W/2-w/2,H/2-18,w,34);ctx.fillStyle='#111';ctx.textAlign='center';ctx.fillText(t,W/2,H/2+5)}
    if(S.froze&&S.mark){ctx.font='700 13px Barlow,sans-serif';ctx.textAlign='left';const t='❚❚ FALLO: '+S.mark.title.toUpperCase();const w=Math.min(W-20,ctx.measureText(t).width+20);
      ctx.fillStyle=CATC_[S.mark.cat]||'#1FCB6A';ctx.fillRect(W/2-w/2,H-36,w,24);ctx.fillStyle='#111';ctx.fillText(t,W/2-w/2+10,H-19,w-20)}
    return}
  if(S.froze){ctx.fillStyle='rgba(31,203,106,.95)';ctx.font='700 13px Barlow,sans-serif';ctx.textAlign='left';
    const t='❚❚ MOMENTO CLAVE';const w=ctx.measureText(t).width+20;ctx.fillRect(W/2-w/2,H-36,w,24);ctx.fillStyle='#111';ctx.fillText(t,W/2-w/2+10,H-19)}
}
function tag(ctx,x,y,t,col){ctx.font='700 12px Barlow,sans-serif';const w=ctx.measureText(t).width+12;ctx.fillStyle=col;ctx.fillRect(x-w/2,y-12,w,17);ctx.fillStyle='#111';ctx.textAlign='center';ctx.fillText(t,x,y+1)}
function hud(ctx,R,f,k,W,H){
  const secs=R.secs0+f/R.fps;
  ctx.fillStyle='rgba(11,12,14,.82)';ctx.fillRect(10,10,196,74);ctx.strokeStyle='#2a2e33';ctx.strokeRect(10,10,196,74);
  ctx.font='700 14px Barlow,sans-serif';ctx.fillStyle='#eceef0';ctx.textAlign='left';
  ctx.fillText(`RONDA ${R.round} · ${Math.floor(secs/60)}:${String(Math.floor(secs%60)).padStart(2,'0')}`,20,30);
  const s=R.spd[k]||0;ctx.fillStyle=s<80?'#4fd36a':s<150?'#f2a600':'#ff8a80';ctx.font='700 22px Barlow,sans-serif';ctx.fillText(s+' u/s',20,56);
  ctx.font='600 10px Barlow,sans-serif';ctx.fillStyle='#8d949c';ctx.fillText('tu velocidad',20,72);
  const keys=R.keys[k]||'';['W','A','S','D','⇧'].forEach((c,i)=>{const on=keys.includes(c),x=110+i*18,y=46;
    ctx.fillStyle=on?'#1FCB6A':'#1d2024';ctx.fillRect(x,y-14,16,18);ctx.fillStyle=on?'#111':'#5c636b';ctx.font='700 12px Barlow,sans-serif';ctx.textAlign='center';ctx.fillText(c,x+8,y)});
  ctx.textAlign='left';ctx.font='600 10px Barlow,sans-serif';ctx.fillStyle='#8d949c';ctx.fillText('teclas',110,72);
  // killfeed
  const kf=R.ev.filter(e=>e[0]==='k'&&f>=e[1]&&f<=e[1]+R.fps*4).slice(-4);
  kf.forEach((e,i)=>{const a=R.p.find(p=>p.id===e[2]),v=R.p.find(p=>p.id===e[3]);if(!v)return;
    const t=`${a?(a.me?'TÚ':a.n):'?'}  ›  ${v.me?'TÚ':v.n}${e[5]?'  ✱HS':''}`;ctx.font='700 13px Barlow,sans-serif';const w=ctx.measureText(t).width+18;
    const inv=(a&&a.me)||v.me;ctx.fillStyle=inv?'rgba(31,203,106,.25)':'rgba(11,12,14,.8)';ctx.fillRect(W-w-10,10+i*24,w,20);
    ctx.strokeStyle=inv?'#1FCB6A':'#2a2e33';ctx.strokeRect(W-w-10,10+i*24,w,20);ctx.fillStyle='#eceef0';ctx.textAlign='left';ctx.fillText(t,W-w-1,25+i*24)});
}
function annotate(ctx,R,me,en,X,Y,sc,key){
  const [mx,my]=pos(me,key),px=X(mx),py=Y(my),a=ang(me,key)*Math.PI/180;
  ctx.save();
  const kind=R.kind;
  const label=(x,y,t,col)=>{ctx.font='700 14px Barlow,sans-serif';const w=ctx.measureText(t).width+14;ctx.fillStyle='rgba(11,12,14,.9)';ctx.fillRect(x-w/2,y-13,w,20);ctx.strokeStyle=col;ctx.lineWidth=1.5;ctx.strokeRect(x-w/2,y-13,w,20);ctx.fillStyle=col;ctx.textAlign='center';ctx.fillText(t,x,y+2)};
  if(['placement_low','placement_side','overshoot','early','duel_lost','spray'].includes(kind)&&en){
    const [ex,ey]=pos(en,key),ea=Math.atan2(ey-my,ex-mx),d=Math.hypot(ex-mx,ey-my)*sc;
    ctx.setLineDash([6,5]);ctx.strokeStyle='rgba(255,255,255,.9)';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(px,py);ctx.lineTo(px+Math.cos(-a)*d,py+Math.sin(-a)*d);ctx.stroke();
    ctx.setLineDash([]);ctx.strokeStyle=RED;ctx.beginPath();ctx.moveTo(px,py);ctx.lineTo(X(ex),Y(ey));ctx.stroke();
    let diff=((ea-a)*180/Math.PI+540)%360-180;
    ctx.strokeStyle='#f2a600';ctx.lineWidth=2.5;ctx.beginPath();const r=Math.min(70,d*0.5);ctx.arc(px,py,r,-a,-ea,diff>0);ctx.stroke();
    const deg=R.extra&&R.extra.deg!=null&&kind!=='placement_low'?R.extra.deg:Math.abs(diff);
    const mid=-(a+ea)/2;label(px+Math.cos(mid)*(r+26),py+Math.sin(mid)*(r+26),Math.round(deg)+'°','#f2a600');
    if(kind==='placement_low')label(px,py-34,'MIRA BAJA','#338ced');
  }
  if(['moving','caught_running','wpeek'].includes(kind)){
    const s=(R.extra&&R.extra.speed)||R.spd[Math.round(key)]||0;label(px,py-34,kind==='wpeek'?`PEEK CON W · ${s} u/s`:`${s} u/s${R.extra&&R.extra.limit?' (máx. '+R.extra.limit+')':''}`,'#ff8a80');
  }
  if(kind==='alone'){
    ctx.setLineDash([7,6]);ctx.strokeStyle='rgba(152,135,239,.9)';ctx.lineWidth=2;ctx.beginPath();ctx.arc(px,py,1000*sc,0,7);ctx.stroke();ctx.setLineDash([]);
    label(px,py-1000*sc-4,'25 m: NINGÚN COMPAÑERO','#9887ef');
    R.p.filter(p=>p.mate&&alive(p,key-1)).forEach(p=>{const [x,y]=pos(p,key);const d=Math.hypot(x-mx,y-my);
      ctx.strokeStyle='rgba(152,135,239,.55)';ctx.lineWidth=1.5;ctx.setLineDash([3,4]);ctx.beginPath();ctx.moveTo(px,py);ctx.lineTo(X(x),Y(y));ctx.stroke();ctx.setLineDash([]);
      label((px+X(x))/2,(py+Y(y))/2,Math.round(d*0.0254)+' m','#9887ef')});
  }
  if(kind==='flank'&&en){
    ctx.fillStyle='rgba(255,255,255,.16)';ctx.beginPath();ctx.moveTo(px,py);ctx.arc(px,py,170,-a-0.78,-a+0.78);ctx.closePath();ctx.fill();
    const [ex,ey]=pos(en,key);arrow(ctx,X(ex),Y(ey),px,py,RED);label(X(ex),Y(ey)-22,'TE DISPARAN DESDE AQUÍ','#ff8a80');label(px+Math.cos(-a)*120,py+Math.sin(-a)*120,'TÚ MIRABAS AQUÍ','#fff');
  }
  if(kind==='repeek'&&R.extra&&R.extra.kill_xy){
    const [kx,ky]=R.extra.kill_xy;ctx.strokeStyle='#1FCB6A';ctx.lineWidth=2.5;ctx.beginPath();ctx.arc(X(kx),Y(ky),14,0,7);ctx.stroke();
    label(X(kx),Y(ky)-26,'AQUÍ HICISTE LA KILL','#1FCB6A');ctx.setLineDash([5,5]);ctx.beginPath();ctx.moveTo(X(kx),Y(ky));ctx.lineTo(px,py);ctx.stroke();ctx.setLineDash([]);
    label(px,py+34,'MISMO SITIO','#338ced');
  }
  if(kind==='flashed')label(px,py-34,'CEGADO','#fff');
  if(kind==='reload')label(px,py-34,'RECARGANDO','#d28e05');
  if(kind==='nades')label(px,py-34,`${(R.extra&&R.extra.nades)||'?'} GRANADAS SIN USAR`,'#9887ef');
  if((kind==='spray'||kind==='duel_lost')){const shots=R.ev.filter(e=>e[0]==='f'&&e[2]===R.me&&e[1]<=key+16&&e[1]>=key-16).length,hits=R.ev.filter(e=>e[0]==='h'&&e[2]===R.me&&e[1]<=key+16&&e[1]>=key-16).length;
    label(px,py-36,`${shots} BALAS · ${hits} IMPACTOS`,'#ffe08a')}
  ctx.restore();
}
function arrow(ctx,x0,y0,x1,y1,col){const a=Math.atan2(y1-y0,x1-x0),d=Math.hypot(x1-x0,y1-y0)-14;const ex=x0+Math.cos(a)*d,ey=y0+Math.sin(a)*d;
  ctx.strokeStyle=col;ctx.fillStyle=col;ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(x0,y0);ctx.lineTo(ex,ey);ctx.stroke();
  ctx.beginPath();ctx.moveTo(ex+Math.cos(a)*10,ey+Math.sin(a)*10);ctx.lineTo(ex+Math.cos(a+2.5)*10,ey+Math.sin(a+2.5)*10);ctx.lineTo(ex+Math.cos(a-2.5)*10,ey+Math.sin(a-2.5)*10);ctx.fill()}

// controles
document.addEventListener('click',e=>{
  const rv=e.target.closest('[data-rv]');if(rv){e.stopPropagation();open(rv.dataset.rv,(rv.dataset.rvList||rv.dataset.rv).split(','),rv.dataset.rvAuto==='1');return}
  const o=e.target.closest('[data-rp]');if(o){e.stopPropagation();const list=[...new Set([...document.querySelectorAll('.view.on [data-rp]')].map(b=>b.dataset.rp))];open(o.dataset.rp,list.includes(o.dataset.rp)?list:[o.dataset.rp]);return}
  if(!S)return;
  if(e.target.closest('#rp-close')||e.target.id==='rp'){if(S.back){const b=S.back;open(b.id,b.list);return}close();return}
  if(e.target.closest('#rp-play')){setPlay(!S.playing);S.froze=false;return}
  if(e.target.closest('#rp-restart')){S.f=0;S.passedKey=false;S.froze=false;setPlay(true);return}
  if(e.target.closest('#rp-key')){S.f=Math.max(0,S.R.key-24);S.passedKey=false;S.speed=0.5;speedBtns();setPlay(true);return}
  const sp=e.target.closest('[data-rp-speed]');if(sp){S.speed=+sp.dataset.rpSpeed;speedBtns();return}
  const nv=e.target.closest('[data-rp-nav]');if(nv){const i=S.list.indexOf(S.id)+(+nv.dataset.rpNav),id=S.list[i];if(id)open(id,S.list,S.auto);return}
  if(S.vod){
    const sk=e.target.closest('[data-rv-seek]');if(sk){S.f=Math.max(0,+sk.dataset.rvSeek-8);S.froze=false;S.passed=new Set(S.R.tl.filter(m=>m.f<S.f));setPlay(true);return}
    const go=e.target.closest('[data-rv-go]');if(go){open(go.dataset.rvGo,S.list,S.auto);return}
    const ex=e.target.closest('[data-rv-ex]');if(ex){const back={id:S.id,list:S.list};open(ex.dataset.rvEx,[ex.dataset.rvEx]);S.back=back;return}
    if(e.target.closest('#rv-follow')){VPREF.follow=!VPREF.follow;S.cam=null;setupCamera();toggles();return}
    if(e.target.closest('#rv-stop')){VPREF.stop=!VPREF.stop;toggles();return}
  }
});
function speedBtns(){document.querySelectorAll('[data-rp-speed]').forEach(b=>b.classList.toggle('on',+b.dataset.rpSpeed===S.speed))}
document.addEventListener('input',e=>{if(e.target.id==='rp-scrub'&&S){S.f=+e.target.value;S.froze=false;S.passedKey=S.f>=S.R.key;if(S.vod)S.passed=new Set(S.R.tl.filter(m=>m.f<S.f));setPlay(false)}});
document.addEventListener('keydown',e=>{if(!S)return;if(e.key==='Escape'){if(S.back){const b=S.back;open(b.id,b.list)}else close();return}if(e.key===' '){e.preventDefault();setPlay(!S.playing);S.froze=false}
  if(e.key==='ArrowRight'){S.f=Math.min(S.R.n-1,S.f+4);setPlay(false)}if(e.key==='ArrowLeft'){S.f=Math.max(0,S.f-4);setPlay(false)}});
window.openReplay=open;
})();
