"""Movimiento y decisiones: peeks, re-peeks, aperturas, trades, muertes evitables, granadas y zonas del mapa."""
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field

import numpy as np

from .demo_loader import Demo, TICKRATE
from .analysis import Moment

S = TICKRATE
GRENADES_INV = {"Flashbang", "Smoke Grenade", "High Explosive Grenade", "Molotov", "Incendiary Grenade"}
GRENADE_FIRE = {"weapon_flashbang", "weapon_smokegrenade", "weapon_hegrenade", "weapon_molotov", "weapon_incgrenade"}
NON_DUEL_WEAPONS = ("hegrenade", "inferno", "molotov", "incgrenade", "world", "planted_c4", "decoy", "flashbang", "smokegrenade")
ALONE_DIST = 1000     # ~25 m: más lejos, nadie puede tradearte
TRADE_WINDOW = 5 * S
TRADE_NEAR = 700      # ~18 m: a esta distancia del asesino tenías opción aunque no le vieras


def weapon_tier(name) -> float:
    """Fuerza aproximada del arma que llevas en la mano (nombre de la demo: 'AK-47', 'MP9', 'Glock-18'...)."""
    n = str(name or "").lower()
    if not n or n == "none" or any(k in n for k in ("knife", "bayonet", "karambit", "dagger", "grenade", "flashbang", "molotov",
                                                    "incendiary", "decoy", "c4", "zeus", "taser")):
        return 0.0
    if any(k in n for k in ("awp", "ak-47", "m4a", "m4a1", "aug", "sg 553", "sg553", "famas", "galil", "ssg", "scar", "g3sg1")):
        return 3.0
    if any(k in n for k in ("mac-10", "mp9", "mp7", "mp5", "ump", "p90", "bizon", "nova", "xm1014", "mag-7", "sawed", "m249", "negev")):
        return 2.0
    if "desert eagle" in n or "deagle" in n or "r8" in n:
        return 1.5
    return 1.0


def disadvantage(mine, theirs) -> bool:
    """Peor arma que el rival (pistola contra subfusil o rifle, subfusil contra rifle). Con cuchillo en la mano no cuenta: es decisión tuya."""
    a, b = weapon_tier(mine), weapon_tier(theirs)
    return a > 0 and b - a >= 1.0


@dataclass
class Duel:
    tick: int
    won: bool
    enemy: int
    contact: int
    moving: bool          # te movías al contactar
    peek: str             # "aguantando" | "A/D" | "W" | "salto"
    crouch: bool
    side: str             # "T" | "CT"
    opening: bool = False
    weapon: str = ""
    enemy_weapon: str = ""
    disadv: bool = False


@dataclass
class Death:
    tick: int
    round: int
    side: str
    place: str
    secs: float
    killer: str
    shot_back: bool
    traded: bool = False
    alone: bool = False
    flank: bool = False
    flashed: bool = False
    running: bool = False
    reloading: bool = False
    repeek: bool = False
    nades_left: int = 0
    postplant: bool = False
    opening: bool = False
    thrusmoke: bool = False
    killer_sid: int = 0
    repeek_kill: int = 0
    last_alive: bool = False     # no quedaba ningún compañero vivo: nadie podía tradearte
    weapon: str = ""
    killer_weapon: str = ""
    disadv: bool = False


@dataclass
class Tactics:
    duels: list[Duel] = field(default_factory=list)
    deaths: list[Death] = field(default_factory=list)
    kill_places: dict = field(default_factory=lambda: defaultdict(int))
    death_places: dict = field(default_factory=lambda: defaultdict(int))
    trade_opps: int = 0
    trades_done: int = 0
    nades_thrown: int = 0
    util_dmg: int = 0
    enemies_flashed: int = 0
    enemy_flash_time: float = 0.0
    team_flashed: int = 0
    rounds: int = 0
    clutches: list[tuple[int, bool]] = field(default_factory=list)    # (contra cuántos, ganado)
    openings: list[tuple[bool, str]] = field(default_factory=list)    # (ganada, lado)
    moments: list[Moment] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)
    maps: list[str] = field(default_factory=list)


def place_es(p: str) -> str:
    """Nombres de zona legibles (la demo los da en inglés pegados: 'TopofMid' -> 'Top of Mid')."""
    import re
    if not p:
        return "?"
    p = re.sub(r"(?<=[a-z])of(?=[A-Z])", " of ", p)
    p = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", p)
    p = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", p).replace("Bombsite", "Sitio ")
    return p.replace("  ", " ").strip()


def _side(team) -> str:
    return "T" if team == 2 else "CT" if team == 3 else "?"


def _speed(d, i):
    a = max(i - 3, 0)
    dt = (i - a) / S or 1
    v = math.hypot(d["X"][i] - d["X"][a], d["Y"][i] - d["Y"][a]) / dt
    return v if v == v and v < 400 else 0.0


def _contact(demo: Demo, me: int, enemy: int, t: int) -> int:
    """Primer tick del último tramo en que tú le ves o él te ve antes de t."""
    i = demo.idx(t)
    lo = max(i - 3 * S, 0)
    a = demo.spotted_by(enemy, me)
    b = demo.spotted_by(me, enemy) if me in demo.p else None
    if a is None and b is None:
        return max(i - S // 2, 0)
    seen = np.zeros(i - lo + 1, bool)
    if a is not None:
        seen |= a[lo:i + 1]
    if b is not None:
        seen |= b[lo:i + 1]
    if not seen.any():
        return max(i - S // 2, 0)
    k = len(seen) - 1
    while k > 0 and not seen[k]:
        k -= 1
    while k > 0 and seen[k - 1]:
        k -= 1
    return lo + k


def _peek_kind(me: dict, c: int) -> tuple[bool, str, bool]:
    lo = max(c - 8, 0)
    speeds = [_speed(me, k) for k in range(lo, c + 1, 2)]
    v = float(np.mean(speeds)) if speeds else 0.0
    crouch = bool(np.nan_to_num(me["duck_amount"][c]) > 0.5)
    if me["is_airborne"][lo:c + 1].any():
        return True, "salto", crouch
    if v < 45:
        return False, "aguantando", crouch
    fwd = me["FORWARD"][lo:c + 1].mean() > 0.5 or me["BACK"][lo:c + 1].mean() > 0.5
    lat = me["LEFT"][lo:c + 1].mean() > 0.3 or me["RIGHT"][lo:c + 1].mean() > 0.3
    return True, ("W" if fwd and not lat else "A/D"), crouch


def analyze_tactics(demo: Demo, player: int) -> Tactics:
    T = Tactics(maps=[demo.map_name])
    me = demo.p[player]
    live = ~(demo.warmup | demo.freeze)
    D = demo.deaths
    D = D[[live[demo.idx(t)] for t in D.tick]] if len(D) else D
    D = D[(D.attacker_steamid != 0) & (D.attacker_steamid != D.user_steamid)]
    team_of = lambda sid, i: demo.p[sid]["team_num"][i] if sid in demo.p else None
    # tras acabar la ronda (ya decidida) las muertes no cuentan para duelos, trades ni apoyo
    if len(D):
        D = D[[not demo.postround[demo.idx(int(t))] for t in D.tick]]

    # rondas (por fin de freezetime)
    fe = [int(t) for t in demo.freeze_end_ticks if not demo.warmup[demo.idx(t)]]
    T.rounds = len(fe)

    def round_window(t):
        prev = [x for x in fe if x <= t]
        if not prev:
            return None
        start = prev[-1]
        nxt = [x for x in fe if x > start]
        return start, (nxt[0] if nxt else demo.t1 + 1)

    # aperturas
    opening_ticks = set()
    for start in fe:
        w = round_window(start)
        rd = D[(D.tick >= w[0]) & (D.tick < w[1])].sort_values("tick")
        rd = rd[~rd.weapon.astype(str).isin(["world", "planted_c4"])]
        if not len(rd):
            continue
        f = rd.iloc[0]
        opening_ticks.add(int(f.tick))
        i = demo.idx(int(f.tick))
        if int(f.attacker_steamid) == player:
            T.openings.append((True, _side(me["team_num"][i])))
        elif int(f.user_steamid) == player:
            T.openings.append((False, _side(me["team_num"][i])))

    # duelos (kills y muertes con arma de fuego)
    duel_rows = D[((D.attacker_steamid == player) | (D.user_steamid == player)) &
                  ~D.weapon.astype(str).str.contains("|".join(NON_DUEL_WEAPONS))]
    for _, r in duel_rows.iterrows():
        t = int(r.tick)
        won = int(r.attacker_steamid) == player
        enemy = int(r.user_steamid if won else r.attacker_steamid)
        if enemy not in demo.p:
            continue
        c = _contact(demo, player, enemy, t)
        moving, peek, crouch = _peek_kind(me, c)
        ib = max(demo.idx(t) - 1, 0)
        mw, ew = str(me["weapon"][ib] or ""), str(demo.p[enemy]["weapon"][ib] or "")
        T.duels.append(Duel(t, won, enemy, c + demo.t0, moving, peek, crouch,
                            _side(me["team_num"][demo.idx(t)]), t in opening_ticks, mw, ew, disadvantage(mw, ew)))
        if won:
            T.kill_places[str(me["place"][demo.idx(t)] or "?")] += 1

    my_fires = demo.fires[demo.fires.user_steamid == player]
    fire_ticks = my_fires.tick.to_numpy()
    my_kills = D[D.attacker_steamid == player].tick.to_numpy()
    my_reloads = demo.reloads[demo.reloads.user_steamid == player].tick.to_numpy() if len(demo.reloads) else np.array([])
    blinds = demo.blinds if len(demo.blinds) else None

    # muertes
    inv_ticks = []
    for _, r in D[D.user_steamid == player].iterrows():
        t = int(r.tick); i = demo.idx(t); ib = max(i - 1, 0)
        killer = int(r.attacker_steamid)
        my_team = me["team_num"][ib]
        if killer not in demo.p or team_of(killer, ib) == my_team:
            continue
        w = round_window(t)
        secs = (t - w[0]) / S if w else 0
        shot_back = bool(((fire_ticks >= t - 3 * S) & (fire_ticks <= t)).any())
        de = Death(t, demo.round_of(t), _side(my_team), str(me["place"][ib] or "?"), secs, demo.name_of(killer),
                   shot_back, opening=t in opening_ticks, thrusmoke=bool(r.get("thrusmoke", False)), killer_sid=killer)
        # ¿te tradearon?
        later = D[(D.user_steamid == killer) & (D.tick > t) & (D.tick <= t + TRADE_WINDOW)]
        de.traded = bool(len(later))
        # ¿solo? distancia al compañero vivo más cercano (si no queda ninguno vivo no es un fallo: eras el último)
        best, mates = 1e9, 0
        for sid, d in demo.p.items():
            if sid == player or d["team_num"][ib] != my_team or not d["alive"][ib]:
                continue
            mates += 1
            dist = math.hypot(d["X"][ib] - me["X"][ib], d["Y"][ib] - me["Y"][ib])
            if dist == dist:
                best = min(best, dist)
        de.last_alive = mates == 0
        de.alone = mates > 0 and best > ALONE_DIST
        de.weapon, de.killer_weapon = str(me["weapon"][ib] or ""), str(demo.p[killer]["weapon"][ib] or "")
        de.disadv = disadvantage(de.weapon, de.killer_weapon)
        # ¿desde un ángulo que no mirabas?
        k = demo.p[killer]
        ang = math.degrees(math.atan2(k["Y"][ib] - me["Y"][ib], k["X"][ib] - me["X"][ib]))
        diff = abs((me["yaw"][ib] - ang + 180) % 360 - 180)
        de.flank = bool(diff == diff and diff > 70)
        # ¿cegado?
        if blinds is not None:
            bl = blinds[(blinds.user_steamid == player) & (blinds.tick <= t) & (blinds.tick >= t - 4 * S)]
            de.flashed = bool(any(bt + bd * S > t - 6 and bd > 0.7 for bt, bd in zip(bl.tick, bl.blind_duration)))
        de.running = bool(_speed(me, ib) > 170 and not me["is_walking"][ib] and not shot_back)
        de.reloading = bool(((my_reloads >= t - int(2.5 * S)) & (my_reloads <= t)).any())
        # re-peek: hiciste una kill hace poco y moriste casi en el mismo sitio
        rk = my_kills[(my_kills < t - S // 3) & (my_kills >= t - 8 * S)]
        if len(rk):
            j = demo.idx(int(rk[-1]))
            de.repeek = bool(math.hypot(me["X"][j] - me["X"][ib], me["Y"][j] - me["Y"][ib]) < 260)
            if de.repeek:
                de.repeek_kill = int(rk[-1])
        de.postplant = bool(demo.bomb_planted[ib])
        T.deaths.append(de)
        T.death_places[de.place] += 1
        inv_ticks.append(max(t - 1, demo.t0))

    # granadas sin usar al morir
    if inv_ticks:
        try:
            inv = demo.parser.parse_ticks(["inventory"], ticks=inv_ticks, players=[player])
            by_tick = {int(a): b for a, b in zip(inv.tick, inv.inventory)}
            for de, tt in zip(T.deaths, inv_ticks):
                items = by_tick.get(tt) or []
                de.nades_left = sum(1 for x in items if x in GRENADES_INV)
        except Exception:
            pass

    # trades que podías hacer tú: solo cuenta si de verdad tenías opción
    round_end_ticks = np.sort(demo.round_ends.tick.to_numpy()) if len(demo.round_ends) else np.array([])
    for _, r in D.iterrows():
        v, kl, t = int(r.user_steamid), int(r.attacker_steamid), int(r.tick)
        if v == player or v not in demo.p or kl not in demo.p:
            continue
        ib = max(demo.idx(t) - 1, 0)
        if team_of(v, ib) != me["team_num"][ib] or team_of(kl, ib) == me["team_num"][ib] or not me["alive"][ib]:
            continue
        vd, kd = demo.p[v], demo.p[kl]
        if math.hypot(vd["X"][ib] - me["X"][ib], vd["Y"][ib] - me["Y"][ib]) > 1100:
            continue
        # la ronda se acabó justo después (era el último rival, explotó la bomba...): no había nada que tradear
        nxt = round_end_ticks[round_end_ticks > t]
        if len(nxt) and nxt[0] - t < int(1.5 * S):
            continue
        after = D[(D.user_steamid == kl) & (D.tick > t) & (D.tick <= t + TRADE_WINDOW)]
        mine = after[after.attacker_steamid == player]
        if len(mine):
            T.trade_opps += 1
            T.trades_done += 1
            continue
        if len(after):          # otro compañero ya lo tradeó
            continue
        # ¿llegaste a verle o estabas lo bastante cerca para ir a por él?
        i = demo.idx(t)
        sp = demo.spotted_by(kl, player)
        saw = bool(sp[i:i + TRADE_WINDOW].any()) if sp is not None else False
        near = math.hypot(kd["X"][ib] - me["X"][ib], kd["Y"][ib] - me["Y"][ib]) < TRADE_NEAR
        if saw or near:
            T.trade_opps += 1

    # granadas
    lv = [live[demo.idx(t)] for t in my_fires.tick] if len(my_fires) else []
    T.nades_thrown = int(my_fires[lv].weapon.isin(GRENADE_FIRE).sum()) if len(my_fires) else 0
    H = demo.hurts
    ud = H[(H.attacker_steamid == player) & H.weapon.astype(str).str.contains("hegrenade|inferno|molotov|incgrenade")]
    ud = ud[[team_of(int(u), demo.idx(int(t))) != me["team_num"][demo.idx(int(t))] for u, t in zip(ud.user_steamid, ud.tick)]] if len(ud) else ud
    T.util_dmg = int(ud.dmg_health.sum()) if len(ud) else 0
    if blinds is not None:
        mine = blinds[(blinds.attacker_steamid == player) & (blinds.user_steamid != player) & (blinds.blind_duration > 0.7)]
        for u, t, bd in zip(mine.user_steamid, mine.tick, mine.blind_duration):
            i = demo.idx(int(t))
            if not live[i] or int(u) not in demo.p:
                continue
            if team_of(int(u), i) == me["team_num"][i]:
                T.team_flashed += 1
            else:
                T.enemies_flashed += 1
                T.enemy_flash_time += float(bd)

    # clutches: te quedas el último vivo de tu equipo
    for start in fe:
        w = round_window(start)
        rd = D[(D.tick >= w[0]) & (D.tick < w[1])].sort_values("tick")
        for t in rd.tick:
            i = demo.idx(int(t))
            if not me["alive"][i]:
                break
            team = me["team_num"][i]
            mates = sum(1 for sid, d in demo.p.items() if sid != player and d["team_num"][i] == team and d["alive"][i])
            foes = sum(1 for sid, d in demo.p.items() if d["team_num"][i] not in (team, 0, 1) and d["alive"][i])
            if mates == 0 and foes >= 1:
                res = None
                re_ = demo.round_ends
                if len(re_):
                    e = re_[(re_.tick > t)].head(1)
                    if len(e):
                        res = str(e.winner.iloc[0]) == _side(team)
                if res is not None:
                    T.clutches.append((foes, res))
                break

    _tactic_moments(T, demo)
    tactics_metrics(T)
    return T


def _tactic_moments(T: Tactics, demo: Demo):
    mom = []
    for d in T.deaths:
        base = dict(round=d.round, secs=d.secs, map=demo.map_name, enemy=d.killer_sid, key_tick=d.tick)
        zona = place_es(d.place)
        if d.repeek:
            mom.append(Moment(d.tick - 4 * S, "repeek", "Re-peek tras kill",
                              f"Hiciste una kill y volviste a asomar por el mismo sitio. Te mató {d.killer} en {zona}.", 3.2,
                              extra={"kill_tick": d.repeek_kill}, **base))
        if d.running:
            mom.append(Moment(d.tick - 3 * S, "caught_running", "Te pillaron corriendo",
                              f"Ibas corriendo sin disparar cuando te mató {d.killer} en {zona}.", 2.6, **base))
        if d.flank and not d.shot_back:
            mom.append(Moment(d.tick - 3 * S, "flank", "Muerte desde un ángulo que no mirabas",
                              f"{d.killer} te mató desde un lado o la espalda en {zona}.", 2.4, **base))
        if d.alone and not d.traded and d.secs < 75 and not d.postplant:
            mom.append(Moment(d.tick - 3 * S, "alone", "Muerte sin apoyo",
                              f"Ningún compañero a menos de ~25 m: imposible tradearte. Moriste en {zona}.", 2.0, **base))
        if d.flashed:
            mom.append(Moment(d.tick - 3 * S, "flashed", "Moriste cegado",
                              f"Estabas cegado por una flash cuando te mató {d.killer} en {zona}.", 2.2, **base))
        if d.reloading:
            mom.append(Moment(d.tick - 3 * S, "reload", "Recarga en mal momento",
                              f"Recargaste justo antes de morir contra {d.killer}.", 2.3, **base))
        if d.nades_left >= 2 and not d.postplant:
            mom.append(Moment(d.tick - 3 * S, "nades", "Moriste con granadas sin usar",
                              f"Llevabas {d.nades_left} granadas encima al morir en {zona}.", 1.4 + d.nades_left * 0.3,
                              extra={"nades": d.nades_left}, **base))
    for du in T.duels:
        if not du.won and du.peek == "W":
            mom.append(Moment(du.contact - 2 * S, "wpeek", "Peek con W",
                              "Asomaste caminando hacia delante: te expones más tiempo y no puedes frenar rápido.", 2.5,
                              round=demo.round_of(du.tick), secs=demo.secs_into_round(du.tick), map=demo.map_name,
                              enemy=du.enemy, key_tick=du.contact))
    for m in mom:
        m.secs = demo.secs_into_round(m.tick + 3 * S)
    T.moments = mom


def _pct(a, b):
    return 100.0 * a / b if b else None


def tactics_metrics(T: Tactics):
    M = {}
    M["duels_disadv"] = sum(d.disadv for d in T.duels)
    du = [d for d in T.duels if not d.disadv]      # los duelos con peor arma (ecos, pistola contra rifle) no cuentan
    hold = [d for d in du if not d.moving]
    peek = [d for d in du if d.moving]
    M["duels"] = len(du)
    M["duel_win"] = _pct(sum(d.won for d in du), len(du))
    M["hold_n"], M["hold_win"] = len(hold), _pct(sum(d.won for d in hold), len(hold))
    M["peek_n"], M["peek_win"] = len(peek), _pct(sum(d.won for d in peek), len(peek))
    for kind in ("A/D", "W", "salto"):
        g = [d for d in du if d.peek == kind]
        M[f"peek_{kind}_n"], M[f"peek_{kind}_win"] = len(g), _pct(sum(d.won for d in g), len(g))
    M["w_peek_pct"] = _pct(M["peek_W_n"], len(peek))
    cr = [d for d in du if d.crouch]
    M["crouch_n"], M["crouch_win"] = len(cr), _pct(sum(d.won for d in cr), len(cr))

    de = T.deaths
    n = len(de)
    M["deaths"] = n
    for k in ("traded", "alone", "flank", "flashed", "running", "reloading", "repeek", "postplant", "thrusmoke", "last_alive", "disadv"):
        M[f"death_{k}"] = sum(getattr(d, k) for d in de)
        M[f"death_{k}_pct"] = _pct(M[f"death_{k}"], n)
    M["death_flank_noshot"] = sum(d.flank and not d.shot_back for d in de)
    M["death_alone_untraded"] = sum(d.alone and not d.traded for d in de)
    M["death_nades"] = sum(d.nades_left >= 2 for d in de)
    M["nades_left_total"] = sum(d.nades_left for d in de)
    M["early_deaths"] = sum(d.secs < 25 and not d.postplant for d in de)
    phase = {"Primeros 25 s": 0, "25–60 s": 0, "Más de 60 s": 0, "Tras plantar": 0}
    for d in de:
        if d.postplant:
            phase["Tras plantar"] += 1
        elif d.secs < 25:
            phase["Primeros 25 s"] += 1
        elif d.secs < 60:
            phase["25–60 s"] += 1
        else:
            phase["Más de 60 s"] += 1
    M["death_phase"] = phase
    # causas (una por muerte, en orden de prioridad)
    causes = defaultdict(int)
    for d in de:
        if d.flashed: c = "Cegado"
        elif d.reloading: c = "Recargando"
        elif d.repeek: c = "Re-peek"
        elif d.flank and not d.shot_back: c = "Desde un lado/espalda"
        elif d.running: c = "Corriendo"
        elif not d.shot_back: c = "Sin poder disparar"
        elif d.disadv: c = "Con peor arma"
        else: c = "Duelo de cara"
        causes[c] += 1
    M["death_causes"] = dict(causes)

    op = T.openings
    M["open_n"] = len(op)
    M["open_win"] = _pct(sum(w for w, _ in op), len(op))
    for side in ("T", "CT"):
        g = [w for w, s in op if s == side]
        M[f"open_{side}_n"], M[f"open_{side}_win"] = len(g), _pct(sum(g), len(g))
    M["open_deaths"] = sum(1 for w, _ in op if not w)
    M["rounds"] = T.rounds
    M["open_death_rate"] = _pct(M["open_deaths"], T.rounds)

    M["trade_opps"], M["trades_done"] = T.trade_opps, T.trades_done
    M["trade_pct"] = _pct(T.trades_done, T.trade_opps)
    M["nades_per_round"] = T.nades_thrown / T.rounds if T.rounds else None
    M["util_dmg_per_round"] = T.util_dmg / T.rounds if T.rounds else None
    M["enemies_flashed"], M["team_flashed"] = T.enemies_flashed, T.team_flashed
    M["clutch_n"] = len(T.clutches)
    M["clutch_win"] = sum(1 for _, w in T.clutches if w)
    places = set(T.kill_places) | set(T.death_places)
    zones = [dict(place=p, kills=T.kill_places.get(p, 0), deaths=T.death_places.get(p, 0)) for p in places if p and p != "?"]
    zones.sort(key=lambda z: -(z["kills"] + z["deaths"]))
    M["zones"] = zones[:14]
    T.metrics = _py(M)


def _py(x):
    """Convierte tipos de numpy a tipos de Python (para JSON)."""
    if isinstance(x, dict):
        return {k: _py(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_py(v) for v in x]
    if isinstance(x, np.generic):
        return x.item()
    return x


def combine_tactics(ts: list[Tactics]) -> Tactics:
    if len(ts) == 1:
        return ts[0]
    C = Tactics()
    for t in ts:
        C.duels += t.duels; C.deaths += t.deaths; C.moments += t.moments
        C.trade_opps += t.trade_opps; C.trades_done += t.trades_done
        C.nades_thrown += t.nades_thrown; C.util_dmg += t.util_dmg
        C.enemies_flashed += t.enemies_flashed; C.enemy_flash_time += t.enemy_flash_time
        C.team_flashed += t.team_flashed; C.rounds += t.rounds
        C.clutches += t.clutches; C.openings += t.openings; C.maps += t.maps
        for k, v in t.kill_places.items():
            C.kill_places[f"{k}"] += v
        for k, v in t.death_places.items():
            C.death_places[f"{k}"] += v
    tactics_metrics(C)
    # en el combinado, las zonas solo tienen sentido por mapa
    C.metrics["zones"] = []
    return C
