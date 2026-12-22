# -*- coding: utf-8 -*-
"""Saúde dos discos, programas desatualizados (winget) e reparo do Windows (DISM/SFC)."""
from .core import *  # noqa: F401,F403
from .system import *  # noqa: F401,F403
from .tasks import *  # noqa: F401,F403

# --------------------------------------------------------------------------
# Saúde dos discos (só leitura)
# --------------------------------------------------------------------------
# Get-PhysicalDisk funciona sem administrador; os contadores (temperatura, desgaste, erros) normalmente pedem administrador.
DISK_HEALTH_PS = r"""
$out = @()
foreach ($d in (Get-PhysicalDisk | Sort-Object DeviceId)) {
  $r = $null
  try { $r = $d | Get-StorageReliabilityCounter -ErrorAction Stop } catch { $r = $null }
  $out += [pscustomobject]@{
    name=[string]$d.FriendlyName; media=[string]$d.MediaType; bus=[string]$d.BusType; size=$d.Size
    health=[string]$d.HealthStatus; counters=[bool]$r
    temp=$(if($r){$r.Temperature}else{$null}); wear=$(if($r){$r.Wear}else{$null}); hours=$(if($r){$r.PowerOnHours}else{$null})
    rerr=$(if($r){$r.ReadErrorsUncorrected}else{$null}); werr=$(if($r){$r.WriteErrorsUncorrected}else{$null})
  }
}
ConvertTo-Json -InputObject @($out) -Compress
"""

def _num(v):
    try: return None if v is None or v == "" else float(v)
    except (TypeError, ValueError): return None

def parse_disk_health(text):
    """Lê o JSON do PowerShell (um disco vem como objeto, vários como lista) e devolve uma lista de dicts limpos."""
    try: data = json.loads(str(text or "").strip().splitlines()[-1])
    except (ValueError, IndexError): return []
    if isinstance(data, dict): data = [data]
    disks = []
    for d in data if isinstance(data, list) else []:
        if not isinstance(d, dict): continue
        disks.append({"name": str(d.get("name") or "Disco").strip(), "media": str(d.get("media") or ""), "bus": str(d.get("bus") or ""),
                      "size": _num(d.get("size")), "health": str(d.get("health") or ""), "counters": bool(d.get("counters")),
                      "temp": _num(d.get("temp")), "wear": _num(d.get("wear")), "hours": _num(d.get("hours")),
                      "rerr": _num(d.get("rerr")), "werr": _num(d.get("werr"))})
    return disks

def disk_kind_label(d):
    """'SSD NVMe · 512 GB' a partir do tipo, do barramento e do tamanho."""
    media = {"SSD": "SSD", "HDD": "HD"}.get(d.get("media"), "Disco")
    bus = d.get("bus") or ""
    if bus == "NVMe": media = "SSD NVMe"
    elif bus == "USB": media += " externo (USB)"
    size = d.get("size")
    if size: media += f" · {size/1e12:.1f} TB" if size >= 1e12 else f" · {size/1e9:.0f} GB"
    return media

def disk_verdict(d):
    """(tipo do aviso, rótulo, explicação). Problema de verdade vem primeiro; depois desgaste e calor."""
    health = (d.get("health") or "").lower()
    errors = (d.get("rerr") or 0) + (d.get("werr") or 0)
    if health == "unhealthy" or errors > 0:
        why = "o Windows marcou este disco como com falha" if health == "unhealthy" else f"{int(errors)} erros de leitura ou escrita que não foram corrigidos"
        return "err", "Com problema", f"Faça backup dos seus arquivos agora: {why}."
    notes = []
    wear, temp = d.get("wear"), d.get("temp")
    if wear is not None and wear >= 80: notes.append(f"já usou {int(wear)}% da vida útil; planeje a troca")
    hot = 55 if d.get("media") == "HDD" else 70
    if temp is not None and temp >= hot: notes.append(f"está quente ({int(temp)} °C); confira a ventilação do PC")
    if health == "warning" and not notes: notes.append("o Windows marcou este disco com um aviso; faça backup e acompanhe")
    if notes: return "warn", "Atenção", "Este disco " + "; ".join(notes) + "."
    if health == "healthy": return "ok", "Saudável", ""
    return "unknown", "Sem leitura", "O Windows não informou o estado deste disco."

def disk_details(d, admin):
    """Linha curta com temperatura, desgaste e horas ligado, ou o motivo de não ter."""
    parts = []
    if d.get("temp"): parts.append(f"{int(d['temp'])} °C")
    if d.get("wear") is not None and d.get("counters"): parts.append(f"desgaste {int(d['wear'])}%")
    if d.get("hours"): parts.append(f"{int(d['hours']):,} h ligado".replace(",", "."))
    if parts: return " · ".join(parts)
    if not d.get("counters") and not admin: return "Temperatura e desgaste aparecem com o PC Turbo aberto como administrador."
    return "Este disco não informa temperatura nem desgaste."

def read_disk_health():
    code, out = ps(DISK_HEALTH_PS, timeout=60)
    return parse_disk_health(out) if code == 0 else []

# --------------------------------------------------------------------------
# Programas desatualizados (winget, só leitura)
# --------------------------------------------------------------------------
def parse_winget_upgrade(text):
    """Lê a tabela do `winget upgrade` em qualquer idioma: as colunas saem das posições do cabeçalho, logo acima da linha de traços."""
    lines = [ln.split("\r")[-1] for ln in str(text or "").replace("\r\n", "\n").split("\n")]
    found, seen = [], set()
    for i, line in enumerate(lines):
        if i == 0 or not re.fullmatch(r"-{20,}", line.strip()): continue
        starts = [m.start() for m in re.finditer(r"\S+", lines[i - 1])]
        if len(starts) < 4: continue
        for row in lines[i + 1:]:
            if not row.strip() or re.fullmatch(r"-{20,}", row.strip()): break
            cols = [row[a:b].strip() for a, b in zip(starts, starts[1:] + [len(row) + 1])]
            name, pid, cur, new = cols[0], cols[1], cols[2], cols[3]
            if not pid or " " in pid or not new or pid in seen: continue
            seen.add(pid)
            found.append({"name": name, "id": pid, "current": cur, "available": new, "source": cols[4] if len(cols) > 4 else ""})
    return found

def read_winget_upgrades():
    """{'ok', 'items', 'error'}. Só lista; não instala nada."""
    code, out = run(["winget", "upgrade", "--accept-source-agreements", "--disable-interactivity"], timeout=180, encoding="utf-8")
    if code == -1 and "não encontrado" in (out or ""):
        return {"ok": False, "items": [], "error": "O winget não está instalado neste Windows. Ele vem com o Instalador de Aplicativo, da Microsoft Store."}
    if code == -2:
        return {"ok": False, "items": [], "error": "O winget demorou demais para responder. Confira a internet e tente de novo."}
    items = parse_winget_upgrade(out)
    if not items and not re.search(r"-{20,}", out or "") and code != 0:
        return {"ok": False, "items": [], "error": "O winget não conseguiu consultar as atualizações. Confira a internet e tente de novo."}
    return {"ok": True, "items": items, "error": ""}

WINGET_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+\-]{0,127}")

def source_args(source):
    """--source da origem que o próprio winget mostrou. Sem ela, o winget consulta também a Microsoft Store (msstore),
    que tem certificado fixo: em PC com antivírus/proxy que inspeciona HTTPS, isso falha (0x8A15005E) mesmo
    para programa que nem vem da Store."""
    s = str(source or "").strip().lower()
    return ["--source", s] if s in ("winget", "msstore") else []

def winget_upgrade_cmd(pid, source=None):
    """Comando para atualizar UM programa pelo ID exato. O ID vem da tabela do winget; mesmo assim só passa se tiver o formato de ID."""
    if not WINGET_ID_RE.fullmatch(str(pid or "")): raise ValueError(f"ID inválido: {pid!r}")
    return ["winget", "upgrade", "--id", pid, "--exact", *source_args(source), "--silent", "--accept-package-agreements",
            "--accept-source-agreements", "--disable-interactivity"]

# Códigos de saída do winget (APPINSTALLER_CLI_ERROR_*) e do instalador do Windows, com a explicação para a tela.
WINGET_FAIL = {
    0x8A150101: "o programa está aberto; feche ele e tente de novo",
    0x8A150103: "um arquivo do programa está em uso; feche o programa e tente de novo",
    0x8A150102: "outra instalação estava em andamento; tente de novo daqui a pouco",
    0x8A150104: "falta um componente de que o instalador precisa",
    0x8A150105: "falta espaço no disco",
    0x8A150106: "falta memória para instalar",
    0x8A150107: "sem conexão com a internet",
    0x8A150108: "o instalador falhou; veja no site do programa",
    0x8A15010A: "o Windows precisa reiniciar antes de instalar",
    0x8A15010C: "a instalação foi cancelada",
    0x8A15010E: "a versão oferecida é mais antiga que a instalada",
    0x8A15010F: "bloqueado por uma política do Windows (empresa)",
    0x8A150011: "o arquivo baixado não confere com o esperado; tente mais tarde",
    0x8A150014: "o winget não achou mais esse programa",
    0x8A15002B: "o winget não tem atualização que sirva para essa instalação; atualize pelo próprio programa",
    0x8A15005E: "a conexão com a Microsoft Store foi bloqueada: um antivírus ou proxy está inspecionando o HTTPS. Desligue a verificação de HTTPS do antivírus ou atualize o \"Instalador de Aplicativo\" na Microsoft Store",
    1602: "a instalação foi cancelada", 1603: "o instalador falhou", 1618: "outra instalação estava em andamento; tente de novo daqui a pouco",
    0x80070652: "outra instalação estava em andamento; tente de novo daqui a pouco",
}
WINGET_OK = {0: False, 0x8A150109: True, 3010: True, 1641: True, 0x8A15010D: False}   # código: precisa reiniciar?
WINGET_RETRY = {0x8A150102, 1618, 0x80070652}

def winget_result(code, out=""):
    """('ok', reiniciar?, '') ou ('falha', False, motivo em português). Aceita o código com ou sem sinal."""
    if code == -2: return "falha", False, "demorou demais (mais de 30 minutos)"
    if code == -1: return "falha", False, "o winget não abriu"
    c = int(code) & 0xFFFFFFFF
    if c in WINGET_OK: return "ok", WINGET_OK[c], ""
    if c in WINGET_FAIL: return "falha", False, WINGET_FAIL[c]
    last = clean_winget_line(out)
    return "falha", False, f"código 0x{c:08X}" + (f": {last}" if last else "")

def clean_winget_line(out):
    """Última linha útil da saída do winget, sem barra de progresso nem animação."""
    for line in reversed(str(out or "").replace("\r", "\n").splitlines()):
        t = line.strip()
        if not t or re.fullmatch(r"[-\\|/ █▒░\d.%KMGBkbs]+", t) or set(t) <= set("-\\|/ "): continue
        return t[:160]
    return ""

def self_in_use(item):
    """Python que está rodando o PC Turbo agora (quando aberto pelo .py): o instalador não consegue trocar
    os arquivos em uso e a atualização falha (ou fecha o PC Turbo no meio). Pelo .exe não há esse problema."""
    if getattr(sys, "frozen", False): return False
    pid = str(item.get("id") or "")
    return pid == f"Python.Python.{sys.version_info[0]}.{sys.version_info[1]}" or pid == "Python.Launcher"

def run_winget_updates(items, log, progress=lambda i, n, it: None, wait=time.sleep):
    """Atualiza um por um, na ordem. Falha de um não para os outros. Devolve (atualizados, falhas);
    falhas = [(item, motivo)]. Itens atualizados que pedem reinício vêm com "reboot": True."""
    done, failed = [], []
    for i, it in enumerate(items, 1):
        progress(i, len(items), it)
        if self_in_use(it):
            why = "é o Python que está rodando o PC Turbo agora; feche o PC Turbo e atualize depois"
            log(f"pulado      {it.get('name')}: {why}"); failed.append((it, why)); continue
        try: cmd = winget_upgrade_cmd(it.get("id"), it.get("source"))
        except ValueError as ex:
            log(f"pulado      {it.get('name')}: {ex}"); failed.append((it, "ID inválido")); continue
        log(f"atualizando {it['name']} ({it.get('current')} para {it.get('available')})")
        for tentativa in (1, 2):
            code, out = run(cmd, timeout=1800, encoding="utf-8")
            if code >= 0 and (int(code) & 0xFFFFFFFF) in WINGET_RETRY and tentativa == 1:
                log(f"aguardando  outra instalação terminar para tentar de novo: {it['name']}"); wait(30); continue
            break
        st, reboot, why = winget_result(code, out)
        if st == "ok":
            done.append(dict(it, reboot=reboot)); log(f"ok          {it['name']}" + (" (reinicie o PC para terminar)" if reboot else ""))
        else:
            failed.append((it, why)); log(f"falhou      {it['name']}: {why}")
    return done, failed

# Frases do SFC em inglês e português (o texto segue o idioma do Windows; o código de saída do SFC não é confiável).
SFC_PATTERNS = (
    ("pending_reboot", ("system repair pending", "reparo do sistema pendente", "reparação do sistema pendente")),
    ("unrepaired",     ("unable to fix", "não foi possível corrigir", "não conseguiu corrigir", "não pôde corrigir")),
    ("repaired",       ("successfully repaired", "reparou com êxito", "reparou-os com êxito", "reparou com sucesso")),
    ("clean",          ("did not find any integrity violations", "não encontrou nenhuma violação de integridade", "não encontrou violações de integridade")),
    ("failed",         ("could not perform the requested operation", "não pôde executar a operação solicitada", "não pôde realizar a operação solicitada")),
)

def classify_sfc(output):
    """Lê a saída do SFC /scannow e devolve clean, repaired, unrepaired, pending_reboot, failed ou unknown."""
    text = re.sub(r"\s+", " ", str(output or "").replace("\x00", "")).lower()
    for kind, phrases in SFC_PATTERNS:
        if any(p in text for p in phrases): return kind
    # Texto que não reconhecemos (outro idioma ou outra versão do Windows): não afirma sucesso nem falha.
    return "unknown" if text.strip() and not text.startswith("tempo limite") else "failed"

def summarize_repair(dism_code, sfc_output):
    """Resultado do reparo em linguagem simples: (tipo do aviso, título, detalhe)."""
    sfc = classify_sfc(sfc_output)
    dism_ok = dism_code == 0
    if sfc == "pending_reboot":
        return "warn", "Reinicie e repare de novo", "O Windows tem um reparo esperando a reinicialização. Reinicie o PC e clique em Reparar outra vez."
    if sfc == "unrepaired":
        return "err", "Alguns arquivos não foram reparados", "O Windows achou arquivos corrompidos que não conseguiu trocar. Os detalhes ficam em C:\\Windows\\Logs\\CBS\\CBS.log."
    if sfc == "failed":
        return "err", "O reparo não terminou", "O SFC não conseguiu rodar. Reinicie o PC e tente de novo; se repetir, veja o Registro."
    if sfc == "unknown":
        return "warn", "Reparo concluído", "Não deu para ler o resultado do SFC neste idioma do Windows. O texto completo está no Registro."
    if not dism_ok:
        detail = "Os arquivos do sistema estão íntegros, mas o DISM não conseguiu restaurar a imagem do Windows (precisa de internet ou do Windows Update funcionando)."
        return "warn", "Reparo parcial", detail
    if sfc == "repaired":
        return "ok", "Windows reparado", "Arquivos corrompidos foram trocados por cópias boas. Reinicie o PC para terminar."
    return "ok", "Windows íntegro", "Nenhum arquivo corrompido foi encontrado."

def run_windows_repair(log):
    """Repara o Windows: DISM /RestoreHealth (conserta a imagem) e depois SFC /scannow (troca os arquivos com a imagem boa).
    O DISM vem primeiro porque o SFC usa essa imagem como fonte. Pode levar de 15 a 60 minutos."""
    log("iniciando DISM /RestoreHealth (pode levar de 10 a 40 minutos)")
    c1, o1 = run(["DISM", "/Online", "/Cleanup-Image", "/RestoreHealth"], timeout=3600)
    log(f"DISM terminou com código {c1}")
    log("iniciando SFC /scannow (pode levar de 5 a 20 minutos)")
    c2, o2 = run(["sfc", "/scannow"], timeout=2400, encoding="utf-16-le")
    kind, title, detail = summarize_repair(c1, o2)
    log(f"resultado do reparo: {title}. {detail}")
    for line in (o2 or "").splitlines()[-6:]:
        if line.strip(): log(f"SFC  {line.strip()}")
    return {"dism": {"code": c1, "output": o1 or ""}, "sfc": {"code": c2, "output": o2 or "", "kind": classify_sfc(o2)},
            "kind": kind, "title": title, "detail": detail}


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
