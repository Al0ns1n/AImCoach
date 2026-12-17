/* AImCoach: guía visual de ejercicios (animaciones Bien / Mal). Uso: AimGuia.para(nombre) -> [ids]; AimGuia.abrir(ids, titulo) */
(function(){
const EX={
 strafe:{t:'Counter-strafe',P:2.6,k:.55,s:['Muévete con A o D.','Suelta la tecla y toca un instante la contraria.','Dispara justo cuando la velocidad llega a 0, no antes.'],m:'Mal: disparas con la tecla aún pulsada y la bala sale desviada.'},
 first:{t:'Primera bala a la cabeza',P:2.8,k:.5,s:['Lleva la mira ya a la altura de la cabeza.','Frena el ratón justo encima de la cabeza.','Un solo clic. Si fallas, recoloca y vuelve a empezar.'],m:'Mal: disparas mientras la mira aún se mueve y haces spray: las balas van al cuerpo y luego suben.'},
 over:{t:'Flick sin pasarte',P:2.4,k:.52,s:['Mueve rápido al principio y frena al llegar.','Para encima del objetivo, no detrás.','Haz clic solo con la mira quieta.'],m:'Mal: te pasas y tienes que volver: pierdes unos 200 ms.'},
 track:{t:'Tracking suave',P:3,k:.4,s:['Pega la mira al objetivo y síguelo con el brazo suelto.','Anticipa los cambios de dirección.','Si te despegas, vuelve con calma, sin tirones.'],m:'Mal: vas a tirones: te quedas atrás y luego te pasas.'},
 spray:{t:'Control del spray',P:3.4,k:.55,s:['Las primeras balas suben: tira del ratón hacia abajo.','Después corrige a un lado y al otro siguiendo el patrón.','Repite hasta que los impactos queden juntos.'],m:'Mal: sin bajar el ratón, las balas suben en forma de 7 por encima de la cabeza.'},
 burst:{t:'Ráfagas a media distancia',P:3,k:.85,s:['Dispara 2 o 3 balas.','Suelta un momento para que la mira vuelva a su sitio.','Repite. Nunca vacíes el cargador a media distancia.'],m:'Mal: un spray entero desde lejos: casi todas las balas pasan por encima.'},
 prefire:{t:'Prefire de esquinas',P:4.2,k:.62,s:['Antes de girar una esquina, apunta al sitio donde suele haber alguien.','Ve limpiando los sitios uno a uno.','Si no hay nadie, pasa al siguiente con la mira ya colocada.'],m:'Mal: vas mirando al frente o al suelo y el rival de la esquina te pilla.'},
 peek:{t:'Asomar, disparar y volver',P:3.4,k:.42,s:['Asoma con A o D (nunca con W) con la mira ya en el ángulo.','Frena y dispara.','Vuelve a cubierto aciertes o falles.'],m:'Mal: te quedas fuera después de disparar y te matan.'},
 awp:{t:'AWP: asomar y volver',P:3.4,k:.42,s:['Sal con la mira ya puesta en el ángulo.','Un solo tiro.','Vuelve a cubierto, aciertes o falles.'],m:'Mal: te quedas fuera después de disparar y te matan.'},
 hold:{t:'Aguantar un ángulo',P:3.2,k:.47,s:['Coloca la mira donde va a aparecer el rival, pegada al borde.','A la altura de la cabeza, sin moverte.','Cuando aparece solo haces clic: no tienes que girar.'],m:'Mal: la mira está en otro sitio, tienes que girar hacia él y te mata primero.'},
 trade:{t:'Jugar cerca para el trade',P:3.6,k:.6,s:['Juega a 1 o 2 segundos de un compañero.','Si él asoma y muere, asomas tú justo después.','No vayas solo a la primera pelea.'],m:'Mal: tu compañero está lejos y nadie puede vengarte.'}
};
const ORDER=['strafe','first','over','track','spray','burst','prefire','peek','awp','hold','trade'];
const RULES=[[/tracking/,['track']],[/spray/,['spray']],[/ráfaga|rafaga|larga distancia/,['burst']],[/prefire/,['prefire']],[/peek|asoma|slicing/,['peek']],
 [/awp|pistola/,['awp']],[/strafe|adad|frenando|sin saltar/,['strafe']],[/flick|precisi|micro|confirmar|reacci/,['over']],
 [/deathmatch con un objetivo/,['strafe','first','burst']],[/one tap|tap tras|paseo|calentamiento/,['first']]];
function para(n){n=String(n||'').toLowerCase();for(const [re,ids] of RULES)if(re.test(n))return ids;return []}

const C={g:'#1FCB6A',r:'#FF5C5C',t:'#EDEDED',m:'#8A8A8A',y:'#E8B04B',ct:'#4EA1FF',wall:'#2e2e2e',floor:'#1c1c1c',bg:'#151515',tg:'#4FD1FF'};
const cl=(v,a,b)=>Math.max(a,Math.min(b,v)),sg=(t,a,b)=>cl((t-a)/(b-a),0,1),lp=(a,b,u)=>a+(b-a)*u,eo=u=>1-(1-u)**3,eo5=u=>1-(1-u)**5;
function txt(c,s,x,y,col,sz,al,w){c.fillStyle=col;c.font=`${w||600} ${sz||12}px Barlow,sans-serif`;c.textAlign=al||'left';c.fillText(s,x,y)}
function cap(c,s,ok){c.font='600 13px Barlow,sans-serif';const w=c.measureText(s).width;c.fillStyle='rgba(0,0,0,.6)';c.fillRect(8,8,w+16,22);txt(c,s,16,24,ok?C.g:C.r,13)}
function xh(c,x,y,col){c.strokeStyle=col||C.g;c.lineWidth=2;c.beginPath();c.moveTo(x-9,y);c.lineTo(x-3,y);c.moveTo(x+3,y);c.lineTo(x+9,y);c.moveTo(x,y-9);c.lineTo(x,y-3);c.moveTo(x,y+3);c.lineTo(x,y+9);c.stroke()}
function hit(c,x,y){c.strokeStyle='#fff';c.lineWidth=2;c.beginPath();for(const [a,b] of [[-1,-1],[1,-1],[-1,1],[1,1]]){c.moveTo(x+6*a,y+6*b);c.lineTo(x+2*a,y+2*b)}c.stroke()}
function hole(c,x,y){c.fillStyle='#111';c.beginPath();c.arc(x,y,2.4,0,7);c.fill();c.strokeStyle=C.r;c.lineWidth=1;c.stroke()}
function fp(c){c.fillStyle='#202020';c.fillRect(0,0,320,200);c.fillStyle=C.floor;c.fillRect(0,150,320,50);c.strokeStyle='#2a2a2a';c.lineWidth=1;for(let x=0;x<320;x+=40){c.beginPath();c.moveTo(x,0);c.lineTo(x,150);c.stroke()}}
function guy(c,x,y,s,a){c.globalAlpha=a==null?1:a;c.fillStyle=C.y;c.beginPath();c.rect(x-8*s,y-38*s,16*s,38*s);c.fill();c.beginPath();c.arc(x,y-45*s,6*s,0,7);c.fill();c.globalAlpha=1;return y-45*s}
function top(c){c.fillStyle=C.floor;c.fillRect(0,0,320,200)}
function dot(c,x,y,col,dead,lab){c.fillStyle=col;c.globalAlpha=dead?.45:1;c.beginPath();c.arc(x,y,7,0,7);c.fill();c.globalAlpha=1;if(dead){c.strokeStyle=C.r;c.lineWidth=2.5;c.beginPath();c.moveTo(x-6,y-6);c.lineTo(x+6,y+6);c.moveTo(x+6,y-6);c.lineTo(x-6,y+6);c.stroke()}if(lab)txt(c,lab,x,y+20,C.m,11,'center')}
function ray(c,x1,y1,x2,y2,col,w,a){c.globalAlpha=a==null?1:a;c.strokeStyle=col;c.lineWidth=w||1.5;c.beginPath();c.moveTo(x1,y1);c.lineTo(x2,y2);c.stroke();c.globalAlpha=1}
function key(c,x,y,k,on){c.fillStyle=on?C.g:'#2a2a2a';c.fillRect(x,y,26,26);txt(c,k,x+13,y+18,on?'#08140d':C.t,14,'center',800)}
function peekScene(c,t,bad,awp){top(c);c.fillStyle=C.wall;c.fillRect(100,55,30,90);txt(c,'Cobertura',115,165,C.m,11,'center');
 const E=[268,100];
 const x=!bad?(t<.1?75:t<.25?lp(75,150,eo(sg(t,.1,.25))):t<.35?150:lp(150,75,eo(sg(t,.35,.5)))):(t<.1?75:lp(75,150,eo(sg(t,.1,.25))));
 const aim=bad?[E[0],113]:E,ed=!bad&&t>.3,yd=bad&&t>.45;
 ray(c,x,100,aim[0],aim[1],bad?C.m:C.g,1.5,.8);
 if(t>.3&&t<.34)ray(c,x,100,aim[0]+20,aim[1]+(bad?2:0),'#fff',2);
 if(bad&&t>.45&&t<.5)ray(c,E[0],E[1],x,100,C.r,2);
 dot(c,E[0],E[1],C.y,ed,'Rival');dot(c,x,100,C.ct,yd,'Tú');
 cap(c,!bad?(t<.3?'Sales con la mira puesta':t<.35?(awp?'Un tiro':'Frenas y disparas'):'Vuelves a cubierto'):(t<.45?'Fallas y te quedas fuera':'Te mata desde lejos'),!bad)}
const D={
strafe(c,t,bad){fp(c);const hy=guy(c,230,150,1.2);let v,dOn,aOn,ts;
 if(!bad){dOn=t>.05&&t<.45;aOn=t>=.45&&t<.5;ts=.52;v=t<.05?0:t<.3?eo(sg(t,.05,.3)):t<.45?1:t<.5?1-sg(t,.45,.5):0}
 else{dOn=t>.05&&t<.62;aOn=false;ts=.4;v=t<.05?0:t<.3?eo(sg(t,.05,.3)):t<.62?1:1-eo(sg(t,.62,.92))}
 c.strokeStyle=v<.12?C.g:C.y;c.lineWidth=1.2;c.globalAlpha=.8;c.beginPath();c.arc(230,hy,3+v*20,0,7);c.stroke();c.globalAlpha=1;xh(c,230,hy);
 if(t>ts){if(!bad){hit(c,230,hy);txt(c,'A la cabeza',248,hy-12,C.g,13)}else{hole(c,247,hy-15);txt(c,'Fallo',252,hy-22,C.r,13)}}
 if(t>ts&&t<ts+.03){c.fillStyle='rgba(255,230,150,.25)';c.fillRect(0,0,320,150)}
 key(c,16,162,'A',aOn);key(c,48,162,'D',dOn);txt(c,'Velocidad',90,166,C.m,11);c.fillStyle='#2a2a2a';c.fillRect(90,172,150,9);c.fillStyle=v<.12?C.g:C.y;c.fillRect(90,172,150*v,9);
 cap(c,!bad?(t<.45?'1. Te mueves con D':t<.5?'2. Sueltas D y tocas A':t<ts?'3. Velocidad 0':'3. Disparas parado'):(t<ts?'Te mueves con D':'Disparas aún moviéndote'),!bad)},
first(c,t,bad){fp(c);const dead=!bad&&t>.5;const hy=guy(c,220,150,1.2,dead?lp(1,.3,sg(t,.5,.65)):1);
 const fx=tt=>!bad?lp(60,220,eo(sg(tt,.1,.42))):tt<.32?lp(60,238,sg(tt,.1,.32)):lp(238,222,sg(tt,.32,.5));
 if(!bad){if(t>.46){hit(c,220,hy);txt(c,'Una bala',238,hy-12,C.g,13)}}else for(let k=0;k<7;k++){const ts=.22+k*.045;if(t>ts)hole(c,fx(ts)+(k%2?3:-3)*(1+k*.3),hy+16-k*7)}
 xh(c,fx(t),hy);cap(c,!bad?(t<.42?'Llevas la mira a la cabeza':'Frenas y haces un clic'):'Disparas en movimiento y haces spray',!bad)},
over(c,t,bad){c.fillStyle=C.bg;c.fillRect(0,0,320,200);c.fillStyle='#232323';for(const [x,y] of [[60,60],[280,150],[150,170],[110,40]]){c.beginPath();c.arc(x,y,7,0,7);c.fill()}
 const T=[235,85],S=[70,140],ck=bad?.62:.5;
 const u=tt=>!bad?eo5(sg(tt,.1,.45)):tt<.33?1.22*sg(tt,.1,.33):lp(1.22,1,eo(sg(tt,.33,.55)));const p=tt=>[lp(S[0],T[0],u(tt)),lp(S[1],T[1],u(tt))];
 if(t<ck+.12){c.fillStyle=C.tg;c.globalAlpha=t>ck?1-sg(t,ck,ck+.12):1;c.beginPath();c.arc(T[0],T[1],7,0,7);c.fill();c.globalAlpha=1}
 if(t>ck&&t<ck+.2){c.strokeStyle=C.tg;c.lineWidth=1.5;c.beginPath();c.arc(T[0],T[1],7+sg(t,ck,ck+.2)*14,0,7);c.stroke()}
 c.strokeStyle=bad?C.r:C.g;c.globalAlpha=.5;c.lineWidth=2;c.beginPath();for(let i=0;i<=40;i++){const q=p(Math.min(t,.1+(i/40)*(ck-.1)));i?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1])}c.stroke();c.globalAlpha=1;
 const q=p(Math.min(t,ck));xh(c,q[0],q[1]);if(t>ck)txt(c,bad?'~600 ms':'~400 ms',T[0],T[1]+30,bad?C.r:C.g,13,'center');
 cap(c,!bad?'Rápido, frenas y paras encima':'Te pasas y tienes que volver',!bad)},
track(c,t,bad){c.fillStyle=C.bg;c.fillRect(0,0,320,200);
 const tx=tt=>160+110*Math.sin(tt*Math.PI*2*1.5),y=95;
 const x=!bad?tx(t-.012):tx(t-((t*7)%1)*.09)+(((t*7)%1)<.15?18*Math.sign(Math.cos(t*Math.PI*3)):0);
 c.strokeStyle='#2a2a2a';c.lineWidth=1;c.beginPath();c.moveTo(50,y);c.lineTo(270,y);c.stroke();
 const on=Math.abs(x-tx(t))<9;c.fillStyle=C.tg;c.beginPath();c.arc(tx(t),y,10,0,7);c.fill();
 if(on){c.strokeStyle='#fff';c.lineWidth=2;c.beginPath();c.arc(tx(t),y,13,0,7);c.stroke()}
 xh(c,x,y,on?C.g:C.r);txt(c,on?'En el objetivo':'Fuera',160,150,on?C.g:C.r,13,'center');
 cap(c,!bad?'Sigues el objetivo pegado':'Vas a tirones',!bad)},
spray(c,t,bad){fp(c);const hy=guy(c,100,190,1.1);
 const P=[[0,0],[1,5],[-1,12],[1,20],[2,29],[3,37],[2,44],[-5,49],[-12,52],[-17,54],[-12,56],[-2,57],[8,58],[16,58],[22,59]];
 const n=P.filter((_,k)=>t>.08+k*.03).length;
 for(let k=0;k<n;k++){const [dx,dy]=P[k],j=((k*37)%7-3)*.8;bad?hole(c,100+dx,hy-dy):hole(c,100+dx*.15+j,hy+3-dy*.08+j*.5)}
 xh(c,100,hy,'rgba(31,203,106,.6)');c.fillStyle='rgba(0,0,0,.35)';c.fillRect(214,40,96,150);c.strokeStyle='#3a3a3a';c.strokeRect(214,40,96,150);txt(c,'Tu ratón',262,56,C.m,11,'center');
 if(!bad){c.strokeStyle=C.g;c.lineWidth=2;c.beginPath();for(let k=0;k<Math.max(n,1);k++){const [dx,dy]=P[k];k?c.lineTo(262-dx*.9,68+dy*1.8):c.moveTo(262-dx*.9,68+dy*1.8)}c.stroke();const [dx,dy]=P[Math.max(n-1,0)];c.fillStyle=C.g;c.beginPath();c.arc(262-dx*.9,68+dy*1.8,4,0,7);c.fill()}
 else{c.fillStyle=C.r;c.beginPath();c.arc(262,68,4,0,7);c.fill();txt(c,'quieto',262,90,C.r,12,'center')}
 cap(c,!bad?'Tiras hacia abajo y corriges':'Sin compensar: las balas suben',!bad)},
burst(c,t,bad){fp(c);const hy=guy(c,190,150,.9);
 if(!bad){let i=0;for(const b of [.1,.4,.7])for(let k=0;k<3;k++,i++){if(t>b+k*.03)hole(c,190+((i*13)%5-2),hy+3-k*2)}if((t>.2&&t<.4)||(t>.5&&t<.7))txt(c,'pausa',190,hy-22,C.g,12,'center')}
 else for(let i=0;i<14;i++){if(t>.1+i*.035)hole(c,190+((i*7)%9-4)*(1+i*.18),hy+6-i*5.5)}
 xh(c,190,hy,'rgba(31,203,106,.6)');cap(c,!bad?'2–3 balas, pausa, repites':'Spray entero desde lejos',!bad)},
prefire(c,t,bad){c.fillStyle='#111';c.fillRect(0,0,320,200);
 const L=[[30,160],[170,160],[170,45],[300,45]];c.strokeStyle='#262626';c.lineWidth=46;c.lineJoin='miter';c.beginPath();L.forEach((p,i)=>i?c.lineTo(p[0],p[1]):c.moveTo(p[0],p[1]));c.stroke();
 const SP=[[176,112],[218,48],[290,45]],len=[140,115,130],tot=385,tk=.48;let u=sg(t,.05,.9);if(bad&&t>tk)u=sg(tk,.05,.9);
 let s=u*tot,leg=0;while(leg<2&&s>len[leg]){s-=len[leg];leg++}
 const a=L[leg],b=L[leg+1],f=Math.min(s/len[leg],1),px=lp(a[0],b[0],f),py=lp(a[1],b[1],f),dist=u*tot,passed=[len[0]+48,len[0]+len[1]+48,tot-12];
 SP.forEach((p,i)=>{const ok=!bad&&dist>passed[i];c.setLineDash([3,3]);c.strokeStyle=ok?C.g:C.y;c.lineWidth=1.5;c.beginPath();c.arc(p[0],p[1],9,0,7);c.stroke();c.setLineDash([]);txt(c,String(i+1),p[0],p[1]+4,ok?C.g:C.y,11,'center',800)});
 let ax,ay;if(!bad){const nx=SP.findIndex((_,i)=>dist<=passed[i]);const q=SP[nx<0?2:nx];ax=q[0];ay=q[1]}else{ax=px+Math.sign(b[0]-a[0])*45;ay=py+Math.sign(b[1]-a[1])*45}
 ray(c,px,py,ax,ay,bad?C.m:C.g,1.5,.9);
 if(bad&&t>tk-.02){dot(c,SP[1][0],SP[1][1],C.y);if(t>tk&&t<tk+.05)ray(c,SP[1][0],SP[1][1],px,py,C.r,2)}
 dot(c,px,py,C.ct,bad&&t>tk);cap(c,!bad?'Apuntas a cada sitio antes de girar':(t<tk?'Vas mirando al frente':'El de la esquina te pilla'),!bad)},
peek(c,t,bad){peekScene(c,t,bad,false)},
awp(c,t,bad){peekScene(c,t,bad,true)},
hold(c,t,bad){top(c);const tsh=.44,tk=.58,eyAt=tt=>lp(40,118,sg(tt,.15,.5));
 const ey=eyAt(bad?(t>tk?tk:t):(t>tsh?tsh:t)),eDead=!bad&&t>tsh,yDead=bad&&t>tk;
 dot(c,225,ey,C.y,eDead,ey>95?'Rival':'');c.fillStyle=C.wall;c.fillRect(160,15,85,80);txt(c,'Pared',202,58,C.m,11,'center');
 const Y=[50,105];let ax,ay;if(!bad){ax=226;ay=112}else{const r=eo(sg(t,.42,.7));ax=lp(250,225,r);ay=lp(178,ey,r)}
 const ang=Math.atan2(ay-Y[1],ax-Y[0]);ray(c,Y[0],Y[1],Y[0]+Math.cos(ang)*190,Y[1]+Math.sin(ang)*190,bad?C.m:C.g,1.5,.8);xh(c,ax,ay,bad?C.m:C.g);
 if(!bad&&t>tsh&&t<tsh+.05)ray(c,Y[0],Y[1],225,ey,'#fff',2);if(bad&&t>tk&&t<tk+.05)ray(c,225,ey,Y[0],Y[1],C.r,2);
 dot(c,Y[0],Y[1],C.ct,yDead,'Tú');cap(c,!bad?(t<tsh?'Mira ya donde va a salir':'Sale y solo haces clic'):(t<tk?'La mira está en otro sitio':'Giras tarde: te mata él'),!bad)},
trade(c,t,bad){top(c);c.fillStyle=C.wall;c.fillRect(122,30,22,125);const E=[275,72],ydead=t>.3,edead=!bad&&t>.5,yx=t<.1?100:lp(100,165,eo(sg(t,.1,.22)));
 let mx,my;if(!bad){mx=t<.36?98:lp(98,165,eo(sg(t,.36,.46)));my=128}else{mx=lp(25,95,sg(t,.36,.95));my=lp(182,130,sg(t,.36,.95))}
 if(t>.3&&t<.35)ray(c,E[0],E[1],yx,88,C.r,2);if(!bad&&t>.5&&t<.55)ray(c,mx,my,E[0],E[1],'#fff',2);
 c.setLineDash([4,4]);ray(c,yx,88,mx,my,bad?C.r:C.g,1,.6);c.setLineDash([]);
 dot(c,E[0],E[1],C.y,edead,'Rival');dot(c,yx,88,C.ct,ydead,'Tú');dot(c,mx,my,C.ct,false,'Compañero');
 cap(c,!bad?(t<.3?'Asomas con tu compañero cerca':t<.5?'Te matan…':'…y él te tradea'):(t<.3?'Asomas solo':'Está lejos: nadie te tradea'),!bad)}
};

const css=`.gx{position:fixed;inset:0;z-index:60;background:rgba(8,8,8,.97);overflow-y:auto;-webkit-overflow-scrolling:touch}
.gx[hidden]{display:none}.gxin{max-width:1180px;margin:0 auto;padding:22px 16px 48px}
.gxh{display:flex;align-items:center;gap:12px;margin-bottom:6px;position:sticky;top:0;background:rgba(8,8,8,.96);padding:10px 0;z-index:1}
.gxh h2{margin:0;font-size:24px;flex:1}.gxx{all:unset;cursor:pointer;width:40px;height:40px;display:grid;place-items:center;border:1px solid #333;border-radius:4px;font-size:20px}
.gxx:hover{border-color:var(--acc)}.gxx:focus-visible,.gxs button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.gxc{color:var(--mut);margin:0 0 18px;font-size:14px}
.gxg{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,340px),1fr));gap:14px}
.gxe{background:#181818;border:1px solid var(--line2);border-radius:6px;padding:14px;display:flex;flex-direction:column;gap:10px}
.gxe h3{margin:0;font-size:19px}.gxv{position:relative;border-radius:4px;overflow:hidden;aspect-ratio:16/10;background:#151515;cursor:pointer}
.gxv canvas{width:100%;height:100%;display:block}.gxv .pz{position:absolute;right:8px;top:8px;font-size:12px;background:rgba(0,0,0,.6);padding:2px 8px;border-radius:4px;display:none}.gxv.paused .pz{display:block}
.gxs{display:grid;grid-template-columns:1fr 1fr;border:1px solid #333;border-radius:4px;overflow:hidden}
.gxs button{all:unset;cursor:pointer;text-align:center;padding:9px 0;font-weight:600;font-size:14px}
.gxs button[aria-pressed=true].ok{background:var(--acc);color:#0E0E0E}.gxs button[aria-pressed=true].ko{background:var(--bad);color:#fff}
.gxe ol{margin:0;padding-left:20px;font-size:14px;color:var(--sub)}.gxe li{margin:2px 0}.gxm{margin:0;font-size:13.5px;color:var(--bad)}
.gxsep{grid-column:1/-1;margin:14px 0 0;font-size:16px;color:var(--mut)}`;
let root,cards=[],raf=0,last=null;
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
function build(){if(root)return;const st=document.createElement('style');st.textContent=css;document.head.appendChild(st);
 root=document.createElement('div');root.className='gx';root.hidden=true;root.setAttribute('role','dialog');root.setAttribute('aria-modal','true');root.setAttribute('aria-labelledby','gxt');
 root.innerHTML='<div class="gxin"><div class="gxh"><h2 id="gxt"></h2><button class="gxx" aria-label="Cerrar">✕</button></div><p class="gxc">Cada animación muestra el ejercicio bien hecho y el error típico. Cambia entre Bien y Mal; toca la animación para pausarla.</p><div class="gxg"></div></div>';
 document.body.appendChild(root);
 root.addEventListener('click',e=>{if(e.target.closest('.gxx')||e.target===root){cerrar();return}
  const b=e.target.closest('.gxs button');if(b){const o=cards.find(k=>k.el.contains(b));o.bad=b.classList.contains('ko');o.el.querySelectorAll('.gxs button').forEach(x=>x.setAttribute('aria-pressed',x===b));o.start=performance.now();if(!o.play)draw(o,EX[o.id].k);return}
  const v=e.target.closest('.gxv');if(v){const o=cards.find(k=>k.el.contains(v));if(o.play){o.fz=cur(o,performance.now());o.play=false}else{o.play=true;o.start=performance.now()-o.fz*EX[o.id].P*1000}v.classList.toggle('paused',!o.play);if(!o.play)draw(o,o.fz)}});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&root&&!root.hidden)cerrar()})}
function size(o){const r=o.cv.getBoundingClientRect(),d=devicePixelRatio||1;o.cv.width=Math.round(r.width*d);o.cv.height=Math.round(r.height*d);o.sc=r.width/320*d}
function cur(o,now){return((now-o.start)/1000%EX[o.id].P)/EX[o.id].P}
function draw(o,t){const c=o.ctx;c.setTransform(o.sc,0,0,o.sc,0,0);c.clearRect(0,0,320,200);D[o.id](c,t,o.bad)}
function loop(now){for(const o of cards)if(o.play&&o.sc)draw(o,cur(o,now));raf=requestAnimationFrame(loop)}
function card(id){const e=EX[id];return `<article class="gxe" data-id="${id}"><h3>${e.t}</h3><div class="gxv${reduce?' paused':''}"><canvas aria-label="Animación: ${e.t}"></canvas><span class="pz">Pausado</span></div>
 <div class="gxs"><button class="ok" aria-pressed="true">Bien</button><button class="ko" aria-pressed="false">Mal</button></div><ol>${e.s.map(x=>`<li>${x}</li>`).join('')}</ol><p class="gxm">${e.m}</p></article>`}
function abrir(ids,titulo,extra){build();ids=[...new Set(ids)].filter(i=>EX[i]);if(!ids.length)ids=ORDER.slice();
 const more=extra?ORDER.filter(i=>!ids.includes(i)):[];
 root.querySelector('#gxt').textContent=titulo||'Ejercicios explicados';
 root.querySelector('.gxg').innerHTML=ids.map(card).join('')+(more.length?`<p class="gxsep">${extra}</p>`+more.map(card).join(''):'');
 last=document.activeElement;root.hidden=false;document.body.style.overflow='hidden';
 cards=[...root.querySelectorAll('.gxe')].map(el=>{const cv=el.querySelector('canvas');return {id:el.dataset.id,el,cv,ctx:cv.getContext('2d'),bad:false,play:!reduce,start:performance.now(),fz:0}});
 requestAnimationFrame(()=>{cards.forEach(o=>{size(o);draw(o,o.play?0:EX[o.id].k)});cancelAnimationFrame(raf);raf=requestAnimationFrame(loop)});
 root.querySelector('.gxx').focus();root.scrollTop=0}
function cerrar(){if(!root)return;root.hidden=true;document.body.style.overflow='';cancelAnimationFrame(raf);cards=[];if(last&&last.focus)last.focus()}
addEventListener('resize',()=>{if(root&&!root.hidden)cards.forEach(o=>{size(o);draw(o,o.play?cur(o,performance.now()):o.fz||EX[o.id].k)})});
window.AimGuia={para,abrir,cerrar,EX,ORDER};
})();
