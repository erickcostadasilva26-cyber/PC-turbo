# -*- coding: utf-8 -*-
"""Monitor de CPU/RAM e catálogo da limpeza detalhada."""
from .core import *  # noqa: F401,F403
from .system import *  # noqa: F401,F403
from .tasks import *  # noqa: F401,F403
from .diagnostics import *  # noqa: F401,F403
from .inventory import *  # noqa: F401,F403
from .theme import *  # noqa: F401,F403
from .widgets import *  # noqa: F401,F403

class SysMonitor:
    """Amostra uso de CPU (GetSystemTimes) e RAM (GlobalMemoryStatusEx)."""
    def __init__(self):
        self.cpu = None; self.ram = None; self.running = False
    def _ram_load(self):
        if not IS_WIN: return None
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtended", ctypes.c_ulonglong)]
            st = MEMORYSTATUSEX(); st.dwLength = ctypes.sizeof(st)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
                return float(st.dwMemoryLoad)
        except Exception: pass
        return None
    def _cpu_sample(self):
        if not IS_WIN: return None
        try:
            class FILETIME(ctypes.Structure):
                _fields_ = [("dwLow", ctypes.c_ulong), ("dwHigh", ctypes.c_ulong)]
            def val():
                i, k, u = FILETIME(), FILETIME(), FILETIME()
                ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
                idle = (i.dwHigh << 32) | i.dwLow
                ker = (k.dwHigh << 32) | k.dwLow
                usr = (u.dwHigh << 32) | u.dwLow
                return idle, ker + usr
            i1, t1 = val(); time.sleep(1.0); i2, t2 = val()
            dt = t2 - t1; di = i2 - i1
            if dt <= 0: return None
            return max(0.0, min(100.0, 100.0 * (1.0 - di / dt)))
        except Exception: return None
    def start(self, on_tick):
        if self.running: return
        self.running = True
        def loop():
            while self.running:
                cpu = self._cpu_sample()
                ram = self._ram_load()
                if cpu is not None: self.cpu = cpu
                if ram is not None: self.ram = ram
                try: on_tick(self.cpu, self.ram)
                except Exception: pass
                time.sleep(2.0)
        threading.Thread(target=loop, daemon=True).start()
    def stop(self): self.running = False

# --------------------------------------------------------------------------
# Catálogo da limpeza detalhada
# --------------------------------------------------------------------------
def builtin_cleanup_catalog():
    """Catálogo limitado a caches e temporários recriáveis."""
    home = os.path.expanduser("~")
    windir = os.getenv("WINDIR", r"C:\Windows")
    items = [
        ("Temporários do usuário", os.getenv("TEMP") or os.path.join(home, "AppData", "Local", "Temp")),
        ("Temporários do Windows", os.path.join(windir, "Temp")),
        ("Relatórios de erro", os.path.join(windir, "LiveKernelReports")),
        ("Cache de shaders", os.path.join(home, "AppData", "Local", "D3DSCache")),
    ]
    result = []
    for label, path in items:
        # A validação de pastas escolhidas pelo usuário bloqueia AppData/Windows.
        # Aqui só entram caminhos fixos, conhecidos e recriáveis do próprio catálogo.
        ok = bool(path and os.path.isabs(path) and os.path.isdir(path) and not os.path.islink(path) and _norm(path) != _norm(DATA_DIR))
        result.append({"label": label, "path": path, "safe": ok, "stats": folder_stats(path) if ok else {"files": 0, "bytes": 0}})
    return result


def cleanup_entries(path, cap=400, max_files=20000, max_seconds=1.0):
    """Itens de primeiro nível de uma pasta de limpeza: [(nome, bytes, é_pasta)], maiores primeiro. Só lê.
    O tamanho de cada subpasta é somado com um limite de arquivos e de tempo, para abrir a lista nunca travar."""
    out = []
    try: scan = list(os.scandir(path))[:cap]
    except OSError: return []
    for e in scan:
        try:
            if e.is_dir(follow_symlinks=False):
                sz = n = 0; t0 = time.time(); stop = False
                for r, _d, fs in os.walk(e.path):
                    for fn in fs:
                        n += 1
                        if n > max_files or time.time() - t0 > max_seconds: stop = True; break
                        try: sz += os.path.getsize(os.path.join(r, fn))
                        except OSError: pass
                    if stop: break
                out.append((e.name, sz, True))
            else:
                out.append((e.name, e.stat(follow_symlinks=False).st_size, False))
        except OSError: pass
    return sorted(out, key=lambda x: x[1], reverse=True)


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
