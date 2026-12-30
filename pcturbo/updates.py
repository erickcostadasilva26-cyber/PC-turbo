# -*- coding: utf-8 -*-
"""Programas (instalar e desinstalar pelo winget), instalação do PC Turbo no PC e atualização automática dele."""
from .core import *  # noqa: F401,F403
from .system import *  # noqa: F401,F403
from .tasks import *  # noqa: F401,F403
from .diagnostics import *  # noqa: F401,F403
from .inventory import *  # noqa: F401,F403
from .maintenance import *  # noqa: F401,F403
from .update_key import UPDATE_KEY
import urllib.request

# --------------------------------------------------------------------------
# winget: buscar, listar, instalar, desinstalar
# --------------------------------------------------------------------------
def parse_winget_table(text):
    """Tabelas do winget em qualquer idioma: devolve linhas como listas de colunas, pelas posições do cabeçalho."""
    lines = [ln.split("\r")[-1] for ln in str(text or "").replace("\r\n", "\n").split("\n")]
    rows = []
    for i, line in enumerate(lines):
        if i == 0 or not re.fullmatch(r"-{20,}", line.strip()): continue
        starts = [m.start() for m in re.finditer(r"\S+", lines[i - 1])]
        if len(starts) < 3: continue
        for row in lines[i + 1:]:
            if not row.strip() or re.fullmatch(r"-{20,}", row.strip()): break
            rows.append([row[a:b].strip() for a, b in zip(starts, starts[1:] + [len(row) + 1])])
    return rows

# Ícone de cada programa: o winget não diz onde o programa está; o registro de desinstalação diz (DisplayIcon).
UNINSTALL_ICONS_PS = r"""
$keys = 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*','HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*','HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*'
@(Get-ItemProperty $keys -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -and $_.DisplayIcon } |
  ForEach-Object { [pscustomobject]@{ name=[string]$_.DisplayName; icon=[string]$_.DisplayIcon } }) | ConvertTo-Json -Compress
"""

def match_uninstall_entry(name, entries):
    """Acha o programa no registro pelo nome: igual primeiro; senão o nome mais longo que começa igual ("Antigravity 2.34.0" acha "Antigravity")."""
    n = norm_text(name); best = None
    for e in entries:
        d = norm_text(e.get("name"))
        if not d: continue
        if d == n: return e
        if min(len(d), len(n)) >= 5 and (n.startswith(d) or d.startswith(n)) and (best is None or len(d) > len(norm_text(best["name"]))): best = e
    return best

# Apps da Microsoft Store: o ícone fica no pacote, não num .exe. O próprio Windows diz o nome traduzido e o
# arquivo do logo (PackageManager, só leitura); reduzimos para 32 px no mesmo cache dos outros ícones.
APPX_ICONS_PS = r"""
Add-Type -AssemblyName System.Drawing
$dir=[Environment]::GetEnvironmentVariable('PC_TURBO_ICON_DIR'); New-Item -ItemType Directory -Force -Path $dir | Out-Null
$null=[Windows.Management.Deployment.PackageManager,Windows.Management.Deployment,ContentType=WindowsRuntime]
$pm=New-Object Windows.Management.Deployment.PackageManager
@(foreach($p in $pm.FindPackagesForUser('')){ try {
  if($p.IsFramework -or $p.IsResourcePackage){ continue }
  $logo=$p.Logo.LocalPath; if(-not $logo -or -not (Test-Path -LiteralPath $logo)){ continue }
  $t=Join-Path $dir ('appx_'+$p.Id.FullName+'.png')
  if(-not (Test-Path -LiteralPath $t)){
    $src=[System.Drawing.Image]::FromFile($logo); $b=New-Object System.Drawing.Bitmap 32,32
    $g=[System.Drawing.Graphics]::FromImage($b); $g.InterpolationMode='HighQualityBicubic'; $g.DrawImage($src,0,0,32,32)
    $g.Dispose(); $src.Dispose(); $b.Save($t,[System.Drawing.Imaging.ImageFormat]::Png); $b.Dispose()
  }
  [pscustomobject]@{ name=[string]$p.DisplayName; full=[string]$p.Id.FullName; png=$t }
} catch {} }) | ConvertTo-Json -Compress
"""

def match_appx_entry(item, rows):
    """App da Store do winget: pelo nome completo do pacote (ID MSIX\\...) ou, para IDs da Store (9N...), pelo nome."""
    pid = str(item.get("id") or "")
    if pid.upper().startswith("MSIX\\"):
        full = pid[5:].lower()
        for r in rows:
            if str(r.get("full") or "").lower() == full: return r
    return match_uninstall_entry(item.get("name"), rows)

def _cached_png(path):
    """Só aceita PNG que esteja de fato no nosso cache (o caminho vem da saída do PowerShell)."""
    try:
        p = os.path.realpath(str(path or "")); root = os.path.realpath(STARTUP_ICON_CACHE)
        return p if os.path.commonpath([p, root]) == root and os.path.isfile(p) and os.path.getsize(p) > 64 else ""
    except (OSError, ValueError):
        return ""

def resolve_program_icons(items):
    """{id do winget: PNG do ícone}. Programas sem ícone achado ficam de fora (a tela mostra a inicial no lugar)."""
    ok, rows = _ps_json_list(UNINSTALL_ICONS_PS, timeout=60)
    out, rest = {}, []
    for it in items:
        e = match_uninstall_entry(it.get("name"), rows) if ok else None
        path = icon_png_for_file(display_icon_path(e.get("icon"))) if e else ""
        if path: out[it["id"]] = path
        else: rest.append(it)
    if rest:
        ok2, apps = _ps_json_list(APPX_ICONS_PS, timeout=90, env={**os.environ, "PC_TURBO_ICON_DIR": STARTUP_ICON_CACHE})
        for it in rest if ok2 else []:
            e = match_appx_entry(it, apps)
            path = _cached_png(e.get("png")) if e else ""
            if path: out[it["id"]] = path
    return out

# IDs do winget: de pacotes (Git.Git), da Store (9NBLGGH4NNS1) e de programas fora do winget (ARP\Machine\X64\{GUID}, MSIX\...).
WINGET_ANY_ID_RE = re.compile(r"[A-Za-z0-9{][A-Za-z0-9._+\-\\{}~ ]{0,200}")

def _clean_id(pid):
    pid = str(pid or "").strip()
    if not WINGET_ANY_ID_RE.fullmatch(pid) or pid.endswith("…"): raise ValueError(f"ID inválido: {pid!r}")
    return pid

def winget_search(query, limit=25):
    q = str(query or "").strip()[:80]
    if not q: return {"ok": True, "items": []}
    code, out = run(["winget", "search", q, "--accept-source-agreements", "--disable-interactivity"], timeout=120, encoding="utf-8")
    if code == -1 and "não encontrado" in (out or ""): return {"ok": False, "items": [], "error": "O winget não está instalado neste Windows."}
    items = []
    for cols in parse_winget_table(out):
        name, pid, ver = cols[0], cols[1], cols[2] if len(cols) > 2 else ""
        source = cols[-1] if len(cols) >= 4 else ""
        try: _clean_id(pid)
        except ValueError: continue
        items.append({"name": name, "id": pid, "version": ver, "source": source})
    return {"ok": True, "items": items[:limit]}

def winget_installed():
    """Programas instalados que o winget sabe desinstalar (inclui os que não vieram dele: IDs ARP\\...)."""
    code, out = run(["winget", "list", "--accept-source-agreements", "--disable-interactivity"], timeout=180, encoding="utf-8")
    if code == -1 and "não encontrado" in (out or ""): return {"ok": False, "items": [], "error": "O winget não está instalado neste Windows."}
    items, seen = [], set()
    for cols in parse_winget_table(out):
        name, pid, ver = cols[0], cols[1], cols[2] if len(cols) > 2 else ""
        if not name or pid in seen: continue
        try: _clean_id(pid)
        except ValueError: continue
        seen.add(pid); items.append({"name": name, "id": pid, "version": ver})
    items.sort(key=lambda it: it["name"].lower())
    return {"ok": bool(items) or code == 0, "items": items}

def winget_install_cmd(pid, source=None):
    return ["winget", "install", "--id", _clean_id(pid), "--exact", *source_args(source), "--silent", "--accept-package-agreements",
            "--accept-source-agreements", "--disable-interactivity"]

def winget_uninstall_cmd(pid):
    return ["winget", "uninstall", "--id", _clean_id(pid), "--exact", "--silent", "--accept-source-agreements", "--disable-interactivity"]

def winget_run(cmd, log, label):
    code, out = run(cmd, timeout=1800, encoding="utf-8")
    last = [ln for ln in (out or "").splitlines() if ln.strip()][-1:] or [""]
    st, reboot, why = winget_result(code, out)
    if st != "ok" and code >= 0 and cmd[1] == "install" and int(code) & 0xFFFFFFFF == 0x8A15002B: st, why = "ok", "já estava instalado"   # instalar o que já existe vira "atualizar", sem nada mais novo
    log(f"{label}: {st} {why or last[0][:160]}" + (" (reinicie o PC para terminar)" if reboot else ""))
    return st == "ok"

# Programas que o PC Turbo não oferece para desinstalar: o próprio Windows e o que ele precisa.
UNINSTALL_PROTECTED_RE = re.compile(r"(?i)(microsoft\.(windowsstore|desktopappinstaller|vclibs|ui\.xaml|net\.native|windowsterminal)"
                                    r"|^microsoft visual c\+\+|^microsoft \.net|^microsoft edge(webview)?|windows (sdk|driver|software development))")

def uninstall_protected(item):
    return bool(UNINSTALL_PROTECTED_RE.search(item.get("id", "")) or UNINSTALL_PROTECTED_RE.search(item.get("name", "")))

# --------------------------------------------------------------------------
# Instalação no PC
# --------------------------------------------------------------------------
# Em Arquivos de Programas: só administrador troca o .exe. Antes (até a 6.3.0) ficava em AppData, onde qualquer
# programa rodando como o usuário podia trocar o .exe e ganhar administrador na próxima vez que o PC Turbo abrisse.
INSTALL_DIR = os.path.join(os.getenv("ProgramFiles") or r"C:\Program Files", "PC Turbo")
OLD_INSTALL_DIR = os.path.join(os.getenv("LOCALAPPDATA") or os.path.expanduser("~"), "Programs", "PC Turbo")
EXE_NAME = "PC_Turbo_6.exe"
UNINSTALL_KEY = r"HKLM\Software\Microsoft\Windows\CurrentVersion\Uninstall\PCTurbo"
OLD_UNINSTALL_KEYS = (r"HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\PCTurbo", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\PCTurbo_is1")

def running_exe():
    return os.path.abspath(sys.executable) if getattr(sys, "frozen", False) else None

def is_installed():
    return os.path.isfile(os.path.join(INSTALL_DIR, EXE_NAME))

def running_installed():
    exe = running_exe()
    return bool(exe) and os.path.normcase(exe) == os.path.normcase(os.path.join(INSTALL_DIR, EXE_NAME))

def run_hidden_later(command, seconds):
    """Roda um comando do cmd alguns segundos depois, sem janela, mesmo com o PC Turbo já fechado (para apagar a pasta dele).
    Só CREATE_NO_WINDOW: com DETACHED_PROCESS junto, o ping da espera abria uma janela preta própria.
    Roda a partir da pasta do Windows: se o cmd ficasse dentro da pasta a apagar, o rmdir não conseguia apagá-la."""
    if IS_WIN and command:
        # Linha de comando em texto: em lista, o Python escapava as aspas do caminho (\") e o cmd entendia errado.
        subprocess.Popen(f'"{tool_path("cmd")}" /d /c "{tool_path("ping")} 127.0.0.1 -n {int(seconds) + 1} >nul & {command}"', creationflags=CREATE_NO_WINDOW, close_fds=True,
                         cwd=os.path.dirname(SYSTEM_DIR))

def remove_old_install_leftover(log):
    """Pasta antiga de AppData que ficou para trás depois da mudança (até a 6.3.1 o rmdir rodava de dentro dela e falhava)."""
    exe = running_exe()
    if not exe or running_old_install() or not os.path.isfile(os.path.join(OLD_INSTALL_DIR, EXE_NAME)): return False
    return delete_old_install(log)

def delete_old_install(log):
    """Apaga a pasta antiga. Ela fica onde qualquer programa do usuário mexe: um rmdir de administrador poderia ser desviado por um link
    para Arquivos de Programas. Por isso as duas pastas ficam trancadas enquanto os arquivos saem, e não entra em subpastas."""
    locks = []
    try:
        for d in (os.path.dirname(OLD_INSTALL_DIR), OLD_INSTALL_DIR): locks.append(LockedFile(d))
        for e in list(os.scandir(OLD_INSTALL_DIR)):
            if e.is_file(follow_symlinks=False): os.remove(e.path)
        locks.pop().close(); os.rmdir(OLD_INSTALL_DIR)   # se virou junção agora, sai só a junção
        log(f"pasta antiga apagada: {OLD_INSTALL_DIR}"); return True
    except OSError as ex: log(f"pasta antiga não apagada: {ex}"); return False
    finally:
        for x in locks: x.close()

def running_old_install():
    exe = running_exe()
    return bool(exe) and os.path.normcase(os.path.dirname(exe)) == os.path.normcase(OLD_INSTALL_DIR)

def migrate_install(log):
    """6.3.1: leva a instalação de AppData para Arquivos de Programas (atalhos e Aplicativos passam a apontar para lá).
    A pasta antiga sai quando a versão instalada abrir (remove_old_install_leftover). Precisa de administrador. Devolve True se deu certo."""
    if not is_admin(): return False
    ok, msg = install_app(os.path.isfile(os.path.join(desktop_dir(), "PC Turbo.lnk")), log)
    if not ok: log(f"mudança de pasta falhou: {msg}"); return False
    for k in OLD_UNINSTALL_KEYS: run(["reg", "delete", k, "/f"], timeout=30)
    log(f"instalação movida para {INSTALL_DIR}")
    return True

def _shortcut_ps(lnk, target):
    return ps("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:PCT_LNK); $s.TargetPath=$env:PCT_EXE; "
              "$s.WorkingDirectory=Split-Path $env:PCT_EXE; $s.IconLocation=$env:PCT_EXE; $s.Save()", timeout=30,
              env={"PCT_LNK": lnk, "PCT_EXE": target})

def start_menu_dir():
    return os.path.join(os.getenv("APPDATA") or "", r"Microsoft\Windows\Start Menu\Programs")

def desktop_dir():
    """Pergunta ao Windows: com o OneDrive cuidando da Área de Trabalho, ela não fica em ~\\Desktop."""
    if IS_WIN:
        try:
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf) == 0 and buf.value: return buf.value   # CSIDL_DESKTOPDIRECTORY
        except OSError: pass
    return os.path.join(os.path.expanduser("~"), "Desktop")

def install_app(desktop_shortcut, log):
    """Copia o .exe para Arquivos de Programas\\PC Turbo, cria o atalho no Menu Iniciar (e na Área de Trabalho)
    e registra em Configurações > Aplicativos para desinstalar. Devolve (ok, mensagem)."""
    src = running_exe()
    if not src: return False, "A instalação só funciona a partir do PC_Turbo_6.exe."
    os.makedirs(INSTALL_DIR, exist_ok=True)
    dst = os.path.join(INSTALL_DIR, EXE_NAME)
    if os.path.normcase(src) != os.path.normcase(dst):
        hold_running_exe()   # a cópia sai do arquivo que foi trancado ao abrir, e não do que estiver nesse endereço agora
        if not _RUNNING_LOCK: return False, "Outro programa está mexendo no PC_Turbo_6.exe. Feche os outros programas, abra o PC Turbo de novo e tente instalar."
        try:
            _RUNNING_LOCK.file.seek(0)
            with open(dst, "wb") as f: shutil.copyfileobj(_RUNNING_LOCK.file, f)
        except OSError as ex: return False, f"Não foi possível copiar o programa: {ex}"
    _shortcut_ps(os.path.join(start_menu_dir(), "PC Turbo.lnk"), dst)
    if desktop_shortcut:
        lnk = os.path.join(desktop_dir(), "PC Turbo.lnk"); _shortcut_ps(lnk, dst); desktop_shortcut = os.path.isfile(lnk)
    size_kb = max(1, os.path.getsize(dst) // 1024)
    values = [("DisplayName", "sz", APP), ("DisplayVersion", "sz", VERSION), ("Publisher", "sz", APP), ("InstallLocation", "sz", INSTALL_DIR),
              ("DisplayIcon", "sz", dst), ("UninstallString", "sz", f'"{dst}" --uninstall'), ("NoModify", "dword", 1), ("NoRepair", "dword", 1),
              ("EstimatedSize", "dword", size_kb)]
    # Já instalado pelo PC_Turbo_Setup (Inno Setup, chave PCTurbo_is1): não cria um segundo item em Aplicativos.
    inno = run(["reg", "query", UNINSTALL_KEY + "_is1"], timeout=15)[0] == 0
    ok = inno or all(reg_set(UNINSTALL_KEY, name, kind, value) for name, kind, value in values)
    log(f"instalação: {dst} · registro em Aplicativos: {'ok' if ok else 'falhou'}")
    save_settings(installed_at=datetime.now().isoformat(timespec="minutes"))
    return True, f"O PC Turbo foi instalado. Ele está no Menu Iniciar{' e na Área de Trabalho' if desktop_shortcut else ''}."

def uninstall_app(remove_data, log):
    """Tira atalhos e o registro em Aplicativos e apaga a pasta do programa logo depois que ele fechar.
    Os ajustes do Windows continuam: para voltar, use Restauração antes."""
    for lnk in (os.path.join(start_menu_dir(), "PC Turbo.lnk"), os.path.join(desktop_dir(), "PC Turbo.lnk")):
        try:
            if os.path.isfile(lnk): os.remove(lnk)
        except OSError: pass
    run(["reg", "delete", UNINSTALL_KEY, "/f"], timeout=30)
    if os.path.isdir(OLD_INSTALL_DIR): delete_old_install(log)
    targets = [INSTALL_DIR] + ([DATA_DIR, SECURE_DIR] if remove_data else [])
    # O .exe em uso não pode ser apagado por ele mesmo: um cmd espera ele fechar e apaga a pasta.
    # Tenta de novo por até 1 minuto, e fecha antes o PC Turbo que tiver ficado aberto (a pessoa já confirmou a desinstalação).
    auto_clean_set("", False)
    run_hidden_later(f'"{tool_path("taskkill")}" /f /im {EXE_NAME} & ' + " & ".join(
        f'for /l %i in (1,1,20) do if exist "{t}" (rmdir /s /q "{t}" & "{tool_path("ping")}" 127.0.0.1 -n 4 >nul)' for t in targets if t and os.path.isabs(t)), 3)
    log(f"desinstalação agendada: {', '.join(targets)}")
    return True

# --------------------------------------------------------------------------
# Atualização automática do PC Turbo
# --------------------------------------------------------------------------
# Endereço de um arquivo JSON: {"version": "6.2.0", "url": "https://.../PC_Turbo_6.exe", "sha256": "<64 hex>", "notes": "...", "sig": "<assinatura>"}.
# Fixo no código: nenhum arquivo do usuário troca de onde vem a atualização.
# Publicado junto com cada versão em Releases do GitHub (ver docs/PUBLICAR.md). "latest" aponta sempre para a mais nova.
UPDATE_MANIFEST_URL = "https://github.com/erickcostadasilva26-cyber/PC-turbo/releases/latest/download/atualizacao.json"
UPDATE_EXE_URL = "https://github.com/erickcostadasilva26-cyber/PC-turbo/releases/download/v{version}/PC_Turbo_6.exe"
UPDATE_DOWNLOAD_PREFIX = "https://github.com/erickcostadasilva26-cyber/PC-turbo/releases/download/"   # só baixa .exe daqui

def build_manifest(version, exe_bytes, notes=""):
    """O atualizacao.json de uma versão: endereço do .exe nessa versão e o SHA-256 dele."""
    return {"version": version, "url": UPDATE_EXE_URL.format(version=version), "sha256": hashlib.sha256(exe_bytes).hexdigest(),
            "notes": notes or f"PC Turbo {version}. O que mudou está na página de versões do projeto no GitHub."}

def release_notes(changelog, version, limit=4):
    """Até `limit` itens da seção da versão no CHANGELOG, um por linha, sem a parte "Projeto" (é de quem desenvolve)."""
    out, inside, keep = [], False, True
    for line in str(changelog or "").splitlines():
        m = re.match(r"##\s+(\d+(?:\.\d+)+)", line)
        if m: inside = m.group(1) == version; keep = True; continue
        s = line.strip()
        if not inside or not s: continue
        if s.startswith("**") and s.endswith("**"): keep = s.strip("*").strip().lower() != "projeto"; continue
        if keep and s.startswith(("-", "*")):
            item = s.lstrip("-* ").replace("**", "").replace("`", "")
            if len(item) > 95:   # curto: cabe em 2 linhas no aviso. Só as frases inteiras que couberem; "…" se nem a primeira cabe
                end = item.rfind(". ", 0, 95)
                item = item[:end + 1] if end > 0 else item[:92].rsplit(" ", 1)[0].rstrip(",;:") + "…"
            out.append(item)
    return "\n".join(out[:limit])

def update_url():
    return UPDATE_MANIFEST_URL

def version_tuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v or ""))[:4]) or (0,)

def signed_bytes(m):
    """O que é assinado: todos os campos que o programa usa."""
    return json.dumps({k: str(m.get(k) or "") for k in ("version", "url", "sha256", "notes")}, sort_keys=True).encode("ascii")

_SHA256_INFO = bytes.fromhex("3031300d060960864801650304020105000420")   # diz "SHA-256" dentro da assinatura (RFC 8017)

def signature_block(data, size):
    """Conteúdo de uma assinatura RSA PKCS#1 v1.5 com SHA-256, para uma chave de `size` bytes."""
    tail = b"\0" + _SHA256_INFO + hashlib.sha256(data).digest()
    return b"\0\1" + b"\xff" * (size - 2 - len(tail)) + tail

def signature_ok(m, key=None):
    """O arquivo de versão foi assinado com a chave privada de quem publica? Quem invadir a conta do GitHub não tem essa chave."""
    n = int((UPDATE_KEY if key is None else key) or "0", 16); size = (n.bit_length() + 7) // 8
    try: sig = bytes.fromhex(str(m.get("sig") or ""))
    except ValueError: return False
    if n.bit_length() < 3072 or len(sig) != size or int.from_bytes(sig, "big") >= n: return False
    return hmac.compare_digest(pow(int.from_bytes(sig, "big"), 65537, n).to_bytes(size, "big"), signature_block(signed_bytes(m), size))

def validate_manifest(m, key=None):
    """Só aceita https, versão e SHA-256 bem formados, e assinados por quem publica o PC Turbo. Devolve o manifesto limpo ou levanta ValueError com o motivo."""
    if not isinstance(m, dict): raise ValueError("o arquivo de versão não é um JSON de objeto")
    url, sha, ver = str(m.get("url") or ""), str(m.get("sha256") or "").lower(), str(m.get("version") or "")
    if not url.startswith(UPDATE_DOWNLOAD_PREFIX): raise ValueError("o download não vem da página de versões do PC Turbo no GitHub")
    if not re.fullmatch(r"[0-9a-f]{64}", sha): raise ValueError("SHA-256 ausente ou inválido")
    if version_tuple(ver) == (0,): raise ValueError("versão inválida")
    if not signature_ok(m, key): raise ValueError("o arquivo de versão não tem a assinatura de quem publica o PC Turbo")
    return {"version": ver, "url": url, "sha256": sha, "notes": str(m.get("notes") or "")[:600]}

def _fetch(url, timeout=20, limit=200 * 1024 * 1024):
    req = urllib.request.Request(url, headers={"User-Agent": f"PCTurbo/{VERSION}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(limit + 1)
    if len(data) > limit: raise ValueError("arquivo grande demais")
    return data

def check_update(fetch=_fetch, key=None):
    """{'state': 'off'|'none'|'available'|'error', ...}. Não baixa o programa, só o arquivo de versão."""
    url = update_url()
    if not url: return {"state": "off"}
    try:
        if not url.lower().startswith("https://"): raise ValueError("o endereço do arquivo de versão precisa ser https")
        m = validate_manifest(json.loads(fetch(url).decode("utf-8-sig")), key)
    except Exception as ex:
        return {"state": "error", "error": str(ex)}
    if version_tuple(m["version"]) <= version_tuple(VERSION): return {"state": "none", "latest": m["version"]}
    return {"state": "available", **m}

def download_verified(manifest, fetch=_fetch):
    """Baixa o .exe novo e confere o SHA-256. Devolve os bytes, ainda na memória: no disco, outro programa poderia trocar."""
    data = fetch(manifest["url"], timeout=120)
    got = hashlib.sha256(data).hexdigest()
    if got != manifest["sha256"]: raise ValueError(f"o arquivo baixado não confere (SHA-256 {got[:12]}…); nada foi trocado")
    return data

_RUNNING_LOCK = None

def hold_running_exe():
    """Fora de Arquivos de Programas, qualquer programa do usuário poderia trocar o nosso .exe enquanto ele está aberto, e a troca
    ganharia administrador na instalação ou ao reabrir. Aqui o arquivo fica trancado até o PC Turbo fechar."""
    global _RUNNING_LOCK
    exe = running_exe()
    if not exe or running_installed() or _RUNNING_LOCK: return
    try: _RUNNING_LOCK = LockedFile(exe)
    except OSError: pass   # sem a tranca funciona como antes

def release_running_exe():
    global _RUNNING_LOCK
    if _RUNNING_LOCK: _RUNNING_LOCK.close(); _RUNNING_LOCK = None

def install_update(data, sha, target, tampered=lambda: None):
    """Grava o .exe novo no lugar do atual e devolve ele TRANCADO, já conferido de novo pela própria tranca: o que foi conferido é o que vai abrir.
    Se alguém mexeu no meio, o antigo volta e nada é aberto. `tampered` só existe para o teste mexer no arquivo na pior hora."""
    tmp = f"{target}.{uuid.uuid4().hex}.tmp"   # nome que não dá para adivinhar, e "x" recusa se já existir algo lá
    try:
        with open(tmp, "xb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
        release_running_exe(); swap_exe(tmp, target)
    except OSError:
        with contextlib.suppress(OSError): os.remove(tmp)
        hold_running_exe(); raise
    tampered()
    lock = None
    for _ in range(10):   # o antivírus costuma segurar por um instante um .exe recém-gravado
        try: lock = LockedFile(target); break
        except OSError: time.sleep(0.3)
    if lock and lock.sha256() == sha: return lock
    if lock: lock.close()
    try: os.replace(target + ".old", target)
    except OSError: pass
    hold_running_exe()
    raise ValueError("outro programa mexeu no arquivo durante a troca, e nada foi aberto. Passe o antivírus e baixe o PC Turbo de novo pelo site")

def swap_exe(new_file, target):
    """Troca o .exe: o atual vira .old (o Windows deixa renomear um .exe em uso) e o novo entra no lugar.
    Se a troca falhar no meio, o antigo volta. Devolve True se trocou."""
    old = target + ".old"
    try:
        if os.path.exists(old): os.remove(old)
    except OSError: pass
    os.replace(target, old)
    try:
        os.replace(new_file, target)
    except OSError:
        os.replace(old, target)   # volta o antigo
        raise
    return True

def cleanup_old_exe():
    exe = running_exe()
    if exe and os.path.exists(exe + ".old"):
        try: os.remove(exe + ".old")
        except OSError: pass


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
