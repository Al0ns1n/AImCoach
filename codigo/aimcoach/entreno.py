"""Modo Entreno: analiza demos grabadas entrenando (mapas de aim, partidas con bots o deathmatch),
guarda cada sesión en tu historial y te dice si mejoras y qué corregir de tu técnica."""
from __future__ import annotations

import json
import math
import os
import re
from datetime import datetime

import numpy as np

from .analysis import analyze, weapon_breakdown
from .report import CLS_NAME
from .demo_loader import Demo, TICKRATE

AIM_MAPS = re.compile(r"aim|botz|train|yprac|recoil|prefire|reflex|flick|spray|crashz|warmup|practice|dm_", re.I)

KINDS = {"aim": "Mapa de aim", "bots": "Partida con bots", "dm": "Deathmatch", "partida": "Partida"}

# métricas que se siguen sesión a sesión: clave, nombre, unidad, ¿más es mejor?, objetivo por tipo
METRICS = [
    ("first", "Primera bala", "%", True, {"aim": 55, "bots": 45, "dm": 40}),
    ("hs", "Kills a la cabeza", "%", True, {"aim": 60, "bots": 50, "dm": 45}),
    ("moving", "Disparo sin frenar", "%", False, {"aim": 15, "bots": 20, "dm": 20}),
    ("head_ready", "Mira ya en la cabeza", "%", True, {"aim": 40, "bots": 40, "dm": 40}),
    ("overshoot", "Flicks pasados", "%", False, {"aim": 20, "bots": 20, "dm": 20}),
    ("spray_late", "Spray desde la 5.ª bala", "%", True, {"aim": 30, "bots": 30, "dm": 25}),
    ("ttd", "Tiempo hasta dañar", " ms", False, {"aim": 300, "bots": 350, "dm": 350}),
    ("kpm", "Kills por minuto", "", True, {}),
    ("acc", "Precisión", "%", True, {"aim": 45, "bots": 35, "dm": 30}),
]
METRIC = {m[0]: m for m in METRICS}


# ----------------------------------------------------------------------------- detección
def detect(demo: Demo, player: int) -> dict:
    """¿Qué tipo de entreno es? aim (mapa de aim), bots (partida contra bots) o dm (deathmatch)."""
    mp = (demo.map_name or "").lower()
    bots = {sid for sid in demo.p if sid < 0}
    humans = {sid for sid in demo.p if sid > 0}
    kills = demo.deaths[demo.deaths.attacker_steamid == player] if len(demo.deaths) else demo.deaths
    victims = set(kills.user_steamid.astype(int)) if len(kills) else set()
    rounds_won = 0
    if len(demo.round_ends) and "winner" in demo.round_ends:
        rounds_won = int(demo.round_ends.winner.astype(str).isin(["T", "CT", "2", "3"]).sum())
    # ¿todos contra todos? alguna kill a alguien de tu mismo equipo
    ffa = False
    me = demo.p.get(player)
    if me is not None and len(kills):
        same = 0
        for t, v in zip(kills.tick, kills.user_steamid.astype(int)):
            i = demo.idx(int(t))
            if v in demo.p and demo.p[v]["team_num"][i] == me["team_num"][i]:
                same += 1
        ffa = same >= max(2, 0.2 * len(kills))
    if AIM_MAPS.search(mp) or mp.startswith("workshop"):
        kind = "aim"
    elif rounds_won >= 6:
        kind = "partida"
    elif victims and victims <= bots and len(humans) <= 2:
        kind = "bots"
    elif rounds_won <= 1:
        kind = "dm"
    else:
        kind = "bots" if bots and not (humans - {player}) else "dm"
    return dict(kind=kind, label=KINDS[kind], ffa=ffa, bots=len(bots), humans=len(humans))


def _ffa_teams(demo: Demo, player: int):
    """En el todos contra todos, el resto de jugadores cuenta como rival."""
    for sid, d in demo.p.items():
        d["team_num"] = np.full(demo.n, 3.0 if sid == player else 2.0)


def es_entreno(path: str) -> bool:
    """Pista rápida por el nombre del mapa (sin leer toda la demo)."""
    try:
        from demoparser2 import DemoParser
        from .demo_loader import descomprimir_si_hace_falta
        mp = DemoParser(descomprimir_si_hace_falta(path)).parse_header().get("map_name", "")
        return bool(AIM_MAPS.search(mp or "")) or (mp or "").startswith("workshop")
    except Exception:
        return False


# ----------------------------------------------------------------------------- una sesión
def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else round(float(v), d)


def analyze_session(path: str, player: int) -> tuple[dict, object, dict]:
    """Analiza una demo de entreno. Devuelve (sesión, Analysis, desglose por arma)."""
    d = Demo(path, training=True)
    if player not in d.p:
        raise ValueError("No apareces en esta demo.")
    det = detect(d, player)
    if det["kind"] == "partida":
        raise ValueError("es una partida con rondas, no un entreno: analízala en el modo Partida.")
    if det["ffa"]:
        _ffa_teams(d, player)
    a = analyze(d, player)
    W = weapon_breakdown(a)
    M = a.metrics

    me = d.p[player]
    alive_s = float(me["alive"].sum()) / TICKRATE
    total_s = (d.t1 - d.t0) / TICKRATE
    minutes = max(alive_s, total_s * 0.5) / 60 if alive_s > 30 else total_s / 60

    # tiempo entre kills (mapas de aim: lo rápido que encadenas objetivos)
    kills = d.deaths[(d.deaths.attacker_steamid == player) & (d.deaths.user_steamid != player)]
    kt = np.sort(kills.tick.to_numpy()) if len(kills) else np.array([])
    gaps = np.diff(kt) / TICKRATE if len(kt) > 1 else np.array([])
    gaps = gaps[(gaps > 0.05) & (gaps < 8)]
    # tiempo desde el primer disparo de la ráfaga hasta la kill
    ttk = [(b.shot_ticks[-1] - b.t0) * 1000 / TICKRATE for b in a.bursts if b.killed_target]

    sc = M.get("placement_scatter_deg") or []
    dist = [math.hypot(x, y) for x, y in sc]
    head_ready = 100 * sum(v <= 2 for v in dist) / len(dist) if dist else None
    short_adj = 100 * sum(2 < v <= 5 for v in dist) / len(dist) if dist else None

    wmain = max(W.items(), key=lambda kv: kv[1]["n"])[0] if W else None
    st = os.stat(path)
    ses = dict(
        id=f"{os.path.basename(path)}|{st.st_size}",
        file=os.path.basename(path),
        date=datetime.fromtimestamp(st.st_mtime).isoformat(timespec="minutes"),
        analysed=datetime.now().isoformat(timespec="minutes"),
        map=d.map_name.split("/")[-1], kind=det["kind"], label=det["label"], ffa=det["ffa"],
        minutes=_r(minutes), kills=int(a.kills), deaths=len(a.deaths),
        shots=int(M.get("total_shots") or 0),
        kpm=_r(a.kills / minutes, 2) if minutes > 0.3 else None,
        hs=_r(M.get("hs_kill_pct")), first=_r(M.get("first_bullet_pct")), acc=_r(M.get("accuracy_pct")),
        moving=_r(M.get("moving_first_shot_pct")), head_ready=_r(head_ready), short_adj=_r(short_adj),
        low=_r(M.get("placement_low_pct")), overshoot=_r(M.get("overshoot_pct")),
        spray_early=_r((M.get("spray_2_4") or (None,))[0]), spray_late=_r((M.get("spray_5_10") or (None,))[0]),
        spray_late_n=int((M.get("spray_5_10") or (0, 0))[1]),
        ttd=_r(M.get("ttd_ms_median"), 0), airborne=_r(M.get("airborne_pct")),
        kill_gap=_r(float(np.median(gaps)), 2) if len(gaps) >= 5 else None,
        ttk=_r(float(np.median(ttk)), 0) if len(ttk) >= 5 else None,
        shots_per_kill=_r(M.get("total_shots", 0) / a.kills, 1) if a.kills else None,
        weapon=CLS_NAME.get(wmain, wmain) if wmain else None,
        hits={k: int(v) for k, v in a.hitgroups.items()},
        spray={str(k): [_r(p), int(n)] for k, (p, n) in (M.get("spray_by_bullet") or {}).items() if n >= 5 and p is not None},
        place=[_r(head_ready), _r(short_adj), _r(100 - (head_ready or 0) - (short_adj or 0)) if dist else None],
        placement_n=len(dist), flicks_n=int(M.get("flicks_n") or 0), strafe_n=int(M.get("strafe_n") or 0),
        weapons=[dict(name=CLS_NAME.get(c, c), n=w["n"], kills=w["kills"], first=_r(w["first_hit"]),
                      moving=_r(w["moving"]), over=_r(w["overshoot"])) for c, w in W.items()],
    )
    return ses, a, W


# ----------------------------------------------------------------------------- historial
def history_path(data_dir: str) -> str:
    return os.path.join(data_dir, "entreno", "historial.json")


def load_history(data_dir: str, player: int | None = None) -> list[dict]:
    try:
        with open(history_path(data_dir), encoding="utf-8") as f:
            h = json.load(f)
    except (OSError, ValueError):
        return []
    if player is not None:
        h = [s for s in h if str(s.get("player")) == str(player)]
    return sorted(h, key=lambda s: s.get("date", ""))


def save_sessions(data_dir: str, sessions: list[dict]):
    p = history_path(data_dir)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    try:
        with open(p, encoding="utf-8") as f:
            h = json.load(f)
    except (OSError, ValueError):
        h = []
    ids = {(s["id"], str(s.get("player"))) for s in sessions}
    h = [s for s in h if (s.get("id"), str(s.get("player"))) not in ids] + sessions
    h.sort(key=lambda s: s.get("date", ""))
    tmp = p + ".part"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(h, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


# ----------------------------------------------------------------------------- comparar y diagnosticar
def compare(ses: dict, history: list[dict]) -> dict:
    """Para cada métrica: valor de hoy, la sesión anterior del mismo tipo y tu media reciente."""
    prev = [s for s in history if s["id"] != ses["id"] and s.get("date", "") <= ses.get("date", "")]
    same = [s for s in prev if s.get("kind") == ses.get("kind")] or prev
    last = same[-1] if same else None
    out = {}
    for key, name, unit, up, tgt in METRICS:
        v = ses.get(key)
        vals = [s.get(key) for s in same[-5:] if s.get(key) is not None]
        avg = sum(vals) / len(vals) if vals else None
        pv = last.get(key) if last else None
        delta = None if v is None or pv is None else v - pv
        thr = {" ms": 15, "": 0.03}.get(unit, 1)
        better = None if delta is None or abs(delta) < thr else (delta > 0) == up
        out[key] = dict(name=name, unit=unit, up=up, value=v, prev=pv, avg=avg, delta=delta, better=better,
                        target=tgt.get(ses.get("kind")))
    out["_prev"] = dict(date=last["date"], label=last["label"], map=last["map"]) if last else None
    out["_n"] = len(same)
    return out


def _lvl(gap):
    return "alta" if gap >= 15 else "media" if gap >= 6 else "baja"


def diagnose(ses: dict) -> tuple[list[dict], list[str]]:
    """Fallos de técnica de la sesión, con qué corregir y qué hacer en la siguiente."""
    k = ses["kind"]
    iss, good = [], []

    def add(key, title, stat, evidence, why, fix, nxt, gap, metric=None):
        iss.append(dict(key=key, title=title, stat=stat, evidence=evidence, why=why, fix=fix, next=nxt,
                        level=_lvl(gap), severity=gap, metric=metric))

    mv, n = ses.get("moving"), ses.get("strafe_n", 0)
    tgt = METRIC["moving"][4][k]
    if mv is not None and n >= 10:
        if mv > tgt:
            add("moving", "Disparas sin frenar", f"{mv:.0f}%",
                f"{mv:.0f}% de tus primeros disparos van moviéndote (objetivo: menos del {tgt}%).",
                "Si disparas mientras te mueves, la primera bala sale desviada aunque tengas la mira encima: en el entreno lo pagas en tiros que no entran y en partida, en duelos que pierdes.",
                ["Suelta la tecla de movimiento y pulsa la contraria un instante (A → D) justo antes del clic.",
                 "Piensa en «paro, disparo»: el clic llega cuando el muñeco ya está quieto, no a la vez.",
                 "Con rifle, por debajo de unas 34 unidades/s la bala ya va donde apuntas."],
                "Haz 10 minutos de strafe-disparo: mueve A-D entre dos objetivos y dispara solo en el instante en que paras. Cuenta en voz baja «paro, disparo».",
                mv - tgt, "moving")
        else:
            good.append(f"Frenas bien antes de disparar: solo el {mv:.0f}% de tus primeros disparos van en movimiento.")

    fb = ses.get("first")
    tgt = METRIC["first"][4][k]
    if fb is not None and ses.get("shots", 0) >= 30:
        if fb < tgt:
            add("first", "La primera bala falla", f"{fb:.0f}%",
                f"Aciertas la primera bala en el {fb:.0f}% de las ráfagas (objetivo: {tgt}%).",
                "La primera bala es la más precisa. Si falla, dependes del spray y de que el rival no te mate antes.",
                ["Llega al objetivo y para la mira medio segundo antes de disparar: precisión primero, velocidad después.",
                 "Dispara un tiro y suelta; no encadenes clics si el primero no ha entrado.",
                 "Si fallas por poco hacia el mismo lado, revisa la sensibilidad: puede que te pases o te quedes corto."],
                "Sesión de tiro a tiro: solo un disparo por objetivo, sin spray, y apunta a la cabeza. Baja el ritmo hasta acertar 6 de cada 10.",
                tgt - fb, "first")
        else:
            good.append(f"Tu primera bala entra el {fb:.0f}% de las veces.")

    hr, pn = ses.get("head_ready"), ses.get("placement_n", 0)
    if hr is not None and pn >= 10:
        low = ses.get("low") or 0
        if hr < 40:
            add("place", "La mira no está en la cabeza cuando aparece el rival", f"{hr:.0f}%",
                f"Solo en el {hr:.0f}% de las veces tenías ya la mira a la altura de la cabeza al aparecer el objetivo"
                + (f"; en el {low:.0f}% estaba por debajo." if low >= 20 else "."),
                "Cuanto menos tengas que mover la mira al aparecer el rival, antes disparas. Lo ideal es que solo tengas que hacer clic.",
                ["Lleva la mira siempre a la altura de la cabeza, también mientras te mueves entre objetivos.",
                 "Apunta al borde de la esquina por donde va a salir, no al centro de la pared.",
                 "Mira al suelo solo para saltar o bajar escaleras y vuelve a subir la mira."],
                "En DM o en un mapa de prefire, muévete con la mira pegada a la altura de la cabeza y castígate cada vez que la bajes: vuelve a empezar el recorrido.",
                (40 - hr) + (10 if low >= 30 else 0), "head_ready")
        elif hr >= 55:
            good.append(f"Tu mira ya está en la cabeza el {hr:.0f}% de las veces que aparece un objetivo.")

    ov, fn = ses.get("overshoot"), ses.get("flicks_n", 0)
    if ov is not None and fn >= 8:
        if ov > 20:
            add("overshoot", "Te pasas en los flicks", f"{ov:.0f}%",
                f"En el {ov:.0f}% de tus movimientos grandes de mira te pasas del objetivo y tienes que volver.",
                "Pasarte y corregir te cuesta tiempo y te hace disparar cuando la mira todavía se mueve.",
                ["Frena la mano al final del movimiento: más lento los últimos centímetros.",
                 "Mueve el brazo para los giros grandes y la muñeca solo para el ajuste final.",
                 "Si siempre te pasas, prueba a bajar un poco la sensibilidad (5–10%) durante una semana."],
                "Flicks lentos: elige objetivos lejanos y haz el movimiento a medio ritmo, parando justo encima. Sube la velocidad solo cuando ya no te pases.",
                ov - 20, "overshoot")
        else:
            good.append(f"Controlas los flicks: solo te pasas en el {ov:.0f}%.")

    sl, sn = ses.get("spray_late"), ses.get("spray_late_n", 0)
    tgt = METRIC["spray_late"][4][k]
    if sl is not None and sn >= 15:
        if sl < tgt:
            add("spray", "El spray se te va a partir de la 5.ª bala", f"{sl:.0f}%",
                f"De la 5.ª a la 10.ª bala aciertas el {sl:.0f}% (objetivo: {tgt}%)"
                + (f", frente al {ses['spray_early']:.0f}% de las balas 2 a 4." if ses.get("spray_early") is not None else "."),
                "El retroceso sube y luego se va de lado. Si no tiras la mira hacia abajo a la vez, las balas acaban por encima de la cabeza.",
                ["Tira hacia abajo desde la 2.ª bala, cada vez más fuerte hasta la 10.ª.",
                 "A partir de la 10.ª el patrón va a la izquierda y luego a la derecha: compénsalo al revés.",
                 "A distancia, mejor ráfagas cortas de 3–5 balas que el spray entero."],
                "Spray contra la pared a 15 metros: 20 cargadores intentando que todos los agujeros queden en un círculo. Luego, lo mismo contra un bot quieto.",
                tgt - sl, "spray_late")

    hs = ses.get("hs")
    tgt = METRIC["hs"][4][k]
    if hs is not None and ses.get("kills", 0) >= 15:
        if hs < tgt:
            add("hs", "Pocas kills a la cabeza", f"{hs:.0f}%",
                f"El {hs:.0f}% de tus kills son a la cabeza (objetivo en {ses['label'].lower()}: {tgt}%).",
                "Si apuntas al pecho necesitas varias balas por kill; a la cabeza, con una basta.",
                ["Apunta a la cabeza aunque falles más al principio: la precisión llega con las repeticiones.",
                 "Ajusta la altura de la mira a la cabeza del objetivo según la distancia: más lejos, más baja."],
                "Solo vale la cabeza: haz una sesión en la que las kills al cuerpo no cuentan.",
                (tgt - hs) * 0.7, "hs")
        elif hs >= tgt + 10:
            good.append(f"El {hs:.0f}% de tus kills son a la cabeza.")

    ttd = ses.get("ttd")
    tgt = METRIC["ttd"][4][k]
    if ttd is not None and k != "aim":
        if ttd > tgt + 100:
            add("ttd", "Tardas en hacer daño desde que ves al rival", f"{ttd:.0f} ms",
                f"Desde que el rival es visible hasta tu primer impacto pasan {ttd:.0f} ms de media (objetivo: {tgt} ms).",
                "En un duelo igualado gana quien dispara primero. Cada décima cuenta.",
                ["Ten la mira preparada en la esquina para no tener que buscar al rival.",
                 "No esperes a tenerlo perfecto: en cuanto la mira está sobre la cabeza, dispara."],
                "Reflejos: en DM, céntrate solo en el primer disparo de cada duelo, rápido y a la cabeza.",
                (ttd - tgt) / 15, "ttd")

    air = ses.get("airborne")
    if air is not None and air > 5 and ses.get("shots", 0) >= 30:
        add("air", "Disparas saltando", f"{air:.0f}%", f"El {air:.0f}% de tus ráfagas empiezan en el aire.",
            "En el aire la bala sale casi aleatoria con cualquier arma salvo la Scout.",
            ["Si saltas para asomar, dispara al caer, cuando ya has aterrizado."],
            "Prohibido disparar en el aire durante toda la próxima sesión.", air, None)

    iss.sort(key=lambda x: -x["severity"])
    return iss, good


def score(ses: dict) -> float | None:
    """Nota orientativa 0–100 de la sesión según lo lejos que estás de cada objetivo."""
    parts = []
    for key, _, unit, up, tgt in METRICS:
        v, t = ses.get(key), tgt.get(ses.get("kind"))
        if v is None or t is None:
            continue
        if up:
            parts.append(max(0, min(100, 70 + (v - t) * 1.5)))
        else:
            r = (t - v) / (t if unit == " ms" else 10)
            parts.append(max(0, min(100, 70 + r * (30 if unit == " ms" else 15))))
    return sum(parts) / len(parts) if parts else None
