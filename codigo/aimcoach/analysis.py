"""Extracción de enfrentamientos y métricas de aim a partir de una demo."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .demo_loader import Demo, TICKRATE

RIFLES = {"ak47", "m4a1", "m4a1_silencer", "famas", "galilar", "aug", "sg556"}
SNIPERS = {"awp", "ssg08", "scar20", "g3sg1"}
PISTOLS = {"glock", "hkp2000", "usp_silencer", "p250", "fiveseven", "tec9", "cz75a", "elite"}
HEAVY_PISTOLS = {"deagle", "revolver"}
SMGS = {"mac10", "mp9", "mp7", "mp5sd", "ump45", "p90", "bizon"}
HEAVY = {"nova", "xm1014", "sawedoff", "mag7", "m249", "negev"}
AUTO = RIFLES | SMGS | {"m249", "negev", "cz75a"}

# Velocidad horizontal (u/s) por encima de la cual el primer disparo ya es impreciso
# (aprox. 34 % de la velocidad máxima del arma).
SPEED_LIMIT = {**{w: 75 for w in RIFLES}, **{w: 55 for w in SNIPERS},
               **{w: 80 for w in HEAVY_PISTOLS}, **{w: 105 for w in PISTOLS}}

SCOPE_RIFLES = {"aug", "sg556"}
# Con mira (AUG/SG 553) la velocidad máxima baja a 150 u/s, así que el límite para disparar preciso también baja
SCOPED_LIMIT = 51


def speed_limit(b) -> int | None:
    """Velocidad máxima para que el primer disparo sea preciso, según el arma y si llevabas la mira puesta."""
    if b.weapon in SCOPE_RIFLES and b.scoped:
        return SCOPED_LIMIT
    return SPEED_LIMIT.get(b.weapon)


def zoomed(b) -> bool:
    """Disparo con mira (AUG/SG 553 o francotirador): la sensibilidad cambia, así que no vale para medir flicks ni la sens."""
    return bool(b.scoped and (b.weapon in SCOPE_RIFLES or b.wclass == "sniper"))


STAND_EYE = 64.0
HEAD_Z = 61.0          # centro aproximado de la cabeza sobre el origen (de pie)
DUCK_DROP = 18.0
BURST_GAP = 24         # ticks (~375 ms) entre disparos para seguir en la misma ráfaga
LOOKBACK = 3 * TICKRATE


def weapon_class(w: str) -> str | None:
    w = w.replace("weapon_", "")
    if w in RIFLES: return "rifle"
    if w in SNIPERS: return "sniper"
    if w in PISTOLS or w in HEAVY_PISTOLS: return "pistola"
    if w in SMGS: return "smg"
    if w in HEAVY: return "pesada"
    return None


@dataclass
class Burst:
    weapon: str
    wclass: str
    shot_ticks: list[int]
    shot_hits: list[int]
    target: int | None = None
    distance: float | None = None
    spot_tick: int | None = None
    spot_estimated: bool = True
    place_yaw: float | None = None       # error angular horizontal al detectar (º)
    place_pitch: float | None = None     # + = mira por debajo de la cabeza
    place_h_units: float | None = None   # desplazamiento horizontal en unidades del juego
    place_v_units: float | None = None   # + = por debajo de la cabeza
    fire_err: float | None = None        # error angular total al primer disparo
    body_tol: float | None = None
    overshoot: bool = False
    undershoot: bool = False             # se paró antes de llegar y necesitó otro empujón en la misma dirección
    flick: bool = False
    flick_deg: float | None = None       # cuánto tuvo que girar la mira
    flick_peak_dps: float | None = None  # velocidad máxima de la mira en el flick (º/s)
    settle_ratio: float | None = None    # recorrido / desplazamiento neto en el ajuste final (1 = limpio; >2 = tiembla)
    early: bool = False
    first_speed: float | None = None
    airborne: bool = False
    scoped: bool = True
    reaction_ms: float | None = None
    ttd_ms: float | None = None
    killed_target: bool = False

    @property
    def t0(self): return self.shot_ticks[0]
    @property
    def n(self): return len(self.shot_ticks)
    @property
    def hits(self): return sum(1 for h in self.shot_hits if h)


@dataclass
class Moment:
    tick: int
    kind: str
    title: str
    detail: str
    score: float
    round: int = 0
    secs: float = 0.0
    clip: str | None = None
    video_time: float | None = None
    map: str = ""
    weapon: str = ""
    enemy: int = 0            # rival implicado (steamid)
    key_tick: int = 0         # instante clave de la jugada
    extra: dict = field(default_factory=dict)
    replay: str | None = None


@dataclass
class Analysis:
    player: int
    name: str
    map_name: str
    bursts: list[Burst] = field(default_factory=list)
    deaths: list[dict] = field(default_factory=list)
    kills: int = 0
    hs_kills: int = 0
    hitgroups: dict = field(default_factory=dict)
    total_shots: int = 0
    no_target_shots: int = 0
    metrics: dict = field(default_factory=dict)
    moments: list[Moment] = field(default_factory=list)
    rounds: int = 0
    score: tuple = (0, 0)
    round_results: dict = field(default_factory=dict)
    damage: int = 0
    replays: dict = field(default_factory=dict)
    map_layers: dict = field(default_factory=dict)
    vod: list = field(default_factory=list)        # [{map, rounds:[...]}] para el apartado VOD
    vod_data: dict = field(default_factory=dict)


def _wrap(d):
    return (d + 180.0) % 360.0 - 180.0


def _undershoot(err: np.ndarray, tol: float) -> bool:
    """La mira se para (casi quieta 2+ ticks) lejos del objetivo y luego sigue acercándose."""
    init = err[0]
    if init < 3 * tol:
        return False
    de = np.diff(err)
    for k in range(1, len(de) - 2):
        if err[k] > max(tol, 0.25 * init) and abs(de[k]) < 0.12 and abs(de[k + 1]) < 0.12:
            if err[k:].min() < err[k] - tol:
                return True
    return False


def _settle(me: dict, iv: int, n: int = 10):
    """Temblor en el ajuste final: cuánto recorre la mira frente a lo que avanza de verdad."""
    lo = max(iv - n, 0)
    if iv - lo < 4:
        return None
    dy = _wrap(np.diff(me["yaw"][lo:iv + 1]))
    dp = np.diff(me["pitch"][lo:iv + 1])
    path = float(np.hypot(dy, dp).sum())
    net = float(math.hypot(dy.sum(), dp.sum()))
    if path < 0.3:            # quieta: no hay ajuste que medir
        return None
    return path / max(net, 0.15)


def _angles_to(src: dict, dst: dict, i: int, j: int | None = None):
    """Error angular (yaw, pitch) de la mira de src respecto a la cabeza de dst, y distancia."""
    j = i if j is None else j
    ex, ey = src["X"][i], src["Y"][i]
    ez = src["Z"][i] + STAND_EYE - DUCK_DROP * np.nan_to_num(src["duck_amount"][i])
    hx, hy = dst["X"][j], dst["Y"][j]
    hz = dst["Z"][j] + HEAD_Z - DUCK_DROP * np.nan_to_num(dst["duck_amount"][j])
    dx, dy, dz = hx - ex, hy - ey, hz - ez
    hor = math.hypot(dx, dy)
    dist = math.sqrt(hor * hor + dz * dz)
    ty = math.degrees(math.atan2(dy, dx))
    tp = -math.degrees(math.atan2(dz, hor))
    eyaw = (src["yaw"][i] - ty + 180.0) % 360.0 - 180.0
    epitch = src["pitch"][i] - tp
    return eyaw, epitch, dist


def analyze(demo: Demo, player: int) -> Analysis:
    A = Analysis(player=player, name=demo.name_of(player), map_name=demo.map_name)
    me = demo.p[player]
    live = ~(demo.warmup | demo.freeze)

    fires = demo.fires[demo.fires.user_steamid == player].sort_values("tick")
    hurts = demo.hurts[(demo.hurts.attacker_steamid == player) & (demo.hurts.user_steamid != player)]
    hurts = hurts[~hurts.weapon.astype(str).str.contains("grenade|inferno|molotov|knife|decoy|taser|world", regex=True)]
    hurt_ticks = hurts.tick.to_numpy()
    hurt_vic = hurts.user_steamid.to_numpy()
    hurt_hg = hurts.hitgroup.astype(str).to_numpy()

    for hg, live_ok in zip(hurt_hg, live[[demo.idx(t) for t in hurt_ticks]] if len(hurt_ticks) else []):
        if live_ok:
            A.hitgroups[hg] = A.hitgroups.get(hg, 0) + 1

    # ---------- 1) construir ráfagas ----------
    raw: list[tuple[int, str]] = []
    for t, w in zip(fires.tick.to_numpy(), fires.weapon.astype(str).to_numpy()):
        if not live[demo.idx(t)]:
            continue
        if weapon_class(w) is None:
            continue
        raw.append((int(t), w.replace("weapon_", "")))
    A.total_shots = len(raw)

    groups: list[list[tuple[int, str]]] = []
    for t, w in raw:
        if groups and groups[-1][-1][1] == w and t - groups[-1][-1][0] <= BURST_GAP and weapon_class(w) != "sniper":
            groups[-1].append((t, w))
        else:
            groups.append([(t, w)])

    my_team = lambda i: me["team_num"][i]

    for g in groups:
        ticks = [t for t, _ in g]
        w = g[0][1]
        hits_per_shot, victims = [], {}
        for k, t in enumerate(ticks):
            t_next = ticks[k + 1] if k + 1 < len(ticks) else t + 8
            m = (hurt_ticks >= t) & (hurt_ticks < max(t_next, t + 1))
            hits_per_shot.append(int(m.sum() > 0))
            for v in hurt_vic[m]:
                victims[int(v)] = victims.get(int(v), 0) + 1
        b = Burst(weapon=w, wclass=weapon_class(w), shot_ticks=ticks, shot_hits=hits_per_shot)
        i0 = demo.idx(ticks[0])
        iv = max(i0 - 1, 0)  # ángulo de vista justo antes del disparo

        # objetivo
        team = my_team(i0)
        target = max(victims, key=victims.get) if victims else None
        if target is None:
            best, best_err = None, 12.0
            for sid, d in demo.p.items():
                if sid == player or not d["alive"][i0] or d["team_num"][i0] == team or np.isnan(d["X"][i0]):
                    continue
                ey, ep, dist = _angles_to(me, d, iv)
                err = math.hypot(ey, ep)
                sp = demo.spotted_by(sid, player)
                # el «visto» de la demo es aproximado y llega tarde: si la mira está casi encima (<4º), cuenta igual
                seen = sp is None or err < 4.0 or sp[max(i0 - 64, 0):i0 + 4].any()
                if err < best_err and seen:
                    best, best_err = sid, err
            target = best
        if target is None or target not in demo.p:
            A.no_target_shots += b.n
            continue
        b.target = target
        tgt = demo.p[target]

        # velocidad / aire / mira
        # velocidad a partir de la posición (la velocidad que da la demo a veces trae picos falsos)
        ia = max(i0 - 2, 0)
        dt = (i0 - ia) / TICKRATE or 1
        vx = (me["X"][i0] - me["X"][ia]) / dt
        vy = (me["Y"][i0] - me["Y"][ia]) / dt
        vz = (me["Z"][i0] - me["Z"][ia]) / dt
        sp = math.hypot(vx, vy)
        b.first_speed = sp if (sp == sp and sp < 400) else None
        # en el aire: el dato directo de la demo si lo trae; si no, por la velocidad vertical
        b.airborne = bool(me["is_airborne"][i0]) if demo.has("is_airborne") else bool(vz == vz and abs(vz) > 60)
        b.scoped = bool(me["scoped"][iv] or me["scoped"][i0])

        ey, ep, dist = _angles_to(me, tgt, iv)
        b.distance = dist
        b.fire_err = math.hypot(ey, ep)
        b.body_tol = math.degrees(math.atan2(15.0, max(dist, 1)))

        # momento de detección
        spotted = demo.spotted_by(target, player)
        spot_i = None
        if spotted is not None:
            lo = max(i0 - LOOKBACK, 0)
            win = spotted[lo:i0 + 6]
            if win.any():
                # inicio del último tramo continuo visible antes del disparo
                last_vis = lo + int(np.nonzero(win)[0][-1])
                k = min(last_vis, i0)
                if spotted[k]:
                    while k > lo and spotted[k - 1]:
                        k -= 1
                    if k > lo:
                        spot_i = k
                else:
                    spot_i = None
        if spot_i is not None and spot_i <= i0:
            b.spot_tick = spot_i + demo.t0
            b.spot_estimated = False
            b.reaction_ms = (i0 - spot_i) * 1000 / TICKRATE
        else:
            spot_i = max(i0 - 16, 0)
            b.spot_tick = spot_i + demo.t0
        pyaw, ppitch, pdist = _angles_to(me, tgt, spot_i)
        if not (np.isnan(pyaw) or np.isnan(ppitch)):
            b.place_yaw, b.place_pitch = pyaw, ppitch
            b.place_h_units = pdist * math.tan(math.radians(max(min(pyaw, 80), -80)))
            b.place_v_units = pdist * math.tan(math.radians(max(min(ppitch, 80), -80)))

        # flick: trayectoria de la mira entre la detección y el disparo
        init_err = math.hypot(pyaw, ppitch) if b.place_yaw is not None else 0
        b.flick = init_err > 3.0 and (i0 - spot_i) >= 3
        if b.flick:
            ys = []
            for k in range(spot_i, iv + 1):
                y, _, _ = _angles_to(me, tgt, k)
                ys.append(y)
            ys = np.array(ys)
            if len(ys) > 2 and not np.isnan(ys).any():
                sign0 = np.sign(ys[0])
                crossed = np.nonzero(np.sign(ys) == -sign0)[0]
                tol = max(1.5, math.degrees(math.atan2(14, max(dist, 1))))
                if len(crossed):
                    after = np.abs(ys[crossed[0]:])
                    b.overshoot = after.max() > tol
                else:
                    b.undershoot = _undershoot(np.abs(ys), tol)
                b.flick_deg = float(abs(ys[0]))
                vy = np.abs(_wrap(np.diff(me["yaw"][spot_i:iv + 1])))
                if len(vy):
                    b.flick_peak_dps = float(vy.max() * TICKRATE)
        b.settle_ratio = _settle(me, iv)
        b.early = (b.fire_err > max(3 * b.body_tol, 2.5)) and not hits_per_shot[0]

        if any(hits_per_shot):
            first_hit_t = ticks[hits_per_shot.index(1)]
            if not b.spot_estimated:
                b.ttd_ms = (first_hit_t - b.spot_tick) * 1000 / TICKRATE
        A.bursts.append(b)

    # ---------- 2) muertes y kills ----------
    kills = demo.deaths[(demo.deaths.attacker_steamid == player) & (demo.deaths.user_steamid != player)]
    kills = kills[[live[demo.idx(t)] for t in kills.tick]] if len(kills) else kills
    A.kills = len(kills)
    A.hs_kills = int(kills.headshot.fillna(False).astype(bool).sum()) if len(kills) else 0
    killed = set(zip(kills.user_steamid, kills.tick)) if len(kills) else set()
    for b in A.bursts:
        b.killed_target = any(v == b.target and b.t0 <= t <= b.shot_ticks[-1] + 16 for v, t in killed)

    my_deaths = demo.deaths[(demo.deaths.user_steamid == player) & (demo.deaths.attacker_steamid != player) &
                            (demo.deaths.attacker_steamid != 0)]
    for _, d in my_deaths.iterrows():
        t = int(d.tick)
        if not live[demo.idx(t)] or "grenade" in str(d.weapon) or str(d.weapon) in ("inferno", "world", "planted_c4"):
            continue
        killer = int(d.attacker_steamid)
        shots = [b for b in A.bursts if t - LOOKBACK <= b.t0 <= t]
        on_killer = [b for b in shots if b.target == killer]
        dmg = hurts[(hurts.user_steamid == killer) & (hurts.tick >= t - LOOKBACK) & (hurts.tick <= t)].dmg_health.sum()
        A.deaths.append(dict(tick=t, killer=demo.name_of(killer), killer_sid=killer, weapon=str(d.weapon),
                             shots_any=sum(b.n for b in shots), shots_on=sum(b.n for b in on_killer),
                             dmg=int(dmg), bursts=on_killer))

    A.rounds = demo.round_of(demo.t1)
    # daño total a rivales (para el ADR), incluidas granadas
    try:
        Hh = demo.hurts[(demo.hurts.attacker_steamid == player) & (demo.hurts.user_steamid != player)]
        tot = 0
        for t, u, dmg in zip(Hh.tick, Hh.user_steamid, Hh.dmg_health):
            i = demo.idx(int(t))
            if live[i] and int(u) in demo.p and demo.p[int(u)]["team_num"][i] != me["team_num"][i]:
                tot += int(dmg)
        A.damage = tot
    except Exception:
        pass
    try:
        re_ = demo.round_ends
        won = lost = 0
        for t, w in zip(re_.tick, re_.winner.astype(str)):
            i = demo.idx(int(t))
            if demo.warmup[i] or w not in ("T", "CT"):
                continue
            team = me["team_num"][max(i - 64, 0)]
            mine = "T" if team == 2 else "CT" if team == 3 else None
            if mine:
                won += mine == w
                lost += mine != w
                A.round_results[demo.round_of(max(int(t) - 64, demo.t0))] = "W" if mine == w else "L"
        A.score = (won, lost)
        if won + lost:
            A.rounds = won + lost      # sin ronda de cuchillo ni calentamiento
    except Exception:
        pass
    _metrics(A)
    _moments(A, demo)
    return A


def _pct(a, b):
    return 100.0 * a / b if b else None


def _metrics(A: Analysis):
    B = A.bursts
    M = {}
    pl = [b for b in B if b.place_v_units is not None and b.distance and b.distance > 150]
    M["placement_n"] = len(pl)
    if pl:
        M["placement_deg_median"] = float(np.median([math.hypot(b.place_yaw, b.place_pitch) for b in pl]))
        M["placement_v_units_median"] = float(np.median([b.place_v_units for b in pl]))
        M["placement_h_units_median_abs"] = float(np.median([abs(b.place_h_units) for b in pl]))
        M["placement_low_pct"] = _pct(sum(b.place_v_units > 12 for b in pl), len(pl))
        M["placement_high_pct"] = _pct(sum(b.place_v_units < -12 for b in pl), len(pl))
        M["placement_scatter"] = [(round(b.place_h_units, 1), round(b.place_v_units, 1)) for b in pl
                                  if abs(b.place_h_units) < 400 and abs(b.place_v_units) < 200]
        M["placement_scatter_deg"] = [(round(-b.place_yaw, 2), round(b.place_pitch, 2)) for b in pl]

    judged = [b for b in B if b.weapon in SPEED_LIMIT and b.first_speed is not None and (b.wclass != "sniper" or b.scoped)]
    M["strafe_n"] = len(judged)
    if judged:
        bad = [b for b in judged if b.first_speed > speed_limit(b)]
        M["moving_first_shot_pct"] = _pct(len(bad), len(judged))
        M["moving_first_shot_hit_pct"] = _pct(sum(b.shot_hits[0] for b in bad), len(bad))
        good = [b for b in judged if b.first_speed <= speed_limit(b)]
        M["still_first_shot_hit_pct"] = _pct(sum(b.shot_hits[0] for b in good), len(good))
        M["speeds"] = [round(b.first_speed) for b in judged if b.wclass in ("rifle", "pistola", "sniper")]
    M["airborne_pct"] = _pct(sum(b.airborne for b in B), len(B))
    M["noscope_shots"] = sum(1 for b in B if b.wclass == "sniper" and not b.scoped)

    M["first_bullet_n"] = len(B)
    M["first_bullet_pct"] = _pct(sum(b.shot_hits[0] for b in B), len(B))
    M["first_bullet_rifle_pct"] = _pct(sum(b.shot_hits[0] for b in B if b.wclass == "rifle"),
                                       sum(1 for b in B if b.wclass == "rifle"))

    sprays = [b for b in B if b.weapon in AUTO]
    sw = {}
    for b in sprays:
        if b.n >= 5:
            sw[b.weapon] = sw.get(b.weapon, 0) + 1
    M["spray_weapon"] = max(sw, key=sw.get) if sw else None
    M["scoped_rifle_pct"] = _pct(sum(1 for b in B if b.weapon in SCOPE_RIFLES and b.scoped), sum(1 for b in B if b.wclass == "rifle"))
    idx_hits = {}
    for b in sprays:
        for k, h in enumerate(b.shot_hits[:20]):
            a = idx_hits.setdefault(k + 1, [0, 0]); a[0] += h; a[1] += 1
    M["spray_by_bullet"] = {k: (_pct(h, n), n) for k, (h, n) in sorted(idx_hits.items())}

    def rate(lo, hi):
        h = sum(idx_hits.get(k, [0, 0])[0] for k in range(lo, hi + 1))
        n = sum(idx_hits.get(k, [0, 0])[1] for k in range(lo, hi + 1))
        return (_pct(h, n), n)
    M["spray_1"], M["spray_2_4"], M["spray_5_10"], M["spray_11p"] = rate(1, 1), rate(2, 4), rate(5, 10), rate(11, 30)
    # con la AUG/SG 553 con mira hacer spray de lejos es razonable: no cuenta
    long = [b for b in sprays if b.wclass == "rifle" and not zoomed(b) and b.distance and b.distance > 1400 and b.n >= 8]
    M["long_sprays"] = len(long)
    M["long_sprays_bad"] = sum(1 for b in long if b.hits / b.n < 0.2)

    fl = [b for b in B if b.flick and not zoomed(b)]
    M["flicks_n"] = len(fl)
    M["overshoot_pct"] = _pct(sum(b.overshoot for b in fl), len(fl))
    M["undershoot_pct"] = _pct(sum(b.undershoot for b in fl), len(fl))
    pk = [b.flick_peak_dps for b in fl if b.flick_peak_dps and b.wclass != "sniper"]
    M["flick_peak_dps"] = float(np.median(pk)) if len(pk) >= 5 else None
    big = [b.flick_peak_dps for b in fl if b.flick_peak_dps and (b.flick_deg or 0) >= 20]
    M["flick_peak_big_dps"] = float(np.median(big)) if len(big) >= 4 else None
    st = [b.settle_ratio for b in B if b.settle_ratio and b.wclass != "sniper" and not zoomed(b)]
    M["settle_ratio"] = float(np.median(st)) if len(st) >= 8 else None
    M["settle_shaky_pct"] = _pct(sum(r > 2.2 for r in st), len(st)) if len(st) >= 8 else None
    M["early_pct"] = _pct(sum(b.early for b in B), len(B))
    rt = [b.reaction_ms for b in B if b.reaction_ms is not None and 0 < b.reaction_ms < 2500]
    td = [b.ttd_ms for b in B if b.ttd_ms is not None and 0 < b.ttd_ms < 3000]
    M["reaction_ms_median"] = float(np.median(rt)) if len(rt) >= 5 else None
    M["ttd_ms_median"] = float(np.median(td)) if len(td) >= 5 else None
    M["reaction_n"], M["ttd_n"] = len(rt), len(td)

    M["kills"], M["hs_kills"] = A.kills, A.hs_kills
    M["hs_kill_pct"] = _pct(A.hs_kills, A.kills)
    tot = sum(A.hitgroups.values())
    M["head_hit_pct"] = _pct(A.hitgroups.get("head", 0), tot)
    M["deaths"] = len(A.deaths)
    M["deaths_no_shot_pct"] = _pct(sum(d["shots_on"] == 0 for d in A.deaths), len(A.deaths))
    M["deaths_shot_no_dmg_pct"] = _pct(sum(d["shots_on"] > 0 and d["dmg"] == 0 for d in A.deaths), len(A.deaths))
    M["total_shots"], M["no_target_shots"] = A.total_shots, A.no_target_shots
    M["accuracy_pct"] = _pct(sum(b.hits for b in B), sum(b.n for b in B))
    M["adr"] = A.damage / A.rounds if A.rounds else None
    A.metrics = M


def _moments(A: Analysis, demo: Demo):
    mom: list[Moment] = []
    death_ticks = {d["tick"] for d in A.deaths}

    def died_soon(b):
        return any(b.t0 <= t <= b.t0 + 3 * TICKRATE for t in death_ticks)

    for b in A.bursts:
        n_before = len(mom)
        lost = died_soon(b) and not b.killed_target
        bonus = 2.0 if lost else 1.0
        d_m = (b.distance or 0) * 0.0254
        if b.place_v_units is not None and b.place_v_units > 18 and b.distance and b.distance > 300:
            low_cm = b.place_v_units * 2.54
            txt = (f"Mirabas hacia el suelo cuando apareció el rival a {d_m:.0f} m (mira ~{low_cm / 100:.1f} m por debajo de su cabeza)."
                   if low_cm > 120 else f"Tu mira estaba ~{low_cm:.0f} cm por debajo de la cabeza ({d_m:.0f} m).")
            mom.append(Moment(b.spot_tick, "placement_low", "Mira baja al aparecer el rival", txt
                              + (" Perdiste el duelo." if lost else ""), b.place_v_units / 10 * bonus))
        if b.place_yaw is not None and 15 < abs(b.place_yaw) < 60 and b.distance and b.distance > 300:
            mom.append(Moment(b.spot_tick, "placement_side", "Mira lejos del ángulo",
                              f"Tuviste que girar {abs(b.place_yaw):.0f}º para llegar al rival."
                              + (" Perdiste el duelo." if lost else ""), abs(b.place_yaw) / 8 * bonus))
        lim = speed_limit(b)
        if lim and b.first_speed and b.first_speed > lim * 1.25 and not b.shot_hits[0]:
            mom.append(Moment(b.t0, "moving", "Disparo en movimiento",
                              f"Primer disparo con {b.weapon.upper()}{' con mira' if b.scoped and b.weapon in SCOPE_RIFLES else ''} a {b.first_speed:.0f} u/s (límite ~{lim}). Falló."
                              + (" Perdiste el duelo." if lost else ""), b.first_speed / lim * bonus))
        if b.overshoot and not zoomed(b):
            mom.append(Moment(b.t0, "overshoot", "Flick pasado de largo",
                              "La mira cruzó al rival y tuviste que volver antes de disparar."
                              + (" Perdiste el duelo." if lost else ""), 2.0 * bonus))
        if b.early and b.fire_err and b.fire_err < 25:
            mom.append(Moment(b.t0, "early", "Disparaste antes de llegar",
                              f"El primer disparo salió a {b.fire_err:.1f}º del rival."
                              + (" Perdiste el duelo." if lost else ""), b.fire_err / 2 * bonus))
        if b.weapon in AUTO and b.n >= 10 and b.hits / b.n < 0.2 and not (zoomed(b) and b.hits / b.n >= 0.1):
            mom.append(Moment(b.t0, "spray", "Spray sin control",
                              f"{b.n} balas, {b.hits} impactos a {d_m:.0f} m."
                              + (" Perdiste el duelo." if lost else ""), b.n / 6 * bonus))
        for m in mom[n_before:]:
            m.weapon = b.weapon
            m.enemy = b.target or 0
            m.key_tick = b.spot_tick if m.kind.startswith("placement") else b.t0
            if m.kind == "moving":
                m.extra = {"speed": round(b.first_speed or 0), "limit": speed_limit(b)}
            if m.kind in ("placement_side", "overshoot", "early"):
                m.extra = {"deg": round(abs(b.place_yaw or 0) if m.kind == "placement_side" else (b.fire_err or 0), 1)}
    for d in A.deaths:
        if d["shots_on"] > 0 and d["dmg"] == 0:
            mom.append(Moment(d["tick"] - 2 * TICKRATE, "duel_lost", "Duelo perdido sin hacer daño",
                              f"Disparaste {d['shots_on']} balas a {d['killer']} y no le diste.", 3.0,
                              enemy=d.get("killer_sid", 0), key_tick=d["tick"]))
    for m in mom:
        m.map = demo.map_name
        m.round = demo.round_of(m.tick)
        m.secs = demo.secs_into_round(m.tick)
    mom.sort(key=lambda m: -m.score)
    A.moments = mom


def weapon_breakdown(A: Analysis) -> dict:
    """Métricas separadas por tipo de arma (rifle, AWP/francotirador, pistola, subfusil)."""
    out = {}
    for cls in ["rifle", "sniper", "pistola", "smg"]:
        B = [b for b in A.bursts if b.wclass == cls]
        if len(B) < 3:
            continue
        pl = [b for b in B if b.place_v_units is not None and b.distance and b.distance > 150]
        mv = [b for b in B if b.first_speed is not None and b.weapon in SPEED_LIMIT]
        fl = [b for b in B if b.flick and not zoomed(b)]
        close = [b for b in B if b.distance and b.distance * 0.0254 < 18]
        far = [b for b in B if b.distance and b.distance * 0.0254 >= 18]
        out[cls] = dict(
            n=len(B), shots=sum(b.n for b in B), kills=sum(b.killed_target for b in B),
            first_hit=_pct(sum(b.shot_hits[0] for b in B), len(B)),
            accuracy=_pct(sum(b.hits for b in B), sum(b.n for b in B)),
            moving=_pct(sum(b.first_speed > speed_limit(b) for b in mv), len(mv)),
            speed_med=float(np.median([b.first_speed for b in mv])) if mv else None,
            place_deg=float(np.median([math.hypot(b.place_yaw, b.place_pitch) for b in pl])) if pl else None,
            place_v=float(np.median([b.place_v_units for b in pl])) if pl else None,
            overshoot=_pct(sum(b.overshoot for b in fl), len(fl)), flicks=len(fl),
            close_n=len(close), close_hit=_pct(sum(b.shot_hits[0] for b in close), len(close)),
            far_n=len(far), far_hit=_pct(sum(b.shot_hits[0] for b in far), len(far)),
        )
    return out


def combine(analyses: list[Analysis]) -> Analysis:
    """Une varias partidas del mismo jugador en un único análisis."""
    if len(analyses) == 1:
        return analyses[0]
    a0 = analyses[0]
    C = Analysis(player=a0.player, name=a0.name, map_name=" + ".join(a.map_name for a in analyses))
    for a in analyses:
        C.bursts += a.bursts
        C.deaths += a.deaths
        C.kills += a.kills
        C.hs_kills += a.hs_kills
        C.total_shots += a.total_shots
        C.no_target_shots += a.no_target_shots
        C.rounds += a.rounds
        C.damage += a.damage
        C.score = (C.score[0] + a.score[0], C.score[1] + a.score[1])
        for k, v in a.hitgroups.items():
            C.hitgroups[k] = C.hitgroups.get(k, 0) + v
        C.moments += a.moments
        C.replays.update(a.replays)
        C.vod += a.vod
        C.vod_data.update(a.vod_data)
        for k, v in a.map_layers.items():
            C.map_layers.setdefault(k, v)
    _metrics(C)
    from .pipeline import _interleave
    C.moments = _interleave(C.moments)
    return C
