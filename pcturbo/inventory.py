# -*- coding: utf-8 -*-
"""Inicialização (StartupApproved), drivers e a busca (Ctrl+K)."""
from .core import *  # noqa: F401,F403
from .system import *  # noqa: F401,F403
from .tasks import *  # noqa: F401,F403
from .diagnostics import *  # noqa: F401,F403

# --------------------------------------------------------------------------
# Inicialização (StartupApproved)
# --------------------------------------------------------------------------
# Renomear o valor dentro de "Run" NÃO impede a execução: o Windows roda todos os valores
# dessa chave, seja qual for o nome. O Gerenciador de Tarefas desativa itens gravando um
# valor binário em StartupApproved\Run (byte 0 ímpar = desativado). Fazemos o mesmo.
RUN_KEYS = (r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run", r"HKLM\Software\Microsoft\Windows\CurrentVersion\Run",
            r"HKLM\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run")   # 3ª: programas de 32 bits
STARTUP_APPROVED = {
    RUN_KEYS[0]: r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run",
    RUN_KEYS[1]: r"HKLM\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run",
    RUN_KEYS[2]: r"HKLM\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run32",
}
LEGACY_PREFIX = "Disabled_"   # convenção antiga (4.x): não desativava de fato

def startup_flag_bytes(enabled):
    """12 bytes no formato do StartupApproved: 02.. = ativado; 03.. + FILETIME = desativado."""
    if enabled: return bytes([2]) + bytes(11)
    ft = int((time.time() + 11644473600) * 10_000_000)
    return bytes([3, 0, 0, 0]) + ft.to_bytes(8, "little")

def startup_is_disabled(run_key, name):
    key = STARTUP_APPROVED.get(run_key)
    if not key: return False
    ok, val = reg_get(key, name)
    return bool(ok and isinstance(val, (bytes, bytearray)) and len(val) >= 1 and (val[0] & 1))

def startup_set_enabled(run_key, name, enabled):
    key = STARTUP_APPROVED.get(run_key)
    return bool(key) and reg_set_raw(key, name, KINDS["binary"], startup_flag_bytes(enabled))

def startup_items():
    items = []
    for loc in RUN_KEYS:
        for it in reg_values(loc):
            name = it["name"]; legacy = name.startswith(LEGACY_PREFIX)
            original = name[len(LEGACY_PREFIX):] if legacy else name
            items.append({"name": name, "original": original, "value": it["value"], "kind": it["kind"],
                          "location": loc, "legacy": legacy,
                          "disabled": legacy or startup_is_disabled(loc, name)})
    return items

def startup_executable(command):
    """Extrai o primeiro executável de um comando Run sem executar o programa."""
    text = os.path.expandvars(str(command or "")).strip()
    quoted = re.match(r'"([^"\r\n]+?\.exe)"', text, re.I)
    if quoted: return quoted.group(1).strip() if is_local_path(quoted.group(1).strip()) and os.path.isfile(quoted.group(1).strip()) else ""
    if not is_local_path(text): return ""
    for m in re.finditer(r"\.exe(?=\s|$)", text, re.I):   # sem aspas o caminho pode ter espaço: C:\\Program Files\\x\\app.exe --opção
        if os.path.isfile(text[:m.end()]): return text[:m.end()]
    return ""

# Só orienta a coluna da tela; quem decide é o usuário, e "Ver antes" mostra a assinatura do arquivo.
STARTUP_KEEP = re.compile(r"securityhealth|defender|antivirus|avast|\bavg|avira|kaspersky|mcafee|norton|bitdefender|\beset|malwarebytes|realtek|\brt(hd|k)|audio|synaptics|\bsyntp|\betd|touchpad|bluetooth", re.I)
STARTUP_OFF = re.compile(r"steam|epicgames|discord|spotify|teams|msedge|microsoftedge|chrome|firefox|brave|\bopera|vivaldi|skype|whatsapp|telegram|slack|\bzoom|adobe|acrobat|ccleaner|torrent|battle\.?net|eadesktop|"
                         r"ubisoft|uplay|\briot|gog ?galaxy|nvidia|\bamd|radeon|\bintel|logitech|lghub|razer|corsair|itunes|notion|\bclaude|docker|overwolf", re.I)

def startup_advice(item):
    """"off" = programa conhecido que pode parar de abrir sozinho; "keep" = proteção ou peça do PC; "ask" = o usuário precisa olhar."""
    text = f"{item.get('original', item['name'])} {ntpath.basename(startup_executable(item.get('value', '')) or '')}"
    return "keep" if STARTUP_KEEP.search(text) else "off" if STARTUP_OFF.search(text) else "ask"

def driver_needs_care(d):
    """BIOS e firmware: a troca não pode ser interrompida."""
    return str(d.get("cls", "")).lower() == "firmware" or bool(re.search(r"\bbios\b|firmware", f"{d.get('name', '')} {d.get('title', '')}", re.I))

def display_icon_path(value):
    """Caminho do DisplayIcon do registro, nos formatos que os instaladores usam:
    "C:\\x\\app.exe",0  ·  "C:\\x\\app.exe,0"  ·  C:\\Program Files\\x\\app.exe  ·  %ProgramFiles%\\x\\app.ico."""
    text = os.path.expandvars(str(value or "")).strip()
    text = re.sub(r",\s*-?\d+\s*$", "", text).strip().strip('"').strip()   # tira o índice do ícone e as aspas
    text = re.sub(r",\s*-?\d+\s*$", "", text).strip()                      # índice que estava dentro das aspas
    if not re.search(r"\.(exe|ico)$", text, re.I): return ""   # .dll daria o ícone genérico de biblioteca
    return text if is_local_path(text) and os.path.isfile(text) else ""

def icon_png_for_file(exe):
    """PNG (cache) do ícone de um .exe, .dll ou .ico, extraído pelo próprio Windows."""
    if not IS_WIN or not exe or not is_local_path(exe): return ""
    try:
        os.makedirs(STARTUP_ICON_CACHE, exist_ok=True)
        key = hashlib.sha1((os.path.normcase(exe) + str(os.path.getmtime(exe))).encode("utf-8", "replace")).hexdigest()
        target = os.path.join(STARTUP_ICON_CACHE, "safe2_" + key + ".png")
        if not no_links(DATA_DIR, STARTUP_ICON_CACHE, target): return ""
        if os.path.isfile(target) and os.path.getsize(target) > 64: return target
        # Não passamos o caminho depois de -Command: o PowerShell pode tratar
        # tokens posteriores como comandos e abrir o aplicativo. Variáveis de
        # ambiente deixam a chamada somente leitura e sem ambiguidade.
        script = ("Add-Type -AssemblyName System.Drawing; "
                  "$source=[Environment]::GetEnvironmentVariable('PC_TURBO_ICON_SOURCE'); "
                  "$dest=[Environment]::GetEnvironmentVariable('PC_TURBO_ICON_TARGET'); "
                  "$i=[System.Drawing.Icon]::ExtractAssociatedIcon($source); "
                  "if($i){$b=$i.ToBitmap();$b.Save($dest,[System.Drawing.Imaging.ImageFormat]::Png);$b.Dispose();$i.Dispose()}")
        env = os.environ.copy(); env["PC_TURBO_ICON_SOURCE"] = exe; env["PC_TURBO_ICON_TARGET"] = target
        subprocess.run([tool_path("powershell"), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                        "-Command", PS_UTF8_PREFIX + script], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=CREATE_NO_WINDOW, timeout=5, check=False)
        return target if os.path.isfile(target) and os.path.getsize(target) > 64 else ""
    except (OSError, subprocess.SubprocessError, ValueError):
        return ""

# --------------------------------------------------------------------------
# Drivers
# --------------------------------------------------------------------------
# Ícone de traço + cores (fundo, traço) por tipo de dispositivo, na paleta do programa.
_BLUE, _GREEN, _PURPLE, _ORANGE, _GRAY = ("#1B3350", "#4EA8FF"), ("#123528", "#35C77F"), ("#2E1F42", "#B98CFF"), ("#402A16", "#FFC246"), ("#252E3B", "#8A94A6")
DRIVER_KINDS = [  # (ícone, cores, palavras no nome, classes do Windows)
    ("cpu",        _BLUE,   ("processor", "processador", "cpu"),                                         ("processor",)),
    ("gpu",        _GREEN,  ("geforce", "radeon", "graphics", "gráfico", "display adapter", "video", "vídeo", "nvidia", "arc a"), ("display",)),
    ("bluetooth",  _BLUE,   ("bluetooth",),                                                              ("bluetooth",)),
    ("wifi",       _BLUE,   ("wi-fi", "wifi", "wireless", "802.11", "wlan"),                             ()),
    ("ethernet",   _BLUE,   ("ethernet", "gbe", "lan ", "network", "rede"),                              ("net",)),
    ("audio",      _ORANGE, ("audio", "áudio", "sound", "som", "speaker", "headphone", "microphone", "microfone"), ("media", "audioendpoint")),
    ("camera",     _ORANGE, ("camera", "câmera", "webcam", "imaging"),                                   ("image", "camera")),
    ("mouse",      _GREEN,  ("mouse", "touchpad", "trackpad"),                                           ("mouse",)),
    ("teclado",    _GREEN,  ("keyboard", "teclado"),                                                     ("keyboard",)),
    ("usb",        _PURPLE, ("usb", "thunderbolt"),                                                      ("usb",)),
    ("disco",      _BLUE,   ("nvme", "ssd", "sata", "ahci", "raid", "disk", "disco", "storage"),          ("diskdrive", "scsiadapter", "hdc")),
    ("sistema",    _BLUE,   ("monitor",),                                                                ("monitor",)),
    ("impressora", _GRAY,   ("printer", "impressora"),                                                   ("printer", "printqueue")),
    ("desempenho", _ORANGE, ("power", "energia", "battery", "bateria", "acpi"),                          ("battery",)),
    ("placa",      _PURPLE, ("chipset", "smbus", "pci", "lpc", "management engine", "serial io", "thermal", "legacy", "system"), ("system", "ports")),
]

def driver_kind(d):
    """Escolhe ícone e cores de um driver pelo nome e pela classe (o WMI devolve a classe em maiúsculas)."""
    name, cls = str(d.get("name", "")).lower(), str(d.get("cls", "")).lower()
    for key, colors, words, classes in DRIVER_KINDS:
        if any(w in name for w in words): return (key,) + colors
    for key, colors, words, classes in DRIVER_KINDS:
        if cls in classes: return (key,) + colors
    return ("drivers",) + _GRAY

# Palavras que as pessoas usam para chegar em cada tela (além do nome dela).
PAGE_SYNONYMS = {
    "inicio": "home começo acelerar um clique velocimetro nota",
    "painel": "dashboard visao geral resumo cpu ram memoria verificar",
    "diagnostico": "problema erro dispositivo antivirus defender virus seguranca windows update atualizacoes relatorio suporte reparar consertar",
    "programas": "apps aplicativos instalar desinstalar remover winget atualizar backup formatar",
    "desempenho": "otimizacoes performance acelerar rapido lento energia processador",
    "jogos": "game games fps cs2 counter strike gamer jogar",
    "gpu": "gpu video nvidia amd radeon geforce intel placa grafica driver",
    "rede": "internet wifi ping latencia dns conexao",
    "servicos": "services telemetria segundo plano",
    "inicializacao": "startup boot ligar programas que abrem com o windows",
    "drivers": "driver atualizar placa de video atualizacoes windows update",
    "sistema": "windows privacidade configuracoes",
    "limpeza": "lixo temporarios espaco disco cache arquivos",
    "restauracao": "desfazer voltar backup ponto de restauracao historico",
    "sobre": "versao autor criador novidades contato licenca",
}

def norm_text(s):
    """Minúsculas, sem acento e com espaços simples: 'Restauração' e 'restauracao' viram a mesma coisa."""
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()

def build_search_items(tasks, services):
    """Tudo o que a busca acha: as telas, os ajustes, os serviços e duas ações. Sem a ação de abrir (a janela liga isso)."""
    labels = {k: label for k, _, label in GROUPS}
    items = [{"kind": "page", "key": k, "title": label, "where": "Tela", "icon": k, "words": PAGE_SYNONYMS.get(k, "")}
             for k, _, label in GROUPS]
    items.append({"kind": "page", "key": "diagnostico", "title": "Reparar o Windows", "where": "Diagnóstico", "icon": "ferramentas",
                  "words": "sfc dism corrompido consertar arquivos do sistema travando"})
    items.append({"kind": "page", "key": "sistema", "title": "Saúde dos discos", "where": "Sistema", "icon": "disco",
                  "words": "ssd hd hdd nvme disco temperatura desgaste vida util smart falha"})
    for key, title, where, icon, words in (
            ("diagnostico", "Dispositivos com problema", "Diagnóstico", "drivers", "erro hardware gerenciador de dispositivos driver"),
            ("diagnostico", "Proteção contra vírus", "Diagnóstico", "escudo", "antivirus defender virus ameaca seguranca verificacao"),
            ("diagnostico", "Atualizações do Windows", "Diagnóstico", "atualizar", "windows update kb correcao seguranca"),
            ("diagnostico", "Relatório do PC", "Diagnóstico", "documento", "relatorio html suporte exportar"),
            ("diagnostico", "Pacote de suporte", "Diagnóstico", "documento", "zip logs suporte ajuda"),
            ("programas", "Instalar um programa", "Programas", "busca", "instalar baixar app winget"),
            ("programas", "Desinstalar um programa", "Programas", "limpeza", "desinstalar remover tirar app"),
            ("programas", "Backup antes de formatar", "Programas", "restauracao", "backup formatar wifi impressora reinstalar"),
            ("limpeza", "Cache de navegadores e programas", "Limpeza", "limpeza", "cache navegador chrome edge firefox discord spotify teams steam limpar recibo"),
            ("limpeza", "O que ocupa espaço", "Limpeza", "disco", "espaco cheio pasta grande arquivo grande"),
            ("limpeza", "Arquivos duplicados", "Limpeza", "copias", "duplicado repetido copia igual"),
            ("diagnostico", "Som que sumiu", "Diagnóstico", "audio", "som audio mudo sem som microfone caixa fone conserto consertar"),
            ("diagnostico", "Bluetooth que não conecta", "Diagnóstico", "bluetooth", "bluetooth fone mouse controle parear conectar conserto consertar"),
            ("diagnostico", "Microsoft Store que não abre", "Diagnóstico", "loja", "loja store wsreset aplicativo download conserto consertar"),
            ("diagnostico", "Windows Update travado", "Diagnóstico", "atualizar", "windows update atualizacao travada parada erro 0x8 conserto consertar"),
            ("diagnostico", "Imagem travada ou com falhas", "Diagnóstico", "gpu", "reiniciar driver de video tela piscando preta travada artefato"),
            ("gpu", "Cache de sombreadores", "Placa de vídeo", "limpeza", "shader shaders cache jogo travando limpar"),
            ("diagnostico", "Impressão travada", "Diagnóstico", "impressora", "impressora fila travada imprimir spooler documento preso"),
            ("sistema", "Saúde da bateria", "Sistema", "bateria", "bateria notebook carga autonomia ciclos desgaste capacidade"),
            ("sistema", "Velocidade do disco", "Sistema", "disco", "velocidade disco leitura gravacao ssd hd benchmark rapido lento mb/s"),
            ("sistema", "Erros no disco (chkdsk)", "Sistema", "disco", "chkdsk check disk erro disco corrompido arquivo pasta nao abre consertar hd ssd"),
            ("rede", "Testar a conexão", "Rede", "wifi", "velocidade internet ping perda pacotes lag teste speedtest dns"),
            ("rede", "Reparar a rede", "Rede", "rede", "internet parou sem internet winsock tcp ip dns resetar consertar"),
            ("desempenho", "Perfis prontos", "Otimizações", "desempenho", "perfil jogos trabalho pc fraco lento conjunto"),
            ("restauracao", "Instalar ou atualizar o PC Turbo", "Restauração", "inicio", "instalar versao nova atualizar pc turbo"),
            ("sobre", "Relatar problema", "Sobre", "sobre", "bug erro defeito reclamar sugestao contato ajuda relato"),
            ("sobre", "Ver novidades", "Sobre", "sobre", "novidades mudou mudancas changelog versao")):
        items.append({"kind": "page", "key": key, "title": title, "where": where, "icon": icon, "words": words})
    items.append({"kind": "page", "key": "programas", "title": "Programas desatualizados", "where": "Programas", "icon": "atualizar",
                  "words": "winget atualizar atualizacoes programas apps versao nova update software"})
    items.append({"kind": "page", "key": "restauracao", "title": "Criar ponto de restauração", "where": "Restauração", "icon": "restauracao",
                  "words": "backup voltar seguranca"})
    for t in tasks:
        items.append({"kind": "task", "key": t.id, "title": t.title, "where": labels.get(t.group, t.group), "icon": t.group,
                      "words": f"{t.summary} {' '.join(t.details[:2])}"})
    for svc in services:
        items.append({"kind": "service", "key": svc[0], "title": svc[1], "where": "Serviços", "icon": "servicos",
                      "words": f"{svc[0]} {svc[2]} {svc[4]}"})
    for it in items:
        it["_title"] = norm_text(it["title"]); it["_all"] = norm_text(f"{it['title']} {it['where']} {it['words']}")
        it["_words"] = set(it["_all"].split())
    return items

def _stem(w):
    return w[:-1] if len(w) > 3 and w.endswith("s") else w

def search_items(query, items, limit=8):
    """Acha pelo nome, por sinônimo, sem acento, no singular ou plural e com um erro de digitação. Todas as palavras precisam bater."""
    q = norm_text(query)
    if not q: return []
    scored = []
    for it in items:
        score = 0
        if it["_title"].startswith(q): score += 100
        elif q in it["_title"]: score += 60
        for tok in q.split():
            st = _stem(tok)
            if st in it["_title"]: score += 20
            elif st in it["_all"]: score += 8
            elif len(st) >= 4 and difflib.get_close_matches(st, it["_title"].split(), n=1, cutoff=0.8): score += 12   # erro de digitação no nome vale mais
            elif len(st) >= 4 and difflib.get_close_matches(st, it["_words"], n=1, cutoff=0.8): score += 4
            else: score = 0; break
        if score:
            score += 3 if it["kind"] == "page" else (1 if it["kind"] == "task" else 0)
            scored.append((-score, it["title"], it))
    scored.sort(key=lambda x: (x[0], x[1]))
    return [it for _, _, it in scored[:limit]]

def fmt_cim_date(s):
    """Aceita data CIM (20230115000000...), /Date(ms)/ (ConvertTo-Json do PowerShell 5.1) e ISO 8601."""
    s = str(s or "")
    m = re.match(r"\\?/Date\((-?\d+)", s)
    if m: return fmt_ms_date(m.group(1))
    if len(s) >= 8 and s[:8].isdigit(): return f"{s[6:8]}/{s[4:6]}/{s[0:4]}"
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m: return f"{m.group(3)}/{m.group(2)}/{m.group(1)}"
    return "—"

def fmt_ms_date(ms):
    try: return datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc).strftime("%d/%m/%Y")
    except (TypeError, ValueError, OSError, OverflowError): return "—"

def group_driver_updates(drivers):
    """Drivers com atualização, um por pacote do Windows Update. Vários dispositivos iguais (ex.: 4 "Intel Processor")
    usam o mesmo pacote: aparecem num cartão só, com "count" dispositivos, e são instalados uma vez."""
    out, by_title = [], {}
    for d in drivers:
        if not d.get("av_ver"): continue
        key = d.get("title") or ("nome", d.get("name"))
        if key in by_title: by_title[key]["count"] += d.get("count", 1); continue
        g = dict(d, count=d.get("count", 1)); by_title[key] = g; out.append(g)
    return out

def parse_driver_scan(out):
    devs, ups = [], []
    if "@@DEV@@" in out:
        rest = out.split("@@DEV@@", 1)[1]
        dev_raw, _, up_raw = rest.partition("@@UPD@@")
        try:
            d = json.loads(dev_raw.strip() or "[]"); devs = d if isinstance(d, list) else [d]
        except Exception: devs = []
        try:
            u = json.loads(up_raw.strip() or "[]"); ups = u if isinstance(u, list) else [u]
        except Exception: ups = []
    return devs, ups

def build_driver_list(devs, ups):
    """(itens, escondidos). Um item por atualização de driver que o Windows Update oferece (a fonte da verdade),
    ligada ao aparelho pelo ID de hardware do próprio pacote (DriverHardwareID, igual ou prefixo de um ID do aparelho).
    Antes o programa casava pelo nome do fabricante: qualquer aparelho Intel ganhava qualquer atualização Intel.
    Ficam de fora (contados em "escondidos") os pacotes com data mais antiga que o driver instalado; e, se houver
    vários para o mesmo aparelho, só o mais novo aparece."""
    devlist = [(d, [str(h).lower() for h in ([d.get("Hw")] if isinstance(d.get("Hw"), str) else (d.get("Hw") or [])) if h]) for d in devs]
    def matches(hw):
        if not hw: return []
        return [d for d, hws in devlist if any(h == hw or h.startswith(hw + "&") for h in hws)]
    best, hidden = {}, 0
    for u in ups:
        title = str(u.get("Title") or "")
        if not title: continue
        found = matches(str(u.get("Hw") or "").lower())
        dev = found[0] if found else {}
        new_date, cur_date = str(u.get("VerDate") or "")[:10], str(dev.get("Date") or "")[:10]
        if new_date and cur_date and new_date <= cur_date: hidden += 1; continue   # datas ISO: comparação de texto vale
        item = {"name": str(u.get("Model") or dev.get("Name") or title), "cls": str(u.get("Cls") or dev.get("Cls") or "System"),
                "manuf": str(u.get("Manuf") or "—"), "cur_ver": str(dev.get("Ver") or ("sem driver" if found else "—")), "cur_date": fmt_cim_date(dev.get("Date")),
                "av_ver": ver_from_title(title), "av_date": fmt_cim_date(new_date) if new_date else fmt_ms_date(u.get("Ms")),
                "title": title, "count": max(1, len(found)), "_date": new_date}
        key = (str(u.get("Model") or title).lower(), str(u.get("Hw") or "").lower())
        if key in best:
            hidden += 1
            if item["_date"] <= best[key]["_date"]: continue
        best[key] = item
    out = sorted(best.values(), key=lambda x: x["name"].lower())
    for x in out: x.pop("_date", None)
    return out, hidden

def ver_from_title(title):
    m = re.search(r"(\d+\.\d+(?:\.\d+){1,3})", title or "")
    return m.group(1) if m else "nova (veja a data)"   # o título nem sempre traz o número da versão


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
