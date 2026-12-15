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


def descomprimir_si_hace_falta(path: str) -> str:
    """Devuelve la ruta a un .dem sin comprimir (crea uno temporal si hace falta)."""
    low = path.lower()
    if low.endswith(".dem"):
        return path
    tmp = os.path.join(tempfile.gettempdir(), "cs2_aimcoach_" + os.path.basename(path).split(".")[0] + ".dem")
    # reutiliza la copia descomprimida si ya existe y es más nueva que la original
    if os.path.exists(tmp) and os.path.getsize(tmp) > 0 and os.path.getmtime(tmp) >= os.path.getmtime(path):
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


class Demo:
    """Datos de la demo organizados por jugador y por tick para consultas rápidas."""

    def __init__(self, path: str):
        self.path = path
        self.parser = DemoParser(descomprimir_si_hace_falta(path))
        self.header = self.parser.parse_header()
        self.map_name = self.header.get("map_name", "?")
        self.players = self.parser.parse_player_info()
        self.players["steamid"] = self.players["steamid"].astype("int64")

        avail = []
        for prop in TICK_PROPS:
            try:
                self.parser.parse_ticks([prop], ticks=[1000])
                avail.append(prop)
            except Exception:
                pass
        ticks = self.parser.parse_ticks(avail)
        ticks["steamid"] = ticks["steamid"].astype("int64")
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

        self.deaths = self._event("player_death")
        self.hurts = self._event("player_hurt")
        self.fires = self._event("weapon_fire")
        self.blinds = self._event("player_blind")
        self.reloads = self._event("weapon_reload")
        self.planted = self._event("bomb_planted")
        self.round_ends = self._event("round_end")
        fe = self._event("round_freeze_end")
        self.freeze_end_ticks = np.sort(fe["tick"].to_numpy()) if len(fe) else np.array([self.t0])
        self._spotted_cache: dict[tuple[int, int], np.ndarray] = {}

    def _event(self, name: str) -> pd.DataFrame:
        try:
            df = self.parser.parse_event(name)
        except Exception:
            return pd.DataFrame(columns=["tick"])
        for c in ("attacker_steamid", "user_steamid", "assister_steamid"):
            if c in df:
                df[c] = df[c].map(_to_sid).astype("int64")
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

    def name_of(self, sid: int) -> str:
        r = self.players[self.players.steamid == sid]
        return str(r["name"].iloc[0]) if len(r) else str(sid)

    def find_player(self, query: str) -> int | None:
        q = query.strip().lower()
        if q.isdigit() and int(q) in set(self.players.steamid):
            return int(q)
        exact = self.players[self.players["name"].str.lower() == q]
        if len(exact):
            return int(exact.steamid.iloc[0])
        part = self.players[self.players["name"].str.lower().str.contains(q, regex=False)]
        if len(part) == 1:
            return int(part.steamid.iloc[0])
        return None
