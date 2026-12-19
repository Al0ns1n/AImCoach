"""Informe HTML visual: pestaña general + una pestaña por mapa."""
from __future__ import annotations

import base64
import html
import json
import os
from datetime import datetime

from .coaching import CM
from .video import fmt_time

E = html.escape

CAT_COLOR = {"Aim": "#1FCB6A", "Movimiento": "#4EA1FF", "Decisiones": "#A78BFA"}
_K = {
    "placement_low": ("Mira baja", "Aim"), "placement_side": ("Mira lejos del ángulo", "Aim"),
    "moving": ("Disparo en movimiento", "Movimiento"), "overshoot": ("Flick pasado", "Aim"),
    "early": ("Disparo precipitado", "Aim"), "spray": ("Spray sin control", "Aim"),
    "duel_lost": ("Duelo sin daño", "Aim"),
    "wpeek": ("Peek con W", "Movimiento"), "repeek": ("Re-peek tras kill", "Movimiento"),
    "caught_running": ("Te pillaron corriendo", "Movimiento"), "reload": ("Recarga en mal momento", "Movimiento"),
    "flank": ("Muerte desde un lado", "Decisiones"), "alone": ("Muerte sin apoyo", "Decisiones"),
    "flashed": ("Moriste cegado", "Decisiones"), "nades": ("Granadas sin usar", "Decisiones"),
}
KIND = {k: (lbl, CAT_COLOR[cat], cat) for k, (lbl, cat) in _K.items()}
CLS_NAME = {"rifle": "Rifle", "sniper": "AWP / Scout", "pistola": "Pistola", "smg": "Subfusil"}
ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


def inline_assets() -> str:
    """Incrusta la fuente (Barlow) para que el informe se vea igual sin internet."""
    try:
        faces = []
        for w in (400, 500, 600, 700):
            with open(os.path.join(ASSET_DIR, f"barlow-latin-{w}-normal.woff2"), "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            faces.append(f"@font-face{{font-family:'Barlow';font-weight:{w};font-style:normal;font-display:swap;"
                         f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
        return "<style>" + "".join(faces) + "</style>"
    except OSError:
        return '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600;700&display=swap">'


def _js(name: str) -> str:
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def _player_js() -> str:
    return _js("replay_player.js")


def guia_js() -> str:
    """Guía visual de ejercicios (animaciones Bien / Mal), compartida con el informe de entreno."""
    return _js("guia_ejercicios.js").replace("</", "<\\/")


def _clamp(x, lo=0.0, hi=100.0):
    return max(lo, min(hi, x))


def map_label(m: str) -> str:
    return m.replace("de_", "").replace("cs_", "").capitalize()


def scores(M: dict, W: dict) -> list[tuple[str, float | None]]:
    """Puntuaciones orientativas 0–100 para el perfil de aim."""
    out = []
    deg, v = M.get("placement_deg_median"), M.get("placement_v_units_median")
    out.append(("Colocación", None if deg is None else _clamp(100 - (deg - 1.5) * 20 - max(0, (v or 0) * CM - 10) * 1.2)))
    mv = M.get("moving_first_shot_pct")
    out.append(("Counter-strafe", None if mv is None else _clamp(100 - mv * 1.8)))
    fb = M.get("first_bullet_pct")
    out.append(("Primera bala", None if fb is None else _clamp((fb - 10) * 2)))
    s24, s510 = M.get("spray_2_4", (None, 0)), M.get("spray_5_10", (None, 0))
    sp = None
    if s24[0] and s510[0] is not None and s510[1] >= 8:
        sp = _clamp((s510[0] / s24[0] - 0.2) / 0.8 * 100)
    out.append(("Spray", sp))
    ov, ea = M.get("overshoot_pct"), M.get("early_pct")
    out.append(("Flicks", None if ov is None else _clamp(100 - ov * 1.6 - (ea or 0) * 0.8)))
    ttd = M.get("ttd_ms_median")
    out.append(("Velocidad", None if ttd is None else _clamp(100 - (ttd - 200) / 5)))
    sn = W.get("sniper")
    out.append(("AWP", _clamp((sn["first_hit"] - 20) * 1.8) if sn and sn["n"] >= 5 and sn["first_hit"] is not None else None))
    return out


import re as _re

GRADES = [(85, "S"), (72, "A"), (58, "B"), (45, "C"), (0, "D")]
LVL_COLOR = {"alta": "#FF5C5C", "media": "#FFB020", "baja": "#4EA1FF"}


def grade(v):
    if v is None:
        return "–"
    return next(g for lim, g in GRADES if v >= lim)


def overall(cats):
    vals = [v for v in (cats or {}).values() if v is not None]
    return sum(vals) / len(vals) if vals else None


def _stat_of(text: str) -> str:
    """El dato clave de un fallo (el primer porcentaje, tiempo o 'x de y' de su explicación)."""
    m = _re.search(r"(\d+\s*de\s*(?:tus\s*)?\d+|\d+(?:[.,]\d+)?\s*(?:%|ms))", text)
    if not m:
        return ""
    t = m.group(1).replace("de tus", "de")
    return _re.sub(r"\s+", " ", t).replace(" %", "%")


def _issue_row(iss, rp_id=None, maps_with=()) -> str:
    cat = getattr(iss, "category", "Aim")
    fixes = "".join(f"<li>{E(f)}</li>" for f in iss.fixes)
    drills = "".join(f'<li><span class="dn">{E(d.name)}</span><span class="dm">{d.minutes} min</span><p>{E(d.how)}</p></li>'
                     for d in iss.drills)
    play = (f'<button class="vbtn" data-rp="{E(rp_id)}"><svg class="ico pl"><use href="#i-play"/></svg>Ver jugada</button>'
            if rp_id else "")
    maps = "".join(f'<button class="lnk" data-go="{E(v)}">Ver en {E(l)}</button>' for v, l in maps_with)
    return f"""<details class="irow" data-cat="{E(cat)}">
  <summary><span class="bar" style="background:{LVL_COLOR[iss.level]}"></span>
    <span class="it"><b>{E(iss.title)}</b><span>{E(iss.evidence)}</span></span>
    <span class="big n">{E(_stat_of(iss.evidence))}</span>{play}<svg class="ico chev"><use href="#i-chev"/></svg></summary>
  <div class="ibody"><p class="why">{E(iss.why)}</p>
    <div class="cols"><div><h4>Qué cambiar</h4><ul class="fix">{fixes}</ul></div><div><h4>Ejercicios</h4><ul class="drl">{drills}</ul></div></div>
    {f'<div class="maps">{maps}</div>' if maps else ''}</div>
</details>"""


def _sens(M):
    from .sensibilidad import recomendar
    try:
        return recomendar(M)
    except Exception:
        return None


def _view_data(vid, label, A, W, issues, good, has_video, TM=None, cats=None, rounds_timeline=True, maps_for=None):
    M = A.metrics
    TM = TM or {}
    cats = cats or {}
    scat = M.get("placement_scatter_deg", [])
    nsc = len(scat) or 1
    d = [((x * x + y * y) ** .5) for x, y in scat]
    place = [round(100 * sum(1 for v in d if v <= 2) / nsc), round(100 * sum(1 for v in d if 2 < v <= 5) / nsc)]
    place.append(100 - place[0] - place[1] if scat else 0)
    spray = M.get("spray_by_bullet", {})
    spray_rows = [(k, round(p), n) for k, (p, n) in spray.items() if n >= 3 and p is not None][:12]
    speeds = M.get("speeds", [])
    bins = list(range(0, 240, 20))
    hist = [sum(1 for s in speeds if b <= s < b + 20) for b in bins] + [sum(1 for s in speeds if s >= 240)]
    hg = {"head": 0, "chest": 0, "stomach": 0, "arms": 0, "legs": 0}
    for k, n in A.hitgroups.items():
        key = "arms" if "arm" in k else "legs" if "leg" in k else "chest" if k in ("chest", "neck") else k
        if key in hg:
            hg[key] += n
    moms = []
    pool = A.moments if not has_video else sorted(A.moments, key=lambda m: (m.clip is None, -m.score))
    for m in pool[:80]:
        moms.append(dict(kind=m.kind, detail=m.detail, round=m.round, secs=round(m.secs),
                         map=map_label(getattr(m, "map", "") or A.map_name), tick=max(m.tick - 192, 0),
                         clip=m.clip, vt=fmt_time(m.video_time) if getattr(m, "video_time", None) is not None else None,
                         weapon=getattr(m, "weapon", ""), rp=getattr(m, "replay", None)))
    weapons = [dict(name=CLS_NAME[c], n=w["n"], kills=w["kills"], first=w["first_hit"], acc=w["accuracy"],
                    moving=w["moving"], over=w["overshoot"], close=w["close_hit"], far=w["far_hit"]) for c, w in W.items()]

    def example(iss):
        kinds = set(iss.moment_kinds or [])
        if iss.key.startswith("zone_") or not kinds:
            return None
        for m in A.moments:
            if m.kind in kinds and getattr(m, "replay", None):
                if iss.key.startswith("awp") and m.weapon not in ("awp", "ssg08", "scar20", "g3sg1"):
                    continue
                return m.replay
        return None

    by_cat = {"Aim": [], "Movimiento": [], "Decisiones": []}
    for iss in issues:
        by_cat.setdefault(getattr(iss, "category", "Aim"), []).append(
            _issue_row(iss, example(iss), maps_for(iss.key) if maps_for else ()))
    top, seen = [], set()
    for iss in issues:
        c = getattr(iss, "category", "Aim")
        if c not in seen:
            top.append(iss); seen.add(c)
    top.sort(key=lambda i: -i.severity)
    ov = overall(cats)
    return dict(
        id=vid, label=label, rounds=A.rounds, score=list(A.score),
        results={str(k): v for k, v in A.round_results.items()},
        kpi=dict(kills=M.get("kills", 0), deaths=len(A.deaths), hs=M.get("hs_kill_pct"), first=M.get("first_bullet_pct"),
                 acc=M.get("accuracy_pct"), adr=M.get("adr"), moving=M.get("moving_first_shot_pct"), ttd=M.get("ttd_ms_median")),
        scores=[[n, v] for n, v in scores(M, W)], place=place, spray=spray_rows, hist=hist, histL=[str(b) for b in bins] + ["240+"],
        hits=hg, moments=moms, weapons=weapons, timeline=rounds_timeline, tm=TM, cats=cats, overall=ov, grade=grade(ov),
        vod=[dict(map=map_label(x['map']), rounds=x['rounds']) for x in (getattr(A, 'vod', None) or [])],
        issue_html={k: "".join(v) for k, v in by_cat.items()}, issue_n={k: len(v) for k, v in by_cat.items()},
        top=[dict(title=i.title, cat=getattr(i, "category", "Aim"), ev=i.evidence, stat=_stat_of(i.evidence), rp=example(i),
                  level=i.level) for i in top[:3]],
        good=list(good or []),
        sens=_sens(M),
    )


def week_data(routine) -> list[dict]:
    """Rutina semanal (build_routine) en el formato que pinta la semana de entreno."""
    def kind(i, b):
        n = b.name.lower()
        return "warm" if i == 0 and "calent" in n else "dm" if "deathmatch" in n else "test" if "benchmark" in n else "drill"
    return [dict(day=d["day"], focus=d["focus"],
                 blocks=[dict(name=b.name, min=b.minutes, how=b.how, kind=kind(i, b)) for i, b in enumerate(d["blocks"])])
            for d in routine]


def render(A, issues, good, routine, out_path: str, has_video: bool, W: dict | None = None, per_match=None,
           TM: dict | None = None, cats: dict | None = None):
    """per_match: lista de (nombre_mapa, Analysis, W, issues, métricas_tácticas, puntuaciones, puntos_fuertes)."""
    W = W or {}
    per_match = [tuple(x) + (None,) * (7 - len(x)) for x in (per_match or [])]
    multi = len(per_match) > 1

    def maps_for(key):
        if not multi:
            return []
        return [(f"m{k}", x[0]) for k, x in enumerate(per_match) if any(i.key == key for i in (x[3] or []))]

    views = [_view_data("general", "Todas" if multi else map_label(A.map_name), A, W, issues, good, has_video,
                        TM=TM, cats=cats, rounds_timeline=not multi, maps_for=maps_for)]
    if multi:
        for k, (name, a, w, iss, tm, ct, gd) in enumerate(per_match):
            views.append(_view_data(f"m{k}", name, a, w, iss or [], gd or [], has_video, TM=tm, cats=ct))
    elif per_match and per_match[0][4]:
        views[0]["tm"] = per_match[0][4]

    week = week_data(routine)

    src = per_match if multi else [(map_label(A.map_name), A, W, issues, TM, cats, good)]
    matches = []
    for k, (name, a, w, iss, tm, ct, gd) in enumerate(src):
        won, lost = a.score
        matches.append(dict(id=f"m{k}" if multi else "general", name=name, won=won, lost=lost,
                            res="win" if won > lost else "loss" if lost > won else "draw",
                            k=a.kills, d=len(a.deaths), hs=a.metrics.get("hs_kill_pct"), adr=a.metrics.get("adr"),
                            ov=overall(ct), rounds=a.rounds,
                            results="".join(a.round_results.get(r, "-") for r in range(1, a.rounds + 1))))
    meta = dict(name=A.name, matches=matches, date=datetime.now().strftime("%d/%m/%Y"),
                stamp=datetime.now().strftime("%Y%m%d%H%M"), week=week)

    doc = (TEMPLATE
           .replace("{{NAME}}", E(A.name))
           .replace("{{MULTI}}", "true" if multi else "false")
           .replace("{{KINDS}}", json.dumps(KIND)).replace("{{CATCOLOR}}", json.dumps(CAT_COLOR))
           .replace("{{META}}", json.dumps(meta).replace("</", "<\\/"))
           .replace("{{DATA}}", json.dumps(views).replace("</", "<\\/"))
           .replace("{{REPLAYS}}", json.dumps(A.replays, separators=(",", ":")).replace("</", "<\\/"))
           .replace("{{MAPLAYERS}}", json.dumps(A.map_layers, separators=(",", ":")))
           .replace("{{VODDATA}}", json.dumps(getattr(A, "vod_data", {}) or {}, separators=(",", ":")).replace("</", "<\\/"))
           .replace("{{REPLAYER}}", _player_js())
           .replace("{{GUIA}}", guia_js())
           .replace("{{ASSETS}}", inline_assets()))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(doc)
    return views, matches


TEMPLATE = r"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{NAME}}, AImCoach</title>
{{ASSETS}}
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 24 24%27%3E%3Cpath d=%27M2 2h15.5L22 6.5V22H2z%27 fill=%27%231FCB6A%27/%3E%3Ccircle cx=%2712%27 cy=%2712%27 r=%275.6%27 fill=%27none%27 stroke=%27%230E0E0E%27 stroke-width=%271.9%27/%3E%3C/svg%3E">
<style>
:root{--bg:#121212;--band:#161616;--line:#222;--line2:#2A2A2A;--track:#262626;--text:#F2F2F2;--sub:#B5B5B5;--mut:#8A8A8A;--dim:#6E6E6E;
--acc:#1FCB6A;--acc2:#5BE596;--warn:#FFB020;--bad:#FF5C5C;--mov:#4EA1FF;--dec:#A78BFA}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.45 Barlow,system-ui,"Segoe UI",sans-serif}
a{color:var(--acc);text-decoration:none}
button{font:inherit;color:inherit}
.n{font-variant-numeric:tabular-nums}
.ico{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;flex:none}
.wrap{max-width:1200px;margin:0 auto;padding:0 32px}
@media(max-width:640px){.wrap{padding:0 16px}}
h2{margin:0 0 14px;font-size:18px;font-weight:600}
.cap{color:var(--mut);font-size:13px;margin:-8px 0 14px}
/* barra superior */
.top{height:56px;border-bottom:1px solid var(--line);display:flex;align-items:center;position:sticky;top:0;background:rgba(18,18,18,.94);backdrop-filter:blur(8px);z-index:40}
.top .wrap{display:flex;align-items:center;gap:20px;width:100%}
.brand{display:flex;align-items:center;gap:10px;font-weight:700;font-size:17px;white-space:nowrap}
.seg{display:flex;gap:2px;background:#1B1B1B;border:1px solid var(--line2);border-radius:6px;padding:3px;overflow-x:auto}
.seg button{all:unset;cursor:pointer;padding:5px 12px;border-radius:4px;font-weight:600;font-size:14px;color:var(--mut);white-space:nowrap}
.seg button.on{background:#2A2A2A;color:var(--text)}
.grow{flex:1}
.abtn{all:unset;cursor:pointer;height:34px;padding:0 12px;border:1px solid #333;border-radius:4px;display:inline-flex;align-items:center;gap:8px;font-weight:600;font-size:13px}
.abtn:hover{border-color:var(--acc)}.abtn[hidden]{display:none}
.abtn.primary{background:var(--acc);border-color:var(--acc);color:#0E0E0E}
/* cabecera de perfil */
.band{background:var(--band);border-bottom:1px solid var(--line)}
.prof{display:flex;flex-wrap:wrap;align-items:center;gap:24px 28px;padding-top:34px}
.av{width:84px;height:84px;border-radius:8px;background:#262626;display:grid;place-items:center;font-size:36px;font-weight:700;color:var(--mut);flex:none}
.who{flex:1 1 220px;min-width:0}.who h1{margin:0;font-size:34px;font-weight:700;line-height:1.1;word-break:break-word}.who div{color:var(--mut);margin-top:4px}
.lvl{display:flex;align-items:center;gap:14px}
.hstats{display:flex;gap:32px;flex-wrap:wrap}
.hs .l{font-size:13px;color:var(--mut)}.hs .v{font-size:22px;font-weight:700}
.tabs{display:flex;gap:28px;margin-top:28px;overflow-x:auto}
.tabs button{all:unset;cursor:pointer;padding:0 0 14px;font-weight:600;font-size:15px;color:var(--mut);border-bottom:2px solid transparent;white-space:nowrap;display:flex;gap:6px;align-items:center}
.tabs button.on{color:var(--text);border-color:var(--acc)}
.tabs .c{font-size:12px;color:var(--dim)}
/* contenido */
main.wrap{padding-top:36px;padding-bottom:60px}
.pane{display:none}.pane.on{display:block}
.two{display:flex;flex-wrap:wrap;gap:40px}.two>.main{flex:999 1 560px;min-width:0}.two>.side{flex:1 1 300px;min-width:0}
.stack{display:flex;flex-direction:column;gap:44px}
.lead{color:var(--sub);max-width:640px;margin:0 0 30px}
/* filas de prioridad / fallos */
.prow,.irow summary{display:grid;grid-template-columns:3px minmax(0,1fr) auto auto 16px;gap:18px;align-items:center;padding:16px 0;border-top:1px solid var(--line);list-style:none;cursor:pointer}
.prow{grid-template-columns:3px minmax(0,1fr) auto auto;cursor:default}
.irow summary::-webkit-details-marker{display:none}
.bar{align-self:stretch;border-radius:2px;min-height:34px}
.it{min-width:0}.it b{display:block;font-weight:600;font-size:16px}.it span{display:block;color:var(--mut);font-size:14px}
.big{font-size:24px;font-weight:700;white-space:nowrap}
.vbtn{all:unset;cursor:pointer;height:36px;padding:0 14px;border:1px solid #333;border-radius:4px;display:inline-flex;align-items:center;gap:8px;font-weight:600;font-size:13px;white-space:nowrap}
.vbtn:hover{border-color:var(--acc)}
.ico.pl{width:10px;height:10px;fill:var(--acc);stroke:none}
.chev{color:var(--dim);transition:transform .2s}.irow[open] .chev{transform:rotate(180deg)}
.irow:last-child,.prow:last-child{border-bottom:1px solid var(--line)}
.ibody{padding:0 0 20px 21px}
.why{color:var(--sub);margin:0 0 14px;max-width:760px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:28px}@media(max-width:760px){.cols{grid-template-columns:1fr}}
.ibody h4{margin:0 0 8px;font-size:13px;font-weight:600;color:var(--mut)}
ul.fix{margin:0;padding-left:18px;color:var(--sub)}ul.fix li{margin:6px 0}
ul.drl{list-style:none;margin:0;padding:0}ul.drl li{display:grid;grid-template-columns:1fr auto;gap:2px 10px;padding:8px 0;border-top:1px solid var(--line)}
ul.drl .dn{font-weight:600}ul.drl .dm{color:var(--acc);font-weight:600;font-size:13px}ul.drl p{grid-column:1/-1;margin:0;color:var(--mut);font-size:13px}
.maps{display:flex;gap:16px;margin-top:12px}.lnk{all:unset;cursor:pointer;color:var(--acc);font-weight:600;font-size:13px}
@media(max-width:640px){.prow,.irow summary{grid-template-columns:3px minmax(0,1fr) auto}.prow .vbtn,.irow summary .vbtn,.irow summary .chev{grid-column:2/-1;justify-self:start}}
/* tablas */
.tbl{display:grid;column-gap:16px;font-size:15px;overflow-x:auto;max-width:100%}
.tbl .h{color:var(--dim);font-size:13px;padding-bottom:10px}
.tbl .c{padding:14px 0;border-top:1px solid var(--line)}
.r{text-align:right}
.mrow{display:contents;cursor:pointer}
.mrow:hover .c{background:#171717}
.rnds{display:flex;flex-wrap:wrap;gap:2px;margin-top:6px}.rnds i{width:7px;height:12px;border-radius:1px;background:#3A3A3A}.rnds i.W{background:var(--acc)}.rnds i.L{background:var(--bad)}.rnds i.s{margin-left:6px}
/* barras */
.mbar{position:relative;height:4px;background:var(--track);border-radius:2px}
.mbar i{position:absolute;inset:0 auto 0 0;border-radius:2px}
.mbar .t{position:absolute;left:70%;top:-3px;width:1px;height:10px;background:var(--dim)}
.area{display:block;margin-bottom:22px;cursor:pointer}
.area .ah{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px}.area .ah b{font-size:22px}
.area .an{font-size:13px;color:var(--mut);margin-top:8px}
.kv{display:flex;justify-content:space-between;align-items:baseline;padding:11px 0;border-bottom:1px solid var(--line)}
.kv span:first-child{color:var(--sub)}.kv b{font-size:16px}.kv small{color:var(--dim);font-size:13px;margin-left:8px}
.srow{display:grid;grid-template-columns:140px minmax(0,1fr) 48px;gap:18px;align-items:center;padding:9px 0}
.srow span:first-child{color:var(--sub)}.srow b{font-size:18px;text-align:right}
.split{display:flex;gap:2px;height:6px;border-radius:3px;overflow:hidden}
.trio{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:12px}
.trio b{font-size:24px}.trio span{display:block;font-size:13px;color:var(--mut)}
.cols2{display:flex;flex-wrap:wrap;gap:48px}.cols2>*{flex:1 1 380px;min-width:0}
.vbars{display:flex;align-items:flex-end;gap:10px;height:170px;border-bottom:1px solid var(--line2);margin-top:18px}
.vbars div{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%;gap:6px;min-width:0}
.vbars span{font-size:13px;color:var(--sub)}.vbars i{width:100%;max-width:28px;border-radius:2px 2px 0 0;display:block}
.vlab{display:flex;gap:10px;margin-top:8px}.vlab span{flex:1;text-align:center;font-size:12px;color:var(--dim);min-width:0}
.bigs{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:28px 24px;margin-bottom:44px}
.bigs .l{font-size:13px;color:var(--mut)}.bigs .v{font-size:30px;font-weight:700;line-height:1.15}.bigs .s{font-size:13px;color:var(--dim)}
.good li{display:flex;gap:10px;padding:8px 0;color:var(--sub);border-bottom:1px solid var(--line)}.good ul{list-style:none;margin:0;padding:0}.good .ico{color:var(--acc);margin-top:3px}
.empty{color:var(--dim);padding:16px 0;border-top:1px solid var(--line)}
/* jugadas */
.chips{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:18px}
.chip{all:unset;cursor:pointer;padding:6px 14px;border:1px solid #333;border-radius:16px;font-weight:600;font-size:13px;color:var(--mut);display:inline-flex;gap:8px;align-items:center}
.chip i{width:8px;height:8px;border-radius:50%}.chip.on{color:var(--text);border-color:var(--text)}
.mom{display:grid;grid-template-columns:54px 3px minmax(0,1fr) auto;gap:16px;align-items:center;padding:14px 0;border-top:1px solid var(--line)}
.mom .rd{text-align:center}.mom .rd b{display:block;font-size:22px;line-height:1}.mom .rd span{font-size:11px;color:var(--dim)}
.mom .k{font-weight:600}.mom .d{color:var(--sub);font-size:14px}.mom .w{color:var(--dim);font-size:12.5px}
.mom .act{display:flex;gap:8px;align-items:center;flex-wrap:wrap;justify-content:flex-end}
code{font-size:12px;color:var(--mut);border:1px solid var(--line2);border-radius:4px;padding:6px 8px;cursor:copy;font-family:inherit}
code.ok{color:var(--acc);border-color:var(--acc)}
@media(max-width:640px){.mom{grid-template-columns:44px 3px minmax(0,1fr)}.mom .act{grid-column:3;justify-content:flex-start}}
.tl{display:grid;gap:3px;align-items:end;overflow-x:auto;padding-bottom:6px;margin-bottom:24px}
.rc{display:flex;flex-direction:column-reverse;gap:3px;align-items:center;min-width:18px}
.rc .rn{font-size:11px;color:var(--dim);margin-top:4px}.rc .rr{width:100%;height:3px;border-radius:1px;background:#333}.rc .rr.W{background:var(--acc)}.rc .rr.L{background:var(--bad)}
.dot{width:12px;height:12px;border-radius:3px;cursor:pointer}.dot:hover{outline:2px solid #fff}
.half{border-left:1px dashed #333;padding-left:3px}
/* entreno */
/* semana de entreno */
.sens{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(280px,1fr);gap:28px 48px;border:1px solid var(--line2);border-radius:8px;padding:24px}
@media(max-width:860px){.sens{grid-template-columns:1fr;padding:18px}}
.sv{font-size:30px;font-weight:700;line-height:1.1;margin:2px 0 6px}
.sconf{display:inline-block;font-size:12px;font-weight:600;color:var(--mut);border:1px solid #333;border-radius:3px;padding:1px 6px;margin-left:8px;vertical-align:5px}
.sreasons{margin:10px 0 18px;padding-left:18px;color:var(--sub)}.sreasons li{margin:5px 0}
.sbal .srow{grid-template-columns:150px minmax(0,1fr) 48px;padding:7px 0}
.calc h3{margin:0 0 12px;font-size:15px;font-weight:600}
.calc .fl{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.calc label{display:block;font-size:12.5px;color:var(--mut);margin-bottom:5px}
.calc input{all:unset;box-sizing:border-box;width:100%;color:var(--text);background:#0E0E0E;border:1px solid #333;border-radius:4px;padding:9px 11px;font-size:16px;font-weight:600;font-variant-numeric:tabular-nums}
.calc input:focus{border-color:var(--acc)}
.cres{margin-top:16px;border-top:1px solid var(--line);padding-top:14px;display:grid;gap:10px}
.cres .kv{padding:0;border:0}.cres .kv b{font-size:17px}
.ccmd{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:4px}
.ccmd code{font-size:14px;color:var(--text);padding:7px 10px}
.chint{font-size:12.5px;color:var(--dim);margin:12px 0 0}
.wkstrip{display:grid;grid-template-columns:repeat(7,minmax(118px,1fr));gap:8px;overflow-x:auto;padding:2px 2px 6px}
.wd{all:unset;box-sizing:border-box;cursor:pointer;display:flex;flex-direction:column;gap:8px;min-height:132px;padding:12px;border:1px solid var(--line2);border-radius:6px;background:#141414;transition:border-color .15s,background .15s}
.wd:hover{border-color:#3A3A3A;background:#171717}
.wd:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.wd.on{border-color:var(--acc);background:#16201A}
.wd .wt{display:flex;justify-content:space-between;align-items:center;font-weight:700;font-size:15px}
.wd .hoy{font-size:11px;font-weight:600;color:#0E0E0E;background:var(--acc);border-radius:3px;padding:1px 6px}
.wd .wf{font-size:13px;line-height:1.3;color:var(--sub);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:34px}
.wd .wb{display:flex;gap:2px;height:5px;border-radius:3px;overflow:hidden;margin-top:auto}
.wd .wm{display:flex;justify-content:space-between;font-size:12.5px;color:var(--mut)}
.wd .wm .ok{color:var(--acc);font-weight:600}
.wleg{display:flex;flex-wrap:wrap;gap:16px;margin:12px 0 0;font-size:12.5px;color:var(--mut)}
.wleg span{display:inline-flex;align-items:center;gap:6px}.wleg i{width:10px;height:10px;border-radius:2px;display:inline-block}
.wkday{margin-top:34px}
.gxb{margin-top:16px;border-color:rgba(31,203,106,.5);color:var(--acc)}
.gxl{all:unset;cursor:pointer;margin-top:6px;display:inline-flex;font-size:13px;font-weight:600;color:var(--acc);border-bottom:1px solid transparent}
.gxl:hover{border-bottom-color:var(--acc)}.gxl:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.wkh{display:flex;flex-wrap:wrap;align-items:flex-end;gap:12px 24px;padding-bottom:16px;border-bottom:1px solid var(--line)}
.wkh h3{margin:0;font-size:26px;line-height:1.1}.wkh .wkf{color:var(--acc);font-weight:600;margin-top:4px}
.wkh .wkr{margin-left:auto;display:flex;align-items:center;gap:16px;color:var(--mut);font-size:14px}
.wkh .wkr b{color:var(--text)}.wkh .wkr>span{white-space:nowrap}
.wprog{width:120px;height:5px;background:var(--track);border-radius:3px;overflow:hidden}.wprog i{display:block;height:100%;background:var(--acc)}
ol.wsteps{list-style:none;margin:0;padding:0;counter-reset:ws}
.wsteps li{counter-increment:ws;display:grid;grid-template-columns:28px 3px minmax(0,1fr) auto;gap:14px;align-items:start;padding:16px 0;border-bottom:1px solid var(--line)}
.wsteps li:before{content:counter(ws);width:26px;height:26px;border-radius:50%;border:1px solid #333;display:grid;place-items:center;font-size:12.5px;font-weight:600;color:var(--mut)}
.wsteps .kb{align-self:stretch;border-radius:2px}
.wsteps .wn{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}.wsteps .wn b{font-size:16px;font-weight:600}
.wsteps .wn span{font-size:13px;color:var(--mut)}
.wsteps p{margin:4px 0 0;color:var(--sub);font-size:14px;max-width:760px}
.wsteps li.done b{color:var(--mut);text-decoration:line-through;text-decoration-color:#555}
.wsteps li.done p{color:var(--dim)}
.wsteps li.done:before{content:"✓";background:var(--acc);border-color:var(--acc);color:#0E0E0E}
.wchk{all:unset;cursor:pointer;display:inline-flex;align-items:center;gap:8px;font-size:13px;font-weight:600;color:var(--mut);padding:6px 10px;border:1px solid #333;border-radius:4px;white-space:nowrap}
.wchk:hover{border-color:var(--acc)}.wchk:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.wchk[aria-checked="true"]{color:var(--acc);border-color:rgba(31,203,106,.5)}
.wchk i{width:14px;height:14px;border:1.5px solid #555;border-radius:3px;display:grid;place-items:center;font-style:normal;font-size:11px;line-height:1}
.wchk[aria-checked="true"] i{background:var(--acc);border-color:var(--acc);color:#0E0E0E}
@media(max-width:640px){.wsteps li{grid-template-columns:26px 3px minmax(0,1fr)}.wsteps .wchk{grid-column:3;justify-self:start}.wkh .wkr{margin-left:0;width:100%;flex-wrap:wrap;gap:10px 14px}.wprog{flex:1;min-width:80px}}
.tbar{display:flex;gap:2px;height:6px;border-radius:3px;overflow:hidden}
.tlab{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:12px;margin-top:12px}
.tlab div{border-left:2px solid var(--c);padding-left:8px;font-size:13px;line-height:1.3}.tlab b{display:block;font-size:15px}.tlab span{color:var(--mut)}
.foot{color:var(--dim);font-size:12.5px;border-top:1px solid var(--line);padding:20px 0 40px}
#tip{position:fixed;z-index:200;pointer-events:none;background:#0C0C0C;border:1px solid #333;border-radius:4px;padding:8px 10px;font-size:13px;max-width:260px;display:none}
/* reproductor */
#rp{position:fixed;inset:0;z-index:100;background:rgba(8,8,8,.88);backdrop-filter:blur(4px);display:flex;align-items:center;justify-content:center;padding:14px}
#rp[hidden]{display:none}
.rp-box{background:#161616;border:1px solid var(--line2);border-radius:8px;width:min(1280px,100%);max-height:100%;overflow:auto;display:grid;grid-template-columns:1fr 320px}
@media(max-width:900px){.rp-box{grid-template-columns:1fr}}
.rp-main{padding:12px;min-width:0}.rp-main canvas{width:100%;display:block;background:#0C0C0C;border-radius:4px}
.rp-ctrl{display:flex;align-items:center;gap:8px;margin-top:10px;flex-wrap:wrap}
.rp-ctrl button{all:unset;cursor:pointer;font-weight:600;font-size:14px;padding:6px 12px;border:1px solid #333;border-radius:4px}
.rp-ctrl button:hover,.rp-ctrl button.on{border-color:var(--acc);color:var(--acc)}
#rp-play{background:var(--acc);color:#0E0E0E;border-color:var(--acc);min-width:22px;text-align:center}
.rp-scrubw{position:relative;flex:1;min-width:160px;display:flex;align-items:center}
#rp-scrub{width:100%;accent-color:#1FCB6A}
#rp-keymark{position:absolute;top:-8px;width:2px;height:8px;background:var(--acc);transform:translateX(-1px)}
.rp-side{border-left:1px solid var(--line);padding:20px;position:relative}
@media(max-width:900px){.rp-side{border-left:0;border-top:1px solid var(--line)}}
#rp-close{all:unset;cursor:pointer;position:absolute;right:14px;top:12px;font-size:20px;color:var(--mut)}
.rp-cat{display:inline-block;font-weight:600;font-size:13px;color:var(--cc)}
.rp-side h3{margin:4px 0 2px;font-size:22px;line-height:1.15}
.rp-where{color:var(--mut);font-size:13px;margin-bottom:16px}
.rp-steps{list-style:none;padding:0;margin:0;counter-reset:st}
.rp-steps li{counter-increment:st;padding:12px 0 12px 30px;position:relative;color:var(--mut);font-size:14px;border-top:1px solid var(--line)}
.rp-steps li:before{content:counter(st);position:absolute;left:0;top:12px;width:20px;height:20px;border-radius:50%;border:1px solid #333;display:grid;place-items:center;font-size:12px;font-weight:600}
.rp-steps li b{display:block;color:var(--text);font-size:14px}
.rp-steps li.on{color:var(--sub)}.rp-steps li.on:before{background:var(--acc);border-color:var(--acc);color:#0E0E0E}
.rp-detail{display:block;margin-top:6px;color:var(--warn);font-size:13px}
.rp-legend{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px;font-size:12px;color:var(--mut)}
.rp-legend span{display:inline-flex;gap:6px;align-items:center}.rp-legend i{width:10px;height:10px;border-radius:50%;display:inline-block}
.rp-nav{display:flex;justify-content:space-between;align-items:center;margin-top:16px;color:var(--dim);font-size:13px}
.rp-nav button{all:unset;cursor:pointer;font-weight:600;font-size:13px;color:var(--acc)}
.rp-nav button[disabled]{opacity:.3;pointer-events:none}
[data-app][hidden]{display:none!important}
.toprog{display:flex;align-items:center;gap:20px;flex-wrap:wrap;border:1px solid var(--line2);border-left:3px solid var(--acc);border-radius:6px;padding:18px 20px}.toprog>div{flex:1;min-width:260px}.toprog .cap{margin-bottom:0}
.vodg{margin-top:22px}.vodh{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin-bottom:12px}.vodh h3{margin:0;font-size:20px}.vods{font-weight:700;color:var(--mut);font-size:18px}.vodh .vbtn{margin-left:auto}
.vodr{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:8px}
.vrd{all:unset;cursor:pointer;display:flex;flex-direction:column;gap:6px;padding:12px;border:1px solid var(--line2);border-left:3px solid #555;border-radius:4px;background:#151515}
.vrd.W{border-left-color:var(--acc)}.vrd.L{border-left-color:var(--bad)}.vrd:hover{border-color:#3a3a3a;background:#1a1a1a}.vrd:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.vt{display:flex;align-items:center;gap:8px}.vt b{font-size:16px}.vside{font-size:11px;font-weight:700;padding:1px 6px;border-radius:3px}.vside.T{background:rgba(232,163,61,.18);color:#e8a33d}.vside.CT{background:rgba(90,162,240,.18);color:#5aa2f0}
.vres{font-size:13px;color:var(--mut)}.vsc{margin-left:auto;font-size:13px;color:var(--dim)}.vst{font-size:13px;color:var(--sub)}
.vmk{display:flex;align-items:center;gap:4px;font-size:12.5px;color:var(--mut)}.vmk i{width:8px;height:8px;border-radius:50%;display:inline-block}.vmk .ok{color:var(--acc)}
#rv-marks{position:absolute;left:0;right:0;top:-10px;height:8px;pointer-events:none}#rv-marks i{position:absolute;top:0;width:4px;height:9px;border-radius:2px;transform:translateX(-2px)}
.rv-only{display:none}#rp.rv .rv-only{display:inline-block}#rp.rv #rp-key,#rp.rv #rp-keymark{display:none}
.rv-sum{color:var(--sub);font-size:14px;margin:6px 0 14px}.rv-list{list-style:none;margin:0;padding:0}
.rv-list li{display:flex;align-items:center;gap:8px;border-top:1px solid var(--line);padding:8px 0;font-size:13.5px}
.rv-list li>button{all:unset;cursor:pointer;flex:1;display:flex;gap:8px;align-items:baseline}.rv-list li>button:hover b{color:var(--acc)}
.rv-list .tm{color:var(--dim);font-variant-numeric:tabular-nums;min-width:34px}.rv-list .ex{all:unset;cursor:pointer;font-size:12px;font-weight:600;color:var(--acc);white-space:nowrap}
.rv-list i{width:8px;height:8px;border-radius:50%;flex:none;display:inline-block}
.rv-chips{display:flex;flex-wrap:wrap;gap:4px;margin-top:14px}.rv-chips button{all:unset;cursor:pointer;font-size:12px;font-weight:700;width:30px;text-align:center;padding:4px 0;border-radius:3px;background:#1d1d1d;color:var(--mut);border-bottom:2px solid transparent}
.rv-chips button.W{border-bottom-color:var(--acc)}.rv-chips button.L{border-bottom-color:var(--bad)}.rv-chips button.on{background:#2c2c2c;color:#fff}
.rp-hint{color:var(--dim);font-size:12px;margin-top:8px}
</style><script>{{GUIA}}</script></head><body>
<svg width="0" height="0" style="position:absolute"><defs>
<symbol id="i-play" viewBox="0 0 24 24"><path d="M6 3l15 9-15 9z"/></symbol>
<symbol id="i-chev" viewBox="0 0 24 24"><path d="M6 9l6 6 6-6"/></symbol>
<symbol id="i-check" viewBox="0 0 24 24"><path d="M4 12l5 5L20 6"/></symbol>
<symbol id="i-back" viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></symbol>
<symbol id="i-folder" viewBox="0 0 24 24"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></symbol>
<symbol id="i-save" viewBox="0 0 24 24"><path d="M12 3v12M7 10l5 5 5-5M4 19h16"/></symbol>
</defs></svg>
<header class="top"><div class="wrap">
  <button class="abtn" data-app="home" hidden><svg class="ico"><use href="#i-back"/></svg>Volver</button>
  <span class="brand"><svg aria-hidden="true" width="26" height="26" viewBox="0 0 24 24"><path d="M2 2h15.5L22 6.5V22H2z" fill="#1FCB6A"/><g stroke="#0E0E0E" stroke-width="1.9" fill="none"><circle cx="12" cy="12" r="5.6"/><path d="M12 4v4.2M12 15.8V20M4 12h4.2M15.8 12H20"/></g><circle cx="12" cy="12" r="1.1" fill="#0E0E0E"/></svg>AImCoach</span>
  <div class="seg" id="vsel" role="group" aria-label="Partida"></div>
  <span class="grow"></span>
  <button class="abtn" data-app="folder" hidden><svg class="ico"><use href="#i-folder"/></svg>Carpeta</button>
  <button class="abtn primary" data-app="export" hidden><svg class="ico"><use href="#i-save"/></svg>Guardar copia</button>
</div></header>
<div id="views"></div>
<div class="wrap foot">Datos de la demo a 64 ticks por segundo. La nota (0–100) y el nivel (1–10) son una escala propia y orientativa, no la de FACEIT ni la de Valve. Los objetivos son los umbrales que usa el programa para detectar fallos. Movimiento y decisiones se miden con reglas sencillas: señalan patrones a revisar en la demo.</div>
<div id="tip"></div>
<div id="rp" hidden><div class="rp-box">
  <div class="rp-main"><canvas id="rp-cv"></canvas>
    <div class="rp-ctrl"><button id="rp-restart" title="Desde el principio">⟲</button><button id="rp-play">▶</button>
      <div class="rp-scrubw"><span id="rp-keymark"></span><div id="rv-marks"></div><input type="range" id="rp-scrub" min="0" max="100" step="0.01" value="0" aria-label="Avance"></div>
      <button data-rp-speed="0.5">0,5x</button><button data-rp-speed="1" class="on">1x</button><button data-rp-speed="2" class="rv-only">2x</button><button id="rp-key">Momento clave</button>
      <button id="rv-follow" class="rv-only on" aria-pressed="true">Seguirme</button><button id="rv-stop" class="rv-only on" aria-pressed="true">Parar en cada fallo</button></div>
    <div class="rp-hint">Vista desde arriba. El minimapa se calcula con la partida: sitios A y B en magenta, base CT en cian y base T en amarillo; nombres en cian del lado CT y en amarillo del lado T; más claro, más alto. Espacio para pausar, flechas para avanzar, Esc para cerrar.</div>
  </div>
  <div class="rp-side"><button id="rp-close" title="Cerrar">✕</button><div id="rp-side"></div></div>
</div></div>
<script type="application/json" id="rp-data">{{REPLAYS}}</script>
<script type="application/json" id="map-data">{{MAPLAYERS}}</script>
<script type="application/json" id="vod-data">{{VODDATA}}</script>
<script>
const VIEWS={{DATA}},KINDS={{KINDS}},MULTI={{MULTI}},CATC={{CATCOLOR}},META={{META}};
const RP=JSON.parse(document.getElementById('rp-data').textContent),MAPL=JSON.parse(document.getElementById('map-data').textContent);
const ACC='#1FCB6A',BAD='#FF5C5C',WARN='#FFB020';
const fmt=(v,s='',d=0)=>v==null||isNaN(v)?'–':(+v).toFixed(d).replace('.',',')+s;
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const col=(v,good,bad,hi=true)=>v==null?'var(--sub)':hi?(v>=good?ACC:v<bad?BAD:WARN):(v<=good?ACC:v>bad?BAD:WARN);
const sc=v=>v==null?'var(--mut)':v>=70?ACC:v>=50?WARN:BAD;
const CATK={Aim:'aim',Movimiento:'mov',Decisiones:'dec'};
const tip=document.getElementById('tip');
const pn=p=>String(p).replace(/([a-z])of([A-Z])/g,'$1 of $2').replace(/([a-z])([A-Z])/g,'$1 $2').replace(/([A-Z])([A-Z][a-z])/g,'$1 $2').replace('Bombsite','Sitio ').replace(/\s+/g,' ');
const play=(rp,txt)=>rp&&RP[rp]?`<button class="vbtn" data-rp="${esc(rp)}"><svg class="ico pl"><use href="#i-play"/></svg>${txt||'Ver jugada'}</button>`:'';

function levelRing(ov){const lv=ov==null?0:Math.max(1,Math.min(10,Math.round(ov/10))),c=sc(ov),L=2*Math.PI*27;
  return `<svg role="img" aria-label="Nivel ${lv} de 10" width="64" height="64" viewBox="0 0 64 64"><circle cx="32" cy="32" r="27" fill="none" stroke="#2A2A2A" stroke-width="5"/>
  <circle cx="32" cy="32" r="27" fill="none" stroke="${c}" stroke-width="5" stroke-dasharray="${L*lv/10} ${L}" transform="rotate(-90 32 32)"/>
  <text x="32" y="40" text-anchor="middle" font-family="Barlow,sans-serif" font-size="24" font-weight="700" fill="${c}">${lv}</text></svg>`}

function header(v){const k=v.kpi,m=META.matches,isG=v.id==='general';
  const mine=META.matches.find(x=>x.id===v.id);
  const sub=isG&&MULTI?`${m.length} partidas analizadas, ${v.rounds} rondas`:`${esc(v.label)}, ${v.rounds} rondas${mine&&mine.won+mine.lost?` · ${mine.won} : ${mine.lost}`:''}`;
  const wins=m.filter(x=>x.res==='win').length;
  const hs=[['K/D',fmt(k.kills/Math.max(k.deaths,1),'',2)],['ADR',fmt(k.adr)],['HS',fmt(k.hs,'%')],isG&&MULTI?['Victorias',`${wins} de ${m.length}`]:['K–D',`${k.kills}–${k.deaths}`]];
  const tabs=[['res','Resumen'],['aim','Aim',v.issue_n.Aim],['mov','Movimiento',v.issue_n.Movimiento],['dec','Decisiones',v.issue_n.Decisiones],['plays','Jugadas',v.moments.filter(x=>x.rp&&RP[x.rp]).length]].concat((v.vod||[]).length?[['vod','VOD',v.vod.reduce((a,g)=>a+g.rounds.length,0)]]:[]);
  return `<section class="band"><div class="wrap">
   <div class="prof"><div class="av">${esc(META.name.slice(0,1).toUpperCase())}</div>
    <div class="who"><h1>${esc(META.name)}</h1><div>${sub}</div></div>
    <div class="lvl">${levelRing(v.overall)}<div class="hs"><div class="l">Nivel</div><div class="v n">${v.overall==null?'–':Math.round(v.overall)} <span style="font-size:14px;color:var(--mut);font-weight:500">/ 100</span></div></div></div>
    <div class="hstats">${hs.map(([l,x])=>`<div class="hs"><div class="l">${l}</div><div class="v n">${x}</div></div>`).join('')}</div></div>
   <nav class="tabs" aria-label="Secciones">${tabs.map(([id,l,c],i)=>`<button data-pane="${id}" class="${i?'':'on'}">${l}${c?`<span class="c">${c}</span>`:''}</button>`).join('')}</nav>
  </div></section>`}

function resumen(v){const t=v.tm||{},k=v.kpi,c=v.cats||{},isG=v.id==='general';
  const prio=v.top.map(p=>`<div class="prow"><span class="bar" style="background:${CATC[p.cat]}"></span><span class="it"><b>${esc(p.title)}</b><span>${p.cat} · ${esc(p.ev)}</span></span><span class="big n">${esc(p.stat)}</span>${play(p.rp)||'<span></span>'}</div>`).join('')||'<div class="empty">Sin fallos claros.</div>';
  const ms=META.matches;
  const mt=`<div class="tbl" style="grid-template-columns:3px minmax(120px,1.6fr) 90px repeat(4,minmax(46px,1fr))">
    <span></span><span class="h">Mapa</span><span class="h">Resultado</span><span class="h r">K–D</span><span class="h r">ADR</span><span class="h r">HS</span><span class="h r">Nota</span>
    ${ms.map(m=>{const rc=m.res==='win'?ACC:m.res==='loss'?BAD:'var(--mut)';const rr=m.results.split('').map((x,i)=>`<i class="${x}${i===12?' s':''}"></i>`).join('');
      return `<div class="mrow" data-go="${m.id}"><span class="c" style="background:${rc};margin:14px 0;padding:0;border:0;border-radius:2px"></span><span class="c"><b>${esc(m.name)}</b><div class="rnds">${rr}</div></span>
      <span class="c n" style="color:${rc};font-weight:700">${m.won+m.lost?m.won+' : '+m.lost:'–'}</span><span class="c r n">${m.k}–${m.d}</span><span class="c r n">${fmt(m.adr)}</span><span class="c r n">${fmt(m.hs,'%')}</span><span class="c r n" style="font-weight:700;color:${sc(m.ov)}">${fmt(m.ov)}</span></div>`}).join('')}</div>`;
  const today=isG?`<section class="toprog"><div><h2>Tus ejercicios están en Progreso</h2>
    <div class="cap">El plan de entreno ya no sale de un solo análisis: se calcula con todas tus partidas recientes, así es más exacto. Lo tienes junto a tu evolución día a día en <b>Progreso</b>, en la pantalla principal de AImCoach.</div></div>
    <button class="vbtn" data-app="progress" hidden>Abrir Progreso</button></section>`:'';
  const areas=[['Aim','aim',CATC.Aim],['Movimiento','mov',CATC.Movimiento],['Decisiones','dec',CATC.Decisiones]].map(([n,key,cc])=>{const fi=(v.issue_html[n]||'').match(/<b>(.*?)<\/b>/);
    return `<div class="area" data-pane="${key}" role="button" tabindex="0"><div class="ah"><span>${n}</span><b class="n">${c[key]==null?'–':Math.round(c[key])}</b></div>
    <div class="mbar"><i style="width:${c[key]||0}%;background:${cc}"></i><span class="t"></span></div><div class="an">${fi?fi[1]:'Sin fallos claros'}</div></div>`}).join('');
  const stats=[['Primera bala',k.first,'%','40%',col(k.first,40,30)],['Precisión',k.acc,'%','35%',col(k.acc,35,22)],['Disparo sin frenar',k.moving,'%','20%',col(k.moving,20,30,false)],
    ['Tiempo hasta daño',k.ttd,' ms','350 ms',col(k.ttd,350,550,false)]].concat(t.duels!=null?[['Duelos de apertura',t.open_n?t.open_win:null,'%','55%',col(t.open_win,55,45)],
    ['Trades',t.trade_opps?t.trade_pct:null,'%','40%',col(t.trade_pct,40,25)],['Muertes sin apoyo',t.deaths?100*t.death_alone_untraded/Math.max(1,t.deaths-(t.death_last_alive||0)):null,'%','28%',col(t.deaths?100*t.death_alone_untraded/Math.max(1,t.deaths-(t.death_last_alive||0)):null,28,35,false)]]:[])
    .map(([l,x,u,tg,cc])=>`<div class="kv"><span>${l}</span><span><b class="n" style="color:${cc}">${fmt(x,u)}</b><small class="n">/ ${tg}</small></span></div>`).join('');
  return `<div class="two"><div class="main stack">
     <section><h2>Qué mejorar primero</h2>${prio}</section>
     <section><h2>Partidas</h2>${mt}</section>
     ${v.timeline?`<section><h2>Ronda a ronda</h2>${timeline(v)}</section>`:''}
     ${today}</div>
   <aside class="side stack"><section><h2>Áreas</h2>${areas}<div style="font-size:12px;color:var(--dim)">La marca gris indica 70, el objetivo.</div></section>
     <section><h2 style="margin-bottom:6px">Estadísticas</h2>${stats}</section>
     ${v.good.length?`<section class="good"><h2 style="margin-bottom:6px">Lo que haces bien</h2><ul>${v.good.map(g=>`<li><svg class="ico"><use href="#i-check"/></svg>${esc(g)}</li>`).join('')}</ul></section>`:''}</aside></div>`}

function aim(v){const h=v.hits,tot=Object.values(h).reduce((a,b)=>a+b,0)||1,mx=Math.max(...Object.values(h),1);
  const skills=[...v.scores].filter(s=>s[1]!=null).sort((a,b)=>b[1]-a[1]).map(([l,x])=>`<div class="srow"><span>${l}</span><div class="mbar"><i style="width:${x}%;background:${sc(x)}"></i><span class="t"></span></div><b class="n" style="color:${sc(x)}">${Math.round(x)}</b></div>`).join('');
  const hz=[['Cabeza','head',ACC],['Pecho','chest','#8A8A8A'],['Estómago','stomach','#5A5A5A'],['Brazos','arms','#5A5A5A'],['Piernas','legs','#5A5A5A']].map(([l,key,cc])=>
    `<div class="srow" style="grid-template-columns:90px minmax(0,1fr) 48px;padding:6px 0"><span>${l}</span><div class="mbar"><i style="width:${h[key]/mx*100}%;background:${cc}"></i></div><b class="n" style="font-size:15px">${Math.round(h[key]/tot*100)}%</b></div>`).join('');
  const p=v.place,sp=v.spray,smax=Math.max(50,...sp.map(r=>r[1]));
  const s14=sp.filter(r=>r[0]<=4),s5=sp.filter(r=>r[0]>=5),avg=a=>a.length?Math.round(a.reduce((x,r)=>x+r[1]*r[2],0)/Math.max(1,a.reduce((x,r)=>x+r[2],0))):null;
  const w=v.weapons.map(x=>`<span class="c"><b>${esc(x.name)}</b><div style="font-size:12.5px;color:var(--dim)">${x.n} duelos</div></span><span class="c r n" style="font-weight:700;color:${col(x.first,45,30)}">${fmt(x.first,'%')}</span><span class="c r n" style="font-weight:700;color:${col(x.moving,15,30,false)}">${fmt(x.moving,'%')}</span><span class="c r n" style="font-weight:700;color:${col(x.over,20,35,false)}">${fmt(x.over,'%')}</span><span class="c r n" style="font-weight:700">${x.kills}</span>`).join('');
  return `<p class="lead">${aimLead(v)}</p><div class="stack">${sensBlock(v)}
   <div class="cols2"><section><h2>Habilidades</h2>${skills}<div style="font-size:12px;color:var(--dim);margin-top:8px">La marca gris indica 70.</div></section>
    <div class="stack" style="gap:36px"><section><h2>Mira al aparecer el rival</h2><div class="split"><span style="flex:${p[0]};background:${ACC}"></span><span style="flex:${p[1]};background:${WARN}"></span><span style="flex:${p[2]};background:${BAD}"></span></div>
      <div class="trio"><div><b class="n">${p[0]}%</b><span>ya en la cabeza</span></div><div><b class="n">${p[1]}%</b><span>ajuste corto</span></div><div><b class="n">${p[2]}%</b><span>flick largo</span></div></div></section>
     <section><h2 style="margin-bottom:8px">Impactos por zona</h2>${hz}</section></div></div>
   <div class="cols2"><section><h2>Acierto en el spray, bala a bala</h2><div class="cap">Rifles y subfusiles</div>
     <div class="vbars">${sp.map(r=>`<div><span class="n">${r[1]}%</span><i style="height:${Math.max(2,r[1]/smax*130)}px;background:${r[0]<=4?'#8A8A8A':BAD}"></i></div>`).join('')}</div>
     <div class="vlab">${sp.map(r=>`<span class="n">${r[0]}</span>`).join('')}</div>
     <div style="font-size:14px;color:var(--sub);margin-top:14px">Balas 1 a 4: <b class="n">${fmt(avg(s14),'%')}</b>. A partir de la 5.ª: <b class="n" style="color:${BAD}">${fmt(avg(s5),'%')}</b>.</div></section>
    <section><h2 style="margin-bottom:4px">Por arma</h2><div class="tbl" style="grid-template-columns:minmax(80px,1.3fr) repeat(4,minmax(50px,1fr))">
     <span class="h" style="padding-top:10px">Arma</span><span class="h r" style="padding-top:10px">1.ª bala</span><span class="h r" style="padding-top:10px">Sin frenar</span><span class="h r" style="padding-top:10px">Flick pasado</span><span class="h r" style="padding-top:10px">Kills</span>${w}</div></section></div>
   <section><h2>Fallos de aim</h2>${v.issue_html.Aim||'<div class="empty">Sin fallos claros de aim.</div>'}</section></div>`}
const SENS_KEY='aimcoach-sens';
function sensSaved(){try{return JSON.parse(localStorage.getItem(SENS_KEY)||'{}')}catch(_){return {}}}
function sensPct(r){return r.verdict==='bajar'?-r.pct:r.verdict==='subir'?r.pct:0}
function sensBlock(v){const r=v.sens;if(!r)return '';
  const head={bajar:`Bájala un ${r.pct}%`,subir:`Súbela un ${r.pct}%`,mantener:'Déjala como está',pocos:'Faltan datos'}[r.verdict];
  const col={bajar:WARN,subir:WARN,mantener:ACC,pocos:'var(--mut)'}[r.verdict];
  const bar=(l,x,bad)=>x==null?'':`<div class="srow"><span>${l}</span><div class="mbar"><i style="width:${Math.min(100,x)}%;background:${x>=bad?WARN:'#8A8A8A'}"></i></div><b class="n" style="font-size:15px">${fmt(x,'%')}</b></div>`;
  const sv=sensSaved();
  return `<section class="sens"><div><h2 style="margin-bottom:4px">Tu sensibilidad</h2>
    <div class="sv" style="color:${col}">${head}${r.confidence?`<span class="sconf">confianza ${r.confidence}</span>`:''}</div>
    <ul class="sreasons">${r.reasons.map(t=>`<li>${esc(t)}</li>`).join('')}</ul>
    <div class="sbal">${bar('Te pasas del objetivo',r.over,28)}${bar('Te quedas corto',r.under,28)}${bar('Tiembla al ajustar',r.shaky,20)}</div>
    <p class="chint">Medido en ${r.n} flicks de estas demos. La demo no guarda tu sensibilidad: se deduce de cómo mueves la mira.</p></div>
   <div class="calc"><h3>Calcula tu valor</h3><div class="fl">
     <div><label>Tu sensibilidad en CS2<input class="sensIn" inputmode="decimal" placeholder="1,25" value="${esc(sv.s||'')}"></label></div>
     <div><label>DPI del ratón<input class="dpiIn" inputmode="numeric" placeholder="800" value="${esc(sv.d||'')}"></label></div></div>
     <div class="cres" data-pct="${sensPct(r)}">${sensCalc(sensPct(r),sv.s,sv.d)}</div></div></section>`}
function num(x){const v=parseFloat(String(x||'').replace(',','.'));return isFinite(v)&&v>0?v:null}
function sensCalc(pct,s,d){s=num(s);d=num(d);
  if(!s||!d)return '<div class="chint" style="margin:0">Escribe tu sensibilidad y tus DPI para ver el valor exacto. La sensibilidad está en Ajustes → Teclado/Ratón de CS2; los DPI, en el programa de tu ratón.</div>';
  const cm=x=>41563.6/(x*d),ns=Math.round(s*(1+pct/100)*1000)/1000,f=(x,dd=2)=>x.toFixed(dd).replace('.',',');
  const rango=c=>c<30?' · muy rápida':c>75?' · muy lenta':'';
  return `<div class="kv"><span>Ahora</span><span><b class="n">${f(cm(s),0)} cm</b><small class="n">por vuelta · eDPI ${Math.round(s*d)}${rango(cm(s))}</small></span></div>
    ${pct?`<div class="kv"><span>Recomendada</span><span><b class="n" style="color:var(--acc)">${f(cm(ns),0)} cm</b><small class="n">por vuelta · eDPI ${Math.round(ns*d)}</small></span></div>
    <div class="ccmd"><code title="Copiar para la consola de CS2">sensitivity ${ns}</code><span class="chint" style="margin:0">Pégalo en la consola o ponlo en Ajustes.</span></div>
    <p class="chint">Cámbiala de una vez y aguanta al menos una semana antes de juzgar: los primeros días siempre se siente rara.</p>`
    :`<p class="chint" style="margin:0">La mayoría de profesionales juegan entre unos 35 y 70 cm por vuelta completa.</p>`}`}
document.addEventListener('input',e=>{if(!e.target.matches('.sensIn,.dpiIn'))return;const box=e.target.closest('.calc');
  const s=box.querySelector('.sensIn').value,d=box.querySelector('.dpiIn').value;try{localStorage.setItem(SENS_KEY,JSON.stringify({s,d}))}catch(_){}
  document.querySelectorAll('.calc').forEach(c=>{if(c!==box){c.querySelector('.sensIn').value=s;c.querySelector('.dpiIn').value=d}const o=c.querySelector('.cres');o.innerHTML=sensCalc(+o.dataset.pct,s,d)})});

function aimLead(v){const s=Object.fromEntries(v.scores);const best=[...v.scores].filter(x=>x[1]!=null).sort((a,b)=>b[1]-a[1]),worst=[...best].reverse();
  return best.length?`Tu punto fuerte: ${best[0][0].toLowerCase()} (${Math.round(best[0][1])}). Lo que más te cuesta: ${worst[0][0].toLowerCase()} (${Math.round(worst[0][1])}) y ${worst[1]?worst[1][0].toLowerCase()+' ('+Math.round(worst[1][1])+')':''}.`:''}

function mov(v){const t=v.tm||{},k=v.kpi;if(t.duels==null)return `<section><h2>Fallos de movimiento</h2>${v.issue_html.Movimiento||'<div class="empty">Sin datos.</div>'}</section>`;
  const big=[['Disparo sin frenar',fmt(k.moving,'%'),'primeros disparos',col(k.moving,20,30,false)],['Peeks con W',fmt(t.w_peek_pct,'%'),`${t.peek_W_n} de ${t.peek_n}`,col(t.w_peek_pct,10,15,false)],
    ['Re-peek tras kill',t.death_repeek,'muertes',t.death_repeek>=2?BAD:ACC],['Te pillan corriendo',t.death_running,'muertes',t.death_running>=2?BAD:ACC],['Recargando',t.death_reloading,'muertes',t.death_reloading>=2?BAD:ACC]];
  const rows=[['Aguantando',t.hold_win,t.hold_n],['Asomando de lado',t['peek_A/D_win'],t['peek_A/D_n']],['Asomando con W',t.peek_W_win,t.peek_W_n],['Saltando',t.peek_salto_win,t.peek_salto_n],['Agachado',t.crouch_win,t.crouch_n]].filter(r=>r[2]>=3);
  const hmax=Math.max(...v.hist,1);
  return `<div class="bigs">${big.map(([l,x,s,cc])=>`<div><div class="l">${l}</div><div class="v n" style="color:${cc}">${x}</div><div class="s">${s}</div></div>`).join('')}</div>
   <div class="stack"><div class="cols2"><section><h2>Duelos ganados según cómo empiezan</h2><div class="cap">Entre paréntesis, cuántos duelos${t.duels_disadv?`. No cuentan ${t.duels_disadv} con peor arma que el rival (ecos, pistola contra rifle)`:''}</div>
    ${rows.map(([l,x,n])=>`<div class="srow" style="grid-template-columns:170px minmax(0,1fr) 48px"><span>${l} <span style="color:var(--dim)">(${n})</span></span><div class="mbar"><i style="width:${x||0}%;background:${col(x,50,40)}"></i><span class="t" style="left:50%"></span></div><b class="n" style="color:${col(x,50,40)}">${fmt(x,'%')}</b></div>`).join('')}
    <div style="font-size:12px;color:var(--dim);margin-top:8px">La marca gris indica 50%.</div></section>
   <section><h2>Tu velocidad al disparar</h2><div class="cap">Unidades por segundo en el primer disparo. Con rifle, por encima de 75 la bala ya no va donde apuntas (con la AUG o la SG 553 con mira, por encima de 51).</div>
    <div class="vbars">${v.hist.map((n,i)=>`<div><span class="n">${n||''}</span><i style="height:${Math.max(2,n/hmax*130)}px;background:${i*20<60?ACC:i*20<80?WARN:BAD}"></i></div>`).join('')}</div>
    <div class="vlab">${v.histL.map(l=>`<span class="n">${l}</span>`).join('')}</div></section></div>
   <section><h2>Fallos de movimiento</h2>${v.issue_html.Movimiento||'<div class="empty">Sin fallos claros de movimiento.</div>'}</section></div>`}

function dec(v){const t=v.tm||{};if(t.duels==null)return `<section><h2>Fallos de decisión</h2>${v.issue_html.Decisiones||'<div class="empty">Sin datos.</div>'}</section>`;
  const n=t.deaths||1,nt=Math.max(1,(t.deaths||0)-(t.death_last_alive||0)),pa=100*t.death_alone_untraded/nt;
  const big=[['Duelos de apertura',t.open_n?fmt(t.open_win,'%'):'–',`ganados de ${t.open_n}`,t.open_n>=4?col(t.open_win,55,45):'var(--text)'],['Trades',`${t.trades_done}/${t.trade_opps}`,'kills devueltas cuando podías',t.trade_opps>=5?col(t.trade_pct,40,25):'var(--text)'],
    ['Muertes sin apoyo',`${t.death_alone_untraded}/${nt}`,t.death_last_alive?`nadie a 25 m (sin contar ${t.death_last_alive} como último vivo)`:'nadie a 25 m',col(pa,28,35,false)],['Granadas sin usar',t.nades_left_total,`al morir, en ${t.death_nades} muertes`,t.death_nades/n>.2?BAD:ACC],
    ['Flashes',`${t.enemies_flashed}/${t.team_flashed}`,'enemigos / compañeros',t.team_flashed>=3&&t.team_flashed>=t.enemies_flashed*.5?BAD:ACC],['Clutches',`${t.clutch_win}/${t.clutch_n}`,'ganados / jugados','var(--text)']];
  const cc={'Duelo de cara':'#5A5A5A','Con peor arma':'#8B7355','Sin poder disparar':BAD,'Desde un lado/espalda':'#A78BFA','Corriendo':'#4EA1FF','Re-peek':'#2DD4BF','Recargando':WARN,'Cegado':'#F472B6'};
  const cs=Object.entries(t.death_causes||{}).sort((a,b)=>b[1]-a[1]);
  const ph=t.death_phase||{},pmax=Math.max(1,...Object.values(ph));
  const zones=(t.zones||[]).filter(z=>z.kills+z.deaths>=2),zm=Math.max(1,...zones.map(z=>Math.abs(z.kills-z.deaths)));
  return `<div class="bigs">${big.map(([l,x,s,c])=>`<div><div class="l">${l}</div><div class="v n" style="color:${c}">${x}</div><div class="s">${s}</div></div>`).join('')}</div>
   <div class="stack"><div class="cols2"><section><h2>Cómo mueres</h2><div class="cap">${t.death_traded} de tus ${t.deaths} muertes fueron tradeadas por tu equipo</div>
     <div class="split" style="height:10px">${cs.map(([k2,c])=>`<span style="flex:${c};background:${cc[k2]||'#888'}"></span>`).join('')}</div>
     ${cs.map(([k2,c])=>`<div class="kv"><span style="display:flex;gap:8px;align-items:center"><i style="width:9px;height:9px;border-radius:50%;background:${cc[k2]||'#888'}"></i>${k2}</span><span><b class="n">${c}</b><small class="n">${Math.round(c/n*100)}%</small></span></div>`).join('')}</section>
    <section><h2>Cuándo mueres</h2><div class="cap">Momento de la ronda</div>
     ${Object.entries(ph).map(([l,c],i)=>`<div class="srow" style="grid-template-columns:120px minmax(0,1fr) 40px"><span>${l}</span><div class="mbar" style="height:8px"><i style="width:${c/pmax*100}%;background:${i===0?'#A78BFA':'#5A5A5A'}"></i></div><b class="n" style="font-size:16px">${c}</b></div>`).join('')}</section></div>
   ${zones.length?`<section><h2>Tus zonas del mapa</h2><div class="tbl" style="grid-template-columns:minmax(120px,1.2fr) 70px 70px minmax(140px,2fr)">
     <span class="h">Zona</span><span class="h r">Kills</span><span class="h r">Muertes</span><span class="h" style="padding-left:16px">Balance</span>
     ${zones.map(z=>{const d=z.kills-z.deaths,w=Math.abs(d)/zm*50;return `<span class="c">${esc(pn(z.place))}</span><span class="c r n" style="color:${ACC};font-weight:700">${z.kills}</span><span class="c r n" style="color:${BAD};font-weight:700">${z.deaths}</span>
     <span class="c" style="padding-left:16px;display:flex;align-items:center"><span style="position:relative;flex:1;height:6px;background:var(--track);border-radius:3px"><i style="position:absolute;top:0;bottom:0;border-radius:3px;${d>=0?`left:50%;width:${w}%;background:${ACC}`:`right:50%;width:${w}%;background:${BAD}`}"></i><i style="position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:#555"></i></span></span>`}).join('')}</div></section>`:''}
   <section><h2>Fallos de decisión</h2>${v.issue_html.Decisiones||'<div class="empty">Sin fallos claros de decisión.</div>'}</section></div>`}

/* semana de entreno */
const WEEK=META.week||[],HOY=(new Date().getDay()+6)%7;
const KC={warm:'#5A5A5A',drill:'#1FCB6A',dm:'#4EA1FF',test:'#A78BFA'},KN={warm:'Calentamiento',drill:'Ejercicio',dm:'Deathmatch',test:'Prueba de la semana'};
const DK='aimcoach-semana-'+META.stamp,MEM={};
let selDay=Math.min(HOY,Math.max(WEEK.length-1,0));
const dayMin=d=>d.blocks.reduce((a,b)=>a+b.min,0);
const guia=n=>window.AimGuia?AimGuia.para(n):[],gxIds=d=>d.blocks.flatMap(b=>guia(b.name));
const ICO_PLAY='<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M3 1.5v9l7-4.5z" fill="currentColor"/></svg>';
function getDone(i){try{const v=localStorage.getItem(DK+'-'+i);if(v)return JSON.parse(v)}catch(_){}return MEM[i]||[]}
function setDone(i,arr){MEM[i]=arr;try{localStorage.setItem(DK+'-'+i,JSON.stringify(arr))}catch(_){}}
function wdCard(d,i){const done=getDone(i).length,n=d.blocks.length;
  return `<button class="wd${i===selDay?' on':''}" data-d="${i}" role="tab" aria-selected="${i===selDay}" aria-label="${esc(d.day)}: ${esc(d.focus)}, ${dayMin(d)} minutos">
    <span class="wt">${esc(d.day.slice(0,3))}${i===HOY?'<span class="hoy">Hoy</span>':''}</span><span class="wf">${esc(d.focus)}</span>
    <span class="wb">${d.blocks.map(b=>`<i style="flex:${b.min};background:${KC[b.kind]}"></i>`).join('')}</span>
    <span class="wm"><span class="n">${dayMin(d)} min</span><span class="n ${done===n?'ok':''}">${done===n?'✓ Hecho':done?`${done} de ${n}`:''}</span></span></button>`}
function wdDetail(i){const d=WEEK[i];if(!d)return '';const done=getDone(i),n=d.blocks.length,all=done.length===n;
  return `<div class="wkh"><div><h3>${esc(d.day)}</h3><div class="wkf">${esc(d.focus)}</div></div>
    <div class="wkr"><span><b class="n">${dayMin(d)} min</b></span><span class="n">${done.length} de ${n} hechos</span><span class="wprog"><i style="width:${done.length/n*100}%"></i></span>
    <button class="wchk" id="wkall" role="checkbox" aria-checked="${all}"><i>${all?'✓':''}</i>${all?'Día hecho':'Marcar todo'}</button></div></div>
    ${gxIds(d).length?`<button class="vbtn gxb" data-gx="${i}">${ICO_PLAY}Ver ejercicios explicados</button>`:''}
    <ol class="wsteps">${d.blocks.map((b,k)=>{const ok=done.includes(k);return `<li class="${ok?'done':''}"><span class="kb" style="background:${KC[b.kind]}"></span>
      <div><div class="wn"><b>${esc(b.name)}</b><span class="n">${b.min} min · ${KN[b.kind]}</span></div><p>${esc(b.how)}</p>${guia(b.name).length?`<button class="gxl" data-gxb="${k}">Cómo se hace</button>`:''}</div>
      <button class="wchk" data-k="${k}" role="checkbox" aria-checked="${ok}" aria-label="Marcar ${esc(b.name)} como hecho"><i>${ok?'✓':''}</i>${ok?'Hecho':'Marcar'}</button></li>`}).join('')}</ol>`}
function semana(){if(!WEEK.length)return '<div class="empty">Sin plan de entreno.</div>';
  return `<h2>Tu semana de entreno</h2><div class="cap">Unos 45 minutos de entreno mecánico al día, centrado en tus fallos. Elige un día para ver sus ejercicios en orden y márcalos al terminar. Con <b>Ver ejercicios explicados</b> ves cada uno animado, bien y mal hecho. Graba cada sesión con <code>record entreno</code> en la consola y analízala en el modo Entreno de la app para ver si mejoras.</div>
    <div class="wkstrip" role="tablist" aria-label="Días de la semana">${WEEK.map(wdCard).join('')}</div>
    <div class="wleg">${Object.keys(KC).filter(k=>WEEK.some(d=>d.blocks.some(b=>b.kind===k))).map(k=>`<span><i style="background:${KC[k]}"></i>${KN[k]}</span>`).join('')}</div>
    <section class="wkday" id="wkday" role="tabpanel">${wdDetail(selDay)}</section>`}
function redrawWeek(){const st=document.querySelector('.wkstrip');if(st)st.innerHTML=WEEK.map(wdCard).join('');const dd=document.getElementById('wkday');if(dd)dd.innerHTML=wdDetail(selDay)}

function timeline(v){const n=Math.max(v.rounds,...v.moments.map(m=>m.round),1),cols=[];
  for(let r=1;r<=n;r++){const ms=v.moments.map((m,i)=>[m,i]).filter(([m])=>m.round===r);
    cols.push(`<div class="rc${r===13?' half':''}"><span class="rn">${r}</span><span class="rr ${v.results[r]||''}"></span>${ms.slice(0,5).map(([m,i])=>`<span class="dot" data-i="${i}" style="background:${(KINDS[m.kind]||['','#888'])[1]}"></span>`).join('')}</div>`)}
  return `<div class="tl" style="grid-template-columns:repeat(${n},minmax(18px,1fr))">${cols.join('')}</div>`}
function plays(v){
  const chips=[['all','Todas',''],['Aim','Aim',CATC.Aim],['Movimiento','Movimiento',CATC.Movimiento],['Decisiones','Decisiones',CATC.Decisiones]].map(([f,l,c],i)=>`<button class="chip${i?'':' on'}" data-f="${f}">${c?`<i style="background:${c}"></i>`:''}${l}</button>`).join('');
  const rows=v.moments.map((m,i)=>{const [kn,c,cat]=KINDS[m.kind]||[m.kind,'#888','Aim'];
    return `<div class="mom" id="mom-${v.id}-${i}" data-cat="${cat}"><div class="rd"><b class="n">${m.round}</b><span>ronda</span></div><span class="bar" style="background:${c}"></span>
     <div style="min-width:0"><div class="k">${kn}</div><div class="d">${esc(m.detail)}</div><div class="w">${MULTI?esc(m.map)+', ':''}segundo ${m.secs}${m.weapon?', '+esc(m.weapon.toUpperCase()):''}${m.vt?', vídeo '+m.vt:''}</div>
     ${m.clip?`<video src="${esc(m.clip)}" controls muted preload="metadata" playsinline style="width:100%;max-width:420px;margin-top:8px;border-radius:4px"></video>`:''}</div>
     <div class="act">${play(m.rp)}<code title="Copiar comando para la consola de CS2">demo_gototick ${m.tick}</code></div></div>`}).join('');
  return `${v.timeline?`<section style="margin-bottom:12px"><h2>Ronda a ronda</h2><div class="cap">Cada cuadro es un fallo; la línea de abajo, ronda ganada (verde) o perdida (rojo). Pulsa uno para ver la jugada.</div>${timeline(v)}</section>`:''}
   <div class="chips">${chips}</div><div class="moms">${rows||'<div class="empty">Sin momentos destacados.</div>'}</div>`}

function vod(v){
  const cc={Aim:CATC.Aim,Movimiento:CATC.Movimiento,Decisiones:CATC.Decisiones};
  return `<section><h2>VOD: todas tus rondas</h2><div class="cap">Cada ronda entera, de la primera a la última, vista desde arriba. Tus fallos están marcados en la línea de tiempo y el vídeo se para en cada uno para que veas qué pasó.</div>
  ${v.vod.map((g,gi)=>{const ids=g.rounds.map(r=>r.id).join(','),last=g.rounds[g.rounds.length-1],sc=last?last.score:[0,0];
   return `<div class="vodg"><div class="vodh"><h3>${esc(g.map)}</h3><span class="vods n">${sc[0]} : ${sc[1]}</span><button class="vbtn" data-rv="${g.rounds[0].id}" data-rv-list="${ids}" data-rv-auto="1">${ICO_PLAY}Ver la partida entera</button></div>
   <div class="vodr">${g.rounds.map(r=>`<button class="vrd ${r.res}" data-rv="${r.id}" data-rv-list="${ids}" aria-label="Ronda ${r.round}: ${r.res==='W'?'ganada':r.res==='L'?'perdida':'sin resultado'}">
     <span class="vt"><b>R${r.round}</b><span class="vside ${r.side}">${r.side}</span><span class="vres">${r.res==='W'?'Ganada':r.res==='L'?'Perdida':''}</span><span class="vsc n">${r.score[0]}:${r.score[1]}</span></span>
     <span class="vst">${r.kills} kill${r.kills===1?'':'s'} · ${r.dmg} daño${r.death?` · moriste a los ${Math.round(r.death.secs)} s`:' · sobreviviste'}</span>
     <span class="vmk">${r.marks?`${r.cats.map(c=>`<i style="background:${cc[c]||'#888'}"></i>`).join('')}${r.marks} fallo${r.marks===1?'':'s'}`:'<span class="ok">Sin fallos</span>'}</span></button>`).join('')}</div></div>`}).join('')}</section>`}
function renderView(v){const el=document.createElement('div');el.className='view';el.id='view-'+v.id;el.hidden=true;
  el.innerHTML=header(v)+`<main class="wrap">
   <div class="pane on" data-pane="res">${resumen(v)}</div><div class="pane" data-pane="aim">${aim(v)}</div><div class="pane" data-pane="mov">${mov(v)}</div>
   <div class="pane" data-pane="dec">${dec(v)}</div><div class="pane" data-pane="plays">${plays(v)}</div>${(v.vod||[]).length?`<div class="pane" data-pane="vod">${vod(v)}</div>`:''}
   </main>`;
  return el}

/* navegación */
const host=document.getElementById('views');VIEWS.forEach(v=>host.appendChild(renderView(v)));
document.getElementById('vsel').innerHTML=VIEWS.map((v,i)=>`<button data-go="${v.id}" class="${i?'':'on'}">${esc(v.label)}</button>`).join('');
if(!MULTI)document.getElementById('vsel').style.display='none';
let curPane='res';
function cur(){return document.querySelector('.view:not([hidden])')}
function go(id){const pane=curPane;document.querySelectorAll('.view').forEach(e=>e.hidden=e.id!=='view-'+id);
  document.querySelectorAll('#vsel button').forEach(b=>b.classList.toggle('on',b.dataset.go===id));
  if(!cur().querySelector(`.pane[data-pane="${pane}"]`))curPane='res';setPane(curPane);window.scrollTo({top:0})}
function setPane(id){curPane=id;const v=cur();v.querySelectorAll('.pane').forEach(p=>p.classList.toggle('on',p.dataset.pane===id));
  v.querySelectorAll('.tabs button').forEach(b=>b.classList.toggle('on',b.dataset.pane===id));
  if(id==='train'){const w=v.querySelector('.wd.on'),st=v.querySelector('.wkstrip');if(w&&st)st.scrollLeft=Math.max(0,w.offsetLeft-st.offsetLeft-8)}}
document.addEventListener('click',e=>{
  if(e.target.closest('[data-rp]'))return;
  const gx=e.target.closest('[data-gx],[data-gxb]');if(gx&&window.AimGuia){
    if(gx.dataset.gxb!=null){const b=WEEK[selDay].blocks[+gx.dataset.gxb];AimGuia.abrir(guia(b.name),b.name,'Otros ejercicios')}
    else{const d=WEEK[+gx.dataset.gx];AimGuia.abrir(gxIds(d),'Ejercicios del '+d.day.toLowerCase(),'Para tus partidas y otros días')}return}
  const wd=e.target.closest('.wd');if(wd){selDay=+wd.dataset.d;redrawWeek();return}
  const wc=e.target.closest('.wchk');if(wc){let done=getDone(selDay).slice();
    if(wc.id==='wkall')done=done.length===WEEK[selDay].blocks.length?[]:WEEK[selDay].blocks.map((_,k)=>k);
    else{const k=+wc.dataset.k;done=done.includes(k)?done.filter(x=>x!==k):done.concat(k)}
    setDone(selDay,done);redrawWeek();return}
  const g=e.target.closest('[data-go]');if(g){go(g.dataset.go);return}
  const p=e.target.closest('[data-pane]:not(.pane)');if(p){setPane(p.dataset.pane);if(!p.closest('.tabs'))window.scrollTo({top:cur().querySelector('.tabs').getBoundingClientRect().top+scrollY-70,behavior:'smooth'});return}
  const c=e.target.closest('code');if(c){try{navigator.clipboard.writeText(c.textContent)}catch(_){};c.classList.add('ok');setTimeout(()=>c.classList.remove('ok'),1200);return}
  const f=e.target.closest('.chip');if(f){const v=cur();v.querySelectorAll('.chip').forEach(x=>x.classList.toggle('on',x===f));v.querySelectorAll('.mom').forEach(m=>m.style.display=(f.dataset.f==='all'||m.dataset.cat===f.dataset.f)?'':'none');return}
  const d=e.target.closest('.dot');if(d){const vv=VIEWS.find(x=>'view-'+x.id===cur().id),mm=vv.moments[+d.dataset.i];
    if(mm&&mm.rp&&RP[mm.rp]&&window.openReplay){window.openReplay(mm.rp,vv.moments.filter(x=>x.rp&&RP[x.rp]).map(x=>x.rp));return}
    setPane('plays');const m=document.getElementById(`mom-${vv.id}-${d.dataset.i}`);if(m)setTimeout(()=>m.scrollIntoView({behavior:'smooth',block:'center'}),60)}
});
document.addEventListener('keydown',e=>{if(e.key==='Enter'&&e.target.matches('.area'))e.target.click();
  if(e.target.matches('.wd')&&(e.key==='ArrowRight'||e.key==='ArrowLeft')){e.preventDefault();selDay=(selDay+(e.key==='ArrowRight'?1:WEEK.length-1))%WEEK.length;redrawWeek();document.querySelector(`.wd[data-d="${selDay}"]`).focus()}});
document.addEventListener('mousemove',e=>{const d=e.target.closest('.dot');if(!d){tip.style.display='none';return}
  const vv=VIEWS.find(x=>'view-'+x.id===cur().id),m=vv.moments[+d.dataset.i];
  tip.innerHTML=`<b>${(KINDS[m.kind]||[m.kind])[0]}</b><br>Ronda ${m.round}, segundo ${m.secs}<br><span style="color:#8A8A8A">${esc(m.detail)}</span>`;tip.style.display='block';
  tip.style.left=Math.min(e.clientX+14,innerWidth-280)+'px';tip.style.top=(e.clientY+14)+'px'});
go(VIEWS[0].id);
/* dentro de la app */
function reportDir(){let p=decodeURIComponent(location.pathname);if(/^\/[A-Za-z]:/.test(p))p=p.slice(1);return p.replace(/[\/][^\/]*$/,'')}
function initApp(){if(window.pywebview&&window.pywebview.api)document.querySelectorAll('[data-app]').forEach(b=>b.hidden=false)}
window.addEventListener('pywebviewready',initApp);initApp();
document.addEventListener('click',e=>{const b=e.target.closest('[data-app]');if(!b||!window.pywebview)return;const a=window.pywebview.api;
  if(b.dataset.app==='home')a.home();else if(b.dataset.app==='progress')a.open_progress();else if(b.dataset.app==='folder')a.open_folder(reportDir());else a.export_report(reportDir())});
</script>
<script>{{REPLAYER}}</script></body></html>"""
