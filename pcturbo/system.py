# -*- coding: utf-8 -*-
"""Personalização, jogos, serviços, energia, limpeza e CS2: as operações que mexem no Windows."""
from .core import *  # noqa: F401,F403

# --------------------------------------------------------------------------
# Personalização (editada pela tela "Personalizar"; sem tocar no código)
# --------------------------------------------------------------------------
CUSTOM_FILE = os.path.join(DATA_DIR, "personalizacao.json")
CUSTOM_DEFAULT = {"brand_name": "", "support": "", "accent": "", "hidden_tasks": [], "profile_cs2": None,
                  "hidden_services": [], "cs2_launch": "", "cs2_autoexec": "", "cleanup_folders": []}
_HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
_LAUNCH_RE = re.compile(r"^[\w\-+.\s=:/\\\"'@,]*$")

def _norm(p): return os.path.normcase(os.path.normpath(os.path.abspath(p)))

def _within(child, parent):
    """True se `child` é a própria `parent` ou está dentro dela."""
    c, p = _norm(child), _norm(parent)
    return c == p or c.startswith(p.rstrip("\\/") + os.sep)

def _plain_path(base, path):
    """True se `path` está dentro de `base` e nenhuma pasta no caminho é link."""
    base, path = os.path.normpath(base), os.path.normpath(path)
    if _norm(base) == _norm(path) or not _within(path, base): return False
    while _norm(path) != _norm(base):
        if _is_link(path): return False
        path = os.path.dirname(path)
    return True

def _protected_dirs():
    """(sistema, pastas pessoais, estruturais): o que a limpeza personalizada jamais pode tocar."""
    env = os.environ.get
    def e(*names): return [v for v in (env(n) for n in names) if v]
    home = env("USERPROFILE") or os.path.expanduser("~")
    system = e("SystemRoot", "WINDIR", "ProgramFiles", "ProgramFiles(x86)", "ProgramW6432")
    personal = [os.path.join(home, d) for d in ("Desktop", "Documents", "Downloads", "Pictures", "Videos", "Music", "OneDrive")]
    personal += e("OneDrive", "OneDriveConsumer", "OneDriveCommercial")
    structural = [home, os.path.join(home, "AppData"), os.path.join(home, "AppData", "Local"),
                  os.path.join(home, "AppData", "Roaming"), DATA_DIR] + e("ProgramData", "LOCALAPPDATA", "APPDATA")
    return system, personal, structural

def _long_path(path):
    """Expande nome curto 8.3 (PROGRA~1 -> Program Files). Sem isso, C:\\PROGRA~1\\... driblava a lista de pastas protegidas."""
    if not IS_WIN or not path: return path
    buf = ctypes.create_unicode_buffer(32768)
    n = ctypes.windll.kernel32.GetLongPathNameW(str(path), buf, 32768)
    return buf.value if 0 < n < 32768 else path

def validate_cleanup_path(path):
    """(ok, motivo). Regras de segurança para pastas que o USUÁRIO escolhe limpar."""
    if not isinstance(path, str) or not path.strip(): return False, "Caminho vazio."
    if path.startswith("\\\\") or path.startswith("//"): return False, "Pastas de rede não são permitidas."
    if not os.path.isabs(path): return False, "Use o caminho completo da pasta."
    if not os.path.isdir(path): return False, "A pasta não existe."
    path = _long_path(path)   # PROGRA~1 -> Program Files antes de comparar com as pastas protegidas
    if os.path.islink(path) or getattr(os.path, "isjunction", lambda _p: False)(path):
        return False, "Atalhos/links simbólicos não são permitidos."
    parts = [x for x in os.path.normpath(path).replace("\\", "/").split("/") if x]
    if len(parts) < 3: return False, "Escolha uma subpasta mais específica (ex.: D:\\Jogos\\Cache), não a raiz de um disco."
    system, personal, structural = _protected_dirs()
    if any(_within(keep, path) for keep in system + personal + structural):
        return False, ("Essa pasta é protegida (ou contém uma pasta protegida): Windows, Arquivos de Programas, "
                       "Documentos, Downloads, Área de Trabalho, Imagens, Vídeos, Música, OneDrive ou dados do usuário.")
    if any(_within(path, inside) for inside in system + personal + [DATA_DIR]):
        return False, "Essa pasta fica dentro de uma área protegida do Windows ou das suas pastas pessoais."
    return True, ""

def folder_stats(path, max_entries=20000, max_seconds=1.5):
    """Estimativa rápida (arquivos, bytes, truncado) sem travar a interface."""
    files = size = n = 0; truncated = False; t0 = time.time()
    try:
        for root_dir, _dirs, names in os.walk(path):
            for name in names:
                n += 1
                if n > max_entries or time.time() - t0 > max_seconds: truncated = True; return {"files": files, "bytes": size, "truncated": True}
                try: size += os.path.getsize(os.path.join(root_dir, name)); files += 1
                except OSError: pass
    except OSError: pass
    return {"files": files, "bytes": size, "truncated": truncated}

def _clean_text(s, maxlen, multiline=False):
    s = s if isinstance(s, str) else ""
    keep = "\n\t" if multiline else ""
    s = "".join(ch for ch in s.replace("\r\n", "\n").replace("\r", "\n") if ch.isprintable() or ch in keep)
    return s.strip()[:maxlen]

def _id_list(v, maxn=500):
    return [x for x in v if isinstance(x, str) and 0 < len(x) <= 80][:maxn] if isinstance(v, list) else []

def sanitize_custom(raw):
    """Valida TUDO que vem do arquivo/tela: tipos, tamanhos, formatos e pastas de limpeza."""
    raw = raw if isinstance(raw, dict) else {}
    out = json.loads(json.dumps(CUSTOM_DEFAULT))
    out["brand_name"] = "".join(ch for ch in _clean_text(raw.get("brand_name"), 30) if ch not in '<>:"/\\|?*').strip()
    out["support"] = _clean_text(raw.get("support"), 120)
    acc = raw.get("accent"); out["accent"] = acc.upper() if isinstance(acc, str) and _HEX_RE.match(acc) else ""
    out["hidden_tasks"] = _id_list(raw.get("hidden_tasks"))
    out["profile_cs2"] = _id_list(raw.get("profile_cs2")) if isinstance(raw.get("profile_cs2"), list) else None
    out["hidden_services"] = _id_list(raw.get("hidden_services"))
    launch = _clean_text(raw.get("cs2_launch"), 300); out["cs2_launch"] = launch if _LAUNCH_RE.match(launch) else ""
    out["cs2_autoexec"] = _clean_text(raw.get("cs2_autoexec"), 8000, multiline=True)
    folders, seen = [], set()
    items = raw.get("cleanup_folders") if isinstance(raw.get("cleanup_folders"), list) else []
    for it in items[:30]:
        p = it.get("path") if isinstance(it, dict) else None
        if not isinstance(p, str): continue
        ok, _why = validate_cleanup_path(p); key = _norm(p) if ok else None
        if ok and key not in seen:
            seen.add(key)
            folders.append({"label": _clean_text(it.get("label"), 60) or os.path.basename(os.path.normpath(p)) or p, "path": _long_path(os.path.normpath(p))})
    out["cleanup_folders"] = folders
    return out

def load_custom(): return sanitize_custom(_load_json_file(CUSTOM_FILE, {}))

CUSTOM = load_custom()

def clean_custom(log):
    """Esvazia (o CONTEÚDO de) cada pasta escolhida pelo usuário, revalidando antes de apagar."""
    ti = tf = 0; skipped = 0
    for f in CUSTOM.get("cleanup_folders", []):
        ok, why = validate_cleanup_path(f["path"])
        if not ok: skipped += 1; log(f"ignorado    {f['path']}: {why}"); continue
        i, b = purge_dir(f["path"], log, f.get("label")); ti += i; tf += b
    msg = f"{ti} itens removidos, {human(tf)} liberados."
    if skipped: msg += f" {skipped} pasta(s) ignorada(s) por segurança."
    return True, msg


def load_games():
    data=_load_json_file(GAMES_FILE,[]); return data if isinstance(data,list) else []

def save_games(games): return _save_json_file(GAMES_FILE,games)

SYSTEM_EXES = {"explorer.exe", "svchost.exe", "csrss.exe", "lsass.exe", "winlogon.exe", "wininit.exe", "services.exe",
               "smss.exe", "dwm.exe", "conhost.exe", "rundll32.exe", "dllhost.exe", "taskhostw.exe", "sihost.exe",
               "fontdrvhost.exe", "ctfmon.exe", "searchhost.exe", "startmenuexperiencehost.exe", "runtimebroker.exe",
               "msmpeng.exe", "securityhealthservice.exe", "spoolsv.exe", "audiodg.exe", "cmd.exe", "powershell.exe",
               "pwsh.exe", "python.exe", "pythonw.exe", "py.exe", "pyw.exe", "msiexec.exe", "regedit.exe", "mmc.exe"}

def validate_game_exe(path):
    """(ok, motivo). A prioridade por IFEO vale para TODO processo com esse nome, então nada do Windows entra."""
    if not isinstance(path, str) or not path.lower().endswith(".exe"): return False, "Escolha um arquivo .exe."
    name = re.split(r"[\\/]", path)[-1].lower()
    if name in SYSTEM_EXES: return False, f"{name} é um programa do Windows. Mudar a prioridade dele pode travar o sistema."
    win = os.getenv("WINDIR") or os.getenv("SystemRoot")
    if win and _within(path, win): return False, "Programas da pasta do Windows não podem ser escolhidos."
    if name == os.path.basename(sys.executable).lower(): return False, "Não é possível escolher o próprio PC Turbo."
    return True, ""

def apply_game_optimizations(exe_name,log):
    ifeo_path=rf"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options\{exe_name}\PerfOptions"
    failures=0
    for name,value in (("CpuPriorityClass",3),("IoPriority",3)):
        JOURNAL.record_reg(ifeo_path,name,"dword",value)
        if not reg_set(ifeo_path,name,"dword",value): failures+=1
    if failures:
        log(f"falhou      prioridade para {exe_name}")
        return False,f"Não foi possível aplicar todas as otimizações de {exe_name}."
    log(f"Otimizações de prioridade aplicadas para {exe_name}")
    return True,f"{exe_name} otimizado."


# --------------------------------------------------------------------------
# Serviços
# --------------------------------------------------------------------------
SERVICE_START = {2: "Automático", 3: "Manual", 4: "Desativado", 0: "Boot", 1: "Sistema"}
def svc_start_type(name):
    ok, v = reg_get(rf"HKLM\SYSTEM\CurrentControlSet\Services\{name}", "Start")
    return int(v) if ok and isinstance(v, int) else None
def svc_set_start(name, value):
    """Pelo sc config: só gravar no registro não chega ao Windows antes de reiniciar (o serviço reativado não ligava). O registro fica de reserva."""
    key = rf"HKLM\SYSTEM\CurrentControlSet\Services\{name}"
    delayed = reg_get(key, "DelayedAutostart")[1] == 1
    mode = {2: "delayed-auto" if delayed else "auto", 3: "demand", 4: "disabled"}.get(value)
    if mode and run(["sc", "config", name, "start=", mode], timeout=25)[0] == 0 and svc_start_type(name) == value:
        if delayed: reg_set(key, "DelayedAutostart", "dword", 1)   # o sc zera a marca ao desligar; sem ela, desfazer traria o serviço de volta sem o atraso
        return True
    return reg_set(key, "Start", "dword", value)

def svc_start(name, seconds=15):
    """True se o serviço está rodando depois do pedido (1056 = já estava, mas o Windows também responde isso enquanto ele ainda está parando)."""
    end = time.time() + seconds
    while True:
        code = run(["sc", "start", name], timeout=25)[0]
        if code != 1056: return code == 0
        if svc_running(name) not in ("Stop_pending", "Stopped"): return True
        if time.time() >= end: return False
        time.sleep(0.5)

def svc_stop_wait(name, seconds=15):
    run(["sc", "stop", name], timeout=25); end = time.time() + seconds
    while svc_running(name) != "Stopped" and time.time() < end: time.sleep(0.5)
    return svc_running(name) == "Stopped"
def svc_exists(name): return svc_start_type(name) is not None
# O `sc query` traduz o rótulo da linha de estado (ex.: "ESTADO" em pt-BR), mas os
# nomes dos estados (RUNNING, STOPPED...) não mudam. Casamos pelos estados.
SC_STATE_RE = re.compile(r":\s*[1-7]\s+(RUNNING|STOPPED|PAUSED|START_PENDING|STOP_PENDING|CONTINUE_PENDING|PAUSE_PENDING)\b")

def parse_sc_state(text):
    m = SC_STATE_RE.search(text or "")
    return m.group(1).capitalize() if m else None

def parse_sc_query_all(out):
    """Converte a saída de `sc query type= service state= all` em {nome_minusculo: estado}."""
    states = {}
    for block in re.split(r"\r?\n\s*\r?\n", out or ""):
        lines = [l for l in block.splitlines() if l.strip()]
        if not lines or ":" not in lines[0]: continue
        st = parse_sc_state(block)
        name = lines[0].split(":", 1)[1].strip()
        if st and name: states[name.lower()] = st
    return states

def svc_running(name):
    if SIM: return None
    code, out = run(["sc", "query", name], timeout=15)
    if code != 0 or not out: return None
    return parse_sc_state(out)

def svc_running_all():
    """Uma única chamada para todos os serviços (evita dezenas de processos na thread da interface)."""
    if SIM: return {}
    code, out = run(["sc", "query", "type=", "service", "state=", "all"], timeout=30)
    if code != 0 or not out: return {}
    return parse_sc_query_all(out)

def running_count(states):
    """Quantos serviços estão rodando agora, a partir de svc_running_all()."""
    return sum(1 for st in (states or {}).values() if st == "Running")

def services_summary(now, opt, disabled, total):
    """Os 3 blocos do topo da tela Serviços: [(número, legenda, cor)]. Cor: "blue", "dim" ou "ok".
    Depois de otimizar mostra antes e a diferença; sem otimização, quantos do catálogo já estão desligados."""
    first = ("—" if now is None else str(now), "ativos agora no Windows", "blue")
    if now is not None and isinstance(opt, dict) and isinstance(opt.get("before"), int) and opt["before"] > now:
        when = f" desde {opt['at']}" if opt.get("at") else ""
        return [first, (str(opt["before"]), "ativos antes de otimizar", "dim"), (f"−{opt['before'] - now}", "serviços a menos" + when, "ok")]
    return [first, (str(total), "no catálogo do PC Turbo", "dim"), (f"{disabled} de {total}", "do catálogo já desligados", "ok")]

SERVICE_LEVEL_LABEL = {"Seguro": "Geralmente opcional", "Avançado": "Avalie seu uso", "Risco": "Não recomendado"}

SERVICE_CATALOG = [
    ("DiagTrack", "Experiência do usuário conectada e telemetria", "Privacidade", "Seguro", "Empacota e envia dados de diagnóstico para a Microsoft em intervalos fixos."),
    ("dmwappushservice", "Roteamento de mensagens WAP", "Privacidade", "Seguro", "Serviço legado de mensagens que praticamente nenhum programa moderno usa."),
    ("diagnosticshub.standardcollector.service", "Coletor de diagnóstico padrão", "Privacidade", "Seguro", "Só é usado quando você abre o Gerenciador de Diagnóstico manualmente."),
    ("RetailDemo", "Modo demonstração de loja", "Privacidade", "Seguro", "Existe apenas para computadores expostos em vitrine de loja."),
    ("MapsBroker", "Atualização de mapas offline", "Privacidade", "Seguro", "Só importa se você usa o aplicativo Mapas da Microsoft offline."),
    ("WerSvc", "Relatório de erros do Windows", "Privacidade", "Seguro", "Envia relatório para a Microsoft quando um programa trava."),
    ("PcaSvc", "Assistente de compatibilidade de programas", "Sistema", "Avançado", "Analisa programas antigos em busca de problema de compatibilidade."),
    ("Fax", "Fax", "Sistema", "Seguro", "Praticamente ninguém usa fax em 2026."),
    ("TapiSrv", "Telefonia (TAPI)", "Sistema", "Seguro", "Suporte a modems e discagem, tecnologia obsoleta."),
    ("RemoteRegistry", "Registro Remoto", "Segurança", "Seguro", "Permite que outro computador da rede edite seu registro."),
    ("SharedAccess", "Compartilhamento de Conexão com a Internet", "Rede", "Avançado", "Só é necessário se este computador compartilha internet com outros dispositivos."),
    ("WMPNetworkSvc", "Compartilhamento de rede do Windows Media Player", "Rede", "Seguro", "Só importa se você transmite mídia do WMP para outro aparelho na rede."),
    ("SysMain", "Superfetch — pré-carrega programas na memória", "Desempenho", "Avançado", "Foi pensado para HD mecânico. Em SSD só gera leitura de disco em segundo plano sem ganho real."),
    ("WSearch", "Windows Search", "Sistema", "Risco", "Indexa seus arquivos para a busca do menu Iniciar ser instantânea."),
    ("BthAvctpSvc", "Roteamento de áudio Bluetooth (AVCTP)", "Periféricos", "Risco", "Necessário para fone ou headset Bluetooth funcionar corretamente."),
    ("XblAuthManager", "Autenticação Xbox Live", "Xbox", "Avançado", "Só é usado para login na Xbox Live."),
    ("XblGameSave", "Salvamento na nuvem do Xbox", "Xbox", "Avançado", "Não desative se você joga algo pelo Game Pass."),
    ("XboxGipSvc", "Serviço de acessórios Xbox", "Xbox", "Avançado", "Não desative se usa controle de Xbox sem fio."),
    ("XboxNetApiSvc", "Rede do Xbox Live", "Xbox", "Avançado", "O CS2 e a Steam não dependem deste serviço."),
    ("PrintNotify", "Notificações de impressora", "Periféricos", "Seguro", "Só mostra pop-ups de status de impressão."),
    ("Spooler", "Fila de impressão", "Periféricos", "Risco", "Sem ele, nenhuma impressora instalada consegue imprimir."),
    ("SEMgrSvc", "Gerenciamento de economia de energia de periféricos", "Sistema", "Avançado", "Controla a suspensão de energia de alguns dispositivos externos."),
    ("TabletInputService", "Entrada de toque e caneta", "Periféricos", "Seguro", "Só é usado por telas sensíveis ao toque ou caneta digital."),
    ("seclogon", "Logon Secundário", "Segurança", "Avançado", "Permite iniciar programas como outro usuário."),
]

def disable_services(services):
    def _apply(log):
        changed=failures=0
        for name,label in services:
            cur=svc_start_type(name)
            if cur is None: log(f"ausente     {name} ({label})"); continue
            if cur==4: log(f"já desativ. {name}"); continue
            JOURNAL.record_service(name,cur)
            if not svc_set_start(name,4): failures+=1; log(f"falhou      {name}: não foi possível alterar o tipo de inicialização"); continue
            code,_=run(["sc","stop",name],timeout=25)
            if code!=0: log(f"atenção     {name}: sc stop retornou {code}")
            if svc_start_type(name)!=4: failures+=1; log(f"falhou      {name}: validação do tipo de inicialização falhou"); continue
            log(f"desativado  {name} ({label})"); changed+=1
        if failures: return False,f"{changed} serviços desativados; {failures} falharam."
        return True,("Nenhum serviço precisou ser alterado." if changed==0 else f"{changed} serviços foram desativados.")
    def _check():
        present=[n for n,_ in services if svc_exists(n)]
        if not present: return None
        return all(svc_start_type(n)==4 for n in present)
    return _apply,_check

# --------------------------------------------------------------------------
# Tarefas agendadas
# --------------------------------------------------------------------------
def sched_root(): return os.path.join(os.getenv("WINDIR") or r"C:\Windows", "System32", "Tasks")
def sched_task_file(path): return os.path.join(sched_root(), *path.strip("\\").split("\\"))

def sched_enabled(xml_bytes):
    """Lê do arquivo da tarefa se ela está ligada (o texto do schtasks muda com o idioma do Windows)."""
    text = xml_bytes.decode("utf-16" if xml_bytes[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "replace")
    m = re.search(r"<Settings>(.*?)</Settings>", text, re.S)
    return not (m and re.search(r"<Enabled>\s*false\s*</Enabled>", m.group(1), re.I))

def sched_find(patterns):
    """{caminho: ligada?} das tarefas cujo nome bate com algum padrão. As da Microsoft nunca entram."""
    root = sched_root(); out = {}
    for folder, dirs, names in os.walk(root):
        if folder == root: dirs[:] = [d for d in dirs if d.lower() != "microsoft"]
        for n in names:
            if not any(fnmatch.fnmatch(n.lower(), p.lower()) for p in patterns): continue
            full = os.path.join(folder, n)
            try:
                with open(full, "rb") as f: out["\\" + os.path.relpath(full, root).replace(os.sep, "\\")] = sched_enabled(f.read())
            except OSError: pass
    return out

def sched_set_enabled(path, on): return run(["schtasks", "/Change", "/TN", path, "/ENABLE" if on else "/DISABLE"], timeout=30)[0] == 0

def vendor_ops(services=(), sched=(), regs=None):
    """Ajuste de fabricante: serviços [(nome, tipo de início)], tarefas agendadas [padrões] e registro (função que devolve as opções deste PC).
    Só mexe no que existe. check() devolve None quando não há nada aqui para mudar."""
    def regs_now(): return regs() if regs else []
    def _apply(log):
        changed = failures = 0
        for path, name, kind, value in regs_now():
            existed, cur = reg_get(path, name)
            if existed and cur == value: continue
            JOURNAL.record_reg(path, name, kind, value); ok = reg_set(path, name, kind, value)
            log(("aplicado    " if ok else "falhou      ") + f"{path}\\{name}"); changed += ok; failures += not ok
        for name, target in services:
            cur = svc_start_type(name)
            if cur is None or cur == target or cur == 4: continue   # já desativado continua desativado
            JOURNAL.record_service(name, cur); ok = svc_set_start(name, target)
            if ok and target == 4: run(["sc", "stop", name], timeout=25)
            log(("aplicado    " if ok else "falhou      ") + f"serviço {name}"); changed += ok; failures += not ok
        for path, on in sched_find(sched).items() if sched else ():
            if not on: continue
            JOURNAL.record_schtask(path); ok = sched_set_enabled(path, False)
            log(("desligada   " if ok else "falhou      ") + f"tarefa {path}"); changed += ok; failures += not ok
        if failures: return False, f"{changed} mudanças feitas; {failures} falharam."
        return True, f"{changed} {'mudança feita' if changed == 1 else 'mudanças feitas'}." if changed else "Nada precisou ser mudado neste PC."
    def _check():
        done = [cur[0] and cur[1] == v for p, n, _, v in regs_now() for cur in [reg_get(p, n)]]
        done += [cur in (target, 4) for name, target in services for cur in [svc_start_type(name)] if cur is not None]
        if sched: done += [not on for on in sched_find(sched).values()]
        return all(done) if done else None
    return _apply, _check

def refresh_user_settings():
    """Passa ao Windows o que está no registro (mouse, animações, teclas de acessibilidade). Sem isso, só valeria depois de sair da conta e entrar."""
    if not IS_WIN: return
    spi = ctypes.windll.user32.SystemParametersInfoW; spi.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
    def num(path, name, default):
        try: return int(reg_get(path, name)[1])
        except (TypeError, ValueError): return default
    mouse = r"HKCU\Control Panel\Mouse"; spi(0x0004, 0, (ctypes.c_int * 3)(num(mouse, "MouseThreshold1", 6), num(mouse, "MouseThreshold2", 10), num(mouse, "MouseSpeed", 1)), 0)   # SPI_SETMOUSE
    desk = r"HKCU\Control Panel\Desktop"; spi(0x006B, num(desk, "MenuShowDelay", 400), None, 0)   # SPI_SETMENUSHOWDELAY
    ok, mask = reg_get(desk, "UserPreferencesMask")
    if ok and isinstance(mask, (bytes, bytearray)) and len(mask) >= 8:
        bits = int.from_bytes(mask[:8], "little")
        for b in (1, 2, 3, 4, 5, 7, 9, 10, 11, 12, 13, 18, 31, 33): spi(0x1001 + 2 * b, 0, bits >> b & 1, 0)   # cada efeito tem um bit na máscara e um SPI_SET na mesma ordem
    acc = r"HKCU\Control Panel\Accessibility"
    for get, sub, default, extra in ((0x003A, "StickyKeys", 510, 0), (0x0034, "ToggleKeys", 62, 0), (0x0032, "Keyboard Response", 126, 4)):
        st = (wintypes.DWORD * (2 + extra))(); st[0] = ctypes.sizeof(st)
        if spi(get, st[0], st, 0): st[1] = num(f"{acc}\\{sub}", "Flags", default); spi(get + 1, st[0], st, 0)
    for area in ("ImmersiveColorSet", "WindowMetrics", "TraySettings"):   # WM_SETTINGCHANGE para todas as janelas; não espera as travadas
        ctypes.windll.user32.SendMessageTimeoutW(wintypes.HWND(0xFFFF), 0x001A, 0, ctypes.c_wchar_p(area), 0x0002, 200, None)

def user_ops(ops, done_msg):
    """reg_ops para ajustes que o Windows só relê quando é avisado."""
    apply, check = reg_ops(ops, done_msg)
    def _apply(log): r = apply(log); refresh_user_settings(); return r
    return _apply, check

def reg_ops(ops,done_msg):
    def _apply(log):
        failures=0
        for path,name,kind,value in ops:
            JOURNAL.record_reg(path,name,kind,value); ok=reg_set(path,name,kind,value); shown=hex(value) if kind=="dword" and isinstance(value,int) else value
            log(("aplicado    " if ok else "falhou      ")+f"{path}\\{name} = {shown}"); failures+=int(not ok)
        return (False,f"{failures} alteração(ões) não puderam ser gravadas.") if failures else (True,done_msg)
    def _check():
        for path,name,kind,value in ops:
            existed,cur=reg_get(path,name)
            if not existed or cur!=value: return False
        return True
    return _apply,_check


RESTORE_POINT_PS = r"""
function U { @(Get-ComputerRestorePoint -ErrorAction SilentlyContinue) | Sort-Object SequenceNumber | Select-Object -Last 1 }
$a = U; Checkpoint-Computer -Description 'PC Turbo' -RestorePointType MODIFY_SETTINGS -ErrorAction Stop -WarningAction SilentlyContinue; $b = U
if ($b -and (-not $a -or $b.SequenceNumber -ne $a.SequenceNumber)) { 'CRIADO'; exit }
if ($b) { $d = [Management.ManagementDateTimeConverter]::ToDateTime($b.CreationTime); if ($d -gt (Get-Date).AddHours(-25)) { 'RECENTE=' + $d.ToString('dd/MM HH:mm'); exit } }
'NAO'
"""

def create_restore_point(log):
    if not is_admin(): return False,"Execute como administrador."
    # Não habilita a Proteção do Sistema silenciosamente: isso muda uma política do
    # usuário e pode consumir espaço em disco. O ponto só é criado se ela já estiver ativa.
    # O Windows recusa um segundo ponto em 24 horas só com um aviso (código 0): confere pelo número do último ponto.
    code,out=ps(RESTORE_POINT_PS,240); last=(out or "").strip().splitlines()[-1:] or [""]
    if code==0 and last[0]=="CRIADO": return True,"Ponto de restauração criado."
    if code==0 and last[0].startswith("RECENTE="): return True,f"O Windows só cria um ponto a cada 24 horas. Continua valendo o de {last[0][8:]}."
    log(f"atenção     Checkpoint-Computer: {out}")
    return False,"O Windows não criou o ponto. Verifique a Proteção do Sistema e se já existe um ponto recente."

ULTIMATE_GUID="e9a42b02-d5df-448d-aa00-03f14749eb61"
GUID_RE=re.compile(r"(?i)\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")

def active_scheme():
    code,out=run(["powercfg","/getactivescheme"]); m=GUID_RE.search(out or ""); guid=m.group(0) if m else ""; m2=re.search(r"\(([^)]*)\)",out or "")
    return guid,(m2.group(1) if m2 else "Não identificado")

def power_scheme_exists(guid):
    if not guid: return False
    code,out=run(["powercfg","/list"],timeout=20); return code==0 and guid.lower() in(out or "").lower()

def duplicate_scheme(guid):
    code,out=run(["powercfg","-duplicatescheme",guid],timeout=30)
    if code!=0: return None
    m=GUID_RE.search(out or ""); return m.group(0) if m else None

def power_setting_value(subgroup,setting,scheme="SCHEME_CURRENT"):
    # /qh mostra também as configurações escondidas (o Unpark é uma delas: com /query a leitura vinha vazia).
    code,out=run(["powercfg","/qh",scheme,subgroup,setting],timeout=20)
    if code!=0 or not out: code,out=run(["powercfg","/query",scheme,subgroup,setting],timeout=20)
    if code!=0 or not out: return None,None
    return parse_power_values(out)

def parse_power_values(out):
    """(CA, CC) da saída do powercfg. Os dois valores atuais são sempre as duas últimas linhas "...: 0x...",
    em qualquer idioma (o texto em português vem com acentos estragados e não dá para confiar no rótulo)."""
    def parse_index(patterns):
        for pattern in patterns:
            m=re.search(pattern+r"\s*:\s*(?:0x)?([0-9A-Fa-f]+)",out,re.I)
            if m:
                try: return int(m.group(1),16)
                except ValueError: pass
        return None
    ac=parse_index((
        r"Current AC Power Setting Index",
        r"Índice\s+(?:(?:da|de)\s+)?configura[cç][ãa]o\s+de\s+energia\s+atual\s+de\s+(?:CA|AC)",
    ))
    dc=parse_index((
        r"Current DC Power Setting Index",
        r"Índice\s+(?:(?:da|de)\s+)?configura[cç][ãa]o\s+de\s+energia\s+atual\s+de\s+(?:CC|DC)",
    ))
    if ac is None or dc is None:
        vals=re.findall(r":\s*0x([0-9A-Fa-f]+)\s*$",out,re.M)
        if len(vals)>=2: ac,dc=int(vals[-2],16),int(vals[-1],16)
    return ac,dc

def _ultimate_target_guid():
    saved=SETTINGS.get("ultimate_scheme_guid")
    if saved and power_scheme_exists(saved): return saved
    target=ULTIMATE_GUID if power_scheme_exists(ULTIMATE_GUID) else duplicate_scheme(ULTIMATE_GUID)
    if target: save_settings(ultimate_scheme_guid=target)
    return target

def power_max(log):
    old_guid,_=active_scheme()
    usb_sub="2a737441-1930-4402-8d77-b2bebba308a3"; usb_set="48e6b7a6-50f5-4782-a5d4-53bb8f07e226"
    cpu_sub="54533251-82be-4824-96c1-47b60b740d00"; cpu_set="893dee8e-2bef-41e0-89c6-b55d0929964c"
    old_scheme=old_guid or "SCHEME_CURRENT"
    ac,dc=power_setting_value(usb_sub,usb_set,old_scheme); cpu_ac,cpu_dc=power_setting_value(cpu_sub,cpu_set,old_scheme)
    if old_guid:
        JOURNAL.record_power(old_guid,[
            {"subgroup":usb_sub,"setting":usb_set,"old_ac":ac,"old_dc":dc},
            {"subgroup":cpu_sub,"setting":cpu_set,"old_ac":cpu_ac,"old_dc":cpu_dc},
        ])
    target=_ultimate_target_guid()
    if not target: return False,"Não foi possível localizar ou criar o plano Desempenho Máximo."
    # O plano alvo também é alterado. Registra seus valores para o rollback completo.
    target_usb_ac,target_usb_dc=power_setting_value(usb_sub,usb_set,target)
    target_cpu_ac,target_cpu_dc=power_setting_value(cpu_sub,cpu_set,target)
    JOURNAL.record_power_setting(usb_sub,usb_set,target_usb_ac,target_usb_dc,target)
    JOURNAL.record_power_setting(cpu_sub,cpu_set,target_cpu_ac,target_cpu_dc,target)
    # O Unpark vale só para o plano em que foi aplicado: se já estava ligado, vai junto para o plano novo.
    park_set="0cc5b647-c1df-4637-891a-dec35c318583"; keep_park=power_setting_value(cpu_sub,park_set,old_scheme)==(100,100)
    if keep_park: JOURNAL.record_power_setting(cpu_sub,park_set,*power_setting_value(cpu_sub,park_set,target),target)
    code,_=run(["powercfg","/setactive",target])
    if code!=0: return False,"O Windows não conseguiu ativar o plano Desempenho Máximo."
    ok=True
    if keep_park:
        for flag in ("/setacvalueindex","/setdcvalueindex"): ok=(run(["powercfg",flag,target,cpu_sub,park_set,"100"])[0]==0) and ok
    for args in (["powercfg","/setacvalueindex",target,usb_sub,usb_set,"0"],["powercfg","/setdcvalueindex",target,usb_sub,usb_set,"0"],["powercfg","/setacvalueindex",target,cpu_sub,cpu_set,"100"],["powercfg","/setdcvalueindex",target,cpu_sub,cpu_set,"100"],["powercfg","/setactive",target]):
        ok=(run(args)[0]==0) and ok
    _,name2=active_scheme()
    return (True,f"Plano de energia ativo: {name2}") if ok else (False,"O plano foi ativado, mas uma ou mais configurações de energia falharam.")

def power_check():
    guid,name=active_scheme(); saved=SETTINGS.get("ultimate_scheme_guid")
    targets={ULTIMATE_GUID.lower()}
    if saved: targets.add(str(saved).lower())
    # Uma cópia do Desempenho Máximo feita por outro programa (ou numa versão antiga) tem outro GUID: vale pelo nome.
    named=bool(re.search(r"desempenho m.ximo|ultimate performance",str(name or ""),re.I))
    return bool(guid) and (guid.lower() in targets or named) and power_scheme_exists(guid)

def network_bytes():
    """Bytes que a placa ligada à internet já recebeu (contador de 32 bits: volta ao zero a cada 4 GB). None se não der para ler."""
    if not IS_WIN: return None
    try:
        api = ctypes.windll.iphlpapi; index = ctypes.c_ulong()
        if api.GetBestInterface(ctypes.c_ulong(0x01010101), ctypes.byref(index)): return None
        row = bytearray(860); struct.pack_into("<I", row, 512, index.value)   # MIB_IFROW: o número da placa fica no byte 512
        buf = (ctypes.c_char * 860).from_buffer(row)
        if api.GetIfEntry(buf): return None
        return struct.unpack_from("<I", row, 552)[0]   # dwInOctets
    except (OSError, AttributeError): return None

def human(n):
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if abs(n) < 1024: return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024.0
    return f"{n:.1f} PB"

def _protected_paths():
    """Pastas que a limpeza nunca pode tocar: dados do PC Turbo e a pasta de extração do PyInstaller."""
    paths = [DATA_DIR, getattr(sys, "_MEIPASS", None)]
    return {os.path.normcase(os.path.abspath(p)) for p in paths if p}

def purge_dir(path, log, label=None):
    items = freed = 0
    # Caminho vazio/relativo (ex.: LOCALAPPDATA ausente) apagaria pastas do diretório atual.
    if not path or not os.path.isabs(path) or not os.path.isdir(path): return 0, 0
    label = label or path
    if SIM: log(f"[simulação] nada foi apagado em {label}"); return 0, 0
    home = os.getenv("USERPROFILE") or os.path.expanduser("~")
    if not _plain_path(home if _within(path, home) else os.path.splitdrive(os.path.abspath(path))[0] + os.sep, path):
        log(f"ignorado    {label}: a pasta é um link para outro lugar (nada foi apagado)"); return 0, 0
    protected = _protected_paths()
    for entry in os.listdir(path):
        full = os.path.join(path, entry)
        if os.path.normcase(os.path.abspath(full)) in protected: continue
        if os.path.isdir(full) and _is_link(full): continue
        try:
            if os.path.isfile(full) or os.path.islink(full):
                size = os.path.getsize(full); os.remove(full); items += 1; freed += size
            elif os.path.isdir(full):
                size = 0
                for r, _, fs in os.walk(full):
                    for fn in fs:
                        try: size += os.path.getsize(os.path.join(r, fn))
                        except OSError: pass
                shutil.rmtree(full, ignore_errors=True)
                if not os.path.exists(full): items += 1; freed += size
        except Exception: pass
    log(f"limpo       {label} — {items} itens, {human(freed)}")
    if freed > 0: record_freed(freed)
    return items, freed

def record_freed(n):
    """Soma o espaço liberado pelas limpezas, para o histórico da tela Início."""
    try: save_settings(freed_total=int(SETTINGS.get("freed_total") or 0) + int(n))
    except Exception: pass

def history_numbers(actions, freed_total):
    """Só o que já aconteceu: espaço liberado, mudanças anotadas e quantas ainda dá para desfazer."""
    changes = sum(int(a.get("entries") or 0) for a in actions)
    undoable = sum(int(a.get("entries") or 0) for a in actions if a.get("status") not in ("restored", "running"))
    return {"freed": int(freed_total or 0), "changes": changes, "undoable": undoable, "runs": len(actions)}

def clean_temp(log):
    ti, tf = clean_temp_count(log)
    return True, f"{ti} itens removidos, {human(tf)} liberados."

AUTO_CLEAN_TASK = "PC Turbo - limpeza semanal"

def auto_clean_set(exe, on):
    """Liga/desliga a tarefa agendada do Windows que roda "PC Turbo --auto-clean" toda segunda ao meio-dia. Devolve True se deu certo."""
    # /RL HIGHEST: o .exe exige administrador, e sem isso a tarefa era recusada pelo Windows na hora marcada
    if on: code, _ = run(["schtasks", "/Create", "/RL", "HIGHEST", "/TN", AUTO_CLEAN_TASK, "/TR", f'"{exe}" --auto-clean', "/SC", "WEEKLY", "/D", "MON", "/ST", "12:00", "/F"], timeout=30)
    else:
        code, _ = run(["schtasks", "/Delete", "/TN", AUTO_CLEAN_TASK, "/F"], timeout=30)
        if code and run(["schtasks", "/Query", "/TN", AUTO_CLEAN_TASK], timeout=30)[0]: code = 0   # já não existia
    return code == 0

def auto_clean_due(last_iso, now, days=8):
    """True se a última limpeza automática foi há mais de `days` dias (ou nunca): o PC estava desligado na hora marcada."""
    try: return (now - datetime.fromisoformat(last_iso)).days >= days
    except (TypeError, ValueError): return True

def clean_temp_count(log):
    """Limpa as pastas de temporários e devolve (itens, bytes)."""
    ti = tf = 0
    for path, label in [(tempfile.gettempdir(), "temporários do usuário"), (os.path.join(os.getenv("WINDIR", r"C:\Windows"), "Temp"), "temporários do Windows"), (os.path.join(os.getenv("LOCALAPPDATA", ""), "Microsoft", "Windows", "INetCache"), "cache da internet"), (os.path.join(os.getenv("LOCALAPPDATA", ""), "CrashDumps"), "despejos de falha")]:
        i, f = purge_dir(path, log, label); ti += i; tf += f
    return ti, tf

def wu_busy():
    """True se o Windows Update está trabalhando ou espera reinício (aí o cache não pode ser apagado)."""
    if "RebootRequired" in reg_subkeys(r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update"): return True
    if "RebootPending" in reg_subkeys(r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing"): return True
    return any(svc_running(s) != "Stopped" for s in ("wuauserv", "bits", "TrustedInstaller"))   # sem leitura = trata como ocupado

def clean_system(log):
    note=""; ti=tf=0; win=os.getenv("WINDIR",r"C:\Windows")
    paths=[
        (os.path.join(os.getenv("LOCALAPPDATA",""),"D3DSCache"),"cache de shaders DirectX"),
        (os.path.join(os.getenv("LOCALAPPDATA",""),"NVIDIA","DXCache"),"cache NVIDIA DX"),
        (os.path.join(os.getenv("LOCALAPPDATA",""),"NVIDIA","GLCache"),"cache NVIDIA GL"),
        (os.path.join(os.getenv("LOCALAPPDATA",""),"AMD","DxCache"),"cache AMD DX"),
    ]
    for path,label in paths:
        i,f=purge_dir(path,log,label); ti+=i; tf+=f
    if is_admin():
        # Nunca para o Windows Update: apagar o cache no meio de um download/instalação pode corromper a atualização.
        if wu_busy(): note=" Os downloads do Windows Update ficaram: ele está ligado ou espera um reinício."; log("ignorado    cache do Windows Update: há atualização em andamento ou reinício pendente")
        else:
            i,f=purge_dir(os.path.join(win,"SoftwareDistribution","Download"),log,"cache de downloads do Windows Update"); ti+=i; tf+=f
        run(["ipconfig","/flushdns"])   # a Lixeira NÃO é esvaziada: seria irreversível e inesperado
    return True,f"{ti} itens removidos, {human(tf)} liberados.{note}"

def network_tune(log):
    base=r"HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"; failures=0
    for sub in reg_subkeys(base):
        path=base+"\\"+sub
        for name in ("TcpAckFrequency","TCPNoDelay"):
            JOURNAL.record_reg(path,name,"dword",1)
            if not reg_set(path,name,"dword",1): failures+=1
    mm=r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"
    JOURNAL.record_reg(mm,"NetworkThrottlingIndex","dword",0xFFFFFFFF)
    if not reg_set(mm,"NetworkThrottlingIndex","dword",0xFFFFFFFF): failures+=1
    for args in (["netsh","int","tcp","set","heuristics","disabled"],["netsh","int","tcp","set","global","autotuninglevel=normal"],["netsh","int","tcp","set","global","ecncapability=disabled"],["netsh","int","tcp","set","global","rss=enabled"],["netsh","int","tcp","set","supplemental","template=internet","congestionprovider=cubic"]):
        code,_=run(args,timeout=40)
        if code!=0: failures+=1; log(f"atenção     comando de rede retornou {code}: {' '.join(args)}")
    run(["ipconfig","/flushdns"])
    return (False,f"Ajustes de rede concluídos com {failures} falhas.") if failures else (True,"Ajustes de rede aplicados.")

def network_check():
    ok,v=reg_get(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile","NetworkThrottlingIndex")
    if not(ok and v==0xFFFFFFFF): return False
    subs=reg_subkeys(r"HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces")
    if not subs: return None
    for sub in subs:
        path="HKLM\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters\\Interfaces\\"+sub
        for name in ("TcpAckFrequency","TCPNoDelay"):
            ex,cur=reg_get(path,name)
            if not ex or cur!=1: return False
    return True

def steam_path():
    for path, name in [(r"HKCU\Software\Valve\Steam", "SteamPath"), (r"HKLM\SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"), (r"HKLM\SOFTWARE\Valve\Steam", "InstallPath")]:
        ok, v = reg_get(path, name)
        if ok and v and is_local_path(v) and os.path.isdir(v): return v.replace("/", "\\")
    return None

def steam_libraries():
    sp = steam_path(); libs = []
    if not sp: return libs
    libs.append(sp)
    vdf = os.path.join(sp, "steamapps", "libraryfolders.vdf")
    try:
        with open(vdf, "r", encoding="utf-8", errors="replace") as f:
            for m in re.finditer(r'"path"\s+"([^"]+)"', f.read()):
                p = m.group(1).replace("\\\\", "\\")
                if is_local_path(p) and os.path.isdir(p): libs.append(p)
    except Exception: pass
    return libs

def cs2_dir():
    for lib in steam_libraries():
        p = os.path.join(lib, "steamapps", "common", "Counter-Strike Global Offensive")
        if os.path.isdir(p): return p
    return None

SERVICE_CATALOG[:] = [e for e in SERVICE_CATALOG if e[0] not in set(CUSTOM.get("hidden_services", []))]

AUTOEXEC = """// autoexec.cfg gerado pelo PC Turbo
fps_max 0
fps_max_ui 120
engine_no_focus_sleep 0
cl_disablehtmlmotd 1
cl_showfps 0
cl_autohelp 0
cl_showhelp 0
cl_join_advertise 2
r_drawtracers_firstperson 0
mm_dedicated_search_maxping 60
cl_updaterate 128
cl_cmdrate 128
rate 786432
host_writeconfig
"""
LAUNCH_OPTIONS = "-novid -nojoy -high -fullscreen +exec autoexec"

CS2_HEADER = "// autoexec.cfg gerado pelo PC Turbo"

def cs2_launch_options(): return CUSTOM.get("cs2_launch") or LAUNCH_OPTIONS

def cs2_autoexec_text():
    """Texto efetivo do autoexec: o personalizado (se houver) ou o padrão; sempre com o cabeçalho de identificação."""
    txt = CUSTOM.get("cs2_autoexec") or AUTOEXEC
    if CS2_HEADER not in txt: txt = CS2_HEADER + "\n" + txt
    return txt.rstrip("\n") + "\n"


def cs2_config(log):
    d=cs2_dir()
    if not d: return False,"Counter-Strike 2 não foi encontrado."
    cfg_dir=os.path.join(d,"game","csgo","cfg"); target=os.path.join(cfg_dir,"autoexec.cfg")
    try:
        if not no_links(d,os.path.join(d,"game"),os.path.join(d,"game","csgo"),cfg_dir,target): return False,"A pasta do Counter-Strike 2 tem um link para outro lugar. Por segurança, nada foi gravado."
        os.makedirs(cfg_dir,exist_ok=True); JOURNAL.record_file(target)
        with open(target,"w",encoding="utf-8") as f: f.write(cs2_autoexec_text())
        log(f"arquivo     {target}")
    except Exception as e: return False,f"Erro: {e}"
    return True,f"autoexec.cfg criado. Opções de inicialização sugeridas: {cs2_launch_options()}"

def cs2_config_check():
    d = cs2_dir()
    if not d: return None
    target=os.path.join(d, "game", "csgo", "cfg", "autoexec.cfg")
    try:
        with open(target,"r",encoding="utf-8",errors="replace") as f: content=f.read()
        want = {l.strip() for l in cs2_autoexec_text().splitlines() if l.strip() and not l.strip().startswith("//")}
        have = {l.strip() for l in content.replace("\r\n", "\n").splitlines()}
        return CS2_HEADER in content and want <= have   # tolera linhas extras que o usuário tenha acrescentado
    except OSError:
        return False

CS2_IFEO = r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options\cs2.exe\PerfOptions"
LAYERS = r"HKCU\Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers"

def cs2_priority(log):
    failures=0
    for name,value in (("CpuPriorityClass",3),("IoPriority",3)):
        JOURNAL.record_reg(CS2_IFEO,name,"dword",value)
        if not reg_set(CS2_IFEO,name,"dword",value): failures+=1
    d=cs2_dir()
    if d:
        exe=os.path.join(d,"game","bin","win64","cs2.exe")
        if os.path.exists(exe):
            JOURNAL.record_reg(LAYERS,exe,"sz","~ DISABLEDXMAXIMIZEDWINDOWEDMODE")
            if not reg_set(LAYERS,exe,"sz","~ DISABLEDXMAXIMIZEDWINDOWEDMODE"): failures+=1
    if failures: return False,"Uma ou mais alterações do perfil do CS2 falharam."
    return True,"cs2.exe ajustado."

def cs2_priority_check():
    ok1,v1=reg_get(CS2_IFEO,"CpuPriorityClass"); ok2,v2=reg_get(CS2_IFEO,"IoPriority")
    if not(ok1 and v1==3 and ok2 and v2==3): return False
    d=cs2_dir()
    if d:
        exe=os.path.join(d,"game","bin","win64","cs2.exe")
        if os.path.exists(exe):
            ok,v=reg_get(LAYERS,exe)
            if ok and v: return "DISABLEDXMAXIMIZEDWINDOWEDMODE" in str(v)
            return False
    return True


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
