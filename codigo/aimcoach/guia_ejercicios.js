/* AImCoach: guía visual de ejercicios. Escenas al estilo CS2 (primera persona y radar) y Aim Lab, en versión Bien y Mal.
   Uso: AimGuia.para(nombreDelEjercicio) -> [ids]; AimGuia.abrir(ids, titulo, textoExtra) */
(function(){
const EX={
 /* ---------- CS2 ---------- */
 strafe:{w:'cs2',sub:'aim_botz o Deathmatch',t:'Counter-strafe',P:2.8,k:.56,s:['Muévete con A o D.','Suelta la tecla y toca un instante la contraria: frenas en seco.','Dispara justo cuando la velocidad llega a 0.'],m:'Mal: disparas con la tecla aún pulsada y la bala sale desviada.'},
 first:{w:'cs2',sub:'aim_botz',t:'Primera bala a la cabeza',P:2.8,k:.5,s:['Lleva la mira ya a la altura de la cabeza.','Frena el ratón justo encima de la cabeza.','Un solo clic. Si fallas, recoloca y vuelve a empezar.'],m:'Mal: disparas con la mira aún en movimiento y haces spray: las balas van al cuerpo y luego suben.'},
 over:{w:'cs2',sub:'aim_botz',t:'Flick sin pasarte',P:2.6,k:.55,s:['Mueve rápido al principio y frena al llegar.','Para encima de la cabeza, no detrás.','Haz clic solo con la mira quieta.'],m:'Mal: te pasas, vuelves y pierdes unos 200 ms.'},
 placement:{w:'cs2',sub:'recorrido de mapa o Deathmatch',t:'Mira a la altura de la cabeza',P:3.4,k:.6,s:['Al andar, lleva la mira a la altura de la cabeza.','Pégala al borde de la esquina por donde puede salir alguien.','Cuando sale, solo tienes que hacer clic.'],m:'Mal: vas mirando al suelo y tienes que subir la mira: te mata él primero.'},
 spray:{w:'cs2',sub:'Recoil Master o aim_botz',t:'Control del spray',P:3.4,k:.55,s:['Las primeras balas suben: tira del ratón hacia abajo.','Después corrige a un lado y al otro siguiendo el patrón.','Repite hasta que los impactos queden juntos.'],m:'Mal: sin bajar el ratón, las balas suben en forma de 7 por encima de la cabeza.'},
 burst:{w:'cs2',sub:'Deathmatch',t:'Ráfagas a media distancia',P:3,k:.85,s:['Dispara 2 o 3 balas.','Suelta un momento para que la mira vuelva a su sitio.','Repite. Nunca vacíes el cargador a media distancia.'],m:'Mal: un spray entero desde lejos: casi todas las balas pasan por encima.'},
 prefire:{w:'cs2',sub:'mapa de prefire',t:'Prefire de esquinas',P:4.2,k:.62,s:['Antes de girar una esquina, apunta al sitio donde suele haber alguien.','Ve limpiando los sitios uno a uno.','Si no hay nadie, pasa al siguiente con la mira ya colocada.'],m:'Mal: vas mirando al frente y el rival de la esquina te pilla.'},
 peek:{w:'cs2',sub:'bots en tu mapa',t:'Asomar, disparar y volver',P:3.4,k:.42,s:['Asoma con A o D (nunca con W) con la mira ya en el ángulo.','Frena y dispara.','Vuelve a cubierto aciertes o falles.'],m:'Mal: te quedas fuera después de disparar y te matan.'},
 awp:{w:'cs2',sub:'aim_botz con AWP',t:'AWP: asomar y volver',P:3.4,k:.42,s:['Sal con la mira ya puesta en el ángulo.','Un solo tiro.','Vuelve a cubierto, aciertes o falles.'],m:'Mal: te quedas fuera después de disparar y te matan.'},
 hold:{w:'cs2',sub:'bots o partida',t:'Aguantar un ángulo',P:3.2,k:.47,s:['Coloca la mira donde va a aparecer el rival, pegada al borde.','A la altura de la cabeza, sin moverte.','Cuando aparece solo haces clic: no tienes que girar.'],m:'Mal: la mira está en otro sitio, tienes que girar hacia él y te mata primero.'},
 trade:{w:'cs2',sub:'partida o retakes en pareja',t:'Jugar cerca para el trade',P:3.6,k:.6,s:['Juega a 1 o 2 segundos de un compañero.','Si él asoma y muere, asomas tú justo después.','No vayas solo a la primera pelea.'],m:'Mal: tu compañero está lejos y nadie puede vengarte.'},
 /* ---------- Aim Lab ---------- */
 grid:{w:'al',sub:'Gridshot Ultimate',t:'Gridshot',P:3.2,k:.45,s:['Solo para calentar la mano: clics rápidos y sueltos.','Ve de un objetivo al siguiente sin parar del todo.','No busques récord.'],m:'Mal: vas tan rápido que fallas y te pasas: la precisión se hunde.'},
 six:{w:'al',sub:'Sixshot',t:'Sixshot',P:3.6,k:.42,s:['Frena encima de cada objetivo.','Un clic limpio y pasa al siguiente.','Mejor lento y sin fallos que rápido fallando.'],m:'Mal: haces clic mientras la mira aún se mueve y fallas.'},
 micro:{w:'al',sub:'Microshot',t:'Microshot',P:3.2,k:.4,s:['Objetivos pequeños y juntos: mueve muy poco.','Para justo encima, no detrás.','Clic solo con la mira quieta.'],m:'Mal: te pasas de cada objetivo y tienes que volver.'},
 spider:{w:'al',sub:'Spidershot Precision',t:'Spidershot Precision',P:3.4,k:.42,s:['Del centro a un objetivo de fuera y vuelta al centro.','Frena al llegar: llega sin pasarte.','Hazlo despacio los primeros días.'],m:'Mal: llegas pasado y corriges en cada flick.'},
 strafetrack:{w:'al',sub:'Strafetrack',t:'Strafetrack',P:3,k:.4,s:['Pega la mira al objetivo y síguelo con el brazo suelto.','Anticipa los cambios de dirección.','Si te despegas, vuelve con calma, sin tirones.'],m:'Mal: vas a tirones: te quedas atrás y luego te pasas.'},
 detect:{w:'al',sub:'Detection',t:'Detection',P:3.4,k:.62,s:['Salen varios objetivos: dispara solo al azul.','Mira primero, decide y después mueve.','Ignora los rojos aunque estén más cerca.'],m:'Mal: disparas al primero que ves y es uno rojo.'},
 reflex:{w:'al',sub:'Reflexshot',t:'Reflexshot',P:3,k:.55,s:['Espera con la mira en el centro.','Cuando sale el objetivo, ve directo y haz clic.','Si tienes que corregir, vas demasiado rápido.'],m:'Mal: dudas, te pasas y el objetivo desaparece antes del clic.'}
};
/* Guion de cada vídeo explicado (texto propio, en español) */
const SCR={
 strafe:{why:'En CS2 la bala solo va donde apuntas si estás casi parado. Si disparas mientras te mueves, sale desviada.',key:'Fíjate en el velocímetro: el disparo sale justo cuando llega a cero.',drill:'En aim_botz: tres series de treinta kills haciendo A, D, frenar y un tiro a la cabeza.'},
 first:{why:'La primera bala es la más precisa del cargador. Si entra en la cabeza, el duelo se acaba ahí.',key:'La mira se para encima de la cabeza antes del clic, no mientras se mueve.',drill:'En aim_botz: cien kills de un solo tiro. Si fallas, recoloca la mira y vuelve a empezar.'},
 over:{why:'Pasarte del objetivo te obliga a volver, y esa corrección te cuesta el duelo.',key:'El movimiento es rápido al principio y lento al final, como cuando frenas un coche.',drill:'En aim_botz: cincuenta kills con flicks lentos entre bots separados, sin pasarte ni una vez.'},
 placement:{why:'Si la mira ya está donde sale el rival, no tienes que apuntar: solo hacer clic.',key:'La mira va pegada al borde de la esquina y a la altura de la cabeza, siempre.',drill:'Recorre tu mapa con bots quietos llevando la mira a la altura de la cabeza en cada esquina.'},
 spray:{why:'Al hacer spray el arma sube y se va a los lados, pero siempre igual. Por eso se puede aprender.',key:'Las primeras siete balas suben recto: ahí es donde más tienes que bajar el ratón.',drill:'En Recoil Master: diez sprays con la AK y diez con la M4 contra la pared, hasta que los impactos queden juntos.'},
 burst:{why:'A media distancia el spray se abre demasiado. Con ráfagas cortas la mira vuelve a su sitio.',key:'Entre ráfaga y ráfaga, una pausa corta: la mira se recoloca sola.',drill:'En Deathmatch: solo ráfagas de dos o tres balas, nunca más.'},
 prefire:{why:'Si sabes dónde suele haber alguien, apuntas antes de verle y ganas el duelo.',key:'La mira llega a cada sitio antes que tu cuerpo: primero apuntas, luego giras.',drill:'Mapa de prefire de Dust2 y de Mirage, dos vueltas a cada uno.'},
 peek:{why:'Asomar bien es salir con la mira ya puesta, disparar parado y volver a cubierto.',key:'Asoma con A o D, nunca andando hacia delante con W: así puedes frenar en seco.',drill:'Con bots en tu mapa: asoma, dispara y vuelve, veinte veces por cada lado.'},
 awp:{why:'Con la AWP, fallar te deja vendido un buen rato. Por eso sales, disparas y vuelves.',key:'Pase lo que pase con el tiro, vuelves a cubierto al momento.',drill:'En aim_botz con AWP: cincuenta kills quieto y treinta asomando y volviendo.'},
 hold:{why:'El que asoma ve antes al que espera. Para ganar aguantando, tu mira tiene que estar ya donde va a salir.',key:'No mires la esquina entera: solo el punto exacto por donde aparece la cabeza.',drill:'Con bots: aguanta un ángulo y dispara solo cuando el bot cruce, sin mover la mira.'},
 trade:{why:'Si mueres pero tu compañero mata al rival al momento, la ronda sigue igualada.',key:'La distancia buena es la que deja a tu compañero asomar justo después que tú.',drill:'En tus partidas: juega a uno o dos segundos de un compañero y entra justo detrás de él.'},
 grid:{why:'Gridshot sirve para calentar: despierta la mano antes de entrenar en serio.',key:'Ritmo constante, sin parar del todo entre un objetivo y otro.',drill:'Una partida de Gridshot Ultimate al empezar, sin mirar la puntuación.'},
 six:{why:'Sixshot entrena frenar encima de objetivos pequeños, lo mismo que necesitas para la primera bala.',key:'Para la mira encima de cada objetivo antes de hacer clic.',drill:'Tres partidas de Sixshot buscando casi un cien por cien de precisión, aunque vayas más lento.'},
 micro:{why:'Microshot entrena movimientos muy cortos, como la corrección final sobre una cabeza.',key:'Mueve solo la muñeca y para justo encima del objetivo.',drill:'Dos o tres partidas de Microshot, despacio y sin pasarte.'},
 spider:{why:'Spidershot entrena ir rápido a un objetivo y llegar sin pasarte.',key:'Frena al llegar al objetivo de fuera y vuelve al centro con calma.',drill:'Dos partidas de Spidershot Precision, despacio.'},
 strafetrack:{why:'Strafetrack entrena seguir a un rival que se mueve, sin tirones.',key:'Con el brazo suelto, sigue el objetivo de forma continua.',drill:'Dos partidas de Strafetrack en el calentamiento.'},
 detect:{why:'Detection entrena decidir antes de disparar, como cuando aguantas un ángulo.',key:'Mira, decide y luego mueve. Los rojos no se tocan.',drill:'Tres partidas de Detection.'},
 reflex:{why:'Reflexshot entrena reaccionar rápido sin perder precisión.',key:'Ve directo al objetivo: si tienes que corregir, vas demasiado rápido.',drill:'Dos partidas de Reflexshot.'}
};
const ORDER=['strafe','first','over','placement','spray','burst','prefire','peek','awp','hold','trade','grid','six','micro','spider','strafetrack','detect','reflex'];
const RULES=[
 [/aim trainer: tracking/,['strafetrack']],[/aim trainer: precisi|confirmar/,['six','micro']],[/aim trainer: micro/,['micro']],
 [/aim trainer: flick/,['spider']],[/aim trainer de reacci/,['reflex','detect']],[/benchmark/,['grid','six','strafetrack']],
 [/tracking/,['strafetrack']],[/spray/,['spray']],[/ráfaga|rafaga/,['burst']],[/larga distancia/,['first','burst']],[/prefire/,['prefire']],
 [/off-angle/,['hold']],[/peek lateral|peeks laterales|slicing/,['peek','hold']],[/awp|pistola/,['awp']],
 [/retake|trades en pareja/,['trade']],[/paseo|recorrido/,['placement']],
 [/strafe|adad|frenando|sin saltar|sin agachar/,['strafe']],[/flick/,['over']],
 [/deathmatch con un objetivo/,['strafe','first','burst']],[/deathmatch de calentamiento/,['placement','first']],
 [/one tap|tap tras|calentamiento/,['first']]];
function para(n){n=String(n||'').toLowerCase();for(const [re,ids] of RULES)if(re.test(n))return ids;return []}

/* ---------- utilidades ---------- */
const cl=(v,a,b)=>Math.max(a,Math.min(b,v)),sg=(t,a,b)=>cl((t-a)/(b-a),0,1),lp=(a,b,u)=>a+(b-a)*u,eo=u=>1-(1-u)**3,eo5=u=>1-(1-u)**5;
const G='#1FCB6A',R='#FF4D4D',T_='#E8B04B',CT='#5DA9FF';
function txt(c,s,x,y,col,sz,al,w,sh){c.font=`${w||600} ${sz||12}px Barlow,sans-serif`;c.textAlign=al||'left';if(sh!==false){c.fillStyle='rgba(0,0,0,.65)';c.fillText(s,x+1,y+1)}c.fillStyle=col;c.fillText(s,x,y)}
function cap(c,s,ok){c.font='700 12.5px Barlow,sans-serif';const w=c.measureText(s).width;c.fillStyle='rgba(8,10,12,.78)';rr(c,7,7,w+26,21,4);c.fill();c.fillStyle=ok?G:R;c.beginPath();c.arc(16,17.5,3.5,0,7);c.fill();c.textAlign='left';c.fillStyle='#fff';c.fillText(s,24,22)}
function rr(c,x,y,w,h,r){c.beginPath();c.moveTo(x+r,y);c.arcTo(x+w,y,x+w,y+h,r);c.arcTo(x+w,y+h,x,y+h,r);c.arcTo(x,y+h,x,y,r);c.arcTo(x,y,x+w,y,r);c.closePath()}
function poly(c,pts,fill,stroke,lw){c.beginPath();pts.forEach((p,i)=>i?c.lineTo(p[0],p[1]):c.moveTo(p[0],p[1]));c.closePath();if(fill){c.fillStyle=fill;c.fill()}if(stroke){c.strokeStyle=stroke;c.lineWidth=lw||1;c.stroke()}}
function lg(c,x0,y0,x1,y1,stops){const g=c.createLinearGradient(x0,y0,x1,y1);stops.forEach(([o,col])=>g.addColorStop(o,col));return g}

/* ---------- CS2: primera persona ---------- */
/* ---------- arte: fondos dibujados una vez y guardados ---------- */
const BG={};
function rnd(seed){return()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function blit(c,key,fn){if(!BG[key]){const cv=document.createElement('canvas');cv.width=1280;cv.height=800;const g=cv.getContext('2d');g.scale(4,4);fn(g,rnd(key.length*7919+key.charCodeAt(0)));BG[key]=cv}c.drawImage(BG[key],0,0,320,200)}
function grain(c,R,x,y,w,h,n,cols,sz){for(let i=0;i<n;i++){c.fillStyle=cols[(R()*cols.length)|0];const z=(sz||1)*(.35+R()*.9);c.fillRect(x+R()*w,y+R()*h,z,z)}}
function stones(c,R,x,y,w,h,bh,base){c.save();c.beginPath();c.rect(x,y,w,h);c.clip();c.fillStyle=base[0];c.fillRect(x,y,w,h);
 for(let yy=y,row=0;yy<y+h;yy+=bh,row++){let xx=x-(row%2?R()*16:R()*6);while(xx<x+w){const bw=20+R()*16,tone=base[1+((R()*(base.length-1))|0)];
  c.fillStyle=tone;c.fillRect(xx+.6,yy+.6,bw-1.2,bh-1.2);c.fillStyle='rgba(255,245,220,.22)';c.fillRect(xx+.6,yy+.6,bw-1.2,.8);c.fillStyle='rgba(70,45,20,.28)';c.fillRect(xx+.6,yy+bh-1.4,bw-1.2,.8);c.fillRect(xx+bw-1.4,yy+.6,.8,bh-1.2);xx+=bw}}
 grain(c,R,x,y,w,h,w*h*.35,['rgba(90,60,30,.18)','rgba(255,240,210,.16)','rgba(60,40,20,.12)'],1);
 for(let i=0;i<6;i++){const sx=x+R()*w,sy=y+h*(.5+R()*.5),g=c.createRadialGradient(sx,sy,1,sx,sy,18+R()*20);g.addColorStop(0,'rgba(70,45,20,.18)');g.addColorStop(1,'rgba(70,45,20,0)');c.fillStyle=g;c.fillRect(x,y,w,h)}c.restore()}
function tiles(c,R,y0,vx,vy,cols){const rows=[y0,y0+5,y0+11.5,y0+20,y0+32,y0+50,y0+78];
 for(let r=0;r<rows.length-1;r++)for(let X=-560,k=0;X<880;X+=46,k++){const at=(Xb,y)=>vx+(Xb-vx)*(y-vy)/(200-vy),ya=rows[r],yb=rows[r+1];
  poly(c,[[at(X,ya),ya],[at(X+46,ya),ya],[at(X+46,yb),yb],[at(X,yb),yb]],cols[(r+k)%2],'rgba(60,40,20,.35)',.6)}
 grain(c,R,0,y0,320,200-y0,9000,['rgba(80,55,30,.15)','rgba(255,240,210,.12)'],1)}
function crate(c,R,x,y,s){const t=s*.17;poly(c,[[x,y],[x+t,y-t],[x+s+t,y-t],[x+s,y]],'#b98a52','#4a3018',.8);poly(c,[[x+s,y],[x+s+t,y-t],[x+s+t,y+s-t],[x+s,y+s]],'#6e4b26','#4a3018',.8);
 c.fillStyle=lg(c,x,y,x,y+s,[[0,'#a27443'],[1,'#7d5530']]);c.fillRect(x,y,s,s);c.strokeStyle='#4a3018';c.lineWidth=.8;c.strokeRect(x,y,s,s);
 c.strokeStyle='rgba(60,38,16,.45)';c.lineWidth=.6;for(let i=1;i<5;i++){c.beginPath();c.moveTo(x,y+s*i/5);c.lineTo(x+s,y+s*i/5);c.stroke()}
 c.fillStyle='#8e6238';c.fillRect(x,y,s,3);c.fillRect(x,y+s-3,s,3);c.fillRect(x,y,3,s);c.fillRect(x+s-3,y,3,s);
 c.strokeStyle='#8e6238';c.lineWidth=3;c.beginPath();c.moveTo(x+2,y+2);c.lineTo(x+s-2,y+s-2);c.stroke();c.strokeStyle='rgba(40,25,10,.5)';c.lineWidth=.6;c.stroke();
 c.fillStyle='#55585c';for(const [a,b] of [[x,y],[x+s-4,y],[x,y+s-4],[x+s-4,y+s-4]])c.fillRect(a,b,4,4);
 grain(c,R,x,y,s,s,s*s*.5,['rgba(60,38,16,.2)','rgba(255,230,190,.12)'],.8);c.fillStyle='rgba(0,0,0,.25)';c.fillRect(x,y+s-2,s,2)}
function vign(c){const v=c.createRadialGradient(160,104,80,160,104,215);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(10,6,2,.5)');c.fillStyle=v;c.fillRect(0,0,320,200)}
function dustBG(c,R){
 c.fillStyle=lg(c,0,0,0,30,[[0,'#8fb6d4'],[1,'#e9dcc1']]);c.fillRect(0,0,320,30);const sun=c.createRadialGradient(262,0,2,262,0,90);sun.addColorStop(0,'rgba(255,250,225,.9)');sun.addColorStop(1,'rgba(255,250,225,0)');c.fillStyle=sun;c.fillRect(0,0,320,40);
 stones(c,R,0,22,320,110,12.5,['#cfa96f','#d6b37a','#caa268','#d9b984','#c59d63']);
 c.fillStyle='#e0c18e';c.fillRect(0,19,320,4.5);c.fillStyle='rgba(80,50,20,.35)';c.fillRect(0,23.5,320,1.2);
 c.fillStyle='rgba(255,236,190,.13)';poly(c,[[0,22],[120,22],[60,132],[0,132]],'rgba(255,236,190,.12)');
 c.save();c.beginPath();c.moveTo(160,132);c.lineTo(160,62);c.ellipse(216,62,56,22,0,Math.PI,0);c.lineTo(272,132);c.closePath();c.clip();
  c.fillStyle=lg(c,0,30,0,56,[[0,'#a9cbe3'],[1,'#f1e6cc']]);c.fillRect(150,30,130,26);stones(c,R,168,52,96,60,9,['#f3dfb2','#f7e6bf','#eed7a5']);c.fillStyle='rgba(255,250,230,.18)';c.fillRect(168,52,96,60);c.fillStyle='#5b4128';c.fillRect(238,74,16,38);c.fillStyle='rgba(0,0,0,.25)';c.fillRect(238,74,16,3);
  c.fillStyle='#d2b27e';c.fillRect(150,112,130,22);tiles(c,R,112,216,70,['#d6b886','#cfb07c']);
  c.fillStyle=lg(c,160,0,182,0,[[0,'#2c2116'],[1,'rgba(44,33,22,0)']]);c.fillRect(160,40,24,92);c.fillStyle=lg(c,250,0,272,0,[[0,'rgba(44,33,22,0)'],[1,'#2c2116']]);c.fillRect(248,40,24,92);
  c.fillStyle=lg(c,0,40,0,70,[[0,'rgba(40,28,16,.75)'],[1,'rgba(40,28,16,0)']]);c.fillRect(150,38,130,34);c.restore();
 c.strokeStyle='#e4c590';c.lineWidth=6;c.beginPath();c.ellipse(216,62,59,25,0,Math.PI,0);c.stroke();c.strokeStyle='rgba(90,60,25,.55)';c.lineWidth=.7;for(let i=0;i<=10;i++){const a=Math.PI+i*Math.PI/10;c.beginPath();c.moveTo(216+Math.cos(a)*56,62+Math.sin(a)*22);c.lineTo(216+Math.cos(a)*62,62+Math.sin(a)*28);c.stroke()}
 c.fillStyle='#dcbd88';c.fillRect(154,62,6,70);c.fillRect(272,62,6,70);
 poly(c,[[138,58],[154,62],[154,132],[138,138]],lg(c,138,0,154,0,[[0,'#4a2f17'],[1,'#6b4423']]),'#2e1c0c',.8);c.strokeStyle='rgba(30,18,8,.6)';c.lineWidth=.6;for(let i=1;i<4;i++){c.beginPath();c.moveTo(138+i*4,58.5+i);c.lineTo(138+i*4,137.5-i*1.5);c.stroke()}c.fillStyle='#2a2a2a';c.fillRect(138,76,16,2);c.fillRect(138,112,16,2);
 c.fillStyle=lg(c,0,132,0,200,[[0,'#b39469'],[1,'#7a6142']]);c.fillRect(0,132,320,68);tiles(c,R,132,170,92,['#b79a6e','#ac8e63']);
 c.fillStyle=lg(c,0,132,0,146,[[0,'rgba(50,32,14,.45)'],[1,'rgba(50,32,14,0)']]);c.fillRect(0,132,320,14);
 poly(c,[[0,132],[70,132],[20,200],[0,200]],'rgba(40,25,10,.22)');
 crate(c,R,8,100,40);crate(c,R,50,120,28);c.fillStyle='rgba(0,0,0,.3)';c.beginPath();c.ellipse(46,149,46,4,0,0,7);c.fill();vign(c)}
function persp(c,R,pts,xa,xb,base,right){c.save();poly(c,pts);c.clip();c.fillStyle=base;c.fillRect(xa,0,xb-xa,200);
 const near=right?xb:xa,far=right?xa:xb,top=(x)=>lp(pts[0][1],pts[1][1],(x-pts[0][0])/(pts[1][0]-pts[0][0])),bot=(x)=>lp(pts[3][1],pts[2][1],(x-pts[3][0])/(pts[2][0]-pts[3][0]));
 for(let i=0;i<18;i++){const xs=[],n=22;for(let k=0;k<=n;k++){const x=lp(near,far,k/n),f=i/17;xs.push([x,lp(top(x),bot(x),f)])}
  c.strokeStyle='rgba(90,60,25,.35)';c.lineWidth=.7;c.beginPath();xs.forEach((q,k)=>k?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]));c.stroke();
  if(i<17){for(let k=(i%2);k<9;k+=2){const u=1-Math.pow(1-k/9,1.6),x=lp(near,far,u),y1=lp(top(x),bot(x),i/17),y2=lp(top(x),bot(x),(i+1)/17);c.beginPath();c.moveTo(x,y1);c.lineTo(x,y2);c.stroke()}}}
 grain(c,R,xa,0,xb-xa,200,(xb-xa)*200*.3,['rgba(90,60,30,.18)','rgba(255,240,210,.14)'],1);
 c.fillStyle=lg(c,near,0,far,0,right?[[0,'rgba(40,25,10,.38)'],[1,'rgba(255,240,200,.10)']]:[[0,'rgba(40,25,10,.5)'],[1,'rgba(40,25,10,.05)']]);c.fillRect(xa,0,xb-xa,200);c.restore()}
function corrBack(c,R){c.fillStyle=lg(c,0,0,0,44,[[0,'#8fb6d4'],[1,'#e9dcc1']]);c.fillRect(0,0,320,60);
 stones(c,R,105,40,110,100,9,['#d9b984','#d1ac74','#ddbf8b']);c.fillStyle=lg(c,0,40,0,140,[[0,'rgba(255,240,200,.15)'],[1,'rgba(60,40,20,.1)']]);c.fillRect(105,40,110,100);
 c.fillStyle='#b39469';poly(c,[[105,140],[215,140],[320,200],[0,200]],'#b39469');c.save();poly(c,[[105,140],[215,140],[320,200],[0,200]]);c.clip();tiles(c,R,140,160,80,['#b79a6e','#ac8e63']);c.restore();
 c.fillStyle=lg(c,215,0,252,0,[[0,'#3b2c1d'],[1,'#21170e']]);c.fillRect(215,30,40,112);c.fillStyle='rgba(255,220,160,.08)';c.fillRect(215,30,10,112);
 persp(c,R,[[0,0],[105,40],[105,140],[0,200]],0,105,'#c29b66',false);
 c.fillStyle=lg(c,0,140,0,152,[[0,'rgba(50,32,14,.4)'],[1,'rgba(50,32,14,0)']]);c.fillRect(105,140,110,12)}
function corrFront(c,R){persp(c,R,[[320,0],[252,30],[252,152],[320,200]],252,320,'#d6b17a',true);
 c.strokeStyle='#f0d6a4';c.lineWidth=1.2;c.beginPath();c.moveTo(252,30);c.lineTo(252,152);c.stroke();vign(c)}
/* ---------- agentes ---------- */
function agent(c,x,y,s,team,a,dead){c.save();c.globalAlpha=a==null?1:a;const ct=team==='ct';
 c.fillStyle='rgba(0,0,0,.32)';c.beginPath();c.ellipse(x+2*s,y,12*s,2.6*s,0,0,7);c.fill();
 if(dead){if(dead>.55){c.fillStyle=`rgba(110,10,8,${.55*sg(dead,.55,1)})`;c.beginPath();c.ellipse(x+16*s,y+.5*s,10*s*sg(dead,.55,1),2.4*s,0,0,7);c.fill()}c.translate(x,y);c.rotate(eo(dead)*1.45);c.translate(-x,-y+eo(dead)*2*s)}
 const P=ct?'#2c3644':'#4b4334',Pd=ct?'#1b222c':'#2f2a20',J=ct?'#40566e':'#76603d',Jd=ct?'#27384a':'#4e3f27',V=ct?'#34402f':'#40392b',K='#141414';
 const sh=(a1,a2,x0,x1)=>lg(c,x0,0,x1,0,[[0,a1],[1,a2]]),o='rgba(0,0,0,.55)';
 poly(c,[[x-7.5*s,y-22*s],[x-.8*s,y-22*s],[x-1.6*s,y-3.5*s],[x-6.8*s,y-3.5*s]],sh(P,Pd,x-7.5*s,x),o,.5);
 poly(c,[[x+.8*s,y-22*s],[x+7.5*s,y-22*s],[x+6.8*s,y-3.5*s],[x+1.6*s,y-3.5*s]],sh(P,Pd,x,x+7.5*s),o,.5);
 c.fillStyle='#202020';rr(c,x-6.8*s,y-13.5*s,5*s,3.4*s,1.2*s);c.fill();rr(c,x+1.8*s,y-13.5*s,5*s,3.4*s,1.2*s);c.fill();
 poly(c,[[x-7.2*s,y-4*s],[x-1.2*s,y-4*s],[x-.6*s,y],[x-8.6*s,y]],K);poly(c,[[x+1.2*s,y-4*s],[x+7.2*s,y-4*s],[x+8.6*s,y],[x+.6*s,y]],K);
 c.fillStyle='#1b1915';c.fillRect(x-8.2*s,y-24*s,16.4*s,2.4*s);c.fillStyle='#4b4b45';c.fillRect(x-1.2*s,y-23.8*s,2.4*s,2*s);
 poly(c,[[x-10.5*s,y-39.5*s],[x+10.5*s,y-39.5*s],[x+8.6*s,y-23*s],[x-8.6*s,y-23*s]],sh(J,Jd,x-10*s,x+10*s),o,.6);
 poly(c,[[x-7*s,y-38.5*s],[x+7*s,y-38.5*s],[x+6.6*s,y-25.5*s],[x-6.6*s,y-25.5*s]],sh(V,'#1f201b',x-7*s,x+7*s),o,.5);
 c.fillStyle='rgba(0,0,0,.38)';for(let i=0;i<3;i++)rr(c,x+(-6+i*4.2)*s,y-30.5*s,3.4*s,4.6*s,.6*s),c.fill();c.fillStyle='rgba(255,255,255,.08)';c.fillRect(x-7*s,y-38.5*s,14*s,1.2*s);
 poly(c,[[x-10.5*s,y-39*s],[x-14*s,y-36.5*s],[x-13*s,y-28.5*s],[x-9.5*s,y-30.5*s]],J,o,.5);poly(c,[[x-13*s,y-30.5*s],[x-9.5*s,y-31.5*s],[x-2*s,y-31*s],[x-3*s,y-27.8*s]],Jd,o,.5);
 poly(c,[[x+10.5*s,y-39*s],[x+13.5*s,y-36.5*s],[x+12.5*s,y-29.5*s],[x+9.5*s,y-31.5*s]],Jd,o,.5);poly(c,[[x+12.5*s,y-31.5*s],[x+10*s,y-32.5*s],[x+5*s,y-28.5*s],[x+7*s,y-26.5*s]],J,o,.5);
 c.lineCap='round';c.strokeStyle='#111';c.lineWidth=2.6*s;c.beginPath();c.moveTo(x+11*s,y-33.5*s);c.lineTo(x-9*s,y-29.5*s);c.stroke();c.lineWidth=1.1*s;c.beginPath();c.moveTo(x-9*s,y-29.5*s);c.lineTo(x-16*s,y-28.2*s);c.stroke();
 c.strokeStyle='#6b4423';c.lineWidth=2*s;c.beginPath();c.moveTo(x-3*s,y-30.6*s);c.lineTo(x-8*s,y-29.7*s);c.stroke();c.lineCap='butt';
 poly(c,[[x+8.5*s,y-34.5*s],[x+13.5*s,y-35.5*s],[x+14*s,y-31.8*s],[x+9.5*s,y-31.3*s]],'#6b4423');poly(c,[[x-.5*s,y-31*s],[x+2*s,y-31.5*s],[x+3.2*s,y-25*s],[x+.8*s,y-24.6*s]],'#151515');
 c.fillStyle=ct?'#26261f':'#3b3226';c.beginPath();c.arc(x-3.2*s,y-29.6*s,1.8*s,0,7);c.arc(x+6*s,y-27.6*s,1.8*s,0,7);c.fill();
 c.fillStyle=ct?'#b98c69':'#26221e';c.fillRect(x-2.2*s,y-42*s,4.4*s,3.5*s);const hy=y-45*s;
 if(ct){c.fillStyle=sh('#e0b28c','#a7775a',x-5*s,x+5*s);c.beginPath();c.ellipse(x,hy+.6*s,4.8*s,5.6*s,0,0,7);c.fill();
  c.fillStyle=sh('#55654c','#2c3729',x-6*s,x+6*s);c.beginPath();c.ellipse(x,hy-1.4*s,6.5*s,5.2*s,0,Math.PI,0);c.lineTo(x+6.6*s,hy-.4*s);c.lineTo(x-6.6*s,hy-.4*s);c.closePath();c.fill();c.strokeStyle=o;c.lineWidth=.5;c.stroke();
  c.fillStyle='#161616';c.fillRect(x-5.2*s,hy-.5*s,10.4*s,1.9*s);c.fillStyle='rgba(120,190,230,.85)';c.fillRect(x-3.8*s,hy-.2*s,3*s,1.3*s);c.fillRect(x+.8*s,hy-.2*s,3*s,1.3*s);c.fillStyle='#6d4f3c';c.fillRect(x-1.6*s,hy+3.4*s,3.2*s,.8*s)}
 else{c.fillStyle=sh('#3f3832','#1c1916',x-5*s,x+5*s);c.beginPath();c.ellipse(x,hy,5.1*s,5.9*s,0,0,7);c.fill();
  c.fillStyle='#c99a72';rr(c,x-3.8*s,hy-1.5*s,7.6*s,2.6*s,1.1*s);c.fill();c.fillStyle='#141414';c.fillRect(x-2.7*s,hy-.9*s,1.7*s,1.3*s);c.fillRect(x+1*s,hy-.9*s,1.7*s,1.3*s);
  c.fillStyle='#8a2f25';c.fillRect(x-5.1*s,hy-4.8*s,10.2*s,1.7*s);c.fillStyle='rgba(255,255,255,.07)';c.beginPath();c.ellipse(x-1.8*s,hy-2.5*s,1.6*s,2.4*s,0,0,7);c.fill()}
 c.restore();return hy}
/* sin arma en pantalla: el retroceso se ve en la mira */
let KICK=0;function gun(c,kick){KICK=kick||0}
function dust(c){blit(c,'dust',dustBG)}
function xh(c,x,y,col){col=col||'#3dff7f';y-=KICK*6;const g=3+KICK*3;c.lineCap='butt';for(const [w,cc] of [[4,'rgba(0,0,0,.85)'],[2,col]]){c.strokeStyle=cc;c.lineWidth=w;c.beginPath();c.moveTo(x-g-7,y);c.lineTo(x-g,y);c.moveTo(x+g,y);c.lineTo(x+g+7,y);c.moveTo(x,y-g-7);c.lineTo(x,y-g);c.moveTo(x,y+g);c.lineTo(x,y+g+7);c.stroke()}c.fillStyle=col;c.fillRect(x-.8,y-.8,1.6,1.6)}
function hud(c,ammo,hp){c.fillStyle='rgba(0,0,0,.42)';rr(c,6,178,58,17,3);c.fill();txt(c,'✚',12,191,'#fff',11,'left',700,false);txt(c,String(hp==null?100:hp),26,192,hp===0?R:'#fff',13,'left',800,false);
 txt(c,`${ammo==null?30:ammo} / 90`,312,193,'#fff',13,'right',800)}
function blood(c,x,y,u){if(u<=0||u>=1)return;c.fillStyle=`rgba(175,25,20,${1-u})`;for(let i=0;i<9;i++){const a=i*.7+.3,d=3+u*13*(.6+(i%3)*.25);c.beginPath();c.arc(x+Math.cos(a)*d,y+Math.sin(a)*d*.8,2.2*(1-u)+.6,0,7);c.fill()}}
function hs(c,x,y){c.fillStyle='rgba(0,0,0,.55)';rr(c,x-2,y-11,58,15,3);c.fill();txt(c,'HEADSHOT',x+27,y,'#fff',10.5,'center',800,false)}
function decal(c,x,y){c.fillStyle='rgba(255,238,205,.32)';c.beginPath();c.arc(x,y,4.2,0,7);c.fill();c.fillStyle='rgba(60,40,20,.35)';c.beginPath();c.arc(x+.4,y+.4,2.8,0,7);c.fill();c.fillStyle='#1a120a';c.beginPath();c.arc(x,y,1.7,0,7);c.fill();c.fillStyle='rgba(255,255,255,.35)';c.fillRect(x-1.6,y-1.6,.8,.8)}
function keys(c,x,y,on){[['W',24,0],['A',0,24],['S',24,24],['D',48,24]].forEach(([k,dx,dy])=>{const a=on.includes(k);c.fillStyle=a?G:'rgba(20,20,20,.72)';rr(c,x+dx,y+dy,21,21,3);c.fill();c.strokeStyle='rgba(255,255,255,.25)';c.lineWidth=1;c.stroke();txt(c,k,x+dx+10.5,y+dy+15,a?'#06140b':'#eee',12,'center',800,false)})}
function speed(c,v,ok){const x=118,y=148;c.fillStyle='rgba(0,0,0,.5)';rr(c,x,y,84,16,3);c.fill();c.fillStyle=ok?G:T_;c.fillRect(x+3,y+3,78*v,10);txt(c,`${Math.round(v*215)} u/s`,x+42,y+12.5,'#fff',10.5,'center',800,false);txt(c,'velocidad',x+42,y-3,'#ddd',9.5,'center',600)}

/* ---------- CS2: radar ---------- */
function radarBase(c,R){c.fillStyle='#0b0f13';c.fillRect(0,0,320,200);c.fillStyle=lg(c,0,8,0,192,[[0,'#3f464e'],[1,'#353b42']]);rr(c,8,8,304,184,6);c.fill();
 grain(c,R,8,8,304,184,7000,['rgba(255,255,255,.035)','rgba(0,0,0,.08)'],1.2);c.strokeStyle='rgba(255,255,255,.045)';c.lineWidth=1;for(let x=8;x<312;x+=16){c.beginPath();c.moveTo(x,8);c.lineTo(x,192);c.stroke()}for(let y=8;y<192;y+=16){c.beginPath();c.moveTo(8,y);c.lineTo(312,y);c.stroke()}}
function radar(c,walls,label){blit(c,'radar',radarBase);
 for(const w of walls){c.fillStyle='rgba(0,0,0,.35)';c.fillRect(w[0]+2,w[1]+2,w[2],w[3]);c.fillStyle=lg(c,w[0],w[1],w[0],w[1]+w[3],[[0,'#1d2228'],[1,'#15191e']]);c.fillRect(w[0],w[1],w[2],w[3]);c.strokeStyle='#7d8893';c.lineWidth=1.2;c.strokeRect(w[0]+.5,w[1]+.5,w[2]-1,w[3]-1)}
 if(label)txt(c,label,302,186,'rgba(255,255,255,.35)',10,'right',700,false)}
function pl(c,x,y,team,dir,dead,lab){const col=team==='ct'?CT:T_;
 if(!dead&&dir!=null){c.fillStyle=team==='ct'?'rgba(93,169,255,.17)':'rgba(232,176,75,.17)';c.beginPath();c.moveTo(x,y);c.arc(x,y,52,dir-.42,dir+.42);c.closePath();c.fill()}
 c.globalAlpha=dead?.5:1;c.fillStyle=col;c.beginPath();c.arc(x,y,6.5,0,7);c.fill();c.strokeStyle='#fff';c.lineWidth=1.5;c.stroke();
 if(!dead&&dir!=null){c.fillStyle='#fff';c.beginPath();c.arc(x+Math.cos(dir)*4,y+Math.sin(dir)*4,1.6,0,7);c.fill()}c.globalAlpha=1;
 if(dead){c.strokeStyle=R;c.lineWidth=2.5;c.beginPath();c.moveTo(x-6,y-6);c.lineTo(x+6,y+6);c.moveTo(x+6,y-6);c.lineTo(x-6,y+6);c.stroke()}
 if(lab)txt(c,lab,x,y+19,'#e8eaed',10.5,'center',700)}
function tracer(c,x1,y1,x2,y2,col){c.strokeStyle=col||'#fff6c8';c.lineWidth=2;c.beginPath();c.moveTo(x1,y1);c.lineTo(x2,y2);c.stroke()}
const ang=(x1,y1,x2,y2)=>Math.atan2(y2-y1,x2-x1);

/* ---------- Aim Lab ---------- */
function roomBG(c,R){c.fillStyle='#070b16';c.fillRect(0,0,320,200);
 poly(c,[[0,0],[320,0],[268,24],[52,24]],lg(c,0,0,0,24,[[0,'#0e1630'],[1,'#121c3a']]));
 for(const x of [96,160,224]){c.fillStyle='rgba(200,235,255,.85)';const k=(x-160)/160;poly(c,[[x-16+k*8,6],[x+16+k*8,6],[x+12+k*4,14],[x-12+k*4,14]],'rgba(215,240,255,.9)');const g=c.createRadialGradient(x,14,2,x,30,70);g.addColorStop(0,'rgba(140,210,255,.22)');g.addColorStop(1,'rgba(140,210,255,0)');c.fillStyle=g;c.fillRect(0,0,320,120)}
 poly(c,[[0,0],[52,24],[52,142],[0,200]],lg(c,0,0,52,0,[[0,'#0a1124'],[1,'#13203f']]));poly(c,[[320,0],[268,24],[268,142],[320,200]],lg(c,268,0,320,0,[[0,'#13203f'],[1,'#0a1124']]));
 c.fillStyle=lg(c,0,24,0,142,[[0,'#17254a'],[1,'#101a36']]);c.fillRect(52,24,216,118);
 c.strokeStyle='rgba(90,210,255,.13)';c.lineWidth=.8;for(let x=52;x<=268;x+=21.6){c.beginPath();c.moveTo(x,24);c.lineTo(x,142);c.stroke()}for(let y=24;y<=142;y+=19.7){c.beginPath();c.moveTo(52,y);c.lineTo(268,y);c.stroke()}
 c.strokeStyle='rgba(90,210,255,.08)';for(let i=1;i<6;i++){const y=24+i*19.7,f=(y-24)/118;c.beginPath();c.moveTo(0,y*1.0+f*58-0);c.lineTo(52,y);c.stroke();c.beginPath();c.moveTo(268,y);c.lineTo(320,y+f*58);c.stroke()}
 poly(c,[[52,142],[268,142],[320,200],[0,200]],lg(c,0,142,0,200,[[0,'#0f1a35'],[1,'#070c1a']]));
 c.strokeStyle='rgba(90,210,255,.12)';for(let x=52;x<=268;x+=21.6){c.beginPath();c.moveTo(x,142);c.lineTo(160+(x-160)*2.5,200);c.stroke()}for(const y of [148,156,167,182]){c.beginPath();c.moveTo(0,y);c.lineTo(320,y);c.stroke()}
 c.fillStyle=lg(c,0,142,0,156,[[0,'rgba(120,200,255,.10)'],[1,'rgba(120,200,255,0)']]);c.fillRect(0,142,320,14);
 c.strokeStyle='rgba(120,220,255,.35)';c.lineWidth=1;c.strokeRect(52.5,24.5,215,117);
 const v=c.createRadialGradient(160,90,70,160,100,210);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(0,0,0,.55)');c.fillStyle=v;c.fillRect(0,0,320,200)}
function room(c){blit(c,'alroom',roomBG)}
function orb(c,x,y,r,red,a){c.globalAlpha=a==null?1:a;
 if(y<142){const ry=142+(142-y)*.32;c.fillStyle=red?'rgba(255,80,80,.10)':'rgba(80,220,255,.12)';c.beginPath();c.ellipse(x,ry,r*.9,r*.35,0,0,7);c.fill()}
 const h=c.createRadialGradient(x,y,r*.6,x,y,r*2.6);h.addColorStop(0,red?'rgba(255,80,80,.38)':'rgba(80,220,255,.38)');h.addColorStop(1,'rgba(0,0,0,0)');c.fillStyle=h;c.beginPath();c.arc(x,y,r*2.6,0,7);c.fill();
 const g=c.createRadialGradient(x-r*.38,y-r*.42,r*.08,x,y,r);g.addColorStop(0,red?'#fff0f0':'#f2feff');g.addColorStop(.35,red?'#ff7272':'#6fe4ff');g.addColorStop(.85,red?'#b42020':'#1886bd');g.addColorStop(1,red?'#6e1010':'#0d4f75');c.fillStyle=g;c.beginPath();c.arc(x,y,r,0,7);c.fill();
 c.strokeStyle=red?'rgba(255,170,170,.6)':'rgba(170,240,255,.6)';c.lineWidth=.7;c.beginPath();c.arc(x,y,r-.4,Math.PI*.15,Math.PI*.85);c.stroke();
 c.fillStyle='rgba(255,255,255,.85)';c.beginPath();c.ellipse(x-r*.35,y-r*.42,r*.22,r*.14,-.6,0,7);c.fill();c.globalAlpha=1}
function axh(c,x,y){c.fillStyle='#000';c.beginPath();c.arc(x,y,2.6,0,7);c.fill();c.fillStyle='#fff';c.beginPath();c.arc(x,y,1.5,0,7);c.fill();c.strokeStyle='rgba(255,255,255,.85)';c.lineWidth=1.2;c.beginPath();c.moveTo(x-8,y);c.lineTo(x-5,y);c.moveTo(x+5,y);c.lineTo(x+8,y);c.moveTo(x,y-8);c.lineTo(x,y-5);c.moveTo(x,y+5);c.lineTo(x,y+8);c.stroke()}
function pop(c,x,y,r,u){if(u<=0||u>=1)return;c.strokeStyle=`rgba(120,230,255,${1-u})`;c.lineWidth=2;c.beginPath();c.arc(x,y,r+u*14,0,7);c.stroke();c.fillStyle=`rgba(160,240,255,${1-u})`;for(let i=0;i<8;i++){const a=i*Math.PI/4,d=r+u*18;c.beginPath();c.arc(x+Math.cos(a)*d,y+Math.sin(a)*d,1.6*(1-u)+.4,0,7);c.fill()}}
function missX(c,x,y){c.strokeStyle=R;c.lineWidth=2;c.beginPath();c.moveTo(x-4,y-4);c.lineTo(x+4,y+4);c.moveTo(x+4,y-4);c.lineTo(x-4,y+4);c.stroke()}
function alhud(c,hits,shots,label){const p=shots?Math.round(100*hits/shots):100;c.fillStyle='rgba(0,0,0,.45)';rr(c,112,178,96,17,3);c.fill();
 txt(c,`${label||'Precisión'} ${p}%`,160,190.5,p>=85?'#7ff0c0':p>=60?'#ffd27a':'#ff8a8a',11,'center',800,false);txt(c,'0:42',312,193,'#cfe8ff',11,'right',700)}
/* secuencia de objetivos: bueno = frena y clic encima; malo 'early' = clic en movimiento; malo 'over' = se pasa y corrige */
function seq(c,t,bad,o){room(c);const L=o.T,n=L.length,sl=1/n,k=Math.min(n-1,Math.floor(t/sl)),u=(t-k*sl)/sl;
 const mode=bad?o.bad:'good',ck=mode==='early'?.24:mode==='over'?.68:.56;
 const mv=uu=>mode==='good'?eo5(sg(uu,0,.45)):mode==='early'?eo(sg(uu,0,.42)):(uu<.32?1.24*sg(uu,0,.32):lp(1.24,1,eo(sg(uu,.32,.6))));
 const res=L.map((p,j)=>{const pr=j?L[j-1]:o.start,m=mv(ck),x=lp(pr[0],p[0],m),y=lp(pr[1],p[1],m);return {x,y,hit:Math.hypot(x-p[0],y-p[1])<=p[2]+.5}});
 let hits=0,shots=0;for(let j=0;j<k;j++){shots++;hits+=res[j].hit}if(u>ck){shots++;hits+=res[k].hit}
 const vis=o.vis||1;for(let j=k;j<Math.min(n,k+vis);j++){const p=L[j];if(j===k&&u>ck&&res[k].hit){pop(c,p[0],p[1],p[2],sg(u,ck,ck+.3));continue}orb(c,p[0],p[1],p[2],false,j===k?1:.85)}
 if(u>ck&&!res[k].hit)missX(c,res[k].x,res[k].y);
 const pr=k?L[k-1]:o.start,p=L[k],m=mv(Math.min(u,u>ck&&mode!=='good'?1:u));
 if(o.trail){c.strokeStyle=bad?'rgba(255,90,90,.45)':'rgba(31,203,106,.5)';c.lineWidth=1.6;c.beginPath();for(let i=0;i<=24;i++){const uu=Math.min(u,i/24*Math.max(u,.01)),mm=mv(uu);const X=lp(pr[0],p[0],mm),Y=lp(pr[1],p[1],mm);i?c.lineTo(X,Y):c.moveTo(X,Y)}c.stroke()}
 axh(c,lp(pr[0],p[0],m),lp(pr[1],p[1],m));alhud(c,hits,shots);
 cap(c,mode==='good'?(u<ck?(o.cg||'Vas al objetivo y frenas'):'Clic con la mira quieta'):mode==='early'?(u<ck?'Vas demasiado rápido…':'Clic en movimiento: fallo'):(u<.6?'Te pasas del objetivo…':'…y tienes que volver'),!bad);return {k,u,ck}}

/* ---------- escenas ---------- */
const D={
strafe(c,t,bad){dust(c);let v,keysOn,ts;
 if(!bad){keysOn=t>.05&&t<.45?['D']:t>=.45&&t<.5?['A']:[];ts=.52;v=t<.05?0:t<.3?eo(sg(t,.05,.3)):t<.45?1:t<.5?1-sg(t,.45,.5):0}
 else{keysOn=t>.05&&t<.62?['D']:[];ts=.4;v=t<.05?0:t<.3?eo(sg(t,.05,.3)):t<.62?1:1-eo(sg(t,.62,.92))}
 const dead=!bad&&t>ts?sg(t,ts+.02,ts+.18):0,hy=agent(c,214,128,1.25,'ct',1,dead);
 if(t>ts&&bad)decal(c,232,hy-16);
 if(!bad)blood(c,214,72,sg(t,ts,ts+.2));
 c.strokeStyle=v<.12?'rgba(61,255,127,.7)':'rgba(232,176,75,.85)';c.lineWidth=1.3;c.beginPath();c.arc(214,72,3+v*22,0,7);c.stroke();
 gun(c,t>ts&&t<ts+.06?1-sg(t,ts,ts+.06):0,v*5*Math.sin(t*40),t>ts&&t<ts+.035);
 hud(c,t>ts?29:30);keys(c,10,126,keysOn);speed(c,v,v<.12);xh(c,214,72);
 if(t>ts&&!bad)hs(c,232,60);if(t>ts&&bad)txt(c,'Fallo',244,52,R,13,'left',800);
 cap(c,!bad?(t<.45?'1. Te mueves con D':t<.5?'2. Sueltas D y tocas A':t<ts?'3. Velocidad 0':'3. Disparas parado'):(t<ts?'Te mueves con D':'Disparas aún moviéndote'),!bad)},
first(c,t,bad){dust(c);const hyH=128-45*1.25,dead=!bad&&t>.47?sg(t,.49,.66):0;agent(c,205,128,1.25,'ct',1,dead);
 const fx=tt=>!bad?lp(70,205,eo(sg(tt,.1,.42))):tt<.32?lp(70,224,sg(tt,.1,.32)):lp(224,207,sg(tt,.32,.5));
 let shots=0,kick=0,fl=false;
 if(!bad){if(t>.46){shots=1;blood(c,205,hyH,sg(t,.46,.66))}kick=t>.46&&t<.52?1-sg(t,.46,.52):0;fl=t>.46&&t<.49}
 else for(let k=0;k<7;k++){const ts=.22+k*.045;if(t>ts){shots++;decal(c,fx(ts)+(k%2?3:-3)*(1+k*.3),hyH+16-k*7)}if(t>ts&&t<ts+.03){kick=.8;fl=true}}
 gun(c,kick,0,fl);hud(c,30-shots);xh(c,fx(t),hyH);if(!bad&&t>.46)hs(c,222,hyH-12);
 cap(c,!bad?(t<.42?'Llevas la mira a la cabeza':'Frenas y un solo clic'):'Disparas en movimiento y haces spray',!bad)},
over(c,t,bad){dust(c);const A=[100,130,1.05],B=[226,124,1.1],ck=bad?.62:.5;
 agent(c,A[0],A[1],A[2],'ct');const hb=B[1]-45*B[2],ha=A[1]-45*A[2];agent(c,B[0],B[1],B[2],'ct',1,t>ck?sg(t,ck+.02,ck+.2):0);
 const u=tt=>!bad?eo5(sg(tt,.1,.45)):tt<.33?1.22*sg(tt,.1,.33):lp(1.22,1,eo(sg(tt,.33,.55))),P=tt=>[lp(A[0],B[0],u(tt)),lp(ha,hb,u(tt))];
 c.strokeStyle=bad?'rgba(255,77,77,.55)':'rgba(61,255,127,.55)';c.lineWidth=2;c.beginPath();for(let i=0;i<=40;i++){const q=P(Math.min(t,.1+(i/40)*(ck-.1)));i?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1])}c.stroke();
 blood(c,B[0],hb,sg(t,ck,ck+.2));gun(c,t>ck&&t<ck+.06?1-sg(t,ck,ck+.06):0,0,t>ck&&t<ck+.035);hud(c,t>ck?29:30);
 const q=P(Math.min(t,ck));xh(c,q[0],q[1]);if(t>ck)txt(c,bad?'~600 ms':'~400 ms',B[0],hb+40,bad?R:'#7dffb0',13,'center',800);
 cap(c,!bad?'Rápido, frenas y paras encima':'Te pasas y tienes que volver',!bad)},
placement(c,t,bad){const off=(t*90)%28;blit(c,'corrB',corrBack);
 const tE=bad?.62:.56,ex=lp(268,238,sg(t,.42,.55)),hd=!bad&&t>tE?sg(t,tE+.02,tE+.18):0;
 const ehy=agent(c,ex,140,.95,'t',1,hd);blit(c,'corrF',corrFront);
 c.strokeStyle='rgba(255,240,210,.10)';c.lineWidth=1;for(let i=0;i<6;i++){const f=((i*28+off)%168)/168,xl=105-105*f;c.beginPath();c.moveTo(xl,40-40*f);c.lineTo(xl,140+60*f);c.stroke()}
 let ax,ay;if(!bad){ax=246;ay=ehy}else{const r=eo(sg(t,.5,.78));ax=lp(160,ex,r);ay=lp(158,ehy,r)}
 if(!bad)blood(c,ex,ehy,sg(t,tE,tE+.2));
 gun(c,!bad&&t>tE&&t<tE+.06?1-sg(t,tE,tE+.06):0,3*Math.sin(t*24),!bad&&t>tE&&t<tE+.035);
 if(bad&&t>tE){c.fillStyle=`rgba(200,0,0,${.45*(1-sg(t,tE+.15,.95))})`;c.fillRect(0,0,320,200)}
 hud(c,t>tE&&!bad?29:30,bad&&t>tE?0:100);xh(c,ax,ay);if(!bad&&t>tE)hs(c,180,ehy-14);if(bad&&t>tE)txt(c,'Te matan',160,110,'#fff',18,'center',800);
 cap(c,!bad?(t<.45?'Andas con la mira en la esquina':'Sale y solo haces clic'):(t<tE?'Vas mirando al suelo':'Subes tarde la mira'),!bad)},
spray(c,t,bad){dust(c);const hy=agent(c,108,128,1.25,'ct');
 const P=[[0,0],[1,5],[-1,12],[1,20],[2,29],[3,37],[2,44],[-5,49],[-12,52],[-17,54],[-12,56],[-2,57],[8,58],[16,58],[22,59]];
 const n=P.filter((_,k)=>t>.08+k*.03).length;
 for(let k=0;k<n;k++){const [dx,dy]=P[k],j=((k*37)%7-3)*.8;bad?decal(c,108+dx,hy-dy):decal(c,108+dx*.15+j,hy+3-dy*.08+j*.5)}
 const firing=n>0&&n<P.length;gun(c,firing?.6+.4*Math.sin(t*120):0,0,firing&&Math.sin(t*120)>0);hud(c,30-n);
 c.fillStyle='rgba(8,10,12,.72)';rr(c,218,30,94,118,6);c.fill();txt(c,'Tu ratón',265,45,'#ddd',11,'center',700,false);
 if(!bad){c.strokeStyle=G;c.lineWidth=2.4;c.beginPath();for(let k=0;k<Math.max(n,1);k++){const [dx,dy]=P[k];k?c.lineTo(265-dx*.9,56+dy*1.45):c.moveTo(265-dx*.9,56+dy*1.45)}c.stroke();const [dx,dy]=P[Math.max(n-1,0)];c.fillStyle=G;c.beginPath();c.arc(265-dx*.9,56+dy*1.45,4,0,7);c.fill()}
 else{c.fillStyle=R;c.beginPath();c.arc(265,56,4,0,7);c.fill();txt(c,'quieto',265,80,R,12,'center',800,false)}
 xh(c,108,hy,'rgba(61,255,127,.75)');cap(c,!bad?'Tiras hacia abajo y corriges':'Sin compensar: las balas suben',!bad)},
burst(c,t,bad){dust(c);const hy=agent(c,206,124,.78,'ct');let n=0,fire=false;
 if(!bad){let i=0;for(const b of [.1,.4,.7])for(let k=0;k<3;k++,i++){const ts=b+k*.03;if(t>ts){n++;decal(c,206+((i*13)%5-2),hy+3-k*2)}if(t>ts&&t<ts+.02)fire=true}
  if((t>.2&&t<.4)||(t>.5&&t<.7))txt(c,'pausa',206,hy-20,'#9ff0c4',12,'center',800)}
 else for(let i=0;i<14;i++){const ts=.1+i*.035;if(t>ts){n++;decal(c,206+((i*7)%9-4)*(1+i*.18),hy+6-i*5.5)}if(t>ts&&t<ts+.02)fire=true}
 gun(c,fire?.8:0,0,fire);hud(c,30-n);xh(c,206,hy,'rgba(61,255,127,.75)');cap(c,!bad?'2–3 balas, pausa, repites':'Spray entero desde lejos',!bad)},
prefire(c,t,bad){radar(c,[[8,8,140,128],[192,73,120,119],[8,180,304,12]],'mapa de prefire');
 const L=[[30,158],[170,158],[170,45],[300,45]],SP=[[176,112],[218,48],[290,45]],len=[140,113,130],tot=383,tk=.48;
 let u=sg(t,.05,.9);if(bad&&t>tk)u=sg(tk,.05,.9);let s=u*tot,leg=0;while(leg<2&&s>len[leg]){s-=len[leg];leg++}
 const a=L[leg],b=L[leg+1],f=Math.min(s/len[leg],1),px=lp(a[0],b[0],f),py=lp(a[1],b[1],f),dist=u*tot,passed=[len[0]+48,len[0]+len[1]+48,tot-12];
 c.setLineDash([4,4]);c.strokeStyle='rgba(255,255,255,.18)';c.lineWidth=1.5;c.beginPath();L.forEach((p,i)=>i?c.lineTo(p[0],p[1]):c.moveTo(p[0],p[1]));c.stroke();c.setLineDash([]);
 SP.forEach((p,i)=>{const ok=!bad&&dist>passed[i];c.fillStyle=ok?'rgba(31,203,106,.25)':'rgba(232,176,75,.18)';c.beginPath();c.arc(p[0],p[1],10,0,7);c.fill();c.strokeStyle=ok?G:T_;c.lineWidth=1.5;c.stroke();txt(c,ok?'✓':String(i+1),p[0],p[1]+4,ok?G:T_,11,'center',800,false)});
 let ax,ay;if(!bad){const nx=SP.findIndex((_,i)=>dist<=passed[i]);const q=SP[nx<0?2:nx];ax=q[0];ay=q[1]}else{ax=px+Math.sign(b[0]-a[0])*45;ay=py+Math.sign(b[1]-a[1])*45}
 if(bad&&t>tk-.02){pl(c,SP[1][0],SP[1][1],'t',ang(SP[1][0],SP[1][1],px,py));if(t>tk&&t<tk+.05)tracer(c,SP[1][0],SP[1][1],px,py,'#ff9c9c')}
 pl(c,px,py,'ct',ang(px,py,ax,ay),bad&&t>tk,'Tú');
 cap(c,!bad?'Apuntas a cada sitio antes de girar':(t<tk?'Vas mirando al frente':'El de la esquina te pilla'),!bad)},
peek(c,t,bad,awp){radar(c,[[96,52,34,96]],awp?'aim_botz con AWP':'');const E=[270,100];
 const x=!bad?(t<.1?72:t<.25?lp(72,150,eo(sg(t,.1,.25))):t<.35?150:lp(150,72,eo(sg(t,.35,.5)))):(t<.1?72:lp(72,150,eo(sg(t,.1,.25))));
 const aim=bad?[E[0],116]:E,ed=!bad&&t>.3,yd=bad&&t>.45;
 if(t>.3&&t<.35)tracer(c,x,100,aim[0]+12,aim[1]+(bad?2:0));if(bad&&t>.45&&t<.5)tracer(c,E[0],E[1],x,100,'#ff9c9c');
 pl(c,E[0],E[1],'t',Math.PI,ed,'Rival');pl(c,x,100,'ct',ang(x,100,aim[0],aim[1]),yd,'Tú');txt(c,'cobertura',113,166,'#9aa4ad',10,'center',700,false);
 cap(c,!bad?(t<.3?'Sales con la mira puesta':t<.35?(awp?'Un tiro':'Frenas y disparas'):'Vuelves a cubierto'):(t<.45?'Fallas y te quedas fuera':'Te mata desde lejos'),!bad)},
awp(c,t,bad){D.peek(c,t,bad,true)},
hold(c,t,bad){radar(c,[[160,8,86,88]]);const tsh=.44,tk=.58,eyAt=tt=>lp(40,118,sg(tt,.15,.5)),Y=[52,112];
 const ey=eyAt(bad?(t>tk?tk:t):(t>tsh?tsh:t));
 let ax,ay;if(!bad){ax=226;ay=112}else{const r=eo(sg(t,.42,.7));ax=lp(250,225,r);ay=lp(178,ey,r)}
 if(!bad&&t>tsh&&t<tsh+.05)tracer(c,Y[0],Y[1],225,ey);if(bad&&t>tk&&t<tk+.05)tracer(c,225,ey,Y[0],Y[1],'#ff9c9c');
 if(ey>96)pl(c,225,ey,'t',ang(225,ey,Y[0],Y[1]),!bad&&t>tsh,'Rival');
 c.fillStyle='#181c21';c.fillRect(160,8,86,88);c.strokeStyle='#6b7680';c.strokeRect(160.5,8.5,85,87);
 pl(c,Y[0],Y[1],'ct',ang(Y[0],Y[1],ax,ay),bad&&t>tk,'Tú');
 if(!bad&&t<tsh){c.setLineDash([3,3]);c.strokeStyle='rgba(61,255,127,.8)';c.beginPath();c.arc(226,112,7,0,7);c.stroke();c.setLineDash([])}
 cap(c,!bad?(t<tsh?'Tu mira ya está donde va a salir':'Sale y solo haces clic'):(t<tk?'Tu mira está en otro sitio':'Giras tarde: te mata él'),!bad)},
trade(c,t,bad){radar(c,[[122,30,22,125]]);const E=[275,72],yd=t>.3,ed=!bad&&t>.5,yx=t<.1?100:lp(100,165,eo(sg(t,.1,.22)));
 let mx,my;if(!bad){mx=t<.36?98:lp(98,165,eo(sg(t,.36,.46)));my=128}else{mx=lp(25,95,sg(t,.36,.95));my=lp(182,132,sg(t,.36,.95))}
 if(t>.3&&t<.35)tracer(c,E[0],E[1],yx,88,'#ff9c9c');if(!bad&&t>.5&&t<.55)tracer(c,mx,my,E[0],E[1]);
 c.setLineDash([4,4]);c.strokeStyle=bad?'rgba(255,77,77,.7)':'rgba(61,255,127,.7)';c.lineWidth=1.2;c.beginPath();c.moveTo(yx,88);c.lineTo(mx,my);c.stroke();c.setLineDash([]);
 pl(c,E[0],E[1],'t',ang(E[0],E[1],yx,88),ed,'Rival');pl(c,yx,88,'ct',0,yd,'Tú');pl(c,mx,my,'ct',ang(mx,my,E[0],E[1]),false,'Compañero');
 cap(c,!bad?(t<.3?'Asomas con tu compañero cerca':t<.5?'Te matan…':'…y él te tradea'):(t<.3?'Asomas solo':'Está lejos: nadie te tradea'),!bad)},
grid(c,t,bad){seq(c,t,bad,{start:[160,83],vis:3,cg:'De uno a otro sin parar del todo',bad:'early',T:[[120,50,10],[200,116,10],[160,83,10],[200,50,10],[120,116,10],[160,50,10]]})},
six(c,t,bad){seq(c,t,bad,{start:[160,83],vis:6,bad:'early',trail:true,T:[[96,52,6.5],[214,64,6.5],[140,118,6.5],[238,112,6.5],[178,44,6.5],[110,94,6.5]]})},
micro(c,t,bad){seq(c,t,bad,{start:[160,83],vis:1,bad:'over',trail:true,T:[[150,74,3.6],[171,80,3.6],[158,95,3.6],[176,68,3.6],[145,88,3.6]]})},
spider(c,t,bad){seq(c,t,bad,{start:[160,83],vis:1,bad:'over',trail:true,T:[[86,44,7],[160,83,9],[244,122,7],[160,83,9],[232,46,7],[160,83,9]]})},
strafetrack(c,t,bad){room(c);const tx=tt=>160+92*Math.sin(tt*Math.PI*2*1.5),y=88;
 const x=!bad?tx(t-.005):tx(t-((t*7)%1)*.09)+(((t*7)%1)<.15?16*Math.sign(Math.cos(t*Math.PI*3)):0);
 c.fillStyle='rgba(0,0,0,.25)';c.beginPath();c.ellipse(tx(t),141,12,3,0,0,7);c.fill();
 const on=Math.abs(x-tx(t))<10;orb(c,tx(t),y,10);if(on){c.strokeStyle='#fff';c.lineWidth=2;c.beginPath();c.arc(tx(t),y,13,0,7);c.stroke()}
 let inn=0;for(let i=0;i<60;i++){const tt=t*i/60,xx=!bad?tx(tt-.005):tx(tt-((tt*7)%1)*.09)+(((tt*7)%1)<.15?16*Math.sign(Math.cos(tt*Math.PI*3)):0);inn+=Math.abs(xx-tx(tt))<10}
 axh(c,x,y);alhud(c,inn,60,'En el objetivo');txt(c,on?'Pegado':'Despegado',160,122,on?'#7ff0c0':'#ff8a8a',13,'center',800);
 cap(c,!bad?'Sigues el objetivo pegado':'Vas a tirones',!bad)},
detect(c,t,bad){room(c);const S=[{ok:[214,60],no:[[120,70],[168,116]]},{ok:[104,112],no:[[150,52],[226,104]]},{ok:[236,96],no:[[176,64],[110,58]]}];
 const n=S.length,sl=1/n,k=Math.min(n-1,Math.floor(t/sl)),u=(t-k*sl)/sl,wrong=bad&&k===1,s=S[k],start=k?(bad&&k===2?S[1].no[0]:S[k-1].ok):[160,83];
 const goal=wrong?s.no[0]:s.ok,ck=.58,m=eo5(sg(u,.12,.5)),x=lp(start[0],goal[0],m),y=lp(start[1],goal[1],m);
 const done=u>ck;if(!(done&&!wrong))orb(c,s.ok[0],s.ok[1],8);s.no.forEach((p,i)=>{if(!(done&&wrong&&i===0))orb(c,p[0],p[1],8,true)});
 if(done)pop(c,goal[0],goal[1],8,sg(u,ck,ck+.3));if(done&&wrong)txt(c,'Era rojo',goal[0],goal[1]-16,R,13,'center',800);
 let hits=0,shots=0;for(let j=0;j<k;j++){shots++;hits+=!(bad&&j===1)}if(done){shots++;hits+=!wrong}
 axh(c,x,y);alhud(c,hits,shots);cap(c,!bad?'Solo disparas al azul':(wrong?'Disparas al primero que ves':'Vas bien… hasta que fallas'),!bad||!wrong)},
reflex(c,t,bad){room(c);const L=[[212,58],[104,110],[230,118]],n=L.length,sl=1/n,k=Math.min(n-1,Math.floor(t/sl)),u=(t-k*sl)/sl,p=L[k],C=[160,83];
 const vis=u>.15,r=lp(10,5,sg(u,.15,.85)),late=bad&&k===2,ck=late?2:bad?.72:.55;
 const m=!bad?eo5(sg(u,.2,.5)):(u<.4?0:u<.58?1.25*sg(u,.4,.58):lp(1.25,1,eo(sg(u,.58,.7)))),x=lp(C[0],p[0],m),y=lp(C[1],p[1],m),done=u>ck;
 if(vis&&!done&&!(late&&u>.66))orb(c,p[0],p[1],r);if(done)pop(c,p[0],p[1],r,sg(u,ck,ck+.25));if(late&&u>.66)txt(c,'Demasiado tarde',p[0],p[1]-14,R,12.5,'center',800);
 let hits=0,shots=0;for(let j=0;j<k;j++){shots++;hits+=!(bad&&j===2)}if(done){shots++;hits++}if(late&&u>.66)shots++;
 axh(c,x,y);alhud(c,hits,shots);cap(c,!bad?(vis?'Sale y vas directo':'Esperas en el centro'):(u<.4&&vis?'Dudas…':'Te pasas y corriges'),!bad)}
};

/* ---------- modal ---------- */
const css=`.gx{position:fixed;inset:0;z-index:60;background:#0b0b0b;overflow-y:auto;-webkit-overflow-scrolling:touch}
.gx[hidden]{display:none}.gxin{max-width:1240px;margin:0 auto;padding:18px 16px 48px}
.gxh{display:flex;align-items:center;gap:12px;position:sticky;top:0;background:rgba(8,8,8,.97);padding:10px 0;z-index:2}
.gxh h2{margin:0;font-size:24px;flex:1}.gxx{all:unset;cursor:pointer;width:42px;height:42px;display:grid;place-items:center;border:1px solid #333;border-radius:4px;font-size:20px}
.gxx:hover{border-color:var(--acc)}.gxx:focus-visible,.gxs button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.gxc{color:var(--mut);margin:0 0 8px;font-size:14px}
.gxsec{display:flex;align-items:center;flex-wrap:wrap;gap:6px 10px;margin:22px 0 12px}.gxsec h3{margin:0;font-size:19px;white-space:nowrap}.gxsec p{margin:0;color:var(--mut);font-size:13.5px}
.gxtag{font-size:12px;font-weight:700;padding:3px 8px;border-radius:3px;letter-spacing:.02em}.gxtag.cs2{background:#3a2e14;color:#f0c46a}.gxtag.al{background:#0f2a3a;color:#6fd8ff}
.gxg{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,380px),1fr));gap:14px}
.gxe{background:#161616;border:1px solid var(--line2);border-radius:6px;padding:14px;display:flex;flex-direction:column;gap:10px}
.gxe.cs2{border-top:3px solid #b8892f}.gxe.al{border-top:3px solid #2aa7d6}
.gxe header{display:flex;align-items:baseline;justify-content:space-between;gap:8px;flex-wrap:wrap}.gxe h4{margin:0;font-size:19px}.gxe header span{font-size:12.5px;color:var(--mut)}
.gxv{position:relative;border-radius:4px;overflow:hidden;aspect-ratio:16/10;background:#111;cursor:pointer}
.gxv canvas{width:100%;height:100%;display:block}.gxv .pz{position:absolute;right:8px;top:8px;font-size:12px;background:rgba(0,0,0,.65);padding:2px 8px;border-radius:4px;display:none}.gxv.paused .pz{display:block}
.gxs{display:grid;grid-template-columns:1fr 1fr;border:1px solid #333;border-radius:4px;overflow:hidden}
.gxs button{all:unset;cursor:pointer;text-align:center;padding:10px 0;font-weight:600;font-size:14px}
.gxs button[aria-pressed=true].ok{background:var(--acc);color:#0E0E0E}.gxs button[aria-pressed=true].ko{background:var(--bad);color:#fff}
.gxe ol{margin:0;padding-left:20px;font-size:14px;color:var(--sub)}.gxe li{margin:2px 0}.gxm{margin:0;font-size:13.5px;color:var(--bad)}
.gxt2{display:grid;grid-template-columns:1fr 1fr;border:1px solid #333;border-radius:4px;overflow:hidden}
.gxt2 button{all:unset;cursor:pointer;text-align:center;padding:8px 0;font-weight:700;font-size:13.5px;color:var(--mut)}.gxt2 button[aria-pressed=true]{background:#262626;color:#fff}
.gxt2 button:focus-visible,.gxyt:focus-visible,.gxy2:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.gxnote{font-size:12px;color:var(--mut);margin:0}
.gxvid{position:relative;border-radius:4px;overflow:hidden;aspect-ratio:16/10;background:#111}.gxvid canvas{width:100%;height:100%;display:block}
.gxbig{all:unset;cursor:pointer;position:absolute;inset:0;display:grid;place-items:center;background:rgba(0,0,0,.28)}.gxbig[hidden]{display:none}
.gxbig span{width:64px;height:64px;border-radius:50%;background:var(--acc);display:grid;place-items:center;box-shadow:0 6px 24px rgba(0,0,0,.5)}.gxbig span::after{content:"";border-left:20px solid #0E0E0E;border-top:12px solid transparent;border-bottom:12px solid transparent;margin-left:5px}
.gxbig:focus-visible span{outline:3px solid #fff;outline-offset:3px}
.gxbar{position:absolute;left:0;right:0;bottom:0;height:4px;background:rgba(255,255,255,.15)}.gxbar i{display:block;height:100%;width:0;background:var(--acc)}
.gxsub{margin:0;min-height:44px;background:#0f0f0f;border:1px solid #262626;border-radius:4px;padding:8px 10px;font-size:14.5px;line-height:1.4;color:#fff}
.gxctl{display:flex;align-items:center;gap:8px}.gxctl>button{all:unset;cursor:pointer;width:38px;height:34px;display:grid;place-items:center;border:1px solid #333;border-radius:4px;font-size:14px;flex:none}
.gxctl>button:focus-visible,.gxch button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}.gxvz[aria-pressed=false]{opacity:.45}
.gxch{display:flex;gap:4px;overflow-x:auto;flex:1;scrollbar-width:none}.gxch button{all:unset;cursor:pointer;white-space:nowrap;font-size:12px;font-weight:600;padding:7px 9px;border-radius:3px;background:#1d1d1d;color:var(--mut)}
.gxch button[aria-current=true]{background:#2b2b2b;color:#fff;box-shadow:inset 0 -2px 0 var(--acc)}.gxpv{display:flex;flex-direction:column;gap:8px}.gxpv[hidden],.gxan[hidden]{display:none}
.gxsep{margin:26px 0 0;font-size:15px;color:var(--mut);border-top:1px solid var(--line2);padding-top:14px}`;
let root,cards=[],raf=0,last=null;
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
function build(){if(root)return;const st=document.createElement('style');st.textContent=css;document.head.appendChild(st);
 root=document.createElement('div');root.className='gx';root.hidden=true;root.setAttribute('role','dialog');root.setAttribute('aria-modal','true');root.setAttribute('aria-labelledby','gxt');
 root.innerHTML='<div class="gxin"><div class="gxh"><h2 id="gxt"></h2><button class="gxx" aria-label="Cerrar">✕</button></div><p class="gxc">Cada ejercicio tiene un vídeo explicado en español, con voz y subtítulos, y una animación con la versión bien y mal hecha. Todo funciona sin internet.</p><div class="gxb2"></div></div>';
 document.body.appendChild(root);
 root.addEventListener('click',e=>{if(e.target.closest('.gxx')||e.target===root){cerrar();return}
  const b=e.target.closest('.gxs button');if(b){const o=cards.find(k=>k.el.contains(b));o.bad=b.classList.contains('ko');o.el.querySelectorAll('.gxs button').forEach(x=>x.setAttribute('aria-pressed',x===b));o.start=performance.now();if(!o.play)draw(o,EX[o.id].k);return}
  const tb=e.target.closest('.gxt2 button');if(tb){const el=tb.closest('.gxe'),o=cards.find(k=>k.el===el),a=tb.dataset.tab==='a';el.querySelectorAll('.gxt2 button').forEach(x=>x.setAttribute('aria-pressed',x===tb));el.querySelector('.gxpv').hidden=a;el.querySelector('.gxan').hidden=!a;if(o){if(a){if(o.pl)vPause(o);size(o);o.start=performance.now();draw(o,o.play?0:EX[o.id].k)}else{vsize(o);vDraw(o)}}return}
  const vb=e.target.closest('.gxbig,.gxpp');if(vb){const o=cards.find(k=>k.el.contains(vb));o.pl?vPause(o):vPlay(o);return}
  const ch=e.target.closest('.gxch button');if(ch){const o=cards.find(k=>k.el.contains(ch));vStart(o,+ch.dataset.sc);if(!o.pl)vPlay(o);else say(o,o.sub.textContent);vDraw(o);return}
  const vz=e.target.closest('.gxvz');if(vz){const o=cards.find(k=>k.el.contains(vz));o.voz=!o.voz;vz.setAttribute('aria-pressed',o.voz);if(!o.voz){hush();o.done=true}else if(o.pl)say(o,o.sub.textContent);return}
  const v=e.target.closest('.gxv');if(v){const o=cards.find(k=>k.el.contains(v));if(o.play){o.fz=cur(o,performance.now());o.play=false}else{o.play=true;o.start=performance.now()-o.fz*EX[o.id].P*1000}v.classList.toggle('paused',!o.play);if(!o.play)draw(o,o.fz)}});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&root&&!root.hidden)cerrar()})}
function size(o){const r=o.cv.getBoundingClientRect(),d=Math.min(devicePixelRatio||1,2);o.cv.width=Math.round(r.width*d);o.cv.height=Math.round(r.height*d);o.sc=r.width/320*d}
function vsize(o){const r=o.vcv.getBoundingClientRect(),d=Math.min(devicePixelRatio||1,2);if(!r.width)return;o.vcv.width=Math.round(r.width*d);o.vcv.height=Math.round(r.height*d);o.vsc=r.width/320*d}
function cur(o,now){return((now-o.start)/1000%EX[o.id].P)/EX[o.id].P}
function draw(o,t){const c=o.ctx;c.setTransform(o.sc,0,0,o.sc,0,0);c.clearRect(0,0,320,200);c.save();D[o.id](c,t,o.bad);c.restore()}
let lastNow=0;function loop(now){const dt=lastNow?Math.min(.1,(now-lastNow)/1000):0;lastNow=now;for(const o of cards){if(!o.el.querySelector('.gxan').hidden){if(o.play&&o.sc&&o.vis)draw(o,cur(o,now))}else if(o.vsc&&o.pl){vTick(o,dt);vDraw(o)}}raf=requestAnimationFrame(loop)}
/* ---------- vídeo explicado: capítulos + subtítulos + voz ---------- */
function script(id){const e=EX[id],g=SCR[id]||{};const cap1=x=>x.charAt(0).toUpperCase()+x.slice(1);
 return [{k:'intro',lines:[e.t+'.',g.why||'']},{k:'anim',bad:false,sp:1,lines:e.s},{k:'anim',bad:true,sp:1,lines:[cap1(e.m.replace(/^Mal:\s*/,''))]},
  {k:'anim',bad:false,sp:.4,lines:[g.key||e.s[1]]},{k:'drill',lines:['Cómo entrenarlo.',g.drill||'']}].map(x=>({...x,lines:x.lines.filter(Boolean)}))}
const est=t=>Math.max(2.4,t.split(/\s+/).length*.4+.9);
let VOICE=null,voiceOK=false;
function pickVoice(){if(!window.speechSynthesis)return;const vs=speechSynthesis.getVoices();VOICE=vs.find(v=>/^es[-_]ES/i.test(v.lang))||vs.find(v=>/^es/i.test(v.lang))||null;voiceOK=!!VOICE}
if(window.speechSynthesis){pickVoice();speechSynthesis.addEventListener&&speechSynthesis.addEventListener('voiceschanged',pickVoice)}
function say(o,text){o.done=true;if(!o.voz||!voiceOK)return;o.done=false;try{speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.lang=VOICE.lang;u.voice=VOICE;u.rate=1.05;u.onend=u.onerror=()=>{if(o.utt===u)o.done=true};o.utt=u;speechSynthesis.speak(u)}catch(_){o.done=true}}
function hush(){try{window.speechSynthesis&&speechSynthesis.cancel()}catch(_){}}
function vStart(o,sc){o.si=sc;o.li=0;o.ss=o.vt;o.ls=o.vt;lineIn(o)}
function lineIn(o){const L=o.scr[o.si].lines[o.li]||'';o.sub.textContent=L;if(o.pl)say(o,L);else o.done=true;
 o.el.querySelectorAll('.gxch button').forEach((b,i)=>b.setAttribute('aria-current',i===o.si?'true':'false'))}
function vTick(o,dt){if(!o.pl)return;o.vt+=dt;const S=o.scr[o.si],L=S.lines[o.li],el=o.vt-o.ls,last=o.li===S.lines.length-1;
 let need=(o.voz&&voiceOK)?.9:est(L);if(last&&S.k==='anim'){const loop=EX[o.id].P/S.sp;need=Math.max(need,loop-(o.ls-o.ss))}
 if(el>=need&&o.done){if(!last){o.li++;o.ls=o.vt;lineIn(o)}else if(o.si<o.scr.length-1)vStart(o,o.si+1);else{vPause(o);vStart(o,0);o.ended=true;o.sub.textContent='Fin. Pulsa ▶ para verlo otra vez o elige un capítulo.'}}}
function vPlay(o){cards.forEach(k=>{if(k!==o&&k.pl)vPause(k)});o.pl=true;o.ended=false;o.el.querySelector('.gxbig').hidden=true;o.el.querySelector('.gxpp').textContent='❚❚';o.el.querySelector('.gxpp').setAttribute('aria-label','Pausar');say(o,o.sub.textContent);o.ls=o.vt}
function vPause(o){o.pl=false;hush();o.el.querySelector('.gxbig').hidden=false;o.el.querySelector('.gxpp').textContent='▶';o.el.querySelector('.gxpp').setAttribute('aria-label','Reproducir')}
function wrap(c,txt,x,y,w,lh){const ws=txt.split(' ');let line='';for(const wd of ws){const t=line?line+' '+wd:wd;if(c.measureText(t).width>w&&line){c.fillText(line,x,y);y+=lh;line=wd}else line=t}if(line)c.fillText(line,x,y);return y}
function vDraw(o){const c=o.vctx;c.setTransform(o.vsc,0,0,o.vsc,0,0);c.clearRect(0,0,320,200);c.save();const S=o.scr[o.si],e=EX[o.id],g=SCR[o.id]||{},al=e.w==='al',st=o.vt-o.ss;
 if(S.k==='anim'){const t=((st*S.sp)/e.P)%1;D[o.id](c,t,S.bad);const lab=S.bad?'ERROR TÍPICO':S.sp<1?'CÁMARA LENTA':'ASÍ SE HACE',col=S.bad?R:S.sp<1?'#5DA9FF':G;
  c.font='800 11px Barlow,sans-serif';const w=c.measureText(lab).width;c.fillStyle=col;rr(c,312-w-16,8,w+16,19,3);c.fill();c.fillStyle=S.bad||S.sp<1?'#fff':'#06140b';c.textAlign='right';c.fillText(lab,304,21.5)}
 else{const gr=c.createLinearGradient(0,0,320,200);gr.addColorStop(0,'#141414');gr.addColorStop(1,al?'#0b1a2a':'#1f1a10');c.fillStyle=gr;c.fillRect(0,0,320,200);
  c.fillStyle=al?'#2aa7d6':'#d4a23c';c.fillRect(22,30,4,S.k==='intro'?62:30);c.font='800 10.5px Barlow,sans-serif';c.textAlign='left';c.fillStyle=al?'#6fd8ff':'#f0c46a';c.fillText(S.k==='intro'?(al?'AIM LAB':'CS2')+' · '+e.sub.toUpperCase():'CÓMO ENTRENARLO',34,40);
  c.fillStyle='#fff';if(S.k==='intro'){c.font='800 24px Barlow,sans-serif';const y=wrap(c,e.t,34,66,262,26);c.font='500 12.5px Barlow,sans-serif';c.fillStyle='#cfcfcf';wrap(c,g.why||'',34,y+22,262,16)}
  else{c.font='700 15px Barlow,sans-serif';wrap(c,g.drill||'',34,66,262,20);c.font='500 11.5px Barlow,sans-serif';c.fillStyle='#9a9a9a';c.fillText('En la pestaña Animación puedes repetir solo el bien y el mal.',34,182)}}
 c.restore();const tot=o.scr.length,frac=(o.si+Math.min(1,(o.li+Math.min(1,(o.vt-o.ls)/est(S.lines[o.li]||'')))/S.lines.length))/tot;o.el.querySelector('.gxbar i').style.width=(frac*100).toFixed(1)+'%'}
function card(id){const e=EX[id];return `<article class="gxe ${e.w}" data-id="${id}"><header><h4>${e.t}</h4><span>${e.w==='al'?'Aim Lab':'CS2'} · ${e.sub}</span></header>
 <div class="gxt2"><button data-tab="v" aria-pressed="true">▶ Vídeo explicado</button><button data-tab="a" aria-pressed="false">Animación bien / mal</button></div>
 <div class="gxpv"><div class="gxvid"><canvas aria-label="Vídeo explicado: ${e.t}"></canvas><button class="gxbig" aria-label="Reproducir el vídeo"><span></span></button><div class="gxbar"><i></i></div></div>
 <p class="gxsub" aria-live="polite"></p>
 <div class="gxctl"><button class="gxpp" aria-label="Reproducir">▶</button><div class="gxch">${['Intro','Bien','Error','Lento','Entreno'].map((c,i)=>`<button data-sc="${i}" title="${['Intro','Así se hace','Error típico','Cámara lenta','Cómo entrenarlo'][i]}">${c}</button>`).join('')}</div><button class="gxvz" aria-pressed="true" title="Voz en español">🔊</button></div></div>
 <div class="gxan" hidden><div class="gxv${reduce?' paused':''}"><canvas aria-label="Animación: ${e.t}"></canvas><span class="pz">Pausado</span></div>
 <div class="gxs" style="margin-top:10px"><button class="ok" aria-pressed="true">Bien</button><button class="ko" aria-pressed="false">Mal</button></div></div><ol>${e.s.map(x=>`<li>${x}</li>`).join('')}</ol><p class="gxm">${e.m}</p></article>`}
function block(ids){const cs=ids.filter(i=>EX[i].w==='cs2'),al=ids.filter(i=>EX[i].w==='al');let h='';
 if(cs.length)h+=`<div class="gxsec"><span class="gxtag cs2">CS2</span><h3>En CS2</h3><p>En aim_botz, Deathmatch, mapas del Workshop o en partida</p></div><div class="gxg">${cs.map(card).join('')}</div>`;
 if(al.length)h+=`<div class="gxsec"><span class="gxtag al">AIM LAB</span><h3>En Aim Lab</h3><p>Con tu sensibilidad de CS2 y el FOV de CS2</p></div><div class="gxg">${al.map(card).join('')}</div>`;return h}
function abrir(ids,titulo,extra){build();ids=[...new Set(ids)].filter(i=>EX[i]);if(!ids.length)ids=ORDER.slice();
 const more=extra?ORDER.filter(i=>!ids.includes(i)):[];
 root.querySelector('#gxt').textContent=titulo||'Ejercicios explicados';
 root.querySelector('.gxb2').innerHTML=block(ids)+(more.length?`<p class="gxsep">${extra}</p>`+block(more):'');
 last=document.activeElement;root.hidden=false;document.body.style.overflow='hidden';
 if(window.IntersectionObserver){if(abrir.io)abrir.io.disconnect();abrir.io=new IntersectionObserver(es=>es.forEach(x=>{const o=cards.find(k=>k.cv===x.target);if(o)o.vis=x.isIntersecting}),{root})}
 cards=[...root.querySelectorAll('.gxe')].map(el=>{const cv=el.querySelector('.gxv canvas');const vcv=el.querySelector('.gxvid canvas');const o={id:el.dataset.id,el,cv,ctx:cv.getContext('2d'),bad:false,play:!reduce,start:performance.now(),fz:0,vis:true,vcv,vctx:vcv.getContext('2d'),vt:0,pl:false,voz:true,done:true,scr:script(el.dataset.id),sub:el.querySelector('.gxsub')};o.si=0;o.li=0;o.ss=0;o.ls=0;o.sub.textContent=o.scr[0].lines[0];if(!voiceOK)el.querySelector('.gxvz').title='Este equipo no tiene voz en español: solo subtítulos';if(abrir.io)abrir.io.observe(cv);return o});
 requestAnimationFrame(()=>{cards.forEach(o=>{if(!o.el.querySelector('.gxan').hidden){size(o);draw(o,o.play?0:EX[o.id].k)}else{vsize(o);vDraw(o)}});cancelAnimationFrame(raf);raf=requestAnimationFrame(loop)});
 if(document.fonts)document.fonts.ready.then(()=>cards.forEach(o=>{if(o.sc&&!o.play)draw(o,o.fz||EX[o.id].k);if(o.vsc&&!o.pl)vDraw(o)}));
 root.querySelector('.gxx').focus();root.scrollTop=0}
function cerrar(){if(!root)return;hush();root.hidden=true;document.body.style.overflow='';cancelAnimationFrame(raf);if(abrir.io)abrir.io.disconnect();cards=[];if(last&&last.focus)last.focus()}
addEventListener('resize',()=>{if(root&&!root.hidden)cards.forEach(o=>{if(o.el.querySelector('.gxan').hidden){vsize(o);vDraw(o);return}size(o);draw(o,o.play?cur(o,performance.now()):o.fz||EX[o.id].k)})});
window.AimGuia={para,abrir,cerrar,EX,ORDER,_draw:(id,t,bad,cv)=>{const c=(cv||document.getElementById('c')).getContext('2d');c.setTransform(cv?cv.width/320:4,0,0,cv?cv.width/320:4,0,0);D[id](c,t,bad)}};
})();
