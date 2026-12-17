# -*- mode: python ; coding: utf-8 -*-
# Construye la carpeta portable "AImCoach" (usa CREAR_EXE.bat).
from PyInstaller.utils.hooks import collect_all, collect_data_files

datas = [("ui", "ui"), ("aimcoach/assets", "aimcoach/assets"), ("aimcoach/replay_player.js", "aimcoach"), ("aimcoach/guia_ejercicios.js", "aimcoach"), ("icono.ico", ".")]
binaries, hidden = [], ["aimcoach.pipeline", "aimcoach.analysis", "aimcoach.coaching",
                        "aimcoach.report", "aimcoach.video", "aimcoach.demo_loader", "zstandard",
                        "aimcoach.tactics", "aimcoach.coaching_tactics", "aimcoach.replay", "aimcoach.entreno", "aimcoach.report_entreno", "aimcoach.sensibilidad",
                        "pyarrow", "pyarrow.lib", "pandas", "polars", "cv2"]
for pkg in ("webview", "demoparser2", "imageio_ffmpeg", "polars"):
    d, b, h = collect_all(pkg)
    datas += d; binaries += b; hidden += h
for pkg in ("clr_loader", "pythonnet"):
    try:
        d, b, h = collect_all(pkg)
        datas += d; binaries += b; hidden += h
    except Exception:
        pass

a = Analysis(
    ["app.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden,
    excludes=["tkinter", "matplotlib", "IPython", "pytest", "PyQt5", "PyQt6", "PySide2", "PySide6", "scipy"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="AImCoach",
    icon="icono.ico",
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="AImCoach", upx=False)
