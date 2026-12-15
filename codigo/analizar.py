"""CS2 Aim Coach por consola (la app de escritorio es app.py).

    python analizar.py partida.dem
    python analizar.py partida1.dem partida2.dem.zst --player "TuNick"
    python analizar.py partida.dem --video partida.mp4 --sync 1@03:21
"""
from __future__ import annotations

import argparse
import os
import sys
import warnings
import webbrowser

warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from aimcoach.pipeline import is_demo, list_players, run, safe_name


def ask(prompt: str) -> str:
    try:
        return input(prompt).strip().strip('"')
    except EOFError:
        return ""


def main():
    ap = argparse.ArgumentParser(description="Analiza tu aim en demos de CS2 y te dice qué entrenar.")
    ap.add_argument("files", nargs="*", help="Una o varias demos (.dem, .dem.gz, .dem.bz2, .dem.zst) y, opcionalmente, el vídeo")
    ap.add_argument("--player", "-p", help="Tu nombre en la partida o tu SteamID64")
    ap.add_argument("--video", "-v", help="Tu grabación de la partida (solo con una demo)")
    ap.add_argument("--sync", "-s", action="append", default=[],
                    help="1@03:21 = tu 1.ª kill está en el 03:21 del vídeo; r5@12:40 = la ronda 5 empieza en el 12:40")
    ap.add_argument("--out", "-o", help="Carpeta de salida")
    ap.add_argument("--clips", type=int, default=15)
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_args()

    demos = [f for f in a.files if is_demo(f)]
    video = a.video or next((f for f in a.files if not is_demo(f)), None)
    print("\n=== CS2 Aim Coach ===\n")
    if not demos:
        p = ask("Arrastra aquí tu demo y pulsa Enter: ")
        demos = [p] if p else []
    missing = [d for d in demos if not os.path.exists(d)]
    if not demos or missing:
        print("No encuentro la demo:", missing or "(ninguna)"); sys.exit(1)

    players, maps = list_players(demos)
    print("Mapas:", ", ".join(maps))
    sid = None
    if a.player:
        q = a.player.lower()
        m = [pl for pl in players if pl["steamid"] == a.player or pl["name"].lower() == q] or \
            [pl for pl in players if q in pl["name"].lower()]
        sid = int(m[0]["steamid"]) if m else None
    if sid is None:
        for i, pl in enumerate(players, 1):
            mark = "  ← en todas" if pl["in_all"] and len(demos) > 1 else ""
            print(f"  {i:2d}. {pl['name']}{mark}")
        while sid is None:
            q = ask("\n¿Quién eres? (número): ")
            if q.isdigit() and 1 <= int(q) <= len(players):
                sid = int(players[int(q) - 1]["steamid"])

    if video and len(demos) > 1:
        print("Con varias demos no se cortan clips: pasa el vídeo con su demo sola.")
        video = None
    sync = a.sync
    if video and not sync:
        t = ask("¿En qué momento del vídeo es tu primera kill? (mm:ss, Enter para saltar): ")
        sync = [f"1@{t}"] if t else []

    name = next(pl["name"] for pl in players if int(pl["steamid"]) == sid)
    base = "varias" if len(demos) > 1 else os.path.basename(demos[0]).split(".")[0][:24]
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(demos[0])), f"AimCoach_{base}_{safe_name(name)}")

    def prog(f, msg):
        print(f"[{f * 100:5.1f}%] {msg}")

    cache = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Datos", "mapas")
    meta = run(demos, sid, out, video, sync, a.clips, prog, map_cache=cache)
    print("\n--- Resumen ---")
    for i, iss in enumerate(meta["issues"][:5], 1):
        print(f" {i}. [{iss.level.upper()}] {iss.title}: {iss.evidence}")
    print(f"\nInforme: {meta['report_path']}")
    if not a.no_open:
        webbrowser.open("file:///" + os.path.abspath(meta["report_path"]).replace("\\", "/"))


if __name__ == "__main__":
    main()
