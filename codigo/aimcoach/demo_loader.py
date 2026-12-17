"""Carga de demos de CS2 (.dem, .dem.gz, .dem.bz2, .dem.zst) con demoparser2."""
from __future__ import annotations

import bz2
import gzip
import os
import shutil
import tempfile

import numpy as np
import pandas as pd
from demoparser2 import DemoParser

TICKRATE = 64

TICK_PROPS = [
    "X", "Y", "Z", "pitch", "yaw",
    "velocity_X", "velocity_Y", "velocity_Z",
    "duck_amount", "is_alive", "team_num", "health",
    "total_rounds_played", "active_weapon_name", "is_scoped",
    "approximate_spotted_by", "is_warmup_period", "is_freeze_period",
    "last_place_name", "FORWARD", "BACK", "LEFT", "RIGHT", "is_walking", "is_airborne", "is_bomb_planted",
]
BOOL_PROPS = ["FORWARD", "BACK", "LEFT", "RIGHT", "is_walking", "is_airborne"]
# todos los eventos que se usan, leídos de una sola pasada por la demo
EVENTS = ["player_death", "player_hurt", "weapon_fire", "player_blind", "weapon_reload", "round_end",
          "round_freeze_end", "smokegrenade_detonate", "inferno_startburn", "flashbang_detonate", "hegrenade_detonate"]


TEMP_PREFIX = "aimcoach_"


def limpiar_temporales(dias: float = 7) -> int:
    """Borra las copias descomprimidas de demos FACEIT que llevan días sin usarse (ocupan cientos de MB)."""
    import glob
    import time
    n = 0
    limite = time.time() - dias * 86400
    for pat in (f"{TEMP_PREFIX}*.dem", f"{TEMP_PREFIX}*.part", "cs2_aimcoach_*.dem"):
        for f in glob.glob(os.path.join(tempfile.gettempdir(), pat)):
            try:
                if os.path.getmtime(f) < limite or os.path.basename(f).startswith("cs2_aimcoach_"):
                    os.remove(f); n += 1
            except OSError:
                pass
    return n


def mapa_de(path: str) -> str | None:
    """Mapa de la demo leyendo solo la cabecera (instantáneo en .dem; None en comprimidas)."""
    if not path.lower().endswith(".dem"):
        return None
    try:
        return DemoParser(path).parse_header().get("map_name") or None
    except Exception:
        return None


def descomprimir_si_hace_falta(path: str) -> str:
    """Devuelve la ruta a un .dem sin comprimir (crea uno temporal si hace falta)."""
    low = path.lower()
    if low.endswith(".dem"):
        return path
    import hashlib
    clave = hashlib.md5(f"{os.path.abspath(path)}|{os.path.getsize(path)}".encode()).hexdigest()[:10]
    base = os.path.basename(path).split(".")[0][:60]
    tmp = os.path.join(tempfile.gettempdir(), f"{TEMP_PREFIX}{base}_{clave}.dem")
    # reutiliza la copia descomprimida si ya existe y es más nueva que la original
    if os.path.exists(tmp) and os.path.getsize(tmp) > 0 and os.path.getmtime(tmp) >= os.path.getmtime(path):
        try:
            os.utime(tmp)
        except OSError:
            pass
        return tmp
    part = tmp + ".part"
    if low.endswith(".gz"):
        with gzip.open(path, "rb") as fi, open(part, "wb") as fo:
            shutil.copyfileobj(fi, fo, 4 << 20)
    elif low.endswith(".bz2"):
        with bz2.open(path, "rb") as fi, open(part, "wb") as fo:
            shutil.copyfileobj(fi, fo, 4 << 20)
    elif low.endswith(".zst"):
        import zstandard  # pip install zstandard
        with open(path, "rb") as fi, open(part, "wb") as fo:
            zstandard.ZstdDecompressor().copy_stream(fi, fo)
    else:
        return path
    os.replace(part, tmp)
    return tmp


def _to_sid(v) -> int:
    """SteamID64 sin pasar por float (los float pierden precisión con 17 dígitos)."""
    if v is None:
        return 0
    if isinstance(v, (int, np.integer)):
        return int(v)
    s = str(v).strip()
    if s.isdigit():
        return int(s)
    try:
        f = float(s)
        return 0 if f != f else int(f)
    except ValueError:
        return 0


def _empty_event() -> pd.DataFrame:
    """Tabla vacía con las columnas que esperan los análisis (para demos sin ese evento)."""
    cols = {"tick": "int64", "attacker_steamid": "int64", "user_steamid": "int64", "assister_steamid": "int64",
            "weapon": "object", "headshot": "bool", "hitgroup": "object", "dmg_health": "int64",
            "blind_duration": "float64", "winner": "object", "reason": "object", "x": "float64", "y": "float64",
            "user_name": "object", "attacker_name": "object"}
    return pd.DataFrame({c: pd.Series(dtype=t) for c, t in cols.items()})


def bot_ids_from(ticks: pd.DataFrame) -> dict[str, int]:
    """{nombre del bot: ID propio negativo}. Los bots no tienen SteamID (todos salen con 0)."""
    if "name" not in ticks or not (ticks["steamid"] == 0).any():
        return {}
    names = sorted({str(n) for n in ticks.loc[ticks["steamid"] == 0, "name"].dropna().unique() if str(n).strip()})
    return {n: -(k + 1) for k, n in enumerate(names)}


class Demo:
    """Datos de la demo organizados por jugador y por tick para consultas rápidas."""

    def __init__(self, path: str, training: bool = False):
        self.path = path
        self.training = training
        self.parser = DemoParser(descomprimir_si_hace_falta(path))
        self.header = self.parser.parse_header()
        self.map_name = self.header.get("map_name", "?")
        self.players = self.parser.parse_player_info()
        self.players["steamid"] = self.players["steamid"].astype("int64")

        try:
            ticks = self.parser.parse_ticks(TICK_PROPS)
        except Exception:
            # alguna propiedad no existe en esta demo: se prueban una a una (más lento, pero raro)
            avail = []
            for prop in TICK_PROPS:
                try:
                    self.parser.parse_ticks([prop], ticks=[1000])
                    avail.append(prop)
                except Exception:
                    pass
            ticks = self.parser.parse_ticks(avail)
        if ticks is None or not len(ticks):
            raise ValueError("La demo está vacía o dañada: no tiene datos de jugadores.")
        self._props = set(ticks.columns)
        ticks["steamid"] = ticks["steamid"].astype("int64")
        # Los bots tienen todos SteamID 0: a cada uno le damos un ID propio (negativo) según su nombre
        self.bot_ids = bot_ids_from(ticks)
        if self.bot_ids:
            m = ticks["steamid"] == 0
            ticks.loc[m, "steamid"] = ticks.loc[m, "name"].map(self.bot_ids).fillna(0).astype("int64")
            ticks = ticks[ticks["steamid"] != 0]
            bots = pd.DataFrame({"name": list(self.bot_ids), "steamid": list(self.bot_ids.values())})
            self.players = pd.concat([self.players[self.players.steamid != 0], bots], ignore_index=True)
        self.t0 = int(ticks["tick"].min())
        self.t1 = int(ticks["tick"].max())
        n = self.t1 - self.t0 + 1
        self.n = n

        # Arrays por jugador indexados por (tick - t0)
        self.p: dict[int, dict[str, np.ndarray]] = {}
        num_cols = ["X", "Y", "Z", "pitch", "yaw", "velocity_X", "velocity_Y", "velocity_Z",
                    "duck_amount", "team_num", "health", "total_rounds_played"]
        for sid, g in ticks.groupby("steamid"):
            g = g.drop_duplicates("tick").set_index("tick").reindex(range(self.t0, self.t1 + 1))
            d = {}
            for c in num_cols:
                if c in g:
                    d[c] = g[c].astype(float).ffill(limit=4).to_numpy()
            d["alive"] = g["is_alive"].fillna(False).astype(bool).to_numpy() if "is_alive" in g else np.ones(n, bool)
            d["scoped"] = g["is_scoped"].fillna(False).astype(bool).to_numpy() if "is_scoped" in g else np.zeros(n, bool)
            d["weapon"] = g["active_weapon_name"].to_numpy() if "active_weapon_name" in g else np.full(n, None)
            d["spotted_by"] = g["approximate_spotted_by"].to_numpy() if "approximate_spotted_by" in g else None
            d["place"] = g["last_place_name"].ffill().to_numpy() if "last_place_name" in g else np.full(n, None)
            for b in BOOL_PROPS:
                d[b] = g[b].fillna(False).astype(bool).to_numpy() if b in g else np.zeros(n, bool)
            self.p[int(sid)] = d

        # Ticks de calentamiento / freezetime (global)
        any_sid = next(iter(self.p))
        g = ticks[ticks.steamid == any_sid].drop_duplicates("tick").set_index("tick").reindex(range(self.t0, self.t1 + 1))
        self.warmup = g["is_warmup_period"].fillna(False).astype(bool).to_numpy() if "is_warmup_period" in g else np.zeros(n, bool)
        self.bomb_planted = g["is_bomb_planted"].fillna(False).astype(bool).to_numpy() if "is_bomb_planted" in g else np.zeros(n, bool)
        self.freeze = g["is_freeze_period"].fillna(False).astype(bool).to_numpy() if "is_freeze_period" in g else np.zeros(n, bool)
        if training:
            # En los mapas de entreno el calentamiento suele durar toda la sesión: todo cuenta
            self.warmup = np.zeros(n, bool)
            self.freeze = np.zeros(n, bool)

        try:
            self._events = {n: df for n, df in self.parser.parse_events(EVENTS)}
        except Exception:
            self._events = {}
        self.deaths = self._event("player_death")
        self.hurts = self._event("player_hurt")
        self.fires = self._event("weapon_fire")
        self.blinds = self._event("player_blind")
        self.reloads = self._event("weapon_reload")
        self.round_ends = self._event("round_end")
        fe = self._event("round_freeze_end")
        self.freeze_end_ticks = np.sort(fe["tick"].to_numpy()) if len(fe) else np.array([self.t0])
        self._spotted_cache: dict[tuple[int, int], np.ndarray] = {}
        if not training:
            self._mark_knife_rounds()
        # entre el final de una ronda y el siguiente freezetime: la ronda ya está decidida
        self.postround = np.zeros(self.n, bool)
        if not training and len(self.round_ends):
            fz = np.sort(np.asarray(self.freeze_end_ticks, dtype=np.int64))
            for te in self.round_ends.tick.to_numpy():
                nx = fz[fz > int(te)]
                self.postround[self.idx(int(te)):self.idx(int(nx[0]) if len(nx) else self.t1) + 1] = True

    def _mark_knife_rounds(self):
        """Las rondas de cuchillo (antes de elegir lado) no cuentan: se tratan como calentamiento."""
        knife = r"knife|bayonet|karambit|dagger"
        fe = [int(t) for t in self.freeze_end_ticks]
        for k, start in enumerate(fe):
            end = fe[k + 1] if k + 1 < len(fe) else self.t1 + 1
            d = self.deaths[(self.deaths.tick >= start) & (self.deaths.tick < end)] if len(self.deaths) else self.deaths
            if not len(d) or not d.weapon.astype(str).str.contains(knife).all():
                continue
            f = self.fires[(self.fires.tick >= start) & (self.fires.tick < end)] if len(self.fires) else self.fires
            w = f.weapon.astype(str) if len(f) else pd.Series([], dtype=str)
            if (~w.str.contains(knife + r"|grenade|molotov|incgrenade|decoy|flashbang|c4")).any():
                continue
            self.warmup = self.warmup.copy()
            self.warmup[self.idx(start):self.idx(end - 1) + 1] = True

    def _event(self, name: str) -> pd.DataFrame:
        if name in getattr(self, "_events", {}):
            df = self._events[name].copy()
        else:
            try:
                df = self.parser.parse_event(name)
            except Exception:
                return _empty_event()
        if df is None or not len(df):
            return _empty_event()
        for c in ("attacker_steamid", "user_steamid", "assister_steamid"):
            if c in df:
                df[c] = df[c].map(_to_sid).astype("int64")
                nc = c.replace("_steamid", "_name")
                if getattr(self, "bot_ids", None) and nc in df:
                    m = df[c] == 0
                    if m.any():
                        df.loc[m, c] = df.loc[m, nc].map(self.bot_ids).fillna(0).astype("int64")
        return df

    def extra_event(self, name: str):
        """Eventos que solo hacen falta para las repeticiones (granadas), con caché."""
        cache = self.__dict__.setdefault("_extra_cache", {})
        if name not in cache:
            df = self._event(name)
            for c in ("x", "y"):
                if c in df:
                    df[c] = pd.to_numeric(df[c], errors="coerce")
            cache[name] = df.dropna(subset=[c for c in ("x", "y") if c in df]) if len(df) else df
        return cache[name]

    # ---------- utilidades ----------
    def idx(self, tick: int) -> int:
        return int(min(max(tick - self.t0, 0), self.n - 1))

    def spotted_by(self, target: int, viewer: int) -> np.ndarray:
        """Array booleano: ¿'viewer' ve a 'target' en cada tick? (spotting aproximado del servidor)."""
        key = (target, viewer)
        if key not in self._spotted_cache:
            arr = self.p[target]["spotted_by"]
            if arr is None:
                self._spotted_cache[key] = None
            else:
                self._spotted_cache[key] = np.fromiter(
                    (isinstance(v, (list, np.ndarray)) and viewer in v for v in arr), bool, len(arr))
        return self._spotted_cache[key]

    def round_of(self, tick: int) -> int:
        sid = next(iter(self.p))
        v = self.p[sid].get("total_rounds_played")
        if v is None:
            return 0
        x = v[self.idx(tick)]
        return int(x) + 1 if not np.isnan(x) else 0

    def secs_into_round(self, tick: int) -> float:
        prev = self.freeze_end_ticks[self.freeze_end_ticks <= tick]
        if len(prev) == 0:
            return 0.0
        return (tick - prev[-1]) / TICKRATE

    def has(self, prop: str) -> bool:
        """¿Trae la demo esta propiedad por tick?"""
        return prop in self._props

    def name_of(self, sid: int) -> str:
        r = self.players[self.players.steamid == sid]
        return str(r["name"].iloc[0]) if len(r) else str(sid)
