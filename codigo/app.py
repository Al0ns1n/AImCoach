"""AImCoach: aplicación de escritorio (ventana propia, sin navegador).

Ejecutar en desarrollo:  python app.py
Crear el .exe portable:  CREAR_EXE.bat
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import string
import sys
import threading
import traceback
import warnings
from datetime import datetime
from pathlib import Path

warnings.filterwarnings("ignore")

APP_NAME = "AImCoach"
VERSION = "1.5.0"
FROZEN = getattr(sys, "frozen", False)
RES_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))   # recursos (ui, assets)
APP_DIR = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent  # junto al .exe


def data_dir() -> Path:
    """Portable: guarda todo junto al .exe. Si no se puede escribir ahí, en AppData."""
    d = APP_DIR / "Datos"
    try:
        d.mkdir(exist_ok=True)
        probe = d / ".w"
        probe.write_text("ok"); probe.unlink()
        return d
    except OSError:
        d = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "AImCoach"
        d.mkdir(parents=True, exist_ok=True)
        return d


DATA = data_dir()
ANALYSES = DATA / "Analisis"
ANALYSES.mkdir(exist_ok=True)
SETTINGS = DATA / "ajustes.json"


def file_url(p: Path | str) -> str:
    return Path(p).resolve().as_uri()


def load_settings() -> dict:
    try:
        return json.loads(SETTINGS.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_settings(**kw):
    s = load_settings(); s.update(kw)
    SETTINGS.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------- búsqueda de demos en el PC ----------
def steam_libraries() -> list[Path]:
    roots = []
    for base in [os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), "C:\\Program Files (x86)", "C:\\Program Files"]:
        if base:
            roots.append(Path(base) / "Steam")
    try:
        import winreg
        for hive, key in [(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
                          (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam")]:
            try:
                with winreg.OpenKey(hive, key) as k:
                    for name in ("SteamPath", "InstallPath"):
                        try:
                            roots.append(Path(winreg.QueryValueEx(k, name)[0]))
                        except OSError:
                            pass
            except OSError:
                pass
    except ImportError:
        pass
    libs = []
    for r in roots:
        vdf = r / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            try:
                for m in re.finditer(r'"path"\s+"([^"]+)"', vdf.read_text(encoding="utf-8", errors="ignore")):
                    libs.append(Path(m.group(1).replace("\\\\", "\\")))
            except OSError:
                pass
        libs.append(r)
    for letter in string.ascii_uppercase[2:8]:   # bibliotecas típicas en otros discos
        for sub in ("SteamLibrary", "Steam", "Games\\Steam", "Juegos\\Steam"):
            libs.append(Path(f"{letter}:\\{sub}"))
    out, seen = [], set()
    for l in libs:
        k = str(l).lower()
        if k not in seen:
            seen.add(k); out.append(l)
    return out


def find_demos(limit: int = 40) -> list[dict]:
    pats = []
    for lib in steam_libraries():
        csgo = lib / "steamapps" / "common" / "Counter-Strike Global Offensive" / "game" / "csgo"
        if csgo.exists():
            pats += [str(csgo / "replays" / "*.dem"), str(csgo / "*.dem")]
    home = Path.home()
    for d in [home / "Downloads", home / "Descargas", home / "Desktop", home / "Escritorio", home / "Documents"]:
        pats += [str(d / "*.dem"), str(d / "*.dem.zst"), str(d / "*.dem.gz"), str(d / "*.dem.bz2"), str(d / "*_dem.zst")]
    files = set()
    for p in pats:
        try:
            files.update(glob.glob(p))
        except Exception:
            pass
    items = []
    for f in files:
        try:
            st = os.stat(f)
        except OSError:
            continue
        grabada = os.path.basename(os.path.dirname(f)).lower() == "csgo"
        items.append(dict(path=f, name=os.path.basename(f), size=st.st_size, mtime=st.st_mtime, rec=grabada, demo=True,
                          date=datetime.fromtimestamp(st.st_mtime).strftime("%d/%m %H:%M"),
                          source="Grabada con record" if grabada else "CS2" if "Counter-Strike" in f else "FACEIT / descarga" if re.search(r"\.(zst|gz|bz2)$", f) else os.path.basename(os.path.dirname(f))))
    items.sort(key=lambda x: -x["mtime"])
    items = items[:limit]
    _poner_mapa(items)
    return items


def _poner_mapa(items):
    """Añade el mapa (y si parece entreno) leyendo solo la cabecera de cada .dem."""
    from aimcoach.demo_loader import mapa_de
    from aimcoach.entreno import AIM_MAPS
    for it in items:
        m = mapa_de(it["path"])
        it["map"] = m.split("/")[-1] if m else None
        it["train"] = bool(m and (AIM_MAPS.search(m) or m.startswith("workshop")))


def _report_file(folder) -> Path:
    try:
        meta = json.loads((Path(folder) / "meta.json").read_text(encoding="utf-8"))
        return Path(folder) / meta.get("report", "informe_aim.html")
    except Exception:
        return Path(folder) / "informe_aim.html"


def history() -> list[dict]:
    out = []
    for meta in ANALYSES.glob("*/meta.json"):
        try:
            m = json.loads(meta.read_text(encoding="utf-8"))
            m["dir"] = str(meta.parent)
            m["has_report"] = (meta.parent / m.get("report", "informe_aim.html")).exists()
            m.setdefault("mode", "partida")
            out.append(m)
        except Exception:
            pass
    out.sort(key=lambda m: m.get("date", ""), reverse=True)
    return out


def _dlg(kind: str):
    import webview
    fd = getattr(webview, "FileDialog", None)
    return getattr(fd, kind) if fd is not None else getattr(webview, f"{kind}_DIALOG")


# ---------- API expuesta a la interfaz ----------
class Api:
    def __init__(self):
        self._window = None
        self._lock = threading.Lock()
        self._job = dict(busy=False, kind=None, progress=0.0, msg="", error=None, result=None)

    # interno
    def _set(self, **kw):
        with self._lock:
            self._job.update(kw)

    def _progress(self, f, msg):
        self._set(progress=round(float(f), 3), msg=msg)

    def _run(self, kind, fn):
        if self._job["busy"]:
            return False
        self._set(busy=True, kind=kind, progress=0.0, msg="Empezando…", error=None, result=None)

        def work():
            try:
                res = fn()
                self._set(busy=False, progress=1.0, result=res)
            except Exception as e:
                traceback.print_exc()
                self._set(busy=False, error=str(e) or e.__class__.__name__)
        threading.Thread(target=work, daemon=True).start()
        return True

    # llamadas desde JS
    def init(self):
        s = load_settings()
        return dict(version=VERSION, history=history(), last_player=s.get("last_player"),
                    last_steamid=s.get("last_steamid"), last_mode=s.get("last_mode", "partida"), data_dir=str(DATA))

    def set_mode(self, mode):
        if mode in ("partida", "entreno"):
            save_settings(last_mode=mode)
        return True

    def status(self):
        with self._lock:
            return dict(self._job)

    def recent_demos(self):
        return find_demos()

    def pick_demos(self):
        types = ("Demos de CS2 (*.dem;*.zst;*.gz;*.bz2)", "Todos los archivos (*.*)")
        r = self._window.create_file_dialog(_dlg("OPEN"), allow_multiple=True, file_types=types)
        return self._describe(list(r or []))

    def pick_video(self):
        types = ("Vídeo (*.mp4;*.mkv;*.mov;*.avi;*.webm)", "Todos los archivos (*.*)")
        r = self._window.create_file_dialog(_dlg("OPEN"), allow_multiple=False, file_types=types)
        return r[0] if r else None

    def _describe(self, paths):
        from aimcoach.pipeline import is_demo
        out = []
        for p in paths:
            if os.path.isfile(p):
                out.append(dict(path=p, name=os.path.basename(p), size=os.path.getsize(p), demo=is_demo(p)))
        _poner_mapa([o for o in out if o["demo"]])
        return out

    def scan_players(self, paths):
        from aimcoach.pipeline import list_players

        def job():
            players, maps = list_players(paths, self._progress)
            return dict(players=players, maps=maps)
        return self._run("scan", job)

    def start_analysis(self, paths, steamid, player_name, video=None, sync_time=None):
        from aimcoach.pipeline import run, safe_name
        save_settings(last_player=player_name, last_steamid=str(steamid))
        sid = int(steamid)

        def job():
            stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
            out = ANALYSES / f"{stamp}_{safe_name(player_name)}"
            k = 2
            while out.exists():
                out = ANALYSES / f"{stamp}_{safe_name(player_name)}_{k}"; k += 1
            sync = [f"1@{sync_time}"] if (video and sync_time) else None
            meta = run(paths, sid, str(out), video if sync else None, sync, 15, self._progress,
                       map_cache=str(DATA / "mapas"))
            return dict(dir=meta["dir"], report=meta["report_path"])
        return self._run("analysis", job)

    def start_training(self, paths, steamid, player_name):
        from aimcoach.pipeline import run_training, safe_name
        save_settings(last_player=player_name, last_steamid=str(steamid))
        sid = int(steamid)

        def job():
            stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
            out = ANALYSES / f"{stamp}_entreno_{safe_name(player_name)}"
            k = 2
            while out.exists():
                out = ANALYSES / f"{stamp}_entreno_{safe_name(player_name)}_{k}"; k += 1
            meta = run_training(paths, sid, str(out), str(DATA), self._progress)
            return dict(dir=meta["dir"], report=meta["report_path"])
        return self._run("analysis", job)

    def open_report(self, folder):
        rep = _report_file(folder)
        if rep.exists():
            self._window.load_url(file_url(rep))
            return True
        return False

    def open_progress(self):
        from aimcoach import progreso
        st = load_settings()
        data = progreso.build(str(ANALYSES), str(DATA), st.get("last_steamid"), st.get("last_player"))
        out = progreso.render(data, str(DATA / "progreso.html"))
        self._window.load_url(file_url(out))
        return True

    def home(self):
        self._window.load_url(file_url(RES_DIR / "ui" / "app.html"))

    def open_folder(self, folder):
        try:
            if sys.platform == "win32":
                os.startfile(folder)  # noqa
            else:
                import subprocess
                subprocess.Popen(["xdg-open" if sys.platform != "darwin" else "open", folder])
            return True
        except Exception:
            return False

    def export_report(self, folder):
        src = _report_file(folder)
        meta = json.loads((Path(folder) / "meta.json").read_text(encoding="utf-8"))
        tipo = "entreno" if meta.get("mode") == "entreno" else "aim"
        name = f"Informe {tipo} {meta.get('player', '')} {' '.join(meta.get('maps', []))}.html".strip()
        r = self._window.create_file_dialog(_dlg("SAVE"), save_filename=name,
                                            file_types=("Página HTML (*.html)",))
        if not r:
            return False
        dst = r if isinstance(r, str) else r[0]
        shutil.copyfile(src, dst)
        return True

    def delete_analysis(self, folder):
        f = Path(folder).resolve()
        if ANALYSES.resolve() in f.parents:
            shutil.rmtree(f, ignore_errors=True)
            return True
        return False


def _setup_drop(window, api: Api):
    """Arrastrar y soltar archivos sobre la ventana (pywebview 5+, Windows)."""
    try:
        from webview.dom import DOMEventHandler
    except Exception:
        return

    def on_drop(e):
        files = (e.get("dataTransfer") or {}).get("files") or []
        paths = [f.get("pywebviewFullPath") for f in files if f.get("pywebviewFullPath")]
        if paths:
            window.evaluate_js(f"window.onDroppedFiles && window.onDroppedFiles({json.dumps(api._describe(paths))})")

    def on_loaded():
        try:
            if not window.get_current_url() or "app.html" not in window.get_current_url():
                return
            window.dom.document.events.dragover += DOMEventHandler(lambda e: None, True, True)
            window.dom.document.events.drop += DOMEventHandler(on_drop, True, True)
        except Exception:
            pass
    window.events.loaded += on_loaded


def _limpiar():
    try:
        from aimcoach.demo_loader import limpiar_temporales
        limpiar_temporales(7)
    except Exception:
        pass


def desbloquear(carpeta: Path) -> int:
    """Windows marca como «descargado de internet» todo lo que sale de un zip bajado de la web,
    y .NET se niega a cargar DLL con esa marca (la ventana no abriría). Se la quitamos: es lo mismo
    que el botón «Desbloquear» de las propiedades del archivo."""
    if os.name != "nt" or not carpeta.is_dir():
        return 0
    n = 0
    for raiz, _, archivos in os.walk(carpeta):
        for a in archivos:
            if a.lower().endswith((".dll", ".exe", ".pyd", ".config")):
                try:
                    os.remove(os.path.join(raiz, a) + ":Zone.Identifier")
                    n += 1
                except OSError:
                    pass
    return n


def cargar_dotnet():
    """Carga .NET Framework para la ventana antes que pywebview, para dar un error claro si falla."""
    os.environ.pop("PYTHONNET_RUNTIME", None)
    import pythonnet
    pythonnet.load("netfx")


def aviso_windows(titulo: str, texto: str):
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, texto, titulo, 0x10)
    else:
        print(f"{titulo}: {texto}", file=sys.stderr)


def main():
    if os.name == "nt":
        desbloquear(APP_DIR)
        try:
            cargar_dotnet()
        except Exception as e:
            _guardar_error(e)
            aviso_windows(f"{APP_NAME} no puede abrir su ventana",
                          "Windows no deja cargar una pieza del programa (.NET Framework).\n\n"
                          "Cómo arreglarlo:\n"
                          "1. Cierra este aviso.\n"
                          "2. Clic derecho en el zip que descargaste → Propiedades → marca «Desbloquear» → Aceptar.\n"
                          "3. Borra la carpeta de AImCoach y vuelve a descomprimir el zip.\n\n"
                          "Si sigue sin abrir, instala «.NET Framework 4.8» de Microsoft.\n\n"
                          f"Detalle técnico guardado en: {DATA / 'error.log'}")
            return
    try:
        _ventana()
    except Exception as e:
        _guardar_error(e)
        aviso_windows(f"{APP_NAME} no puede abrir su ventana",
                      "No se ha podido crear la ventana del programa.\n\n"
                      "Si es la primera vez, instala «Microsoft Edge WebView2 Runtime» (gratis, de Microsoft) "
                      "y vuelve a abrirlo.\n\n"
                      f"Detalle técnico guardado en: {DATA / 'error.log'}")


def _guardar_error(e: Exception):
    try:
        with open(DATA / "error.log", "a", encoding="utf-8") as f:
            f.write(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] {APP_NAME} {VERSION}\n")
            f.write("".join(traceback.format_exception(type(e), e, e.__traceback__)))
    except OSError:
        pass


def _ventana():
    import webview
    api = Api()
    window = webview.create_window(
        APP_NAME, file_url(RES_DIR / "ui" / "app.html"), js_api=api,
        width=1320, height=860, min_size=(1000, 680), background_color="#121212", text_select=True)
    api._window = window
    _setup_drop(window, api)
    threading.Thread(target=_limpiar, daemon=True).start()
    icon = RES_DIR / "icono.ico"
    webview.start(private_mode=False, storage_path=str(DATA / ".webview"),
                  icon=str(icon) if icon.exists() else None)


def selftest(args):
    """Comprobación sin ventana: AImCoach.exe --selftest partida.dem [nombre]"""
    from aimcoach.pipeline import list_players, run
    demos = [a for a in args if os.path.isfile(a)]
    players, maps = list_players(demos)
    name = next((a for a in args if not os.path.isfile(a)), None)
    pl = next((x for x in players if name and x["name"].lower() == name.lower()), players[0])
    out = ANALYSES / f"selftest_{datetime.now():%H%M%S}"
    if "--entreno" in sys.argv:
        from aimcoach.pipeline import run_training
        meta = run_training(demos, int(pl["steamid"]), str(out), str(DATA),
                            progress=lambda f, m: print(f"{f * 100:5.1f}% {m}", flush=True))
        print("OK", meta["report_path"], [t["title"] for t in meta["top"]], flush=True)
        return
    meta = run(demos, int(pl["steamid"]), str(out), progress=lambda f, m: print(f"{f * 100:5.1f}% {m}", flush=True),
               map_cache=str(DATA / "mapas"))
    print("OK", meta["report_path"], [i.title for i in meta["issues"]], flush=True)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest([a for a in sys.argv[1:] if a not in ("--selftest", "--entreno")])
    else:
        main()
