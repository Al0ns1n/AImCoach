"""Repeticiones 2D vistas desde arriba (estilo pizarra táctica) de cada jugada.

El mapa NO usa imágenes oficiales: se dibuja con las zonas por las que se han movido los
jugadores durante la partida, más los nombres de zona que trae la propia demo.
"""
from __future__ import annotations

import base64
import math

import numpy as np

from .demo_loader import Demo, TICKRATE

STEP = 4            # 64 ticks/s -> 16 fotogramas/s
PRE = 5 * TICKRATE
POST = int(1.5 * TICKRATE)
SMOKE_LIFE = 20 * TICKRATE


MAP_RES = 2048        # píxeles del minimapa (lado)


def _box_blur(a: np.ndarray, r: int) -> np.ndarray:
    """Desenfoque de caja (media en una ventana de 2r+1) con sumas acumuladas; rápido y sin scipy."""
    k = 2 * r + 1
    out = a.astype(np.float32)
    for axis in (0, 1):
        c = np.cumsum(np.pad(out, [(r + 1, r) if ax == axis else (0, 0) for ax in (0, 1)], mode="constant"),
                      axis=axis, dtype=np.float64)
        if axis == 0:
            out = ((c[k:, :] - c[:-k, :]) / k).astype(np.float32)
        else:
            out = ((c[:, k:] - c[:, :-k]) / k).astype(np.float32)
    return out


def _png_rgba(img: np.ndarray) -> bytes:
    """Codifica un array HxWx4 uint8 como PNG (sin depender de Pillow)."""
    import struct
    import zlib
    h, w = img.shape[:2]
    raw = np.zeros((h, w * 4 + 1), np.uint8)
    raw[:, 1:] = img.reshape(h, w * 4)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw.tobytes(), 6)) + chunk(b"IEND", b""))


REGION_RES = 1024


def _region_kind(name: str) -> str:
    n = name.lower()
    if n.startswith("bombsitea"):
        return "A"
    if n.startswith("bombsiteb"):
        return "B"
    if n.startswith("bombsite"):
        return "S"
    if n == "ctspawn":
        return "CT"
    if n == "tspawn":
        return "T"
    return ""


def _region_grid(X, Y, P, bx0, by0, span):
    """Zona (callout) dominante en cada celda, a 512x512, extendida a celdas vecinas sin datos."""
    names, inv = np.unique(P.astype(str), return_inverse=True)
    keep = [k for k, n in enumerate(names) if n not in ("", "None", "nan")]
    rng = [[bx0, bx0 + span], [by0, by0 + span]]
    best = np.zeros((REGION_RES, REGION_RES), np.float32)
    rid = np.full((REGION_RES, REGION_RES), -1, np.int32)
    for k in keep:
        sel = inv == k
        h, _, _ = np.histogram2d(X[sel], Y[sel], bins=REGION_RES, range=rng)
        h = _box_blur(h, 2)
        upd = h > best
        best[upd] = h[upd]; rid[upd] = k
    # propagar a huecos (8 pasadas)
    for _ in range(8):
        empty = rid < 0
        if not empty.any():
            break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = np.roll(np.roll(rid, dx, 0), dy, 1)
            fill = empty & (nb >= 0)
            rid[fill] = nb[fill]
            empty = rid < 0
    return rid, [str(n) for n in names]


def _dilate(m, r):
    """Agranda la máscara r píxeles (cuadrado), con OpenCV."""
    import cv2
    return m if r <= 0 else cv2.dilate(np.ascontiguousarray(m, np.uint8), np.ones((2 * r + 1, 2 * r + 1), np.uint8))


def _erode(m, r):
    import cv2
    return m if r <= 0 else cv2.erode(np.ascontiguousarray(m, np.uint8), np.ones((2 * r + 1, 2 * r + 1), np.uint8))


def _ortho(poly: np.ndarray, tol_deg: float = 14.0) -> np.ndarray:
    """Endereza los lados casi horizontales o verticales (los mapas de CS son casi todo ángulos rectos)."""
    P = poly.astype(np.float32).copy()
    n = len(P)
    if n < 4:
        return P
    t = np.tan(np.radians(tol_deg))
    for _ in range(2):
        for i in range(n):
            j = (i + 1) % n
            dx, dy = P[j] - P[i]
            if abs(dx) > 1e-6 and abs(dy) <= abs(dx) * t:
                m = (P[i, 1] + P[j, 1]) / 2; P[i, 1] = P[j, 1] = m
            elif abs(dy) > 1e-6 and abs(dx) <= abs(dy) * t:
                m = (P[i, 0] + P[j, 0]) / 2; P[i, 0] = P[j, 0] = m
    return P


def _drop_short(P: np.ndarray, min_len: float) -> np.ndarray:
    """Quita los dientes: elimina vértices de lados muy cortos."""
    P = list(map(tuple, P))
    changed = True
    while changed and len(P) > 4:
        changed = False
        for i in range(len(P)):
            a, b = np.array(P[i]), np.array(P[(i + 1) % len(P)])
            if np.hypot(*(b - a)) < min_len:
                mid = tuple((a + b) / 2)
                j = (i + 1) % len(P)
                P[i] = mid; P.pop(j)
                changed = True
                break
    return np.array(P, np.float32)


def _polys(mask: np.ndarray, eps: float, min_area: float):
    """Contornos simplificados (exteriores y huecos) de una máscara."""
    import cv2
    cs, hier = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = []
    if hier is None:
        return out
    for c, h in zip(cs, hier[0]):
        area = abs(cv2.contourArea(c))
        if area < min_area or (h[3] < 0 and area < min_area * 6):   # islas sueltas pequeñas fuera
            continue
        ap = cv2.approxPolyDP(c, eps, True)[:, 0, :]
        if len(ap) < 3:
            continue
        P = _ortho(ap)
        P = _drop_short(P, eps * 1.6)
        if len(P) >= 3:
            P = cv2.approxPolyDP(P.reshape(-1, 1, 2).astype(np.float32), eps * 0.6, True)[:, 0, :]
            out.append((_ortho(P), h[3] >= 0))        # (polígono, es_hueco)
    return out


def _fill(shape, polys, ss: int = 4) -> np.ndarray:
    """Rellena polígonos con bordes suavizados (0..1)."""
    import cv2
    m = np.zeros(shape, np.uint8)
    outer = [np.round(p * ss).astype(np.int32) for p, hole in polys if not hole]
    holes = [np.round(p * ss).astype(np.int32) for p, hole in polys if hole]
    if outer:
        cv2.fillPoly(m, outer, 255, cv2.LINE_AA, shift=int(np.log2(ss)))
    if holes:
        cv2.fillPoly(m, holes, 0, cv2.LINE_AA, shift=int(np.log2(ss)))
    return m.astype(np.float32) / 255


def _render_map(H: np.ndarray, ZS: np.ndarray, rid=None, names=None, span: float = 4000.0) -> np.ndarray:
    """Minimapa de polígonos: lados rectos, esquinas limpias, suelo en planos por altura, contorno y sombra."""
    import cv2
    G = H.shape[0]
    cell = span / G
    u = lambda units: max(1, int(round(units / cell)))
    occ = (H > 0).astype(np.uint8)
    floor = _dilate(occ, u(16))
    floor = _erode(_dilate(floor, u(40)), u(40))
    floor = _dilate(_erode(floor, u(22)), u(22))
    eps = u(16)
    min_area = u(70) ** 2
    fpolys = _polys(floor, eps, min_area)
    A = _fill((G, G), fpolys)                       # alfa del suelo
    fl = A > 0.5

    # alturas en 6 planos, cada plano también como polígono
    cnt = H.astype(np.float32); zs = ZS.astype(np.float32)
    zc = np.zeros((G, G), np.float32); have = np.zeros((G, G), bool)
    for rr in (u(30), u(60), u(120), u(240)):
        c = _box_blur(_box_blur(cnt, rr), rr); z = _box_blur(_box_blur(zs, rr), rr)
        ok = (c > 1e-3) & ~have
        zc[ok] = z[ok] / c[ok]; have |= ok
    zv = zc[fl]
    lo, hi = (np.percentile(zv, 2), np.percentile(zv, 98)) if zv.size else (0, 1)
    lv = np.clip(np.round((zc - lo) / max(hi - lo, 1) * 5), 0, 5)
    level = np.zeros((G, G), np.float32)
    lpolys = []
    for k in range(1, 6):
        mk = ((lv >= k) & fl).astype(np.uint8)
        mk = _erode(_dilate(mk, u(30)), u(30))
        mk = _dilate(_erode(mk, u(40)), u(40)) & floor
        pk = _polys(mk, eps, u(160) ** 2)
        lpolys += pk
        level += _fill((G, G), pk)
    g = 100 + level * 19.0
    rgb = np.repeat(g[..., None], 3, 2)

    zone = np.zeros((G, G), np.float32)
    if rid is not None and G % rid.shape[0] == 0:
        ru = G // rid.shape[0]
        for k, nm in enumerate(names):
            kind = _region_kind(nm)
            col = {"A": (190, 50, 104), "B": (190, 50, 104), "S": (190, 50, 104),
                   "CT": (64, 200, 206), "T": (194, 200, 62)}.get(kind)
            if col is None:
                continue
            m = (rid == k).astype(np.uint8)
            if not m.any():
                continue
            m = np.repeat(np.repeat(m, ru, 0), ru, 1)
            m = _erode(_dilate(m, u(48)), u(48))
            m = _dilate(_erode(m, u(40)), u(40)) & floor
            pz = _polys(m, eps, u(90) ** 2)
            a = _fill((G, G), pz) * 0.95
            rgb = rgb * (1 - a[..., None]) + np.array(col, np.float32) * a[..., None]
            zone = np.maximum(zone, a)

    img = np.clip(rgb, 0, 255).astype(np.uint8).copy()
    lw = max(2, u(5))
    # escalones entre planos (fuera de las zonas de color)
    steps = np.zeros((G, G), np.uint8)
    for p, _ in lpolys:
        cv2.polylines(steps, [np.round(p * 4).astype(np.int32)], True, 255, max(1, lw // 2), cv2.LINE_AA, shift=2)
    st = steps.astype(np.float32) / 255 * (1 - zone) * 0.22
    img = (img * (1 - st[..., None])).astype(np.uint8)
    # contorno de paredes
    edge = np.zeros((G, G), np.uint8)
    for p, _ in fpolys:
        cv2.polylines(edge, [np.round(p * 4).astype(np.int32)], True, 255, lw, cv2.LINE_AA, shift=2)
    e = edge.astype(np.float32) / 255 * 0.55
    img = (img * (1 - e[..., None])).astype(np.uint8)

    d = u(16)
    shadow = np.roll(np.roll(A, d, 0), -d, 1) * (1 - A) * 0.5
    out = np.zeros((G, G, 4), np.uint8)
    out[..., :3] = (img * (A / np.maximum(A + shadow, 1e-6))[..., None]).astype(np.uint8)
    out[..., 3] = np.clip((A + shadow) * 255, 0, 255).astype(np.uint8)
    return np.ascontiguousarray(np.flipud(out.transpose(1, 0, 2)))


def build_map_layer(demo: Demo, cache_dir: str | None = None) -> dict:
    """Minimapa generado con las posiciones de todos los jugadores (y de partidas anteriores del mismo mapa)."""
    import os
    xs, ys, zs, places = [], [], [], []
    live = ~demo.warmup
    for d in demo.p.values():
        m = live & ~np.isnan(d["X"]) & ~np.isnan(d["Z"]) & d["alive"]
        xs.append(d["X"][m]); ys.append(d["Y"][m]); zs.append(d["Z"][m]); places.append(d["place"][m])
    X = np.concatenate(xs); Y = np.concatenate(ys); Z = np.concatenate(zs); P = np.concatenate(places)
    cache = None
    path = None
    if cache_dir:
        os.makedirs(cache_dir, exist_ok=True)
        path = os.path.join(cache_dir, f"{demo.map_name}.npz")
        if os.path.exists(path):
            try:
                cache = dict(np.load(path))
            except Exception:
                cache = None
    if cache is not None and int(cache["res"]) == MAP_RES:
        bx0, by0, span = float(cache["x0"]), float(cache["y0"]), float(cache["size"])
    else:
        cache = None
        x0, x1 = np.percentile(X, [0.02, 99.98]); y0, y1 = np.percentile(Y, [0.02, 99.98])
        span = max(x1 - x0, y1 - y0) * 1.12
        bx0, by0 = (x0 + x1) / 2 - span / 2, (y0 + y1) / 2 - span / 2
    rng = [[bx0, bx0 + span], [by0, by0 + span]]
    H, _, _ = np.histogram2d(X, Y, bins=MAP_RES, range=rng)
    ZS, _, _ = np.histogram2d(X, Y, bins=MAP_RES, range=rng, weights=Z)
    if cache is not None:
        H = H + cache["H"].astype(np.float64)
        ZS = ZS + cache["ZS"].astype(np.float64)
    if path:
        try:
            np.savez_compressed(path, H=np.minimum(H, 65535).astype(np.uint16), ZS=ZS.astype(np.float32),
                                x0=bx0, y0=by0, size=span, res=MAP_RES)
        except Exception:
            pass
    try:
        rid, rnames = _region_grid(X[::2], Y[::2], P[::2], bx0, by0, span)
    except Exception:
        rid, rnames = None, None
    img = _render_map(H, ZS, rid, rnames, span)
    labels = []
    names, inv = np.unique(P.astype(str), return_inverse=True)
    for k, nm in enumerate(names):
        if nm in ("", "None", "nan"):
            continue
        sel = inv == k
        if sel.sum() < 600:
            continue
        labels.append(dict(n=nm, k=_region_kind(nm), x=round(float(np.median(X[sel]))), y=round(float(np.median(Y[sel])))))
    # lado de cada zona (color del nombre): el equipo que la ocupa en los primeros 20 s de la ronda
    try:
        tk = demo.t0 + np.arange(demo.n)
        fe = demo.freeze_end_ticks
        k = np.searchsorted(fe, tk, side="right") - 1
        early = (k >= 0) & ~demo.warmup & ~demo.freeze
        early &= (tk - fe[np.maximum(k, 0)]) < 20 * 64
        cnt = {}
        for d in demo.p.values():
            m = early & d["alive"]
            if "team_num" not in d:
                continue
            for team, side in ((2, "t"), (3, "ct")):
                pl, c = np.unique(d["place"][m & (d["team_num"] == team)].astype(str), return_counts=True)
                for nm, n in zip(pl, c):
                    cnt.setdefault(nm, {"t": 0, "ct": 0})[side] += int(n)
        for l in labels:
            c = cnt.get(l["n"])
            if not l["k"] and c and c["t"] + c["ct"] >= 64:
                l["s"] = "t" if c["t"] > c["ct"] else "ct"
    except Exception:
        pass
    return dict(x0=round(bx0), y0=round(by0), size=round(span), n=MAP_RES,
                png=base64.b64encode(_png_rgba(img)).decode(), labels=labels)


def _evt(df, cols):
    return df[cols].itertuples(index=False, name=None) if len(df) else []


def build_replay(demo: Demo, player: int, m) -> dict | None:
    """Fotogramas de una jugada alrededor de m.key_tick."""
    key = int(m.key_tick or m.tick)
    pre = PRE + (3 * TICKRATE if m.kind == "repeek" else 0)
    t0 = max(key - pre, demo.t0)
    t1 = min(key + POST, demo.t1)
    if m.kind.startswith("placement"):
        t0 = max(key - 3 * TICKRATE, demo.t0); t1 = min(key + int(2.5 * TICKRATE), demo.t1)
    ticks = list(range(t0, t1 + 1, STEP))
    if len(ticks) < 8:
        return None
    me = demo.p[player]
    team_me = me["team_num"][demo.idx(key)]
    players = []
    for sid, d in demo.p.items():
        idx = [demo.idx(t) for t in ticks]
        team = d["team_num"][demo.idx(key)]
        if team not in (2, 3):
            continue
        xs = np.nan_to_num(d["X"][idx]).round().astype(int).tolist()
        ys = np.nan_to_num(d["Y"][idx]).round().astype(int).tolist()
        yaw = np.nan_to_num(d["yaw"][idx]).round().astype(int).tolist()
        alive = d["alive"][idx].astype(int).tolist()
        hp = np.nan_to_num(d["health"][idx]).astype(int).tolist() if "health" in d else [100] * len(idx)
        players.append(dict(id=str(sid), n=demo.name_of(sid)[:16], t="T" if team == 2 else "CT",
                            me=sid == player, mate=bool(team == team_me and sid != player),
                            x=xs, y=ys, a=yaw, al=alive, hp=hp))
    # velocidad y teclas tuyas
    idx = [demo.idx(t) for t in ticks]
    spd = []
    for i in idx:
        a = max(i - 3, 0)
        v = math.hypot(me["X"][i] - me["X"][a], me["Y"][i] - me["Y"][a]) / ((i - a) / TICKRATE or 1)
        spd.append(int(v) if v == v and v < 400 else 0)
    keys = ["".join(c for c, k in zip("WASD", ("FORWARD", "LEFT", "BACK", "RIGHT")) if me[k][i]) +
            ("⇧" if me["is_walking"][i] else "") for i in idx]
    rel = lambda t: round((t - t0) / STEP, 2)
    inwin = lambda df: df[(df.tick >= t0) & (df.tick <= t1)] if len(df) else df
    ev = []
    F = inwin(demo.fires)
    for t, u, w in _evt(F, ["tick", "user_steamid", "weapon"]):
        w = str(w)
        if any(g in w for g in ("grenade", "flashbang", "molotov", "decoy", "knife", "c4", "bayonet")):
            continue
        ev.append(["f", rel(t), str(int(u))])
    for t, a, u, dmg, hg in _evt(inwin(demo.hurts), ["tick", "attacker_steamid", "user_steamid", "dmg_health", "hitgroup"]):
        ev.append(["h", rel(t), str(int(a)), str(int(u)), int(dmg), str(hg)])
    for t, a, u, w, hs in _evt(inwin(demo.deaths), ["tick", "attacker_steamid", "user_steamid", "weapon", "headshot"]):
        ev.append(["k", rel(t), str(int(a)), str(int(u)), str(w), bool(hs)])
    for t, u, bd in _evt(inwin(demo.blinds), ["tick", "user_steamid", "blind_duration"]):
        if bd > 0.7:
            ev.append(["b", rel(t), str(int(u)), round(float(bd), 1)])
    rl = inwin(demo.reloads)
    for t, u in _evt(rl, ["tick", "user_steamid"]):
        if int(u) == player:
            ev.append(["r", rel(t), str(int(u))])
    nades = []
    for name, kind, life in (("smokegrenade_detonate", "smoke", SMOKE_LIFE), ("inferno_startburn", "fire", 7 * TICKRATE),
                             ("flashbang_detonate", "flash", TICKRATE // 2), ("hegrenade_detonate", "he", TICKRATE // 2)):
        df = demo.extra_event(name)
        if not len(df):
            continue
        df = df[(df.tick >= t0 - life) & (df.tick <= t1)]
        for t, x, y in _evt(df, ["tick", "x", "y"]):
            nades.append([kind, rel(t), round(rel(t) + life / STEP, 1), round(float(x)), round(float(y))])
    extra = dict(m.extra or {})
    if "kill_tick" in extra:
        kt = int(extra["kill_tick"]); i = demo.idx(kt)
        extra["kill_xy"] = [round(float(me["X"][i])), round(float(me["Y"][i]))]
        extra["kill_f"] = rel(kt)
    return dict(kind=m.kind, title=m.title, detail=m.detail, map=demo.map_name, round=m.round,
                me=str(player), enemy=str(m.enemy or ""), key=rel(key), n=len(ticks), fps=TICKRATE / STEP,
                secs0=round(demo.secs_into_round(t0), 1), spd=spd, keys=keys, p=players, ev=ev, nades=nades, extra=extra)


# ---------------------------------------------------------------- VOD: rondas completas
VOD_STEP = 16          # 4 fotogramas por segundo (el reproductor interpola)
_NADE_SKIP = ("grenade", "flashbang", "molotov", "decoy", "knife", "c4", "bayonet", "incgrenade")


def build_rounds(demo: Demo, player: int, moments, cats: dict | None = None) -> tuple[list, dict]:
    """Todas las rondas de la partida, de principio a fin, para el apartado VOD.
    Devuelve (lista de rondas con su resumen, datos de cada ronda por id). Las posiciones van en deltas."""
    cats = cats or {}
    me = demo.p.get(player)
    if me is None:
        return [], {}
    fz = [int(t) for t in demo.freeze_end_ticks if not demo.warmup[demo.idx(int(t))]]
    ends = demo.round_ends
    ends = [(int(t), str(w)) for t, w in zip(ends.tick, ends.winner.astype(str))
            if not demo.warmup[demo.idx(int(t))]] if len(ends) else []
    out, data, score = [], {}, [0, 0]
    for k, start in enumerate(fz):
        nxt = fz[k + 1] if k + 1 < len(fz) else demo.t1
        end_t, winner = next(((t, w) for t, w in ends if start < t <= nxt), (None, ""))
        t0, t1 = start, min((end_t + 2 * TICKRATE) if end_t else nxt, nxt, demo.t1)
        ticks = list(range(t0, t1 + 1, VOD_STEP))
        if len(ticks) < 8:
            continue
        ref = demo.idx(min(t0 + TICKRATE, t1))
        team_me = me["team_num"][ref]
        if team_me not in (2, 3):
            continue
        idx = [demo.idx(t) for t in ticks]
        rnd = demo.round_of(min(t0 + TICKRATE, t1))
        players = []
        for sid, d in demo.p.items():
            team = d["team_num"][ref]
            if team not in (2, 3):
                continue
            xs = np.nan_to_num(d["X"][idx]).round().astype(int)
            ys = np.nan_to_num(d["Y"][idx]).round().astype(int)
            al = d["alive"][idx].astype(bool)
            dead = int(np.argmax(~al)) if (~al).any() and al.any() else (-1 if al.any() else 0)
            if dead > 0 and al[dead:].any():
                dead = -1
            players.append(dict(id=str(sid), n=demo.name_of(sid)[:16], t="T" if team == 2 else "CT",
                                me=sid == player, mate=bool(team == team_me and sid != player),
                                x=[int(xs[0])] + np.diff(xs).tolist(), y=[int(ys[0])] + np.diff(ys).tolist(),
                                a=np.nan_to_num(d["yaw"][idx]).round().astype(int).tolist(), d=dead))
        spd = []
        for i in idx:
            a = max(i - 3, 0)
            v = math.hypot(me["X"][i] - me["X"][a], me["Y"][i] - me["Y"][a]) / ((i - a) / TICKRATE or 1)
            spd.append(int(v) if v == v and v < 400 else 0)
        keys = ["".join(c for c, kk in zip("WASD", ("FORWARD", "LEFT", "BACK", "RIGHT")) if me[kk][i]) +
                ("⇧" if me["is_walking"][i] else "") for i in idx]
        rel = lambda t: round((t - t0) / VOD_STEP, 2)
        inwin = lambda df: df[(df.tick >= t0) & (df.tick <= t1)] if len(df) else df
        ev, kills, dmg, death = [], 0, 0, None
        for t, u, w in _evt(inwin(demo.fires), ["tick", "user_steamid", "weapon"]):
            if not any(g in str(w) for g in _NADE_SKIP):
                ev.append(["f", rel(t), str(int(u))])
        for t, a, u, dm, hg in _evt(inwin(demo.hurts), ["tick", "attacker_steamid", "user_steamid", "dmg_health", "hitgroup"]):
            ev.append(["h", rel(t), str(int(a)), str(int(u)), int(dm), str(hg)])
            if int(a) == player and int(u) != player and int(u) in demo.p and demo.p[int(u)]["team_num"][ref] != team_me:
                dmg += int(dm)
        for t, a, u, w, hs in _evt(inwin(demo.deaths), ["tick", "attacker_steamid", "user_steamid", "weapon", "headshot"]):
            ev.append(["k", rel(t), str(int(a)), str(int(u)), str(w), bool(hs)])
            if int(a) == player and int(u) != player:
                kills += 1
            if int(u) == player and death is None:
                death = dict(secs=round(demo.secs_into_round(int(t)), 1), by=demo.name_of(int(a))[:16] if int(a) in demo.p else "",
                             w=str(w))
        for t, u, bd in _evt(inwin(demo.blinds), ["tick", "user_steamid", "blind_duration"]):
            if bd > 0.7:
                ev.append(["b", rel(t), str(int(u)), round(float(bd), 1)])
        for t, u in _evt(inwin(demo.reloads), ["tick", "user_steamid"]):
            if int(u) == player:
                ev.append(["r", rel(t), str(int(u))])
        nades = []
        for name, kind, life in (("smokegrenade_detonate", "smoke", SMOKE_LIFE), ("inferno_startburn", "fire", 7 * TICKRATE),
                                 ("flashbang_detonate", "flash", TICKRATE // 2), ("hegrenade_detonate", "he", TICKRATE // 2)):
            df = demo.extra_event(name)
            if not len(df):
                continue
            for t, x, y in _evt(df[(df.tick >= t0 - life) & (df.tick <= t1)], ["tick", "x", "y"]):
                nades.append([kind, rel(t), round(rel(t) + life / VOD_STEP, 1), round(float(x)), round(float(y))])
        marks = []
        for m in moments:
            kt = int(m.key_tick or m.tick)
            if t0 <= kt <= t1:
                marks.append([rel(kt), m.kind, m.title, cats.get(m.kind, "Aim"), m.replay or ""])
        marks.sort(key=lambda x: x[0])
        mine = "T" if team_me == 2 else "CT"
        res = "W" if winner == mine else "L" if winner in ("T", "CT") else ""
        if res:
            score[0 if res == "W" else 1] += 1
        rid = f"{demo.map_name}_r{rnd}_{t0}"
        data[rid] = dict(kind="round", map=demo.map_name, round=rnd, me=str(player), enemy="", key=-1, n=len(ticks),
                         fps=TICKRATE / VOD_STEP, secs0=0.0, spd=spd, keys=keys, p=players, ev=ev, nades=nades, marks=marks,
                         side=mine, res=res, end=rel(end_t) if end_t else None)
        out.append(dict(id=rid, round=rnd, side=mine, res=res, score=list(score), kills=kills, dmg=dmg,
                        death=death, marks=len(marks), cats=sorted({x[3] for x in marks})))
    return out, data
