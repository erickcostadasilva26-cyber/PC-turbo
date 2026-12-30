# -*- coding: utf-8 -*-
"""Relatório do PC (HTML), pacote de suporte (zip) e backup antes de formatar."""
from .core import *  # noqa: F401,F403
from .system import *  # noqa: F401,F403
from .tasks import *  # noqa: F401,F403
from .diagnostics import *  # noqa: F401,F403
from .maintenance import *  # noqa: F401,F403
import html as _html
import unicodedata
import urllib.request
import zipfile

def output_folder():
    """Documentos\\PC Turbo: onde o relatório e o backup são salvos (fácil de achar e de mandar para alguém)."""
    docs = os.path.join(os.path.expanduser("~"), "Documents")
    if IS_WIN:
        try:
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value: docs = buf.value   # CSIDL_PERSONAL
        except Exception: pass
    path = os.path.join(docs, "PC Turbo"); os.makedirs(path, exist_ok=True)
    return path

def _stamp(): return datetime.now().strftime("%Y-%m-%d_%H%M")

# --------------------------------------------------------------------------
# Relatório do PC
# --------------------------------------------------------------------------
REPORT_CSS = """
body{font-family:'Segoe UI',system-ui,sans-serif;color:#1d2433;background:#f6f7fb;margin:0;line-height:1.5}
main{max-width:880px;margin:0 auto;padding:40px 28px 60px}
h1{font-size:28px;margin:0 0 4px} h2{font-size:18px;margin:34px 0 10px;padding-bottom:6px;border-bottom:2px solid #4ea8ff}
.sub{color:#5b6478;margin:0 0 24px} table{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden}
td,th{padding:9px 14px;border-bottom:1px solid #eceef4;text-align:left;vertical-align:top} th{width:34%;color:#5b6478;font-weight:600}
.ok{color:#14804a;font-weight:600}.warn{color:#a15c00;font-weight:600}.err{color:#c0262d;font-weight:600}.muted{color:#5b6478}
ul{background:#fff;border-radius:10px;padding:12px 14px 12px 34px;margin:0} li{margin:4px 0}
@media print{body{background:#fff} main{padding:0} table,ul{border:1px solid #ddd}}
"""

def _rows(pairs):
    return "<table>" + "".join(f"<tr><th>{_html.escape(str(k))}</th><td>{v}</td></tr>" for k, v in pairs) + "</table>"

def _cls(kind): return {"ok": "ok", "warn": "warn", "err": "err"}.get(kind, "muted")

def build_report_html(data):
    """Monta o relatório a partir do que o PC Turbo já leu. Todo texto vindo do sistema passa por escape (nomes de dispositivo, programas)."""
    e = lambda v: _html.escape(str(v if v not in (None, "") else "—"))
    info, metrics = data.get("info") or {}, data.get("metrics") or {}
    parts = [f"<!DOCTYPE html><html lang='pt-BR'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
             f"<title>Relatório do PC — {e(data.get('computer'))}</title><style>{REPORT_CSS}</style></head><body><main>",
             f"<h1>Relatório do PC</h1><p class='sub'>{e(data.get('computer'))} · gerado pelo {e(data.get('app'))} {e(data.get('version'))} em {e(data.get('when'))}</p>"]
    attention = data.get("attention") or []
    parts.append("<h2>Pontos de atenção</h2>" + ("<ul>" + "".join(f"<li class='{_cls(k)}'>{e(t)}</li>" for k, t in attention) + "</ul>"
                 if attention else "<p class='ok'>Nada pedindo atenção no que o PC Turbo conferiu.</p>"))
    parts.append("<h2>Sistema</h2>" + _rows([("Windows", e(info.get("os"))), ("Build", e(info.get("os_ver"))), ("Plano de energia", e(info.get("power"))),
                 ("Ligado há", e(f"{metrics.get('uptime_h', 0):.1f} h") if metrics.get("uptime_h") is not None else "—"),
                 ("Processos abertos", e(metrics.get("processes"))), ("Programas que abrem com o Windows", e(data.get("startup_count")))]))
    parts.append("<h2>Hardware</h2>" + _rows([("Processador", e(info.get("cpu"))), ("Núcleos", e(info.get("cores"))), ("Placa de vídeo", e(info.get("gpu"))),
                 ("Memória", e(f"{info.get('ram', '—')} {info.get('ram_type', '')}".strip())), ("Uso agora", e(f"CPU {metrics.get('cpu', '—')}% · RAM {metrics.get('ram', '—')}%")),
                 ("Espaço livre no C:", e(f"{metrics.get('free_gb')} GB" if metrics.get("free_gb") is not None else None))]))
    disks = data.get("disks")
    if disks:
        parts.append("<h2>Discos</h2>" + _rows([(d["name"], f"<span class='{_cls(k)}'>{e(label)}</span> · {e(disk_kind_label(d))}" + (f"<br><span class='muted'>{e(note)}</span>" if note else ""))
                                                 for d in disks for k, label, note in [disk_verdict(d)]]))
    dev = data.get("devices")
    if dev is not None:
        parts.append("<h2>Dispositivos com problema</h2>" + (_rows([(d["name"], f"{e(d['why'])}<br><span class='muted'>{e(d['tip'])} (código {d['code']})</span>") for d in dev])
                     if dev else "<p class='ok'>Nenhum dispositivo com erro.</p>"))
    sec = data.get("defender")
    if sec:
        k, title, note = defender_verdict(sec)
        parts.append("<h2>Segurança</h2>" + _rows([("Antivírus", f"<span class='{_cls(k)}'>{e(title)}</span><br><span class='muted'>{e(note)}</span>"),
                     ("Definições de vírus", e(f"{sec.get('sig_age')} dias" if sec.get("sig_age") is not None else None))]))
    tasks = data.get("applied") or []
    parts.append("<h2>Ajustes do PC Turbo em uso</h2>" + ("<ul>" + "".join(f"<li>{e(t)}</li>" for t in tasks) + "</ul>" if tasks else "<p class='muted'>Nenhum ajuste verificável aplicado.</p>"))
    h = data.get("history") or {}
    parts.append("<h2>Histórico</h2>" + _rows([("Liberado nas limpezas", e(human(h.get("freed", 0)))), ("Mudanças anotadas", e(h.get("changes", 0))),
                 ("Dá para desfazer", e(h.get("undoable", 0)))]))
    progs = data.get("outdated")
    if progs:
        parts.append("<h2>Programas com versão nova</h2>" + _rows([(p["name"], e(f"{p['current']} → {p['available']}")) for p in progs]))
    parts.append("<p class='muted' style='margin-top:40px'>Este relatório só tem o que está acima. Antes de mandar para alguém, confira se não há nada pessoal.</p></main></body></html>")
    return "".join(parts)

def report_attention(data):
    """Lista curta do que pede atenção, para o topo do relatório."""
    out = []
    for d in data.get("disks") or []:
        k, label, note = disk_verdict(d)
        if k in ("warn", "err"): out.append((k, f"{d['name']}: {note}"))
    for d in data.get("devices") or []:
        if d["kind"] != "disabled": out.append(("warn", f"{d['name']}: {d['why']}"))
    if data.get("defender"):
        k, title, _ = defender_verdict(data["defender"])
        if k != "ok": out.append((k, title))
    free = (data.get("metrics") or {}).get("free_gb")
    if isinstance(free, (int, float)) and free < 15: out.append(("warn", f"Pouco espaço livre no C: ({free:.0f} GB)."))
    return out

def save_report(data):
    data = dict(data); data["attention"] = report_attention(data)
    path = os.path.join(output_folder(), f"Relatorio do PC {_stamp()}.html")
    with open(path, "w", encoding="utf-8") as f: f.write(build_report_html(data))
    save_settings(last_report=path)
    return path

# --------------------------------------------------------------------------
# Pacote de suporte
# --------------------------------------------------------------------------
SUPPORT_FILES = ("pc_turbo.log", "settings.json", "journal.json", "personalizacao.json", "favorites.json")

def anonymize(text):
    """Troca a pasta do usuário e o nome dele por marcadores, antes de o texto ir para outra pessoa."""
    home = os.path.expanduser("~"); user = os.path.basename(home)
    for v in (home, home.replace("\\", "\\\\"), home.replace("\\", "/")):
        if v: text = re.sub(re.escape(v), "%USERPROFILE%", text, flags=re.I)
    if len(user) >= 3: text = re.sub(r"(?<![\w])" + re.escape(user) + r"(?![\w])", "<usuário>", text, flags=re.I)
    return text

def build_support_pack(dest_folder=None, extra_files=()):
    """Zip com logs, preferências, histórico e o último relatório, sem a pasta e o nome do usuário. Não inclui documentos nem senhas."""
    dest = os.path.join(dest_folder or output_folder(), f"Pacote de suporte {_stamp()}.zip")
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for name in SUPPORT_FILES:
            p = JOURNAL_FILE if name == "journal.json" else os.path.join(DATA_DIR, name)
            if os.path.isfile(p):
                try:
                    with open(p, encoding="utf-8", errors="replace") as f: z.writestr(name, anonymize(f.read()))
                except OSError as ex: z.writestr(name + ".txt", f"Não deu para ler ({type(ex).__name__}): o histórico só abre para administrador.")
        for p in extra_files:
            if p and os.path.isfile(p):
                with open(p, encoding="utf-8", errors="replace") as f: z.writestr(os.path.basename(p), anonymize(f.read()))
        z.writestr("sobre.txt", f"{APP} {VERSION}\nPython {platform.python_version()}\n{platform.platform()}\nGerado em {datetime.now().isoformat(timespec='seconds')}\n")
    return dest

# --------------------------------------------------------------------------
# Relatar problema (tela Sobre)
# --------------------------------------------------------------------------
# O código do PC Turbo é público: aqui só entra a chave do Web3Forms, que é pública e só serve para mandar relatos, NUNCA o e-mail que recebe.
REPORT_KEY = "e6f146f4-e1cf-42cb-ad69-c2610eb2e6c0"
REPORT_URL = "https://api.web3forms.com/submit"
REPORT_MAX = 2000
REPORT_NAME_MAX = 60
REPO_URL = "https://github.com/erickcostadasilva26-cyber/PC-turbo"

def _clean_report(text, drop=("Cc", "Cf", "Cs"), keep=""):
    """Tira caracteres invisíveis e de controle (colados de outros programas), que quebram o envio ou enganam a conferência."""
    return "".join(c for c in str(text or "") if c in keep or unicodedata.category(c) not in drop)

def report_name(name):
    """Nome limpo, numa linha só. Levanta ValueError se faltar."""
    name = " ".join(_clean_report(re.sub(r"\s+", " ", str(name or ""))).split())[:REPORT_NAME_MAX].strip()
    if sum(c.isalpha() for c in name) < 2: raise ValueError("Escreva seu nome ou um apelido.")
    return name

def build_problem_report(name, text):
    """Campos do relato. Levanta ValueError com o motivo se faltar algo. Sai só o que a pessoa escreveu e as versões; o Web3Forms pode registrar o IP."""
    name = report_name(name)
    text = _clean_report(str(text or "").replace("\r\n", "\n"), ("Cc", "Cs"), "\n\t").strip()[:REPORT_MAX]
    if len(text) < 10 or sum(c.isalnum() for c in text) < 5: raise ValueError("Conte com um pouco mais de detalhe o que aconteceu.")
    return {"subject": f"{APP} {VERSION}: problema relatado", "from_name": APP, "Nome": name, "Problema": anonymize(text), "Versão": VERSION, "Windows": platform.platform()}

def _post_report(url, fields, timeout=25):
    req = urllib.request.Request(url, data=json.dumps(fields).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": f"PCTurbo/{VERSION}", "Referer": REPO_URL})
    with urllib.request.urlopen(req, timeout=timeout) as r: return r.read(64 * 1024)

def send_problem_report(fields, post=_post_report):
    """True só quando o serviço confirma que recebeu."""
    try: answer = json.loads(post(REPORT_URL, {"access_key": REPORT_KEY, **fields}).decode("utf-8"))
    except Exception: return False   # resposta cortada, página de erro, sem internet: qualquer falha é "não enviado", nunca um "Enviando" preso
    return isinstance(answer, dict) and str(answer.get("success")).lower() == "true"

# --------------------------------------------------------------------------
# Backup antes de formatar
# --------------------------------------------------------------------------
UNINSTALL_PS = r"""
$keys = 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*','HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*','HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*'
Get-ItemProperty $keys -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -and -not $_.SystemComponent -and -not $_.ParentKeyName } |
  Sort-Object DisplayName -Unique | ForEach-Object { "{0}`t{1}`t{2}" -f $_.DisplayName, $_.DisplayVersion, $_.Publisher }
"""

def run_backup(folder, include_wifi_keys, log):
    """Guarda numa pasta o que dá trabalho refazer depois de formatar. Não copia documentos nem fotos."""
    os.makedirs(folder, exist_ok=True); done = []
    code, out = ps(UNINSTALL_PS, timeout=120)
    if code == 0 and out.strip():
        with open(os.path.join(folder, "Programas instalados.txt"), "w", encoding="utf-8") as f:
            f.write("Nome\tVersão\tFabricante\n" + out.strip() + "\n")
        done.append("lista de programas")
    code, out = run(["winget", "export", "-o", os.path.join(folder, "programas-winget.json"), "--accept-source-agreements", "--disable-interactivity"], timeout=300, encoding="utf-8")
    if os.path.isfile(os.path.join(folder, "programas-winget.json")): done.append("arquivo para reinstalar pelo winget")
    wifi = os.path.join(folder, "Wi-Fi"); os.makedirs(wifi, exist_ok=True)
    args = ["netsh", "wlan", "export", "profile", f"folder={wifi}"] + (["key=clear"] if include_wifi_keys else [])
    code, out = run(args, timeout=60)
    if any(f.endswith(".xml") for f in os.listdir(wifi)): done.append("redes Wi-Fi" + (" com senhas" if include_wifi_keys else ""))
    code, out = ps("Get-Printer -ErrorAction SilentlyContinue | ForEach-Object { \"{0}`t{1}`t{2}\" -f $_.Name, $_.DriverName, $_.PortName }", timeout=60)
    if code == 0 and out.strip():
        open(os.path.join(folder, "Impressoras.txt"), "w", encoding="utf-8").write("Nome\tDriver\tPorta\n" + out.strip() + "\n"); done.append("impressoras")
    code, out = run(["net", "use"], timeout=30)
    if code == 0 and "\\\\" in (out or ""):
        open(os.path.join(folder, "Unidades de rede.txt"), "w", encoding="utf-8").write(out); done.append("unidades de rede")
    readme = ("Backup feito pelo PC Turbo antes de formatar.\n\n"
              "- Programas instalados.txt: tudo o que estava instalado, para lembrar o que baixar de novo.\n"
              "- programas-winget.json: depois de formatar, rode no Prompt: winget import -i programas-winget.json\n"
              "- Wi-Fi: rode como administrador: netsh wlan add profile filename=\"Wi-Fi\\<arquivo>.xml\"\n"
              + ("- ATENÇÃO: os arquivos de Wi-Fi têm as senhas em texto. Guarde este backup num lugar seguro.\n" if include_wifi_keys else "")
              + "- Este backup NÃO copia documentos, fotos ou arquivos pessoais.\n")
    open(os.path.join(folder, "LEIA-ME.txt"), "w", encoding="utf-8").write(readme)
    log(f"backup: {', '.join(done) or 'nada'} em {folder}")
    return done


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
