"""Progreso: junta todas las partidas analizadas (y las sesiones de entreno) para ver la evolución día a día,
qué mejora, qué empeora, los fallos que más se repiten y el plan de ejercicios calculado con las partidas recientes."""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta

from .coaching import Drill, Issue, build_routine

# métrica: (clave, nombre, unidad, más es mejor, decimales, de dónde sale)
METRICS = [
    ("overall", "Nota global", "", True, 0),
    ("aim", "Aim", "", True, 0),
    ("mov", "Movimiento", "", True, 0),
    ("dec", "Decisiones", "", True, 0),
    ("kd", "K/D", "", True, 2),
    ("adr", "ADR", "", True, 0),
    ("hs", "Kills a la cabeza", "%", True, 0),
    ("first", "Primera bala", "%", True, 0),
    ("acc", "Precisión", "%", True, 0),
    ("moving", "Disparo sin frenar", "%", False, 0),
    ("ttd", "Tiempo hasta daño", " ms", False, 0),
    ("duel_win", "Duelos ganados", "%", True, 0),
    ("trade_pct", "Trades hechos", "%", True, 0),
    ("alone_pct", "Muertes sin apoyo", "%", False, 0),
    ("winrate", "Partidas ganadas", "%", True, 0),
]


def _f(x):
    try:
        x = float(x)
        return None if x != x else x
    except (TypeError, ValueError):
        return None


def _flat(m: dict) -> dict:
    """Métricas planas de una partida."""
    k, c, t = m.get("kpi") or {}, m.get("cats") or {}, m.get("tm") or {}
    d = m.get("deaths") or k.get("deaths") or 0
    kills = m.get("kills") if m.get("kills") is not None else k.get("kills")
    dd = (t.get("deaths") or 0) - (t.get("death_last_alive") or 0)
    return dict(
        overall=_f(m.get("overall")), aim=_f(c.get("aim")), mov=_f(c.get("mov")), dec=_f(c.get("dec")),
        kd=(kills / d) if kills is not None and d else None, adr=_f(k.get("adr")), hs=_f(k.get("hs")),
        first=_f(k.get("first")), acc=_f(k.get("acc")), moving=_f(k.get("moving")), ttd=_f(k.get("ttd")),
        duel_win=_f(t.get("duel_win")) if t.get("duels") else None,
        trade_pct=_f(t.get("trade_pct")) if t.get("trade_opps") else None,
        alone_pct=(100 * (t.get("death_alone_untraded") or 0) / dd) if dd > 0 else None,
        winrate=100.0 if m.get("res") == "W" else 0.0 if m.get("res") == "L" else 50.0,
    )


# ----------------------------------------------------------------------------- carga
def _views_from_report(path: str) -> list[dict]:
    try:
        h = open(path, encoding="utf-8").read()
    except OSError:
        return []
    i = h.find("const VIEWS=")
    if i < 0:
        return []
    try:
        v, _ = json.JSONDecoder().raw_decode(h[i + len("const VIEWS="):])
        return v
    except ValueError:
        return []


def _old_analysis(folder: str, meta: dict) -> list[dict]:
    """Análisis de antes de la 1.5 (sin resumen.json): saca lo que se pueda del informe."""
    views = _views_from_report(os.path.join(folder, meta.get("report", "informe_aim.html")))
    mv = views[1:] if len(views) > 1 else views[:1]
    out = []
    demos = meta.get("demos") or []
    for k, v in enumerate(mv):
        sc = v.get("score") or [0, 0]
        won, lost = (sc + [0, 0])[:2]
        kpi = v.get("kpi") or {}
        out.append(dict(demo=demos[k] if k < len(demos) else "", date=meta.get("date", ""), approx_date=True,
                        map=v.get("label"), name=v.get("label"), score=[won, lost],
                        res="W" if won > lost else "L" if lost > won else "D", rounds=v.get("rounds"),
                        kills=kpi.get("kills"), deaths=kpi.get("deaths"), kpi=kpi, cats=v.get("cats"),
                        overall=v.get("overall"), tm=v.get("tm") or {}, issues=None,
                        top=[dict(title=t.get("title"), category=t.get("cat"), level=t.get("level")) for t in v.get("top") or []]))
    return out


def load_matches(analyses_dir: str, steamid: str | None = None) -> list[dict]:
    seen: dict[tuple, dict] = {}
    if not os.path.isdir(analyses_dir):
        return []
    for name in sorted(os.listdir(analyses_dir)):
        folder = os.path.join(analyses_dir, name)
        try:
            meta = json.load(open(os.path.join(folder, "meta.json"), encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if meta.get("mode") == "entreno":
            continue
        if steamid and str(meta.get("steamid")) != str(steamid):
            continue
        try:
            res = json.load(open(os.path.join(folder, "resumen.json"), encoding="utf-8"))
            ms = res.get("matches") or []
        except (OSError, ValueError):
            ms = _old_analysis(folder, meta)
        for m in ms:
            m["folder"] = folder
            m["analysed"] = meta.get("date", "")
            # misma partida = mismo marcador, rondas, kills y muertes (el nombre del archivo puede cambiar)
            key = (tuple(m.get("score") or ()), m.get("rounds"), m.get("kills"), m.get("deaths"))
            prev = seen.get(key)
            # la misma demo analizada dos veces: vale la más completa y reciente
            if prev is None or (m.get("issues") is not None, m["analysed"]) >= (prev.get("issues") is not None, prev["analysed"]):
                seen[key] = m
    out = list(seen.values())
    out.sort(key=lambda m: m.get("date") or "")
    return out


def load_training(data_dir: str, steamid: str | None = None) -> list[dict]:
    try:
        from .entreno import load_history
        h = load_history(data_dir, int(steamid) if steamid else None)
    except Exception:
        return []
    return [dict(date=s.get("date", ""), minutes=s.get("minutes") or 0, kind=s.get("kind"), label=s.get("label"),
                 map=s.get("map"), kills=s.get("kills")) for s in h]


# ----------------------------------------------------------------------------- cálculos
def _avg(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def compare(matches: list[dict]) -> dict:
    """Últimas partidas frente a las anteriores (mismo número)."""
    n = len(matches)
    if n < 2:
        return dict(n=0, rows=[])
    w = max(1, min(5, n // 2))
    recent, prev = matches[-w:], matches[-2 * w:-w]
    rows = []
    for key, name, unit, up, dec in METRICS:
        a = _avg([_flat(m)[key] for m in recent])
        b = _avg([_flat(m)[key] for m in prev])
        if a is None or b is None:
            continue
        delta = a - b
        rel = delta / abs(b) * 100 if b else None
        better = (delta > 0) == up if abs(delta) > 1e-9 else None
        rows.append(dict(key=key, name=name, unit=unit, up=up, dec=dec, now=a, before=b, delta=delta, rel=rel, better=better))
    return dict(n=w, rows=rows, since=prev[0].get("date") if prev else None)


def daily(matches: list[dict], training: list[dict]) -> list[dict]:
    days: dict[str, dict] = {}
    for m in matches:
        d = (m.get("date") or "")[:10]
        if not d:
            continue
        g = days.setdefault(d, dict(day=d, matches=[], train_min=0, train_n=0))
        f = _flat(m)
        g["matches"].append(dict(map=m.get("name") or m.get("map"), score=m.get("score"), res=m.get("res"),
                                 kills=m.get("kills"), deaths=m.get("deaths"), overall=f["overall"], approx=m.get("approx_date", False)))
    for s in training:
        d = (s.get("date") or "")[:10]
        if not d:
            continue
        g = days.setdefault(d, dict(day=d, matches=[], train_min=0, train_n=0))
        g["train_min"] += s.get("minutes") or 0
        g["train_n"] += 1
    out = []
    for d in sorted(days):
        g = days[d]
        ms = [m for m in matches if (m.get("date") or "")[:10] == d]
        fl = [_flat(m) for m in ms]
        g["avg"] = {key: _avg([f[key] for f in fl]) for key, *_ in METRICS}
        g["w"] = sum(1 for m in ms if m.get("res") == "W")
        g["l"] = sum(1 for m in ms if m.get("res") == "L")
        kills = sum(m.get("kills") or 0 for m in ms)
        deaths = sum(m.get("deaths") or 0 for m in ms)
        g["kd"] = kills / deaths if deaths else None
        out.append(g)
    return out


def issue_stats(matches: list[dict]) -> dict:
    """Fallos más repetidos en las últimas 10 partidas, y cuáles han desaparecido o han salido nuevos."""
    withi = [m for m in matches if m.get("issues") is not None]
    last = withi[-10:]
    freq: dict[str, dict] = {}
    for m in last:
        for i in m["issues"]:
            if i.get("severity", 0) < 15:
                continue
            f = freq.setdefault(i["key"], dict(key=i["key"], title=i["title"], category=i.get("category"), n=0, sev=[]))
            f["n"] += 1
            f["sev"].append(i["severity"])
    rows = sorted(({**f, "sev": _avg(f["sev"])} for f in freq.values()), key=lambda f: (-f["n"], -f["sev"]))
    solved, new = [], []
    if len(withi) >= 4:
        w = max(2, min(5, len(withi) // 2))
        rec, prv = withi[-w:], withi[-2 * w:-w]
        cnt = lambda ms, k: sum(1 for m in ms if any(i["key"] == k and i.get("severity", 0) >= 15 for i in m["issues"]))
        titles = {i["key"]: (i["title"], i.get("category")) for m in withi for i in m["issues"]}
        for k, (t, c) in titles.items():
            a, b = cnt(rec, k), cnt(prv, k)
            if b >= max(2, len(prv) // 2) and a == 0:
                solved.append(dict(key=k, title=t, category=c, before=b, of=len(prv)))
            elif a >= max(2, len(rec) // 2) and b == 0:
                new.append(dict(key=k, title=t, category=c, now=a, of=len(rec)))
    return dict(n=len(last), rows=rows, solved=solved, new=new)


def plan(matches: list[dict], now: datetime | None = None) -> dict:
    """Plan de ejercicios con las partidas recientes: la gravedad de cada fallo se promedia (las más nuevas pesan
    más), así un fallo que sale en una sola partida mala no se come la semana."""
    now = now or datetime.now()
    withi = [m for m in matches if m.get("issues") is not None]
    if not withi:
        return dict(week=[], n=0, focus=[])
    cutoff = (now - timedelta(days=30)).isoformat()
    recent = [m for m in withi if (m.get("date") or "") >= cutoff][-10:] or withi[-10:]
    weights = [0.85 ** (len(recent) - 1 - k) for k in range(len(recent))]
    tot = sum(weights)
    agg: dict[str, dict] = {}
    for w, m in zip(weights, recent):
        for i in m["issues"]:
            a = agg.setdefault(i["key"], dict(sev=0.0, n=0, tpl=i))
            a["sev"] += w * float(i.get("severity") or 0)
            a["n"] += 1
            a["tpl"] = i                     # la más reciente
    issues = []
    for key, a in agg.items():
        t = a["tpl"]
        issues.append(Issue(key=key, title=t["title"], severity=a["sev"] / tot, evidence=t.get("evidence", ""),
                            why=t.get("why", ""), fixes=t.get("fixes", []),
                            drills=[Drill(d["name"], d["minutes"], d["how"]) for d in t.get("drills", [])],
                            moment_kinds=t.get("moment_kinds", []), category=t.get("category", "Aim")))
    issues.sort(key=lambda i: -i.severity)
    from .report import week_data
    week = week_data(build_routine(issues))
    focus = [dict(title=i.title, category=i.category, sev=round(i.severity), n=agg[i.key]["n"]) for i in issues[:5] if i.severity >= 15]
    return dict(week=week, n=len(recent), since=recent[0].get("date"), until=recent[-1].get("date"), focus=focus)


def build(analyses_dir: str, data_dir: str, steamid: str | None, player: str | None = None) -> dict:
    matches = load_matches(analyses_dir, steamid)
    training = load_training(data_dir, steamid)
    series = [dict(date=m.get("date"), approx=m.get("approx_date", False), map=m.get("name") or m.get("map"),
                   score=m.get("score"), res=m.get("res"), **{k: v for k, v in _flat(m).items()}) for m in matches]
    return dict(player=player or (matches[-1].get("player") if matches else ""), steamid=steamid,
                generated=datetime.now().isoformat(timespec="minutes"),
                metrics=[dict(key=k, name=n, unit=u, up=up, dec=d) for k, n, u, up, d in METRICS],
                matches=series, days=daily(matches, training), cmp=compare(matches), issues=issue_stats(matches),
                plan=plan(matches), training=dict(n=len(training), minutes=sum(s["minutes"] for s in training)))


# ----------------------------------------------------------------------------- página
def _report_parts() -> tuple[str, str, str]:
    """Estilos, iconos y la semana de entreno del informe, para que Progreso se vea igual."""
    from .report import TEMPLATE
    css = TEMPLATE[TEMPLATE.index("<style>"):TEMPLATE.index("</style>") + len("</style>")]
    body = TEMPLATE[TEMPLATE.index("</head><body>") + len("</head><body>"):TEMPLATE.index('<header class="top">')]
    week = TEMPLATE[TEMPLATE.index("const WEEK=META.week"):TEMPLATE.index("function timeline(")]
    return css, body, week


def render(data: dict, out_path: str) -> str:
    from .report import guia_js, inline_assets
    css, icons, week_js = _report_parts()
    doc = (PAGE.replace("{{ASSETS}}", inline_assets()).replace("{{CSS}}", css).replace("{{ICONS}}", icons)
           .replace("{{GUIA}}", guia_js()).replace("{{WEEK}}", week_js)
           .replace("{{DATA}}", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(doc)
    return out_path


PAGE = r"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tu progreso, AImCoach</title>
{{ASSETS}}
{{CSS}}
<style>
.pane>section{margin-top:40px}.pane>section:first-child{margin-top:20px}
.pg-h{display:flex;flex-wrap:wrap;align-items:flex-end;gap:12px 28px;margin:28px 0 8px}
.pg-h h1{margin:0;font-size:34px;line-height:1.05}.pg-h .sub{color:var(--sub);margin-top:6px}
.pg-h .stats{margin-left:auto;display:flex;gap:28px}.pg-h .stats div{display:flex;flex-direction:column}
.pg-h .stats b{font-size:26px}.pg-h .stats span{font-size:12.5px;color:var(--mut)}
.rng{display:flex;gap:6px;margin:6px 0 12px}
.cmpg{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:10px}
.cmp{border:1px solid var(--line2);border-radius:6px;padding:14px;background:#141414}
.cmp .l{font-size:13px;color:var(--sub)}.cmp .v{display:flex;align-items:baseline;gap:8px;margin-top:6px}
.cmp .v b{font-size:24px}.cmp .d{font-size:13px;font-weight:700}.cmp .b{font-size:12px;color:var(--mut);margin-top:4px}
.cmp.up{border-left:3px solid var(--acc)}.cmp.down{border-left:3px solid #FF5C5C}
.chart{position:relative;margin-top:10px}.chart svg{display:block;width:100%;height:auto;overflow:visible}
.chart .ax{font-size:11px;fill:#8A8A8A}.chart .gl{stroke:#232323}.legend{display:flex;flex-wrap:wrap;gap:16px;font-size:13px;color:var(--sub);margin-top:6px}
.legend span{display:inline-flex;align-items:center;gap:6px}.legend i{width:14px;height:3px;border-radius:2px;display:inline-block}
.dtbl{display:grid;grid-template-columns:minmax(110px,1fr) 70px 80px 70px 70px minmax(90px,1fr);font-size:14px}
.dtbl>span{padding:10px 8px;border-bottom:1px solid var(--line);display:flex;align-items:center}.dtbl .h{color:var(--mut);font-size:12.5px}
.dtbl .r{justify-content:flex-end;text-align:right}.dots{display:flex;gap:3px;flex-wrap:wrap}.dots i{width:9px;height:9px;border-radius:2px;display:inline-block}
.frow{display:grid;grid-template-columns:3px minmax(0,1fr) 120px 60px;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid var(--line)}
.frow .bar{height:100%;min-height:30px;border-radius:2px}.frow .t b{display:block}.frow .t span{font-size:12.5px;color:var(--mut)}
.fbar{height:6px;background:#222;border-radius:3px;overflow:hidden}.fbar i{display:block;height:100%}
.tagl{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}.tag{border:1px solid var(--line2);border-radius:999px;padding:5px 12px;font-size:13px}
.tag.ok{border-color:rgba(31,203,106,.5);color:var(--acc)}.tag.bad{border-color:rgba(255,92,92,.5);color:#FF8A8A}
.pfoc{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 18px}
.emptyp{border:1px dashed var(--line2);border-radius:6px;padding:28px;text-align:center;color:var(--sub)}
@media (max-width:700px){.pg-h .stats{margin-left:0}.dtbl{grid-template-columns:minmax(64px,1fr) 58px 46px 46px 42px;font-size:13.5px}.dtbl>span{padding:10px 4px}.dtbl .hm{display:none}}
</style>
<script>{{GUIA}}</script></head><body>
{{ICONS}}
<header class="top"><div class="wrap">
  <button class="abtn" data-app="home" hidden><svg class="ico"><use href="#i-back"/></svg>Volver</button>
  <span class="brand"><svg aria-hidden="true" width="26" height="26" viewBox="0 0 24 24"><path d="M2 2h15.5L22 6.5V22H2z" fill="#1FCB6A"/><g stroke="#0E0E0E" stroke-width="1.9" fill="none"><circle cx="12" cy="12" r="5.6"/><path d="M12 4v4.2M12 15.8V20M4 12h4.2M15.8 12H20"/></g><circle cx="12" cy="12" r="1.1" fill="#0E0E0E"/></svg>AImCoach</span>
  <span class="grow"></span>
</div></header>
<main class="wrap" id="root"></main>
<div class="wrap foot">Cada partida cuenta en el día en que se jugó (la fecha de la demo). En los análisis hechos antes de la versión 1.5 se usa el día del análisis y no hay detalle de fallos, así que no cuentan para el plan de ejercicios.</div>
<div id="tip"></div>
<script>
const P={{DATA}};
const ACC='#1FCB6A',BAD='#FF5C5C',WARN='#FFB020',CATC={Aim:'#1FCB6A',Movimiento:'#4EA1FF',Decisiones:'#A78BFA'};
const fmt=(v,s='',d=0)=>v==null||isNaN(v)?'–':(+v).toFixed(d).replace('.',',')+s;
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const META={week:P.plan.week||[],stamp:'progreso'};
const MES=['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic'];
const dlabel=s=>{if(!s)return '';const d=new Date(s.slice(0,10)+'T12:00');return d.getDate()+' '+MES[d.getMonth()]};
const tip=document.getElementById('tip');
{{WEEK}}
let range='all',pane='res';
function inRange(day){if(range==='all')return true;const lim=new Date();lim.setDate(lim.getDate()-(+range));return new Date(day+'T23:59')>=lim}

/* gráfica de líneas por día (media de las partidas de ese día) */
function chart(series,{min=0,max=100,unit=''}={}){const days=P.days.filter(d=>d.matches.length&&inRange(d.day));
  if(days.length<2)return '<div class="emptyp">Hace falta jugar al menos dos días distintos en este periodo para ver la evolución.</div>';
  const W=900,H=260,l=40,r=16,t=12,b=28,iw=W-l-r,ih=H-t-b,n=days.length;
  const vals=series.flatMap(s=>days.map(d=>d.avg[s.key]).filter(v=>v!=null));
  if(max==null)max=Math.max(...vals)*1.1;if(min==null)min=Math.min(0,...vals);
  const X=i=>l+(n===1?iw/2:i*iw/(n-1)),Y=v=>t+ih-(v-min)/(max-min||1)*ih;
  let g='';for(let k=0;k<=4;k++){const v=min+(max-min)*k/4;g+=`<line class="gl" x1="${l}" x2="${W-r}" y1="${Y(v)}" y2="${Y(v)}"/><text class="ax" x="${l-6}" y="${Y(v)+4}" text-anchor="end">${fmt(v,'',max-min<5?1:0)}</text>`}
  const step=Math.ceil(n/8);days.forEach((d,i)=>{if(i%step===0||i===n-1)g+=`<text class="ax" x="${X(i)}" y="${H-8}" text-anchor="middle">${dlabel(d.day)}</text>`});
  const lines=series.map(s=>{let p='',pen=false;days.forEach((d,i)=>{const v=d.avg[s.key];if(v==null){pen=false;return}p+=(pen?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1);pen=true});
    return `<path d="${p}" fill="none" stroke="${s.color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`+
      days.map((d,i)=>d.avg[s.key]==null?'':`<circle cx="${X(i)}" cy="${Y(d.avg[s.key])}" r="4" fill="${s.color}" stroke="#0E0E0E" stroke-width="2"/>`).join('')}).join('');
  const hits=days.map((d,i)=>`<rect x="${X(i)-iw/n/2}" y="${t}" width="${iw/n}" height="${ih}" fill="transparent" data-day="${d.day}" data-keys="${series.map(s=>s.key).join(',')}"/>`).join('');
  return `<div class="chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Evolución por día">${g}${lines}${hits}</svg></div>
   ${series.length>1?`<div class="legend">${series.map(s=>`<span><i style="background:${s.color}"></i>${s.name}</span>`).join('')}</div>`:''}`}

function header(){const ms=P.matches,days=P.days.filter(d=>d.matches.length);
  const w=ms.filter(m=>m.res==='W').length;
  return `<div class="pg-h"><div><h1>Tu progreso${P.player?', '+esc(P.player):''}</h1>
   <div class="sub">${ms.length?`Desde el ${dlabel(ms[0].date)} hasta el ${dlabel(ms[ms.length-1].date)}`:'Todavía no hay partidas analizadas.'}</div></div>
   <div class="stats"><div><b class="n">${ms.length}</b><span>partidas</span></div><div><b class="n">${days.length}</b><span>días jugados</span></div>
   <div><b class="n">${ms.length?Math.round(100*w/ms.length)+'%':'–'}</b><span>ganadas</span></div><div><b class="n">${P.training.n}</b><span>entrenos</span></div></div></div>
   <nav class="tabs" aria-label="Secciones">${[['res','Resumen'],['dias','Día a día'],['fallos','Fallos'],['ejer','Ejercicios']].map(([k,l])=>`<button data-p="${k}" class="${k===pane?'on':''}">${l}</button>`).join('')}</nav>`}

function resumen(){if(!P.matches.length)return empty();
  const c=P.cmp,rows=c.rows||[];
  const cards=rows.map(r=>{const cls=r.better==null?'':r.better?'up':'down',col=r.better==null?'var(--mut)':r.better?ACC:BAD;
    const s=r.delta>0?'+':'';return `<div class="cmp ${cls}"><div class="l">${esc(r.name)}</div><div class="v"><b class="n">${fmt(r.now,r.unit,r.dec)}</b>
     <span class="d n" style="color:${col}">${s}${fmt(r.delta,r.unit==='%'?' pts':r.unit,r.dec)}</span></div><div class="b">antes ${fmt(r.before,r.unit,r.dec)}</div></div>`}).join('');
  const best=rows.filter(r=>r.better).sort((a,b)=>Math.abs(b.rel||0)-Math.abs(a.rel||0)).slice(0,3),worst=rows.filter(r=>r.better===false).sort((a,b)=>Math.abs(b.rel||0)-Math.abs(a.rel||0)).slice(0,3);
  return `<section><h2>Cómo vas</h2><div class="cap">${c.n?`${c.n>1?`Tus últimas ${c.n} partidas frente a las ${c.n} anteriores`:'Tu última partida frente a la anterior'}. En verde lo que ha mejorado; en rojo lo que ha empeorado.`:'Con dos partidas o más verás aquí qué mejora y qué empeora.'}</div>
    ${best.length||worst.length?`<div class="tagl">${best.map(r=>`<span class="tag ok">Mejoras en ${esc(r.name.toLowerCase())}</span>`).join('')}${worst.map(r=>`<span class="tag bad">Empeoras en ${esc(r.name.toLowerCase())}</span>`).join('')}</div>`:''}
    <div class="cmpg" style="margin-top:16px">${cards}</div></section>
   <section><h2>Nota por día</h2><div class="cap">Media de las partidas de cada día, de 0 a 100. Pasa por encima para ver las partidas.</div>${ranges()}
    ${chart([{key:'overall',name:'Nota global',color:ACC}])}</section>
   <section><h2>Aim, movimiento y decisiones</h2>${chart([{key:'aim',name:'Aim',color:CATC.Aim},{key:'mov',name:'Movimiento',color:CATC.Movimiento},{key:'dec',name:'Decisiones',color:CATC.Decisiones}])}</section>
   <section><h2>Técnica</h2><div class="cap">Primera bala precisa y disparos sin frenar, en %.</div>${chart([{key:'first',name:'Primera bala',color:ACC},{key:'moving',name:'Disparo sin frenar',color:BAD}],{max:null})}</section>`}
function ranges(){return `<div class="rng chips">${[['7','7 días'],['30','30 días'],['all','Todo']].map(([k,l])=>`<button class="chip${range===k?' on':''}" data-r="${k}">${l}</button>`).join('')}</div>`}

function dias(){if(!P.days.length)return empty();
  const rows=P.days.slice().reverse().map(d=>{const ms=d.matches;
    return `<span><b>${dlabel(d.day)}</b>${ms.some(m=>m.approx)?'<span style="color:var(--mut);font-size:12px;margin-left:6px">(aprox.)</span>':''}</span>
     <span class="r n">${ms.length||'–'}</span><span class="r n" style="color:${d.w>d.l?ACC:d.l>d.w?BAD:'var(--sub)'}">${ms.length?d.w+'–'+d.l:'–'}</span>
     <span class="r n">${fmt(d.kd,'',2)}</span><span class="r n" style="font-weight:700">${fmt(d.avg.overall)}</span>
     <span class="hm"><span class="dots">${ms.map(m=>`<i title="${esc(m.map)} ${m.score?m.score.join(':'):''}" style="background:${m.res==='W'?ACC:m.res==='L'?BAD:'#666'}"></i>`).join('')}</span>${d.train_n?`<span style="margin-left:10px;color:#A78BFA;font-size:12.5px">${d.train_n} entreno${d.train_n>1?'s':''}${d.train_min?', '+Math.round(d.train_min)+' min':''}</span>`:''}</span>`}).join('');
  return `<section><h2>Día a día</h2><div class="cap">Partidas, resultado, K/D y nota media de cada día. Los cuadros son las partidas (verde ganada, rojo perdida).</div>
   <div class="dtbl"><span class="h">Día</span><span class="h r">Partidas</span><span class="h r">G–P</span><span class="h r">K/D</span><span class="h r">Nota</span><span class="h hm">Partidas y entreno</span>${rows}</div></section>`}

function fallos(){const I=P.issues;if(!I.n)return `<div class="emptyp">Analiza partidas con la versión 1.5 o posterior para ver tus fallos más repetidos.</div>`;
  const rows=I.rows.slice(0,12).map(f=>`<div class="frow"><span class="bar" style="background:${CATC[f.category]||'#888'}"></span>
    <span class="t"><b>${esc(f.title)}</b><span>${esc(f.category)}</span></span><span class="fbar"><i style="width:${100*f.n/I.n}%;background:${CATC[f.category]||'#888'}"></i></span><span class="n" style="text-align:right">${f.n} de ${I.n}</span></div>`).join('');
  return `<section><h2>Lo que más se repite</h2><div class="cap">En cuántas de tus últimas ${I.n} partidas aparece cada fallo.</div>${rows||'<div class="empty">Sin fallos repetidos.</div>'}</section>
   ${I.solved.length||I.new.length?`<section><h2>Cambios</h2>${I.solved.length?`<div class="cap">Ya no te salen (estaban en tus partidas anteriores):</div><div class="tagl">${I.solved.map(s=>`<span class="tag ok">✓ ${esc(s.title)}</span>`).join('')}</div>`:''}
    ${I.new.length?`<div class="cap" style="margin-top:14px">Nuevos en tus últimas partidas:</div><div class="tagl">${I.new.map(s=>`<span class="tag bad">${esc(s.title)}</span>`).join('')}</div>`:''}</section>`:''}`}

function ejer(){const p=P.plan;if(!p.week.length)return `<div class="emptyp">Cuando analices partidas con la versión 1.5 o posterior, aquí tendrás tu plan de ejercicios calculado con todas tus partidas recientes.</div>`;
  return `<section><div class="cap" style="color:var(--sub)">Plan calculado con tus últimas ${p.n} partida${p.n>1?'s':''} (del ${dlabel(p.since)} al ${dlabel(p.until)}). Las más recientes pesan más y se actualiza solo cada vez que analizas.</div>
   ${p.focus.length?`<div class="pfoc">${p.focus.map(f=>`<span class="tag" style="border-color:${CATC[f.category]}">${esc(f.title)} <span style="color:var(--mut)">· ${f.n} de ${p.n}</span></span>`).join('')}</div>`:''}
   ${semana()}</section>`}
function empty(){return `<div class="emptyp">Todavía no hay partidas analizadas. Analiza tus demos desde la pantalla principal y aquí verás cómo vas progresando cada día.</div>`}

function draw(){document.getElementById('root').innerHTML=header()+`<div class="pane on">${({res:resumen,dias,fallos,ejer})[pane]()}</div>`}
document.addEventListener('click',e=>{
  const t=e.target.closest('[data-p]');if(t){pane=t.dataset.p;draw();return}
  const r=e.target.closest('[data-r]');if(r){range=r.dataset.r;draw();return}
  const gx=e.target.closest('[data-gx],[data-gxb]');if(gx&&window.AimGuia){
    if(gx.dataset.gxb!=null){const b=WEEK[selDay].blocks[+gx.dataset.gxb];AimGuia.abrir(guia(b.name),b.name,'Otros ejercicios')}
    else{const d=WEEK[+gx.dataset.gx];AimGuia.abrir(gxIds(d),'Ejercicios del '+d.day.toLowerCase(),'Para tus partidas y otros días')}return}
  const wd=e.target.closest('.wd');if(wd){selDay=+wd.dataset.d;redrawWeek();return}
  const wc=e.target.closest('.wchk');if(wc){let done=getDone(selDay).slice();
    if(wc.id==='wkall')done=done.length===WEEK[selDay].blocks.length?[]:WEEK[selDay].blocks.map((_,k)=>k);
    else{const k=+wc.dataset.k;done=done.includes(k)?done.filter(x=>x!==k):done.concat(k)}
    setDone(selDay,done);redrawWeek();return}
  const c=e.target.closest('code');if(c){try{navigator.clipboard.writeText(c.textContent)}catch(_){};return}
  const b=e.target.closest('[data-app]');if(b&&window.pywebview&&b.dataset.app==='home')window.pywebview.api.home();
});
document.addEventListener('keydown',e=>{if(e.target.matches('.wd')&&(e.key==='ArrowRight'||e.key==='ArrowLeft')){e.preventDefault();selDay=(selDay+(e.key==='ArrowRight'?1:WEEK.length-1))%WEEK.length;redrawWeek();document.querySelector(`.wd[data-d="${selDay}"]`).focus()}});
document.addEventListener('mousemove',e=>{const h=e.target.closest('rect[data-day]');if(!h){tip.style.display='none';return}
  const d=P.days.find(x=>x.day===h.dataset.day),M=Object.fromEntries(P.metrics.map(m=>[m.key,m]));
  tip.innerHTML=`<b>${dlabel(d.day)}</b><br>${h.dataset.keys.split(',').map(k=>`${M[k].name}: <b>${fmt(d.avg[k],M[k].unit,M[k].dec)}</b>`).join('<br>')}<br><span style="color:#8A8A8A">${d.matches.map(m=>esc(m.map)+' '+(m.score?m.score.join(':'):'')).join(' · ')}</span>`;
  tip.style.display='block';tip.style.left=Math.min(e.clientX+14,innerWidth-280)+'px';tip.style.top=(e.clientY+14)+'px'});
function initApp(){if(window.pywebview&&window.pywebview.api)document.querySelectorAll('[data-app]').forEach(b=>b.hidden=false)}
window.addEventListener('pywebviewready',initApp);
draw();initApp();
</script></body></html>"""
