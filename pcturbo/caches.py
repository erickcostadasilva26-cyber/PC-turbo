# -*- coding: utf-8 -*-
"""Cache de navegadores e programas: procurar, limpar e guardar o recibo.
Só entram pastas de cache que o programa refaz sozinho. Cookies, senhas, histórico, abas e downloads ficam de fora."""
from .core import *  # noqa: F401,F403
from .system import *  # noqa: F401,F403
from .maintenance import *  # noqa: F401,F403
import glob, stat

# Pastas de cache do Chromium. Valem para os navegadores e para os programas feitos com ele (Discord, Slack, VS Code...).
# "Service Worker" fica de fora de propósito: guarda dados de sites que funcionam sem internet.
CHROMIUM_CACHE = ("Cache", "Code Cache", "GPUCache", "DawnCache", "DawnGraphiteCache", "DawnWebGPUCache", "ShaderCache", "GrShaderCache", "GraphiteDawnCache")
CHROMIUM_PROFILES = ("", "Default/", "Profile */", "Guest Profile/", "WV2Profile_*/")
FIREFOX_CACHE = ("cache2", "startupCache")
VSCODE_EXTRA = ("CachedData", "CachedExtensionVSIXs")

def _chromium(root, *extra): return [f"{root}/{p}{c}" for p in CHROMIUM_PROFILES for c in CHROMIUM_CACHE] + [f"{root}/{x}" for x in extra]
def _firefox(root): return [f"{root}/Profiles/*/{c}" for c in FIREFOX_CACHE]

# (nome, tipo, processos que indicam programa aberto, base: "local" = AppData\Local, "roaming" = AppData\Roaming, pastas)
CACHE_APPS = [
    ("Google Chrome", "Navegador", ("chrome",), "local", _chromium("Google/Chrome/User Data")),
    ("Microsoft Edge", "Navegador", ("msedge",), "local", _chromium("Microsoft/Edge/User Data")),
    ("Mozilla Firefox", "Navegador", ("firefox",), "local", _firefox("Mozilla/Firefox")),
    ("Brave", "Navegador", ("brave",), "local", _chromium("BraveSoftware/Brave-Browser/User Data")),
    ("Opera", "Navegador", ("opera",), "local", _chromium("Opera Software/Opera Stable")),
    ("Opera GX", "Navegador", ("opera",), "local", _chromium("Opera Software/Opera GX Stable")),
    ("Vivaldi", "Navegador", ("vivaldi",), "local", _chromium("Vivaldi/User Data")),
    ("Zen Browser", "Navegador", ("zen",), "local", _firefox("zen")),
    ("Discord", "Programa", ("discord",), "roaming", _chromium("discord")),
    ("Spotify", "Programa", ("spotify",), "local", _chromium("Spotify/Browser") + ["Spotify/Data"]),   # "Storage" guarda as músicas baixadas: fora
    ("Microsoft Teams", "Programa", ("ms-teams", "teams"), "local", _chromium("Packages/MSTeams_8wekyb3d8bbwe/LocalCache/Microsoft/MSTeams/EBWebView")),
    ("Microsoft Teams (clássico)", "Programa", ("teams",), "roaming", _chromium("Microsoft/Teams")),
    ("Slack", "Programa", ("slack",), "roaming", _chromium("Slack")),
    ("Steam", "Programa", ("steam", "steamwebhelper"), "local", _chromium("Steam/htmlcache")),
    ("Epic Games Launcher", "Programa", ("epicgameslauncher", "epicwebhelper"), "local", _chromium("EpicGamesLauncher/Saved/webcache*")),
    ("Microsoft Visual Studio Code", "Programa", ("code",), "roaming", _chromium("Code", *VSCODE_EXTRA)),
    ("Cursor", "Programa", ("cursor",), "roaming", _chromium("Cursor", *VSCODE_EXTRA)),
    ("Claude", "Programa", ("claude",), "roaming", _chromium("Claude")),
    ("Notion", "Programa", ("notion",), "roaming", _chromium("Notion") + _chromium("Notion/Partitions/notion")),
    ("GitHub Desktop", "Programa", ("githubdesktop",), "roaming", _chromium("GitHub Desktop")),
]
RECEIPT_DIR = os.path.join(DATA_DIR, "recibos")
RECEIPTS_KEPT = 10

def cache_bases():
    """Pastas AppData de quem está usando o PC (com a senha de outro administrador, APPDATA seria a dele)."""
    home = os.getenv("USERPROFILE") or os.path.expanduser("~")
    roaming = os.path.join(home, "AppData", "Roaming")
    return {"local": os.getenv("LOCALAPPDATA") or os.path.join(home, "AppData", "Local"),
            "roaming": roaming if REDIRECT_SID else (os.getenv("APPDATA") or roaming)}

def _is_link(path):
    """Link simbólico ou junção. O PC Turbo roda como administrador: seguir um deles apagaria arquivos de outro lugar."""
    try: st = os.lstat(path)
    except OSError: return True
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & 0x400)   # FILE_ATTRIBUTE_REPARSE_POINT

def _plain_path(base, path):
    """True se `path` está dentro de `base` e nenhuma pasta no caminho é link."""
    base, path = os.path.normpath(base), os.path.normpath(path)
    if _norm(base) == _norm(path) or not _within(path, base): return False
    while _norm(path) != _norm(base):
        if _is_link(path): return False
        path = os.path.dirname(path)
    return True

def _files_under(folder):
    """[(tamanho, caminho)] de todos os arquivos, sem entrar em links."""
    out, stack = [], [folder]
    while stack:
        try: entries = list(os.scandir(stack.pop()))
        except OSError: continue
        for e in entries:
            try:
                if _is_link(e.path): continue
                if e.is_dir(follow_symlinks=False): stack.append(e.path)
                else: out.append((e.stat(follow_symlinks=False).st_size, e.path))
            except OSError: pass
    return out

def running_programs():
    """{processo em minúsculas: [pids]}, ou None se o Windows não deixou ler."""
    rows = read_processes()
    if rows is None: return None
    out = {}
    for r in rows: out.setdefault(str(r["name"]).lower(), []).append(r["id"])
    return out

def scan_app_caches(running=None, bases=None):
    """Só lê. Programas com cache no PC, do maior para o menor:
    [{name, kind, exes, base, folders, files [(tamanho, caminho)], bytes, pids}]. `pids` vazio = programa fechado."""
    bases = bases or cache_bases(); running = running or {}; found = []
    for name, kind, exes, where, patterns in CACHE_APPS:
        app = _cache_app(name, kind, exes, bases[where], patterns, running)
        if app: found.append(app)
    return sorted(found, key=lambda a: -a["bytes"])

def _cache_app(name, kind, exes, base, patterns, running):
    if not base or not os.path.isabs(base) or not os.path.isdir(base): return None
    folders = sorted({os.path.normpath(os.path.join(base, hit)) for pat in patterns for hit in glob.glob(pat, root_dir=base)})
    folders = [f for f in folders if os.path.isdir(f) and _plain_path(base, f)]
    files = sorted((x for f in folders for x in _files_under(f)), reverse=True)
    return {"name": name, "kind": kind, "exes": exes, "base": base, "folders": folders, "files": files,
            "bytes": sum(s for s, _ in files), "pids": [p for x in exes for p in running.get(x, ())]} if files else None

SHADER_CACHE = [
    ("local", ("D3DSCache", "NVIDIA/DXCache", "NVIDIA/GLCache", "AMD/DxCache", "AMD/DxcCache", "AMD/VkCache", "AMD/GLCache", "Intel/ShaderCache")),
    ("locallow", ("NVIDIA/PerDriverVersion/DXCache", "Intel/ShaderCache")),
]

def clean_shader_cache(log, bases=None):
    """Apaga o cache de sombreadores de qualquer marca, com as mesmas proteções do cache de programas. Devolve o recibo."""
    bases = bases or dict(cache_bases(), locallow=os.path.join(os.getenv("USERPROFILE") or os.path.expanduser("~"), "AppData", "LocalLow"))
    apps = [_cache_app("Sombreadores da placa de vídeo", "Placa de vídeo", (), bases[where], pats, {}) for where, pats in SHADER_CACHE]
    return clean_app_caches([a for a in apps if a], {}, log)

def clean_app_caches(apps, running, log):
    """Apaga só os arquivos que a prévia mostrou. Programa aberto é pulado: apagar o cache dele no meio do uso pode corrompê-lo.
    Devolve o recibo: {at, bytes, apps: [{name, open, bytes, removed, failed}]}; removed e failed são [(tamanho, caminho)]."""
    receipt = {"at": datetime.now().strftime("%d/%m/%Y %H:%M"), "bytes": 0, "apps": []}
    for app in apps:
        row = {"name": app["name"], "open": any(running.get(x) for x in app["exes"]), "bytes": 0, "removed": [], "failed": []}
        receipt["apps"].append(row)
        if row["open"]: log(f"pulado      cache de {app['name']}: o programa está aberto"); continue
        if SIM: log(f"[simulação] nada foi apagado no cache de {app['name']}"); continue
        safe = {}   # pasta -> ainda sem link no caminho (pode ter mudado desde a prévia)
        for size, path in app["files"]:
            folder = os.path.dirname(path)
            if folder not in safe: safe[folder] = any(_within(folder, f) for f in app["folders"]) and _plain_path(app["base"], folder)
            try:
                if not safe[folder]: raise PermissionError(path)
                os.remove(path); row["removed"].append((size, path)); row["bytes"] += size
            except FileNotFoundError: pass   # o próprio programa já tinha apagado
            except OSError: row["failed"].append((size, path))
        for folder in sorted((d for d, ok in safe.items() if ok), key=len, reverse=True):
            if folder in app["folders"]: continue
            try: os.rmdir(folder)   # só sai se ficou vazia
            except OSError: pass
        receipt["bytes"] += row["bytes"]
        log(f"limpo       cache de {app['name']} — {len(row['removed'])} arquivos, {human(row['bytes'])}; {len(row['failed'])} em uso")
    if receipt["bytes"]: record_freed(receipt["bytes"])
    return receipt

def _count(n, one, many): return f"{n} {one if n == 1 else many}"

def receipt_summary(receipt):
    done = [a for a in receipt["apps"] if a["removed"]]; failed = sum(len(a["failed"]) for a in receipt["apps"])
    skipped = [a["name"] for a in receipt["apps"] if a["open"]]
    text = f"{human(receipt['bytes'])} liberados em {_count(len(done), 'programa', 'programas')}."
    if failed: text += f" {_count(failed, 'arquivo não saiu', 'arquivos não saíram')} (em uso ou protegido)."
    if skipped: text += f" Pulado por estar aberto: {', '.join(skipped)}."
    return text

def receipt_text(receipt):
    lines = [f"Recibo da limpeza de cache, {receipt['at']}", receipt_summary(receipt), "Arquivos apagados não voltam; cada programa refaz o próprio cache."]
    for a in receipt["apps"]:
        lines += ["", a["name"]]
        if a["open"]: lines.append("  pulado: o programa estava aberto"); continue
        lines.append(f"  {_count(len(a['removed']), 'arquivo apagado', 'arquivos apagados')}, {human(a['bytes'])}; {len(a['failed'])} não saíram")
        lines += [f"  não saiu  {human(s):>10}  {p}" for s, p in a["failed"]] + [f"  apagado   {human(s):>10}  {p}" for s, p in a["removed"]]
    return "\n".join(lines) + "\n"

def list_receipts(folder=None):
    """Recibos guardados, do mais novo para o mais velho (o nome começa pela data)."""
    folder = folder or RECEIPT_DIR
    try: return [os.path.join(folder, n) for n in sorted(os.listdir(folder), reverse=True) if re.fullmatch(r"limpeza_[\d_-]+\.txt", n)]
    except OSError: return []

def save_receipt(receipt, folder=None):
    folder = folder or RECEIPT_DIR
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"limpeza_{datetime.now():%Y-%m-%d_%H%M%S}.txt")
    with open(path, "w", encoding="utf-8") as f: f.write(receipt_text(receipt))
    for old in list_receipts(folder)[RECEIPTS_KEPT:]:
        try: os.remove(old)
        except OSError: pass
    return path

__all__ = [n for n in list(globals()) if not n.startswith("__")]
