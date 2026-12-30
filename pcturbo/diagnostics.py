# -*- coding: utf-8 -*-
"""Saúde dos discos, programas desatualizados (winget) e reparo do Windows (DISM/SFC)."""
from .core import *  # noqa: F401,F403
from .system import *  # noqa: F401,F403
from .tasks import *  # noqa: F401,F403

# --------------------------------------------------------------------------
# Saúde dos discos (só leitura)
# --------------------------------------------------------------------------
# Get-PhysicalDisk funciona sem administrador; os contadores (temperatura, desgaste, erros) normalmente pedem administrador.
# O "HealthStatus" do Windows só vira Unhealthy com o disco quase morto. Por isso também lemos o SMART bruto,
# como o CrystalDiskInfo: atributos de discos SATA (root\wmi, pede administrador) e o log de saúde do NVMe (read_nvme_log).
DISK_HEALTH_PS = r"""
$wd = @{}; try { Get-CimInstance Win32_DiskDrive | % { $wd[[string]$_.Index] = [string]$_.PNPDeviceID } } catch {}
$fd = @(); $ft = @(); $fs = @()
try { $fd = @(Get-CimInstance -Namespace root\wmi -ClassName MSStorageDriver_FailurePredictData -ErrorAction Stop) } catch {}
try { $ft = @(Get-CimInstance -Namespace root\wmi -ClassName MSStorageDriver_FailurePredictThresholds -ErrorAction Stop) } catch {}
try { $fs = @(Get-CimInstance -Namespace root\wmi -ClassName MSStorageDriver_FailurePredictStatus -ErrorAction Stop) } catch {}
function pick($list, $pnp) {
  if (-not $pnp) { return $null }
  $list | ? { ([string]$_.InstanceName).StartsWith($pnp, [StringComparison]::OrdinalIgnoreCase) } | Select-Object -First 1
}
$out = @()
foreach ($d in (Get-PhysicalDisk | Sort-Object DeviceId)) {
  $r = $null
  try { $r = $d | Get-StorageReliabilityCounter -ErrorAction Stop } catch { $r = $null }
  $pnp = $wd[[string]$d.DeviceId]; $sd = pick $fd $pnp; $st = pick $ft $pnp; $ss = pick $fs $pnp
  $out += [pscustomobject]@{
    id=[string]$d.DeviceId
    smart=$(if($sd){[int[]]$sd.VendorSpecific}else{$null}); thr=$(if($st){[int[]]$st.VendorSpecific}else{$null})
    predict=$(if($ss){[bool]$ss.PredictFailure}else{$null})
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
                      "rerr": _num(d.get("rerr")), "werr": _num(d.get("werr")), "id": str(d.get("id") or ""),
                      "ata": parse_ata_smart(d.get("smart"), d.get("thr")), "predict": d.get("predict"), "nvme": None})
    return disks

# Atributos SMART que o CrystalDiskInfo usa para "Cuidado": qualquer valor bruto acima de zero é dano real na superfície.
ATA_BAD_SECTORS = {5: "setores realocados", 197: "setores pendentes", 198: "setores que não puderam ser lidos"}

def parse_ata_smart(data, thresholds):
    """Tabela SMART de disco SATA (512 bytes do WMI) -> {id: (valor, pior, bruto, limite)}. Sem dados: {}."""
    if not data or len(data) < 362: return {}
    thr = {}
    for i in range(2, min(len(thresholds or ()), 362), 12):
        if thresholds[i]: thr[thresholds[i]] = thresholds[i + 1]
    attrs = {}
    for i in range(2, 362, 12):
        b = data[i:i + 12]
        if not b[0]: continue
        attrs[b[0]] = (b[3], b[4], int.from_bytes(bytes(x & 255 for x in b[5:9]), "little"), thr.get(b[0], 0))
    return attrs

def parse_nvme_log(b):
    """Log de saúde NVMe (página 02h, 512 bytes): aviso crítico, reserva, desgaste, temperatura, horas e erros de mídia."""
    if not b or len(b) < 192: return None
    u = lambda a, z: int.from_bytes(bytes(b[a:z]), "little")
    return {"critical": b[0], "temp": (u(1, 3) - 273) if u(1, 3) else None, "spare": b[3], "spare_thr": b[4],
            "used": b[5], "hours": u(128, 144), "media_errors": u(160, 176)}

def read_nvme_log(index):
    """Pede ao driver do Windows o log de saúde do SSD NVMe (só leitura; pede administrador). None se não der."""
    if not IS_WIN: return None
    from ctypes import wintypes
    k32 = ctypes.windll.kernel32
    k32.CreateFileW.restype = wintypes.HANDLE
    h = k32.CreateFileW(f"\\\\.\\PhysicalDrive{int(index)}", 0xC0000000, 3, None, 3, 0, None)
    if not h or h == wintypes.HANDLE(-1).value: return None
    try:
        # STORAGE_PROPERTY_QUERY(StorageDeviceProtocolSpecificProperty) + STORAGE_PROTOCOL_SPECIFIC_DATA(NVMe, log page 2)
        head = struct.pack("<II", 50, 0) + struct.pack("<10I", 3, 2, 2, 0, 40, 512, 0, 0, 0, 0)
        buf = ctypes.create_string_buffer(head + bytes(512)); got = wintypes.DWORD()
        if not k32.DeviceIoControl(h, 0x2D1400, buf, len(buf), buf, len(buf), ctypes.byref(got), None): return None
        return parse_nvme_log(buf.raw[48:48 + 512])
    finally:
        k32.CloseHandle(h)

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
    bad, notes = [], []
    if health == "unhealthy": bad.append("o Windows marcou este disco como com falha")
    if errors > 0: bad.append(f"{int(errors)} erros de leitura ou escrita que não foram corrigidos")
    if d.get("predict"): bad.append("o próprio disco avisou pelo SMART que pode falhar")
    for aid, (value, _worst, raw, thr) in sorted((d.get("ata") or {}).items()):
        if 0 < thr < 0xFE and 0 < value <= thr: bad.append(f"o indicador SMART {aid:02X}h passou do limite de segurança")
        elif aid in ATA_BAD_SECTORS and raw > 0: notes.append(f"tem {raw} {ATA_BAD_SECTORS[aid]}")
    n = d.get("nvme")
    if n:
        if n["critical"] & 0x1D: bad.append("o SSD acionou o aviso crítico de saúde")
        if n["spare_thr"] and n["spare"] < n["spare_thr"]: bad.append(f"a área reserva acabou ({n['spare']}%)")
        if n["critical"] & 0x02: notes.append("acionou o aviso de temperatura")
        if n["media_errors"]: notes.append(f"registrou {n['media_errors']} erros de mídia")
    if bad: return "err", "Com problema", "Faça backup dos seus arquivos agora: " + "; ".join(bad) + "."
    if notes: notes[-1] += "; faça backup e acompanhe"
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
    disks = parse_disk_health(out) if code == 0 else []
    for d in disks:
        if d["bus"] != "NVMe" or not d["id"].isdigit(): continue
        try: d["nvme"] = n = read_nvme_log(d["id"])
        except Exception: n = None
        if n:   # o log do próprio SSD é mais completo que os contadores do Windows
            d["temp"] = d["temp"] or n["temp"]; d["hours"] = d["hours"] or n["hours"] or None
            if d["wear"] is None or not d["counters"]: d["wear"] = n["used"]; d["counters"] = True
    return disks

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
    0x8A15007D: "foi instalado só para o seu usuário e o winget não aceita mexer nele como administrador; atualize pelo próprio programa",
    0x8A150056: "o instalador não aceita rodar como administrador; atualize pelo próprio programa",
    0x8A150001: "o winget teve um erro interno; tente de novo daqui a pouco",
    0x8A15005E: "a conexão com a Microsoft Store foi bloqueada: um antivírus ou proxy está inspecionando o HTTPS. Desligue a verificação de HTTPS do antivírus ou atualize o \"Instalador de Aplicativo\" na Microsoft Store",
    1602: "a instalação foi cancelada", 1603: "o instalador falhou", 1618: "outra instalação estava em andamento; tente de novo daqui a pouco",
    0x80070652: "outra instalação estava em andamento; tente de novo daqui a pouco",
}
WINGET_OK = {0: False, 0x8A150109: True, 3010: True, 1641: True, 0x8A15010D: False}   # código: precisa reiniciar?
WINGET_RETRY = {0x8A150102: 30, 1618: 30, 0x80070652: 30, 0x8A150001: 2}   # código: segundos até tentar de novo
WINGET_NO_ADMIN = {0x8A15007D, 0x8A150056}   # recusado por estar como administrador

def run_winget(cmd, log):
    """Comando do winget que muda programas. Se ele recusar por causa do administrador, repete com as permissões normais do usuário."""
    code, out = run(cmd, timeout=1800, encoding="utf-8")
    if code >= 0 and int(code) & 0xFFFFFFFF in WINGET_NO_ADMIN:
        log("sem admin   instalado só para o seu usuário: tentando de novo com as permissões normais")
        again, text = run_as_user(cmd, timeout=1800, encoding="utf-8")
        if again == -1: log(f"atenção     não deu para rodar sem administrador: {text}")   # fica valendo a recusa, que explica melhor
        else: code, out = again, text
    return code, out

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

def installer_url(text):
    """Endereço do instalador na saída do `winget show` (qualquer idioma: "Installer Url:" / "URL do instalador:")."""
    for line in str(text or "").splitlines():
        if "nstal" in line.lower():
            m = re.search(r"https://\S+", line)
            if m: return m.group(0)
    return ""

def download_size(pid, source=None):
    """Tamanho em bytes do instalador que o winget vai baixar (só pergunta ao servidor, não baixa). None se não souber."""
    if not WINGET_ID_RE.fullmatch(str(pid or "")): return None
    code, out = run(["winget", "show", "--id", pid, "--exact", *source_args(source), "--accept-source-agreements", "--disable-interactivity"],
                    timeout=40, encoding="utf-8")
    url = installer_url(out) if code == 0 else ""
    if not url: return None
    import urllib.request
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0 PC-Turbo"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            n = int(resp.headers.get("Content-Length") or 0)
        return n or None
    except Exception:
        return None

def run_winget_updates(items, log, progress=lambda i, n, it: None, wait=time.sleep, on_size=None):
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
        if on_size:   # o tamanho é buscado ao lado, para não atrasar a atualização
            # 1 s depois: dois winget abertos no mesmo milésimo disputam o mesmo arquivo de log e um deles cai (0x8A150001).
            size = threading.Timer(1, lambda it=it: on_size(it, download_size(it.get("id"), it.get("source")))); size.daemon = True; size.start()
        for tentativa in (1, 2):
            code, out = run_winget(cmd, log)
            pause = WINGET_RETRY.get(int(code) & 0xFFFFFFFF) if code >= 0 else None
            if pause and tentativa == 1:
                log(f"aguardando  {pause} s para tentar de novo: {it['name']}"); wait(pause); continue
            break
        st, reboot, why = winget_result(code, out)
        if st == "ok":
            done.append(dict(it, reboot=reboot)); log(f"ok          {it['name']}" + (" (reinicie o PC para terminar)" if reboot else ""))
        else:
            failed.append((it, why)); log(f"falhou      {it['name']}: {why}")
    return done, failed

def rough_time(secs):
    """Tempo restante arredondado: número exato mudaria a cada segundo e não seria verdade."""
    if secs < 55: n = max(5, int(-(-secs // 5) * 5)); return f"Faltam cerca de {n} segundos"
    mins = max(1, round(secs / 60))
    if mins < 60: return "Falta cerca de 1 minuto" if mins == 1 else f"Faltam cerca de {mins} minutos"
    return f"Faltam cerca de {mins // 60} h {mins % 60:02d} min"

class DownloadMeter:
    """Quanto falta de um download, pelo que o PC recebe da internet. O winget não informa o andamento quando roda escondido.
    shortcut: conta tudo o que chega no PC, então outro download ao mesmo tempo adianta a conta; trocar se o winget voltar a informar."""
    WINDOW, SLOW = 8, 100 * 1024
    def __init__(self): self.last, self.total, self.samples = None, 0, []

    def step(self, now, count, size=None):
        """count: leitura de network_bytes(). Devolve (texto, fração de 0 a 1), ou (None, 0) enquanto não há o que dizer."""
        if count is None: return None, 0
        if self.last is not None:
            delta = (count - self.last) & 0xFFFFFFFF
            if delta < 2**31: self.total += delta   # maior que isso: a placa mudou (Wi-Fi para cabo, VPN)
        self.last = count
        self.samples = [s for s in self.samples if now - s[0] <= self.WINDOW] + [(now, self.total)]
        span = now - self.samples[0][0]
        if span < 5 or self.total < 8 * 2**20: return None, 0   # antes disso é só o movimento normal da internet do PC
        speed = (self.total - self.samples[0][1]) / span
        if size and self.total >= size: return "Instalando…", 1
        if span >= self.WINDOW - 1 and speed < self.SLOW: return "Instalando, ou esperando a internet…", 0.95   # app da Store baixa só o que mudou: acaba antes do tamanho cheio
        if not size: return f"Baixando: {human(self.total)}, a {human(speed)} por segundo", 0
        return f"Baixando: {human(self.total)} de {human(size)}\n{rough_time((size - self.total) / max(speed, 1))}", 0.95 * self.total / size

STORE_SERVICES_PS = r"""
$null=[Windows.Management.Deployment.PackageManager,Windows.Management.Deployment,ContentType=WindowsRuntime]
$pm=New-Object Windows.Management.Deployment.PackageManager
$svc=@(Get-CimInstance Win32_Service -Filter "State='Running'" | Where-Object { $_.PathName -match '\\WindowsApps\\' })
@(if($svc){ foreach($p in $pm.FindPackagesForUser('')){ foreach($s in $svc){ if($s.PathName -like ('*\WindowsApps\'+$p.Id.FullName+'\*')){
  [pscustomobject]@{ name=[string]$p.DisplayName; full=[string]$p.Id.FullName; service=[string]$s.Name } } } } }) | ConvertTo-Json -Compress
"""

def store_app_services(item):
    """Serviços de fundo de um app da Store que estão ligados. Eles seguram a versão antiga mesmo com o programa fechado (o ChatGPT tem um)."""
    from .updates import match_appx_entry
    from .maintenance import _ps_json_list   # módulos carregados depois deste
    ok, rows = _ps_json_list(STORE_SERVICES_PS, timeout=60)
    e = match_appx_entry(item, rows) if ok else None
    return [r["service"] for r in rows if r.get("full") == e.get("full") and re.fullmatch(r"[\w.\- ]{1,256}", str(r.get("service") or ""))] if e else []

def confirm_updates(done, listed):
    """Compara o que o winget disse que atualizou com a lista lida depois. Devolve (confirmados, esperando, ainda pendentes).
    Esperando: continua listado com a mesma versão de antes. App da Store aberto recusa a troca (0x80073D02), o winget diz "ok" assim mesmo,
    e só fechar não basta: é preciso mandar atualizar de novo com ele fechado."""
    now = {it["id"]: it for it in listed}
    waiting = [d for d in done if d["id"] in now and now[d["id"]]["current"] == d["current"]]
    late = {d["id"] for d in waiting}; hidden = {d["id"] for d in done if d["id"] in late or (d["id"] in now and now[d["id"]]["available"] == d["available"])}
    return [d for d in done if d not in waiting], waiting, [it for it in listed if it["id"] not in hidden]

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

# --------------------------------------------------------------------------
# Erros no disco (chkdsk)
# --------------------------------------------------------------------------
# Lê o número cru do WMI (0 = íntegro; 1, 2 e 3 = precisa de verificação ou conserto): o texto do chkdsk muda com o idioma.
VOLUME_HEALTH_PS = r"""
$v=Get-CimInstance -Namespace root/Microsoft/Windows/Storage -ClassName MSFT_Volume | Where-Object {[string]$_.DriveLetter -eq $env:LETRA} | Select-Object -First 1
if($v){'HEALTH='+[int]$v.CimInstanceProperties['HealthStatus'].Value}
"""

def parse_volume_health(text):
    m = re.search(r"^HEALTH=(\d+)", str(text or ""), re.M)
    return int(m.group(1)) if m else None

def chkdsk_verdict(code, health):
    """(tipo, etiqueta, explicação, dá para agendar o conserto). Códigos do chkdsk: 0 limpo, 1 corrigiu, 2 limpeza, 3 não conseguiu."""
    if code == -2: return "warn", "Não terminou", "A verificação passou de 2 horas e foi interrompida. Tente de novo com o PC parado.", False
    if code < 0: return "warn", "Não verificado", "O chkdsk não abriu. Veja o Registro.", False
    if health: return "err", "Com erros", "O Windows achou erros que só dá para consertar com o disco livre, ao reiniciar o PC.", True
    if code in (0, 2): return "ok", "Sem erros", "O sistema de arquivos está íntegro.", False
    if code == 1: return "ok", "Corrigido", "Havia erros e o Windows consertou na hora.", False
    if code == 3: return "warn", "Não verificado", "O chkdsk não conseguiu verificar este disco. Acontece com disco que não é NTFS ou está bloqueado pelo BitLocker.", False
    return "warn", "Precisa de atenção", f"O chkdsk não deu o disco como limpo (código {code}). Consertar ao reiniciar faz a verificação completa.", True

def scan_disk_errors(root, log):
    """chkdsk /scan: verifica com o Windows em uso, sem reiniciar. O que é simples o próprio Windows conserta na hora."""
    drive = root[:2]
    log(f"iniciando chkdsk {drive} /scan")
    code, out = run(["chkdsk", drive, "/scan"], timeout=7200, encoding="oem")
    _, health_out = ps(VOLUME_HEALTH_PS, timeout=60, env={"LETRA": drive[0]})
    health = parse_volume_health(health_out)
    kind, label, note, fixable = chkdsk_verdict(code, health)
    log(f"chkdsk {drive} terminou com código {code}, estado do volume {health}: {label}")
    for line in [l.strip() for l in (out or "").splitlines() if l.strip()][-12:]: log(f"chkdsk  {line}")
    return {"drive": drive, "kind": kind, "label": label, "note": note, "fixable": fixable, "scheduled": False}

def schedule_disk_fix(drive, log):
    """Marca o disco para o Windows verificar e consertar no próximo reinício. Usa o fsutil porque o chkdsk /f faz
    perguntas (S/N ou Y/N, conforme o idioma) e, em disco de dados, desmontaria o disco com arquivos abertos."""
    code, out = run(["fsutil", "dirty", "set", drive], timeout=30, encoding="oem")
    log(f"fsutil dirty set {drive}: código {code} {out}")
    return code == 0


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
