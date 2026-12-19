"""Flujo completo: demos -> análisis -> informe. Lo usan la app de escritorio y la consola."""
from __future__ import annotations

import json
import os
import re
import traceback
from datetime import datetime
from typing import Callable

from .analysis import analyze, combine, weapon_breakdown
from .coaching import build_routine, diagnose
from .coaching_tactics import category_scores, diagnose_tactics
from .tactics import analyze_tactics, combine_tactics
from .replay import build_map_layer, build_replay, build_rounds

REPLAYS_PER_DEMO = 26
from .demo_loader import Demo, descomprimir_si_hace_falta
from .report import render
from . import video as vid

Progress = Callable[[float, str], None]

DEMO_RE = re.compile(r"(\.dem|[._]dem\.(gz|bz2|zst)|\.(gz|bz2|zst))$", re.I)


def is_demo(path: str) -> bool:
    return bool(DEMO_RE.search(path))


def list_players(paths: list[str], progress: Progress | None = None) -> list[dict]:
    """Jugadores de cada demo; marca los que aparecen en todas (normalmente, tú)."""
    from demoparser2 import DemoParser
    seen: dict[int, dict] = {}
    maps = []
    for k, p in enumerate(paths):
        if progress:
            progress(k / max(len(paths), 1), f"Leyendo jugadores ({k + 1} de {len(paths)})…")
        parser = DemoParser(descomprimir_si_hace_falta(p))
        grabo = ""
        try:
            hdr = parser.parse_header()
            maps.append(hdr.get("map_name", "?"))
            grabo = str(hdr.get("client_name") or "")
        except Exception:
            maps.append("?")
        info = parser.parse_player_info()
        for _, r in info.iterrows():
            sid = int(r["steamid"])
            if sid == 0:
                continue
            e = seen.setdefault(sid, {"steamid": str(sid), "name": str(r["name"]), "count": 0})
            e["count"] += 1
            if grabo and grabo.lower() == str(r["name"]).lower() and "tv" not in grabo.lower():
                e["pov"] = True   # quien grabó la demo con record
    out = sorted(seen.values(), key=lambda e: (-e["count"], e["name"].lower()))
    for e in out:
        e["in_all"] = e["count"] == len(paths)
    if progress:
        progress(1.0, "Listo")
    return out, maps


def _creep(p: Progress, start: float, end: float, msg: str, fn):
    """Ejecuta fn() mientras la barra avanza poco a poco de start a end (para pasos largos sin progreso propio)."""
    import threading
    import time
    done = threading.Event()

    def tick():
        t0 = time.time()
        while not done.wait(0.4):
            f = 1 - 0.5 ** ((time.time() - t0) / 12)      # se acerca a end sin llegar
            p(start + (end - start) * f * 0.95, msg)
    th = threading.Thread(target=tick, daemon=True)
    p(start, msg)
    th.start()
    try:
        return fn()
    finally:
        done.set()
        th.join(timeout=1)


def _interleave(moms):
    """Ordena los momentos alternando aim, movimiento y decisiones (cada grupo por gravedad)."""
    from .report import KIND
    groups = {}
    for m in sorted(moms, key=lambda m: -m.score):
        groups.setdefault(KIND.get(m.kind, ("", "", "Aim"))[2], []).append(m)
    out, order = [], ["Aim", "Movimiento", "Decisiones"]
    while any(groups.values()):
        for c in order:
            if groups.get(c):
                out.append(groups[c].pop(0))
    return out


def _make_replays(d, player, a, map_cache=None):
    """Repeticiones 2D de las jugadas más importantes (las primeras de la lista + al menos 2 de cada tipo)."""
    try:
        a.map_layers[d.map_name] = build_map_layer(d, map_cache)
    except Exception:
        return
    chosen, per_kind = [], {}
    for m in a.moments:
        if len(chosen) < REPLAYS_PER_DEMO or per_kind.get(m.kind, 0) < 2:
            chosen.append(m); per_kind[m.kind] = per_kind.get(m.kind, 0) + 1
        if len(chosen) >= REPLAYS_PER_DEMO + 12:
            break
    for k, m in enumerate(chosen):
        try:
            r = build_replay(d, player, m)
        except Exception:
            r = None
        if r:
            rid = f"{d.map_name}_{m.key_tick or m.tick}_{m.kind}"
            a.replays[rid] = r
            m.replay = rid
    try:
        from .report import KIND
        cats = {k: v[2] for k, v in KIND.items()}
        rounds, data = build_rounds(d, player, a.moments, cats)
        if rounds:
            a.vod.append(dict(map=d.map_name, rounds=rounds))
            a.vod_data.update(data)
    except Exception:
        pass


def _issue_dict(i) -> dict:
    return dict(key=i.key, title=i.title, severity=round(float(i.severity), 1), evidence=i.evidence, why=i.why,
                fixes=list(i.fixes), drills=[dict(name=d.name, minutes=d.minutes, how=d.how) for d in i.drills],
                moment_kinds=list(i.moment_kinds), category=i.category)


def save_summary(out_dir: str, name: str, player: int, paths: list[str], per_match_full: list, views: list[dict]):
    """resumen.json: una ficha por partida (fecha, resultado, métricas y fallos) para el apartado Progreso."""
    mv = views[1:] if len(views) > 1 else views[:1]
    matches = []
    for k, ((nm, a, w, iss, tm, ct, gd), v) in enumerate(zip(per_match_full, mv)):
        path = paths[k] if k < len(paths) else ""
        try:
            when = datetime.fromtimestamp(os.path.getmtime(path)).isoformat(timespec="minutes")
        except OSError:
            when = datetime.now().isoformat(timespec="minutes")
        won, lost = a.score
        kinds = {}
        for m in a.moments:
            kinds[m.kind] = kinds.get(m.kind, 0) + 1
        t = v.get("tm") or {}
        matches.append(dict(
            demo=os.path.basename(path), date=when, map=a.map_name, name=nm, score=[won, lost],
            res="W" if won > lost else "L" if lost > won else "D", rounds=a.rounds,
            kills=a.kills, deaths=len(a.deaths), kpi=v.get("kpi"), cats=v.get("cats"), overall=v.get("overall"),
            tm={k2: t.get(k2) for k2 in ("duels", "duel_win", "trade_opps", "trade_pct", "death_alone_untraded", "deaths",
                                          "death_last_alive", "open_n", "open_win", "early_deaths", "nades_per_round", "clutch_n",
                                          "clutch_win")},
            issues=[_issue_dict(i) for i in (iss or [])], kinds=kinds))
    data = dict(version=1, player=name, steamid=str(player), date=datetime.now().isoformat(timespec="minutes"), matches=matches)
    with open(os.path.join(out_dir, "resumen.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def run(paths: list[str], player: int, out_dir: str, video: str | None = None, sync: list[str] | None = None,
        clips: int = 15, progress: Progress | None = None, map_cache: str | None = None) -> dict:
    """Analiza las demos y genera el informe. Devuelve un resumen (también se guarda en meta.json)."""
    p = progress or (lambda f, m: None)
    n = len(paths)
    analyses, per_match, tactics, first_demo, errores, used = [], [], [], None, [], []
    name = str(player)
    for k, path in enumerate(paths):
        slot = 0.85 / n
        start = 0.02 + k * slot
        what = f"partida {k + 1} de {n}" if n > 1 else "la partida"
        try:
            d = _creep(p, start, start + slot * 0.6, f"Leyendo {what}…", lambda: Demo(path))
        except Exception as e:
            errores.append(f"{os.path.basename(path)}: no puedo leerla ({_motivo(e)})")
            p(start + slot, errores[-1])
            continue
        if player not in d.p:
            errores.append(f"{os.path.basename(path)}: no apareces en esta partida")
            p(start + slot * 0.6, f"No apareces en la partida {k + 1}, la salto.")
            continue
        name = d.name_of(player)
        a = _creep(p, start + slot * 0.6, start + slot * 0.8, f"Analizando tu aim en {map_name(d.map_name)}…",
                   lambda: analyze(d, player))
        tm = _creep(p, start + slot * 0.8, start + slot, f"Analizando movimiento y decisiones en {map_name(d.map_name)}…",
                    lambda: analyze_tactics(d, player))
        tactics.append(tm)
        a.moments = _interleave(a.moments + tm.moments)
        _creep(p, start + slot * 0.97, start + slot, f"Preparando las repeticiones de {map_name(d.map_name)}…",
               lambda: _make_replays(d, player, a, map_cache))
        analyses.append(a)
        used.append(path)
        nm = map_name(d.map_name)
        if any(x[0] == nm for x in per_match):
            nm += f" ({len(per_match) + 1})"
        per_match.append((nm, a, weapon_breakdown(a)))
        if first_demo is None and n == 1:
            first_demo = d
        else:
            del d
    if not analyses:
        raise ValueError("\n".join(errores) if errores else "Ese jugador no aparece en ninguna de las demos.")

    p(0.88, "Buscando tus fallos y preparando ejercicios…")
    # los momentos de movimiento y decisiones se suman a los de aim
    A = combine(analyses)
    TM = combine_tactics(tactics)
    W = weapon_breakdown(A)
    issues, good = diagnose(A.metrics, W, [(nm, a.metrics, w) for nm, a, w in per_match])
    t_issues, t_good = diagnose_tactics(TM.metrics, A.metrics,
                                        [(nm, tm.metrics) for (nm, _, _), tm in zip(per_match, tactics)])
    issues = sorted(issues + t_issues, key=lambda i: -i.severity)
    good = good + t_good
    from .report import scores as aim_scores
    cats = category_scores(aim_scores(A.metrics, W), TM.metrics, A.metrics)
    per_match_full = []
    for (nm, a, w), tm in zip(per_match, tactics):
        i1, g1 = diagnose(a.metrics, w)
        i2, g2 = diagnose_tactics(tm.metrics, a.metrics, [(nm, tm.metrics)])
        iss = sorted(i1 + i2, key=lambda i: -i.severity)
        per_match_full.append((nm, a, w, iss, tm.metrics, category_scores(aim_scores(a.metrics, w), tm.metrics, a.metrics),
                               g1 + g2))
    routine = build_routine(issues)
    os.makedirs(out_dir, exist_ok=True)

    has_video = False
    if video and first_demo is not None and sync:
        p(0.9, "Cortando clips del vídeo…")
        s = vid.build_sync(first_demo, player, sync)
        nclips = vid.make_clips(video, s, A.moments, os.path.join(out_dir, "clips"), clips)
        has_video = nclips > 0

    p(0.97, "Generando el informe…")
    report = os.path.join(out_dir, "informe_aim.html")
    if os.environ.get("AIMCOACH_DUMP"):
        import pickle
        with open(os.environ["AIMCOACH_DUMP"], "wb") as fdump:
            pickle.dump((A, issues, good, routine, report, has_video, W, per_match_full, TM.metrics, cats), fdump)
    views, _ = render(A, issues, good, routine, report, has_video, W, per_match_full, TM.metrics, cats)
    try:
        save_summary(out_dir, name, player, used, per_match_full, views)
    except Exception:
        traceback.print_exc()

    meta = dict(
        player=name, steamid=str(player), date=datetime.now().isoformat(timespec="minutes"),
        maps=[nm for nm, _, _ in per_match],
        scores=[list(a.score) for _, a, _ in per_match],
        kills=A.kills, deaths=len(A.deaths), hs=A.metrics.get("hs_kill_pct"),
        top=[dict(title=i.title, level=i.level, cat=i.category) for i in issues[:3]],
        cats={k: (round(v) if v is not None else None) for k, v in cats.items()},
        demos=[os.path.basename(x) for x in paths], report="informe_aim.html", clips=has_video,
    )
    with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    p(1.0, "¡Listo!")
    meta["report_path"] = report
    meta["dir"] = out_dir
    meta["issues"] = issues
    return meta


def _motivo(e: Exception) -> str:
    t = str(e)
    if isinstance(e, (MemoryError,)):
        return "no hay memoria suficiente"
    if isinstance(e, ValueError) and t:
        return t
    return "el archivo está dañado, incompleto o no es una demo de CS2"


def map_name(m: str) -> str:
    return m.replace("de_", "").replace("cs_", "").capitalize()


def safe_name(s: str) -> str:
    return re.sub(r"[^\w\- ]", "", s).strip() or "jugador"


def run_training(paths: list[str], player: int, out_dir: str, data_dir: str,
                 progress: Progress | None = None) -> dict:
    """Modo Entreno: cada demo es una sesión. Las guarda en el historial y hace el informe de la última."""
    from .entreno import analyze_session, save_sessions, load_history, diagnose, score
    from .report_entreno import render as render_training
    p = progress or (lambda f, m: None)
    n = len(paths)
    sesiones, errores, name = [], [], str(player)
    for k, path in enumerate(paths):
        start, slot = 0.02 + k * 0.9 / n, 0.9 / n
        what = f"sesión {k + 1} de {n}" if n > 1 else "tu sesión"
        try:
            ses, a, _ = _creep(p, start, start + slot, f"Analizando {what}…", lambda: analyze_session(path, player))
        except Exception as e:
            errores.append(f"{os.path.basename(path)}: {e if isinstance(e, ValueError) else _motivo(e)}")
            p(start + slot, errores[-1])
            continue
        name = a.name
        ses["player"] = str(player)
        ses["player_name"] = name
        sesiones.append(ses)
    if not sesiones:
        raise ValueError(errores[0] if len(errores) == 1 else
                         "No he podido analizar ninguna demo:\n" + "\n".join(errores) if errores else
                         "No apareces en ninguna de esas demos.")
    save_sessions(data_dir, sesiones)
    hist = load_history(data_dir, player)
    last = max(sesiones, key=lambda s: s["date"])
    os.makedirs(out_dir, exist_ok=True)
    p(0.95, "Generando el informe…")
    report = os.path.join(out_dir, "informe_entreno.html")
    render_training(last, hist, report, name)
    issues, _ = diagnose(last)
    sc = score(last)
    meta = dict(
        mode="entreno", player=name, steamid=str(player), date=datetime.now().isoformat(timespec="minutes"),
        maps=[s["map"] for s in sesiones], kinds=[s["label"] for s in sesiones],
        minutes=round(sum(s["minutes"] or 0 for s in sesiones)), kills=sum(s["kills"] for s in sesiones),
        hs=last.get("hs"), first=last.get("first"), moving=last.get("moving"), kpm=last.get("kpm"),
        score=round(sc) if sc is not None else None, sessions=len(hist),
        top=[dict(title=i["title"], level=i["level"], cat="Entreno") for i in issues[:3]],
        demos=[os.path.basename(x) for x in paths], report="informe_entreno.html",
    )
    with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    p(1.0, "¡Listo!")
    meta["report_path"] = report
    meta["dir"] = out_dir
    return meta
