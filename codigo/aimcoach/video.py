"""Sincroniza la demo con tu grabación (VOD) y corta clips de los momentos clave."""
from __future__ import annotations

import os
import re
import subprocess

from .demo_loader import TICKRATE


def ffmpeg_exe() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def parse_time(s: str) -> float:
    """'1:02:03', '03:21', '201.5' -> segundos."""
    s = s.strip()
    if re.fullmatch(r"[\d.]+", s):
        return float(s)
    parts = [float(p) for p in s.split(":")]
    secs = 0.0
    for p in parts:
        secs = secs * 60 + p
    return secs


def fmt_time(secs: float) -> str:
    secs = max(0, secs)
    h, r = divmod(int(secs), 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


class Sync:
    """Puntos de anclaje (tick de la demo -> segundo del vídeo).

    Con varios anclajes se usa el anterior más cercano, así funcionan también
    vídeos con cortes entre rondas (VOD con pausas, highlights, etc.).
    """

    def __init__(self, anchors: list[tuple[int, float]]):
        self.anchors = sorted(anchors)

    def video_time(self, tick: int) -> float:
        prev = [a for a in self.anchors if a[0] <= tick] or self.anchors[:1]
        t_anchor, v_anchor = prev[-1]
        return v_anchor + (tick - t_anchor) / TICKRATE


def build_sync(demo, player: int, specs: list[str]) -> Sync:
    """specs: ['1@03:21', 'r5@12:40', 't12000@1:02:03'].

    N@tiempo   -> tu kill número N ocurre en ese segundo del vídeo
    rN@tiempo  -> la ronda N empieza (fin del freezetime) en ese segundo
    tN@tiempo  -> el tick N de la demo ocurre en ese segundo
    """
    kills = demo.deaths[(demo.deaths.attacker_steamid == player) & (demo.deaths.user_steamid != player)]
    kills = kills[[not demo.warmup[demo.idx(t)] for t in kills.tick]] if len(kills) else kills
    kill_ticks = sorted(int(t) for t in kills.tick)
    anchors = []
    for spec in specs:
        if "@" not in spec:
            raise ValueError(f"Sincronización '{spec}' no válida. Formato: 1@03:21")
        what, when = spec.split("@", 1)
        what = what.strip().lower()
        vt = parse_time(when)
        if what.startswith("r"):
            n = int(what[1:])
            fe = demo.freeze_end_ticks
            # rondas reales: los freeze_end que ocurren fuera del calentamiento
            fe = [int(t) for t in fe if not demo.warmup[demo.idx(t)]]
            if not 1 <= n <= len(fe):
                raise ValueError(f"La demo solo tiene {len(fe)} rondas.")
            anchors.append((fe[n - 1], vt))
        elif what.startswith("t"):
            anchors.append((int(what[1:]), vt))
        else:
            n = int(what)
            if not 1 <= n <= len(kill_ticks):
                raise ValueError(f"En la demo solo tienes {len(kill_ticks)} kills.")
            anchors.append((kill_ticks[n - 1], vt))
    return Sync(anchors)


def cut_clip(video: str, start: float, dur: float, out: str, height: int = 720) -> bool:
    cmd = [ffmpeg_exe(), "-y", "-loglevel", "error", "-ss", f"{max(start, 0):.2f}", "-i", video,
           "-t", f"{dur:.2f}", "-vf", f"scale=-2:{height}", "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "26", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", out]
    try:
        subprocess.run(cmd, check=True, capture_output=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return os.path.exists(out) and os.path.getsize(out) > 1000
    except Exception as e:
        print(f"  ! No se pudo cortar el clip {os.path.basename(out)}: {e}")
        return False


def video_duration(video: str) -> float | None:
    try:
        r = subprocess.run([ffmpeg_exe(), "-i", video], capture_output=True, text=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
        if m:
            return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    except Exception:
        pass
    return None


def make_clips(video: str, sync: Sync, moments, out_dir: str, max_clips: int = 15,
               before: float = 3.0, after: float = 2.0) -> int:
    """Corta los momentos más relevantes, variando tipos para no repetir el mismo fallo."""
    os.makedirs(out_dir, exist_ok=True)
    dur = video_duration(video)
    chosen, per_kind, used = [], {}, []
    for m in moments:  # ya vienen ordenados por gravedad
        if len(chosen) >= max_clips:
            break
        if per_kind.get(m.kind, 0) >= max(3, max_clips // 4):
            continue
        if any(abs(m.tick - u) < 4 * TICKRATE for u in used):
            continue
        vt = sync.video_time(m.tick)
        if vt < 0 or (dur and vt > dur):
            continue
        chosen.append((m, vt)); used.append(m.tick)
        per_kind[m.kind] = per_kind.get(m.kind, 0) + 1
    n = 0
    for k, (m, vt) in enumerate(chosen, 1):
        name = f"clip_{k:02d}_{m.kind}.mp4"
        print(f"  Clip {k}/{len(chosen)}: ronda {m.round}, {m.title} (vídeo {fmt_time(vt)})")
        if cut_clip(video, vt - before, before + after, os.path.join(out_dir, name)):
            m.clip = os.path.basename(out_dir) + "/" + name
            m.video_time = vt
            n += 1
    return n
