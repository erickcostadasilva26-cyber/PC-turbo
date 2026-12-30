# -*- coding: utf-8 -*-
"""Diagnóstico e manutenção: dispositivos com problema, Microsoft Defender, Windows Update,
análise do espaço e arquivos duplicados. As leituras não mudam nada; as ações pedem confirmação na tela."""
from .core import *  # noqa: F401,F403
from .system import *  # noqa: F401,F403
from .tasks import *  # noqa: F401,F403
from .diagnostics import *  # noqa: F401,F403
import heapq

def _ps_json_list(script, timeout=90, env=None):
    """Roda um script que termina em ConvertTo-Json e devolve (ok, lista). Um item vem como objeto; vários como lista."""
    code, out = ps(script, timeout=timeout, env=env)
    if code != 0: return False, []
    try: data = json.loads((out or "").strip().splitlines()[-1]) if (out or "").strip() else []
    except (ValueError, IndexError): return False, []
    if isinstance(data, dict): data = [data]
    return True, [d for d in data if isinstance(d, dict)] if isinstance(data, list) else []

# --------------------------------------------------------------------------
# Peças do PC (tela Painel): uma leitura só, porque roda toda vez que o programa abre
# --------------------------------------------------------------------------
HARDWARE_PS = r"""
$ErrorActionPreference='SilentlyContinue'
$c=Get-CimInstance Win32_Processor | Select-Object -First 1; $os=Get-CimInstance Win32_OperatingSystem; $pc=Get-CimInstance Win32_ComputerSystem
$m=Get-CimInstance Win32_PhysicalMemory | Select-Object -First 1; $d=Get-PhysicalDisk | Select-Object -First 1
$u=Get-CimInstance Win32_UserAccount -Filter ("Name='" + ($env:USERNAME -replace "'","''") + "' AND LocalAccount=True") | Select-Object -First 1
[pscustomobject]@{ cpu=[string]$c.Name; cores=[string]$c.NumberOfCores; gpus=@(Get-CimInstance Win32_VideoController | Where-Object { $_.Name } | ForEach-Object { [string]$_.Name })
  ram=[double]$pc.TotalPhysicalMemory; ram_code=[int]$m.SMBIOSMemoryType; os=[string]$os.Caption; build=[string]$os.BuildNumber
  disk=[string]$d.MediaType; disk_model=[string]$d.FriendlyName; user=[string]$u.FullName } | ConvertTo-Json -Compress
"""

def hardware_info(row):
    """Linha do HARDWARE_PS no formato que as telas usam. O que o Windows não informou fica vazio."""
    text = lambda key: " ".join(str(row.get(key) or "").split())
    gpus = row.get("gpus") or []; gpus = [gpus] if isinstance(gpus, str) else gpus
    return {"cpu": text("cpu"), "cores": text("cores"), "gpu": " · ".join(gpus), "ram": f"{row['ram'] / 1024 ** 3:.0f} GB" if row.get("ram") else "",
            "ram_type": {20: "DDR", 21: "DDR2", 24: "DDR3", 26: "DDR4", 34: "DDR5"}.get(row.get("ram_code"), ""),
            "os": text("os") or platform.platform(), "os_ver": text("build") or "—", "disk": text("disk"), "disk_model": text("disk_model"),
            "user": text("user") or os.getenv("USERNAME", "")}

# --------------------------------------------------------------------------
# Dispositivos com problema
# --------------------------------------------------------------------------
# Códigos do Gerenciador de Dispositivos (ConfigManagerErrorCode). 24 e 45 = aparelho não conectado agora: não é defeito.
DEVICE_ERRORS = {
    1: ("O dispositivo não está configurado direito.", "driver"),
    3: ("O driver está corrompido ou falta memória para ele.", "driver"),
    10: ("O dispositivo não conseguiu iniciar.", "driver"),
    12: ("Não há recursos livres para o dispositivo (conflito).", "driver"),
    14: ("Precisa reiniciar o PC para funcionar.", "reboot"),
    18: ("O driver precisa ser reinstalado.", "driver"),
    19: ("A configuração no registro está danificada.", "driver"),
    21: ("O Windows está removendo o dispositivo.", "reboot"),
    22: ("O dispositivo foi desativado.", "disabled"),
    28: ("O driver não está instalado.", "driver"),
    31: ("O dispositivo não está funcionando direito.", "driver"),
    32: ("O driver foi desativado.", "driver"),
    39: ("O driver está corrompido ou faltando.", "driver"),
    43: ("O Windows parou o dispositivo porque ele relatou um problema.", "driver"),
    48: ("O driver foi bloqueado por causar problemas.", "driver"),
    52: ("O Windows não conseguiu verificar a assinatura do driver.", "driver"),
}
DEVICE_IGNORED = {24, 45}

DEVICES_PS = r"""
Get-CimInstance Win32_PnPEntity | Where-Object { $_.ConfigManagerErrorCode -ne 0 } |
  Select-Object @{n='name';e={[string]$_.Name}}, @{n='cls';e={[string]$_.PNPClass}}, @{n='code';e={[int]$_.ConfigManagerErrorCode}}, @{n='id';e={[string]$_.PNPDeviceID}} |
  ConvertTo-Json -Compress
"""

# O aparelho nem disse quem é: o Windows põe fabricante 0000. Não existe driver para isso.
USB_UNKNOWN = "USB\\VID_0000"

def device_key(dev_id, code):
    """Marca de um aviso ignorado. Só o resumo: o endereço do aparelho pode ter número de série, e as preferências vão no pacote de suporte."""
    return hashlib.sha256(f"{dev_id}|{code}".encode("utf-8")).hexdigest()[:20]

def problem_devices(rows):
    """Só os dispositivos com defeito de verdade, com a explicação em português e o que fazer."""
    out, seen = [], {}
    for r in rows:
        try: code = int(r.get("code") or 0)
        except (TypeError, ValueError): continue
        if code == 0 or code in DEVICE_IGNORED: continue
        name = str(r.get("name") or "").strip() or "Dispositivo sem nome"; dev_id = str(r.get("id") or "").upper()
        why, kind = DEVICE_ERRORS.get(code, (f"O Windows informa o erro {code}.", "driver"))
        unknown = dev_id.startswith(USB_UNKNOWN)
        if unknown or (code == 43 and dev_id.startswith("USB\\")): kind = "usb"
        if unknown: name, why = "Aparelho USB não reconhecido", "Um aparelho ligado no USB não respondeu ao Windows."
        key = (name, code)
        if key in seen: seen[key]["keys"].append(device_key(dev_id, code)); seen[key]["ids"].append(dev_id); continue
        tip = {"driver": "Procure um driver novo em Drivers ou reinstale pelo Gerenciador de Dispositivos.",
               "usb": "Quase sempre é cabo, porta, hub ou o próprio aparelho, não driver.", "reboot": "Reinicie o PC.", "disabled": "Se foi de propósito, está tudo certo. Para ligar, use o Gerenciador de Dispositivos."}[kind]
        seen[key] = {"name": name, "cls": str(r.get("cls") or ""), "code": code, "why": why, "tip": tip, "kind": kind, "ids": [dev_id], "keys": [device_key(dev_id, code)]}; out.append(seen[key])
    order = {"usb": 0, "driver": 0, "reboot": 1, "disabled": 2}
    return sorted(out, key=lambda d: (order[d["kind"]], d["name"].lower()))

# Só mexe no que continua com erro: se o aparelho voltou sozinho entre a leitura e o clique, fica como está.
# Sem identidade, tira da lista e manda o Windows procurar de novo; com identidade, só reinicia.
USB_RETRY_PS = r"""
$ok = 0; $bad = 0; $reboot = 0
foreach ($id in ($env:PCT_DEVS -split "`n")) {
  $d = Get-CimInstance Win32_PnPEntity | Where-Object { $_.PNPDeviceID -eq $id -and $_.ConfigManagerErrorCode -ne 0 }
  if (-not $d) { continue }
  if ($id -like 'USB\VID_0000*') { & pnputil.exe /remove-device $id | Out-Null } else { & pnputil.exe /restart-device $id | Out-Null }
  if ($LASTEXITCODE -eq 3010) { $reboot++ } elseif ($LASTEXITCODE -eq 0) { $ok++ } else { $bad++ }
}
if ($ok + $reboot) { & pnputil.exe /scan-devices | Out-Null; Start-Sleep -Seconds 5 }
if ($bad) { 'FALHOU' } elseif ($reboot) { 'REBOOT' } else { 'OK' }
"""

def retry_usb(ids):
    """Reinicia a conexão dos aparelhos USB com erro e lê de novo. O resultado que vale é a leitura."""
    ids = [i for i in ids if i.startswith("USB\\")]
    out = ps(USB_RETRY_PS, timeout=90, env={"PCT_DEVS": "\n".join(ids)})[1] if ids and IS_WIN else "FALHOU"
    last = (str(out or "").split() or ["FALHOU"])[-1]   # Windows antigo (antes do 2004) não tem o comando: conta como falha
    return dict(read_problem_devices(), retry=last if last in ("OK", "REBOOT") else "FALHOU")

def same_problem(old, items, ignored=()):
    """O mesmo aviso na leitura nova. Aparelho sem identidade muda de endereço ao trocar de porta: vale outro igual que não esteja ignorado."""
    for d in items:
        if set(d["ids"]) & set(old["ids"]): return d
    if old["ids"][0].startswith(USB_UNKNOWN):
        for d in items:
            if d["ids"][0].startswith(USB_UNKNOWN) and not set(d["keys"]) <= set(ignored): return d
    return None

def read_problem_devices():
    ok, rows = _ps_json_list(DEVICES_PS, timeout=60)
    return {"ok": ok, "items": problem_devices(rows) if ok else []}

# --------------------------------------------------------------------------
# Microsoft Defender
# --------------------------------------------------------------------------
# [long]: quem nunca fez verificação recebe 4294967295 do Windows, que não cabe em [int] e derrubava a leitura inteira.
DEFENDER_PS = r"""
$st = $null; try { $st = Get-MpComputerStatus -ErrorAction Stop } catch {}
$av = @(); try { $av = @(Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntiVirusProduct -ErrorAction Stop | ForEach-Object { [string]$_.displayName }) } catch {}
[pscustomobject]@{
  ok = [bool]$st
  enabled = $(if($st){[bool]$st.AntivirusEnabled}else{$null})
  realtime = $(if($st){[bool]$st.RealTimeProtectionEnabled}else{$null})
  mode = $(if($st){[string]$st.AMRunningMode}else{""})
  sig_age = $(if($st){[long]$st.AntivirusSignatureAge}else{$null})
  quick_age = $(if($st){[long]$st.QuickScanAge}else{$null})
  tamper = $(if($st){[bool]$st.IsTamperProtected}else{$null})
  products = $av
} | ConvertTo-Json -Compress
"""

def defender_verdict(d):
    """(tipo, título, explicação). Outro antivírus ativo também é proteção: não é alerta."""
    others = [p for p in (d.get("products") or []) if p and "defender" not in p.lower()]
    mode = (d.get("mode") or "").lower()
    if not d.get("ok") or "passive" in mode or "passivo" in mode:
        if others: return "ok", f"Protegido por {others[0]}", "O Microsoft Defender fica de lado quando outro antivírus está ativo. Isso é normal."
        return "warn", "Não deu para ler o Defender", "O Windows não informou o estado da proteção. Confira em Segurança do Windows."
    if not d.get("enabled") or not d.get("realtime"):
        return "err", "A proteção em tempo real está desligada", "Ligue em Segurança do Windows > Proteção contra vírus e ameaças."
    age = d.get("sig_age")
    if isinstance(age, int) and age > 3650: return "warn", "Proteção ligada, mas desatualizada", "As definições de vírus nunca foram atualizadas neste PC. Clique em Atualizar definições."
    if isinstance(age, int) and age > 7:
        return "warn", "Proteção ligada, mas desatualizada", f"As definições de vírus têm {age} dias. Clique em Atualizar definições."
    return "ok", "Protegido", "Proteção em tempo real ligada e definições de vírus em dia."

def read_defender():
    code, out = ps(DEFENDER_PS, timeout=60)
    try: d = json.loads((out or "").strip().splitlines()[-1])
    except (ValueError, IndexError): d = {"ok": False}
    if not isinstance(d, dict): d = {"ok": False}
    if isinstance(d.get("products"), str): d["products"] = [d["products"]]
    return d

def defender_fresh(d):
    return isinstance(d.get("sig_age"), int) and d["sig_age"] <= 7

def defender_update_signatures(log, wait=time.sleep):
    """Atualiza e confere se a versão mudou. Devolve (resultado, leitura nova): "ok", "igual" (o Windows aceitou, mas segue antiga) ou "falhou".
    Em PC de empresa a primeira tentativa vai ao servidor interno, que pode responder certo sem ter nada novo; a segunda vai direto à Microsoft."""
    before = d = read_defender(); accepted = False
    for source, where in (("", "padrão do Windows"), (" -UpdateSource MMPC", "direto da Microsoft")):
        code, out = ps(f"Update-MpSignature{source} -ErrorAction Stop; 'OK'", timeout=600); accepted = accepted or code == 0
        for pause in (0, 3, 6):   # o Windows leva alguns segundos para mostrar a versão nova
            wait(pause); d = read_defender()
            if defender_fresh(d) or code != 0: break
        log(f"Defender: atualizar definições ({where}): {'aceito' if code == 0 else out}; idade agora: {d.get('sig_age', 'não lida')} dia(s)")
        if defender_fresh(d) and (code == 0 or not defender_fresh(before)): return "ok", d
    return ("igual" if accepted else "falhou"), d

def defender_quick_scan(log):
    """Verificação rápida e quantas ameaças o Defender achou nela. Pode levar de 5 a 30 minutos."""
    script = r"""
    $t0 = Get-Date
    Start-MpScan -ScanType QuickScan -ErrorAction Stop
    $n = @(Get-MpThreatDetection -ErrorAction SilentlyContinue | Where-Object { $_.InitialDetectionTime -ge $t0 }).Count
    "AMEACAS=$n"
    """
    code, out = ps(script, timeout=3600)
    m = re.search(r"AMEACAS=(\d+)", out or "")
    log(f"Defender: verificação rápida terminou ({'ok' if code == 0 else out})")
    return code == 0, (int(m.group(1)) if m else None)

# --------------------------------------------------------------------------
# Windows Update (sem drivers: eles ficam na tela Drivers)
# --------------------------------------------------------------------------
WU_SEARCH_PS = r"""
$s = New-Object -ComObject Microsoft.Update.Session
$r = $s.CreateUpdateSearcher().Search("IsInstalled=0 AND IsHidden=0 AND Type='Software'")
@($r.Updates | ForEach-Object { [pscustomobject]@{ title=[string]$_.Title; kb=(@($_.KBArticleIDs) -join ','); mb=[math]::Round($_.MaxDownloadSize/1MB,0);
  reboot=[bool]$_.InstallationBehavior.RebootBehavior; optional=-not [bool]$_.AutoSelectOnWebSites } }) | ConvertTo-Json -Compress
"""

WU_INSTALL_PS = r"""
$want = $env:PCT_TITLES -split "`n" | Where-Object { $_ }
$s = New-Object -ComObject Microsoft.Update.Session
$r = $s.CreateUpdateSearcher().Search("IsInstalled=0 AND IsHidden=0 AND Type='Software'")
$col = New-Object -ComObject Microsoft.Update.UpdateColl
foreach ($u in $r.Updates) { if ($want -contains $u.Title) { if (-not $u.EulaAccepted) { $u.AcceptEula() }; $col.Add($u) | Out-Null } }
if ($col.Count -eq 0) { "NADA"; exit }
$dl = $s.CreateUpdateDownloader(); $dl.Updates = $col; $dl.Download() | Out-Null
$in = $s.CreateUpdateInstaller(); $in.Updates = $col; $res = $in.Install()
"RESULT=" + $res.ResultCode + ";REBOOT=" + $res.RebootRequired
for ($i = 0; $i -lt $col.Count; $i++) { "ITEM=" + $res.GetUpdateResult($i).ResultCode + "|" + $col.Item($i).Title }
"""

# Lê as atualizações de driver do Windows Update (com o ID de hardware de cada pacote) e os aparelhos do PC
# (IDs de hardware, versão e data do driver instalado). Só lê.
DRIVER_SCAN_PS = r"""
$drv = @{}
Get-CimInstance Win32_PnPSignedDriver -ErrorAction SilentlyContinue | ForEach-Object { if ($_.DeviceID) { $drv[[string]$_.DeviceID] = $_ } }
$devs = @(Get-CimInstance Win32_PnPEntity -ErrorAction SilentlyContinue | Where-Object { $_.HardwareID } | ForEach-Object {
  $s = $drv[[string]$_.DeviceID]
  [pscustomobject]@{ Name = [string]$_.Name; Hw = @($_.HardwareID); Ver = [string]$s.DriverVersion; Cls = [string]$s.DeviceClass;
                     Date = $(if ($s.DriverDate) { $s.DriverDate.ToString('yyyy-MM-dd') } else { '' }) } })
$ups = @()
try {
  $res = (New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher().Search("IsInstalled=0 AND Type='Driver'")
  $ups = @($res.Updates | ForEach-Object { [pscustomobject]@{ Title = [string]$_.Title; Model = [string]$_.DriverModel; Hw = [string]$_.DriverHardwareID;
    Cls = [string]$_.DriverClass; Manuf = [string]$_.DriverManufacturer;
    VerDate = $(if ($_.DriverVerDate) { ([datetime]$_.DriverVerDate).ToString('yyyy-MM-dd') } else { '' });
    Ms = [long]($_.LastDeploymentChangeTime.ToUniversalTime() - [datetime]'1970-01-01').TotalMilliseconds } })
} catch { "@@ERR@@$($_.Exception.Message)"; exit }
'@@DEV@@' + (ConvertTo-Json -InputObject $devs -Compress -Depth 3) + '@@UPD@@' + (ConvertTo-Json -InputObject $ups -Compress)
"""

# Instala UM driver do Windows Update pelo título. Downloader/Installer.Updates começam vazios (nulos):
# é preciso montar uma UpdateColl e atribuir. Antes o script chamava .Updates.Add e falhava (0x80240004).
DRIVER_INSTALL_PS = r"""
$ErrorActionPreference = 'Stop'
try {
  $s = New-Object -ComObject Microsoft.Update.Session
  $r = $s.CreateUpdateSearcher().Search("IsInstalled=0 AND Type='Driver'")
  $u = $r.Updates | Where-Object { $_.Title -eq $env:PCT_TITLE } | Select-Object -First 1
  if (-not $u) { "NAO_ENCONTRADO"; exit }
  if (-not $u.EulaAccepted) { $u.AcceptEula() }
  $col = New-Object -ComObject Microsoft.Update.UpdateColl; $col.Add($u) | Out-Null
  $dl = $s.CreateUpdateDownloader(); $dl.Updates = $col; $dl.Download() | Out-Null
  $in = $s.CreateUpdateInstaller(); $in.Updates = $col; $ir = $in.Install()
  "RESULTCODE=" + $ir.ResultCode + ";REBOOT=" + $ir.RebootRequired
} catch { "ERRO=" + $_.Exception.Message }
"""

def parse_driver_install(out):
    """('ok'|'naoachou'|'erro', reiniciar?, mensagem). ResultCode do Windows Update: 2 = ok, 3 = ok com avisos."""
    text = out or ""
    if "NAO_ENCONTRADO" in text: return "naoachou", False, "O Windows Update não oferece mais essa atualização (talvez já tenha sido instalada)."
    m = re.search(r"RESULTCODE=(\d+);REBOOT=(\w+)", text)
    if m and m.group(1) in ("2", "3"): return "ok", m.group(2).lower() == "true", ""
    e = re.search(r"ERRO=(.*)", text)
    if e: return "erro", False, " ".join(e.group(1).split())[:200]
    return "erro", False, (f"O Windows Update terminou com o código {m.group(1)}." if m else "O Windows Update não respondeu.")

def install_driver_update(title, log):
    code, out = ps(DRIVER_INSTALL_PS, timeout=900, env={"PCT_TITLE": title})
    log(f"driver {title[:80]}: {(out or '').strip()[-300:]}")
    return parse_driver_install(out)

WU_MAX_MB = 20480   # o Windows só informa o tamanho máximo, que em atualização cumulativa chega a 104 GB: acima de 20 GB, não mostra

def read_windows_updates():
    ok, rows = _ps_json_list(WU_SEARCH_PS, timeout=600)
    for r in rows:
        if int(r.get("mb") or 0) > WU_MAX_MB: r["mb"] = 0
    items = [{"title": str(r.get("title") or ""), "kb": str(r.get("kb") or ""), "mb": int(r.get("mb") or 0),
              "optional": bool(r.get("optional"))} for r in rows if r.get("title")]
    return {"ok": ok, "items": items}

def parse_wu_install(out):
    """ResultCode do Windows Update: 2 = ok, 3 = ok com erros, 4 = falhou, 5 = cancelado."""
    res = {"result": None, "reboot": False, "ok": [], "failed": []}
    for line in (out or "").splitlines():
        m = re.match(r"RESULT=(\d+);REBOOT=(\w+)", line.strip())
        if m: res["result"] = int(m.group(1)); res["reboot"] = m.group(2).lower() == "true"
        m = re.match(r"ITEM=(\d+)\|(.*)", line.strip())
        if m: (res["ok"] if m.group(1) in ("2", "3") else res["failed"]).append(m.group(2))
    return res

def install_windows_updates(titles, log):
    code, out = ps(WU_INSTALL_PS, timeout=7200, env={"PCT_TITLES": "\n".join(titles)})
    log(f"Windows Update: {out}")
    return parse_wu_install(out)

# --------------------------------------------------------------------------
# Análise do espaço
# --------------------------------------------------------------------------
def analyze_space(root, max_seconds=25.0, top_files=15, min_file=50 * 1024 ** 2, clock=time.monotonic):
    """Soma o tamanho de cada pasta de primeiro nível e guarda os maiores arquivos. Não segue atalhos.
    Para no limite de tempo e avisa que o resultado é parcial."""
    folders, biggest, t0, partial, scanned = {}, [], clock(), False, 0
    def keep(size, path):
        if size < min_file: return
        if len(biggest) < top_files: heapq.heappush(biggest, (size, path))
        elif size > biggest[0][0]: heapq.heapreplace(biggest, (size, path))
    try: entries = list(os.scandir(root))
    except OSError: return {"folders": [], "files": [], "partial": False, "total": 0, "scanned": 0}
    loose = 0
    for top in entries:
        if partial: break
        try:
            if top.is_symlink(): continue
            if top.is_file(follow_symlinks=False):
                size = top.stat(follow_symlinks=False).st_size; loose += size; keep(size, top.path)
                continue
            if not top.is_dir(follow_symlinks=False): continue
        except OSError: continue
        total, stack = 0, [top.path]
        while stack:
            if clock() - t0 > max_seconds: partial = True; break
            path = stack.pop()
            try: it = os.scandir(path)
            except OSError: continue
            with it:
                for e in it:
                    try:
                        if e.is_symlink(): continue
                        if e.is_dir(follow_symlinks=False): stack.append(e.path); continue
                        size = e.stat(follow_symlinks=False).st_size
                    except OSError: continue
                    total += size; scanned += 1; keep(size, e.path)
        folders[top.name] = total
    if loose: folders["(arquivos soltos)"] = loose
    return {"folders": sorted(folders.items(), key=lambda kv: -kv[1]), "files": sorted(biggest, reverse=True),
            "partial": partial, "total": sum(folders.values()), "scanned": scanned}

# --------------------------------------------------------------------------
# Arquivos duplicados
# --------------------------------------------------------------------------
def _hash_file(path, limit=None, chunk=1024 * 1024):
    h = hashlib.sha256(); left = limit
    with open(path, "rb") as f:
        while True:
            n = chunk if left is None else min(chunk, left)
            if n <= 0: break
            b = f.read(n)
            if not b: break
            h.update(b)
            if left is not None: left -= len(b)
    return h.hexdigest()

def find_duplicates(root, min_size=1024 * 1024, max_seconds=60.0, clock=time.monotonic):
    """Grupos de arquivos iguais (mesmo conteúdo, não só mesmo nome): tamanho, depois início do arquivo, depois o arquivo inteiro.
    Só lê. Devolve os grupos do maior desperdício para o menor."""
    t0, by_size, partial = clock(), {}, False
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not os.path.islink(os.path.join(dirpath, d))]
        for fn in filenames:
            p = os.path.join(dirpath, fn)
            try:
                if os.path.islink(p): continue
                size = os.path.getsize(p)
            except OSError: continue
            if size >= min_size: by_size.setdefault(size, []).append(p)
        if clock() - t0 > max_seconds: partial = True; break
    groups = []
    for size, paths in by_size.items():
        if len(paths) < 2: continue
        heads = {}
        for p in paths:
            try: heads.setdefault(_hash_file(p, 64 * 1024), []).append(p)
            except OSError: pass
        for same_head in heads.values():
            if len(same_head) < 2: continue
            full = {}
            for p in same_head:
                if clock() - t0 > max_seconds: partial = True; break
                try: full.setdefault(_hash_file(p), []).append(p)
                except OSError: pass
            for same in full.values():
                if len(same) >= 2: groups.append({"size": size, "paths": sorted(same), "waste": size * (len(same) - 1)})
    groups.sort(key=lambda g: -g["waste"])
    return {"groups": groups, "partial": partial, "waste": sum(g["waste"] for g in groups)}

def safe_to_remove(group_paths, chosen):
    """Nunca deixa um grupo sem nenhuma cópia: pelo menos um arquivo de cada grupo fica."""
    chosen = [p for p in chosen if p in group_paths]
    return chosen if len(chosen) < len(group_paths) else chosen[:-1]

def send_to_recycle_bin(paths):
    """Manda para a Lixeira (dá para recuperar). Devolve quantos foram. Fora do Windows não faz nada."""
    if not IS_WIN or not paths: return 0
    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [("hwnd", ctypes.c_void_p), ("wFunc", ctypes.c_uint), ("pFrom", ctypes.c_wchar_p), ("pTo", ctypes.c_wchar_p),
                    ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", ctypes.c_int), ("hNameMappings", ctypes.c_void_p),
                    ("lpszProgressTitle", ctypes.c_wchar_p)]
    done = 0
    for p in paths:
        if not os.path.isfile(p): continue
        op = SHFILEOPSTRUCTW(None, 3, p + "\0\0", None, 0x0040 | 0x0010 | 0x0004 | 0x0400, 0, None, None)   # DELETE, ALLOWUNDO, NOCONFIRMATION, SILENT, NOERRORUI
        if ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op)) == 0 and not os.path.exists(p): done += 1
    return done


# --------------------------------------------------------------------------
# Rede: testes (só medem) e reparo (Winsock + TCP/IP + DNS)
# --------------------------------------------------------------------------
# 20 pings de 1 s no máximo para o roteador (rota padrão) e para a internet (1.1.1.1).
NET_PING_PS = r"""
$gw = (Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue | Sort-Object RouteMetric | Select-Object -First 1).NextHop
$p = New-Object System.Net.NetworkInformation.Ping
function P($h, $label) { if (-not $h -or $h -eq '0.0.0.0') { return $null }; $t = @(); $lost = 0
  for ($i = 0; $i -lt 20; $i++) { try { $r = $p.Send($h, 1000) } catch { $r = $null }
    if ($r -and $r.Status -eq 'Success') { $t += [int]$r.RoundtripTime } else { $lost++ }; Start-Sleep -Milliseconds 100 }
  [pscustomobject]@{ target=$label; host=[string]$h; times=$t; lost=$lost } }
@((P $gw 'roteador'), (P '1.1.1.1' 'internet')) | Where-Object { $_ } | ConvertTo-Json -Compress -Depth 3
"""
# Cloudflare recusa pedido grande ou sem cara de navegador (403): pedimos 25 MB por vez. O segundo serve de reserva.
SPEED_URLS = ["https://speed.cloudflare.com/__down?bytes=25000000", "https://proof.ovh.net/files/100Mb.dat"]

def summarize_pings(times, lost):
    """Média, variação (diferença média entre pings seguidos) e perda em %, de uma série de pings."""
    times = [int(t) for t in (times or [])]; total = len(times) + int(lost or 0)
    if not total: return {"avg": None, "jitter": None, "loss": 100}
    jit = sum(abs(a - b) for a, b in zip(times, times[1:])) / (len(times) - 1) if len(times) > 1 else 0
    return {"avg": round(sum(times) / len(times)) if times else None, "jitter": round(jit), "loss": round(100 * int(lost or 0) / total)}

# Pelo .NET do Windows, não pelo Python: assim valem o proxy e os certificados do sistema
# (rede de empresa com inspeção de HTTPS barrava o download pelo Python).
DOWNLOAD_PS = r"""
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$max = [double]$env:PCT_SECS; $err = ''
foreach ($u in ($env:PCT_URLS -split "`n" | Where-Object { $_ })) {
  $got = 0; $sw = [Diagnostics.Stopwatch]::StartNew()
  try {
    while ($sw.Elapsed.TotalSeconds -lt $max -and $got -lt 100MB) {
      $req = [Net.WebRequest]::Create($u); $req.Timeout = 10000
      $req.UserAgent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) PC Turbo'; $req.Referer = 'https://speed.cloudflare.com/'
      $resp = $req.GetResponse(); $st = $resp.GetResponseStream(); $buf = New-Object byte[] 262144
      while ($sw.Elapsed.TotalSeconds -lt $max -and $got -lt 100MB) { $n = $st.Read($buf, 0, $buf.Length); if ($n -le 0) { break }; $got += $n }
      $st.Close(); $resp.Close()
    }
    "BYTES=$got;SECS=" + $sw.Elapsed.TotalSeconds.ToString([Globalization.CultureInfo]::InvariantCulture); exit
  } catch {
    $e = $_.Exception; while ($e.InnerException) { $e = $e.InnerException }
    $code = 0; try { $code = [int]$e.Response.StatusCode } catch {}
    if ($got -ge 1048576) { "BYTES=$got;SECS=" + $sw.Elapsed.TotalSeconds.ToString([Globalization.CultureInfo]::InvariantCulture); exit }
    $err = if ($code) { "HTTP=$code" } else { $e.Message }
  }
}
"ERR=$err"
"""

def parse_download(out):
    """(Mbps, erro). Mbps None quando não deu para medir; erro curto para mostrar na tela."""
    for line in (out or "").splitlines():
        m = re.fullmatch(r"BYTES=(\d+);SECS=([\d.]+)", line.strip())
        if m:
            got, secs = int(m.group(1)), float(m.group(2))
            return (round(got * 8 / secs / 1e6, 1), "") if secs > 0.5 and got >= 1024 * 1024 else (None, "a conexão mandou poucos dados")
        if line.strip().startswith("ERR="):
            msg = " ".join(line.strip()[4:].split())
            m = re.fullmatch(r"HTTP=(\d+)", msg)
            if m: return None, f"o site do teste recusou o acesso (erro {m.group(1)}); redes de empresa costumam bloquear"
            return None, msg[:120] or "erro desconhecido"
    return None, "o teste não respondeu"

def measure_download(urls=SPEED_URLS, max_seconds=8):
    code, out = ps(DOWNLOAD_PS, timeout=60, env={**os.environ, "PCT_URLS": "\n".join(urls), "PCT_SECS": str(max_seconds)})
    return parse_download(out)

def dns_check(name="www.microsoft.com"):
    import socket
    t0 = time.monotonic()
    try: socket.getaddrinfo(name, 443); return round((time.monotonic() - t0) * 1000)
    except OSError: return None

def run_network_test():
    ok, rows = _ps_json_list(NET_PING_PS, timeout=120)
    pings = {str(r.get("target")): {"host": str(r.get("host") or ""), **summarize_pings(r.get("times") if isinstance(r.get("times"), list) else ([r["times"]] if isinstance(r.get("times"), int) else []), r.get("lost"))} for r in rows}
    mbps, why = measure_download()
    return {"ok": ok, "pings": pings, "dns_ms": dns_check(), "mbps": mbps, "mbps_err": why}

def network_verdict(res):
    """(tipo, frase) do resultado. Começa pelo que mais explica o problema: roteador, internet, DNS e por fim a velocidade."""
    gw, net = res.get("pings", {}).get("roteador"), res.get("pings", {}).get("internet")
    if gw and gw["loss"] >= 50: return "err", "O PC quase não fala com o roteador. Confira o cabo ou o sinal do Wi-Fi."
    if not net or net["loss"] >= 50: return "err", "Sem resposta da internet. Se o roteador respondeu, o problema é na operadora ou no modem."
    if res.get("dns_ms") is None: return "err", "A internet responde, mas os nomes de sites não. O Reparar a rede costuma resolver."
    if net["loss"] >= 5 or (gw and gw["loss"] >= 5): return "warn", "Há perda de pacotes: em jogos e chamadas isso vira travadas."
    if (net["jitter"] or 0) >= 30 or (net["avg"] or 0) >= 100: return "warn", "A conexão funciona, mas oscila. Em jogos, prefira cabo ao Wi-Fi."
    return "ok", "A conexão está estável."

def network_tiles(r):
    """Os números do teste de rede: [(cor, nome, número, legenda)]. Sem medida de download não é falha (rede de empresa costuma bloquear o site do teste)."""
    grade = lambda bad, warn: "r" if bad else "y" if warn else "g"
    out = []
    for key, label in (("roteador", "Roteador"), ("internet", "Internet")):
        p = r.get("pings", {}).get(key)
        if p: out.append((grade(p["loss"] >= 50, p["loss"] >= 5 or (p["jitter"] or 0) >= 30 or (p["avg"] or 0) >= 100), label, "—" if p["avg"] is None else f"{p['avg']} ms",
                          "não respondeu" if p["avg"] is None else f"{p['loss']}% de perda, variação de {p['jitter']} ms"))
    dns, mb = r.get("dns_ms"), r.get("mbps")
    out.append((grade(dns is None, (dns or 0) >= 300), "DNS", "—" if dns is None else f"{dns} ms", "não respondeu" if dns is None else "para achar os sites"))
    out.append(("b", "Download", "—", "não deu para medir" + (f": {r['mbps_err']}" if r.get("mbps_err") else "")) if mb is None else (grade(False, mb < 10), "Download", f"{mb:g} Mbps", "velocidade medida agora"))
    return out

NET_REPAIR_STEPS = [(["netsh", "winsock", "reset"], "Winsock"), (["netsh", "int", "ip", "reset"], "TCP/IP"), (["ipconfig", "/flushdns"], "cache de DNS")]

def repair_network(log):
    """Reseta Winsock, TCP/IP e o cache de DNS. Não tem desfazer; termina com reinício."""
    ok_all = True
    for cmd, label in NET_REPAIR_STEPS:
        code, out = run(cmd, timeout=90, encoding="utf-8")
        last = ((out or "").strip().splitlines() or [""])[-1]
        log(f"{'ok         ' if code == 0 else 'falhou     '}{label}: {last[:160]}")
        # "netsh int ip reset" devolve 1 quando um único item está protegido pelo Windows, com o resto feito
        ok_all = ok_all and (code == 0 or (code == 1 and label == "TCP/IP"))
    return ok_all

# --------------------------------------------------------------------------
# Impressão travada
# --------------------------------------------------------------------------
PRINT_QUEUE_PS = r"""
$s = Get-Service Spooler -ErrorAction SilentlyContinue
$pr = @(); if ($s -and $s.Status -eq 'Running') { $pr = @(Get-Printer -ErrorAction SilentlyContinue | ForEach-Object {
  $j = @(Get-PrintJob -PrinterName $_.Name -ErrorAction SilentlyContinue)
  [pscustomobject]@{ name=[string]$_.Name; jobs=$j.Count; stuck=@($j | Where-Object { [string]$_.JobStatus -match 'Error|Blocked|Paused|Deleting|Offline' }).Count } }) }
@([pscustomobject]@{ status=[string]$s.Status; start=[string]$s.StartType; printers=$pr }) | ConvertTo-Json -Compress -Depth 3
"""

PRINT_FIX_PS = r"""
$s = Get-Service Spooler -ErrorAction Stop
if ([string]$s.StartType -eq 'Disabled') { 'DISABLED'; exit }
$d = Join-Path $env:SystemRoot 'System32\spool\PRINTERS'; $n = 0
try {
  Stop-Service Spooler -Force -ErrorAction Stop
  $f = @(Get-ChildItem -LiteralPath $d -File -ErrorAction SilentlyContinue); $n = $f.Count
  $f | Remove-Item -Force -ErrorAction SilentlyContinue
} finally { Start-Service Spooler -ErrorAction SilentlyContinue }
if ((Get-Service Spooler).Status -eq 'Running') { "OK=$n" } else { 'NOSTART' }
"""

def read_print_queue():
    ok, rows = _ps_json_list(PRINT_QUEUE_PS, timeout=60)
    r = rows[0] if rows else {}
    prs = r.get("printers") or []
    prs = [prs] if isinstance(prs, dict) else [p for p in prs if isinstance(p, dict)]
    return {"ok": ok and bool(rows), "status": str(r.get("status") or ""), "start": str(r.get("start") or ""),
            "printers": [{"name": str(p.get("name") or ""), "jobs": int(p.get("jobs") or 0), "stuck": int(p.get("stuck") or 0)} for p in prs]}

def parse_print_fix(out):
    """('ok', n arquivos removidos) | ('disabled', 0) | ('nostart', 0) | ('fail', 0)."""
    for line in (out or "").splitlines():
        line = line.strip()
        if line == "DISABLED": return "disabled", 0
        if line == "NOSTART": return "nostart", 0
        m = re.fullmatch(r"OK=(\d+)", line)
        if m: return "ok", int(m.group(1))
    return "fail", 0

def fix_print_queue(log):
    code, out = ps(PRINT_FIX_PS, timeout=120)
    log(f"Destravar impressão: {(out or '').strip()[-200:]}")
    return parse_print_fix(out)


# --------------------------------------------------------------------------
# Consertos rápidos: som, Bluetooth, Microsoft Store e Windows Update
# --------------------------------------------------------------------------
# Cada script escreve UMA linha com o resultado (ver parse_quick_fix). Serviço que alguém deixou "Desativado" não é ligado
# escondido: pode ter sido de propósito, ou regra da empresa. O conserto para e diz qual é.
_FIX_HEAD = r"""
function Desativados($nomes) { @($nomes | Where-Object { $s = Get-Service $_ -ErrorAction SilentlyContinue; $s -and [string]$s.StartType -eq 'Disabled' }) }
"""

SOUND_FIX_PS = _FIX_HEAD + r"""
$svc = 'AudioEndpointBuilder','Audiosrv'
$off = Desativados $svc; if ($off) { "DISABLED=$($off -join ', ')"; exit }
try { foreach ($s in 'Audiosrv','AudioEndpointBuilder') { Stop-Service $s -Force -ErrorAction SilentlyContinue } }
finally { foreach ($s in $svc) { Start-Service $s -ErrorAction SilentlyContinue } }
$bad = @($svc | Where-Object { (Get-Service $_ -ErrorAction SilentlyContinue).Status -ne 'Running' })
if ($bad) { "NOSTART=$($bad -join ', ')"; exit }
if (@(Get-CimInstance Win32_SoundDevice -ErrorAction SilentlyContinue).Count) { 'OK' } else { 'NODEVICE' }
"""

# O adaptador em si fica no USB, PCI ou ACPI; os outros itens da classe Bluetooth são os aparelhos pareados.
BLUETOOTH_FIX_PS = _FIX_HEAD + r"""
$a = @(Get-PnpDevice -Class Bluetooth -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -match '^(USB|PCI|ACPI)\\' })
if (-not $a) { 'NODEVICE'; exit }
$svc = @('bthserv','BthAvctpSvc' | Where-Object { Get-Service $_ -ErrorAction SilentlyContinue })
$off = Desativados $svc; if ($off) { "DISABLED=$($off -join ', ')"; exit }
try {
  foreach ($s in 'BthAvctpSvc','bthserv') { Stop-Service $s -Force -ErrorAction SilentlyContinue }
  foreach ($d in $a) { & pnputil.exe /restart-device $d.InstanceId | Out-Null; if ($LASTEXITCODE -eq 3010) { $reboot = $true } elseif ($LASTEXITCODE -ne 0) { $bad = $true } }
} finally { Start-Sleep -Seconds 2; foreach ($s in $svc) { Start-Service $s -ErrorAction SilentlyContinue } }
if ((Get-Service bthserv -ErrorAction SilentlyContinue).Status -ne 'Running') { 'NOSTART=bthserv'; exit }
if ($reboot -or $bad) { 'REBOOT' } else { 'OK' }
"""

# wsreset limpa só o cache da loja (contas e apps ficam) e abre a loja no fim.
STORE_FIX_PS = _FIX_HEAD + r"""
$off = Desativados 'InstallService','AppXSvc','ClipSVC'; if ($off) { "DISABLED=$($off -join ', ')"; exit }
if (-not (Get-AppxPackage Microsoft.WindowsStore)) {
  $m = Get-AppxPackage -AllUsers Microsoft.WindowsStore | Select-Object -First 1
  if ($m) { Add-AppxPackage -DisableDevelopmentMode -Register (Join-Path $m.InstallLocation 'AppxManifest.xml') -ErrorAction SilentlyContinue }
  if (-not (Get-AppxPackage Microsoft.WindowsStore)) { 'NODEVICE'; exit }
}
Get-Process WinStore.App -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
$p = Start-Process wsreset.exe -WindowStyle Hidden -PassThru
if ($p.WaitForExit(120000)) { 'OK' } else { 'SLOW' }
"""

# Troca as pastas de download e de assinaturas por novas (o Windows recria). As antigas só são apagadas depois que os serviços voltam;
# se a troca falha no meio, a antiga volta para o lugar.
WU_FIX_PS = _FIX_HEAD + r"""
$svc = 'cryptsvc','bits','wuauserv'
$off = Desativados $svc; if ($off) { "DISABLED=$($off -join ', ')"; exit }
if ((Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired') -or
    (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending')) { 'PENDING'; exit }
if (Get-Process TiWorker -ErrorAction SilentlyContinue) { 'BUSY'; exit }
$sd = Join-Path $env:SystemRoot 'SoftwareDistribution'; $cr = Join-Path $env:SystemRoot 'System32\catroot2'
$feito = $false
try {
  foreach ($s in 'UsoSvc','wuauserv','bits','cryptsvc') { Stop-Service $s -Force -ErrorAction SilentlyContinue }
  foreach ($d in $sd, $cr) {
    if (Test-Path -LiteralPath "$d.pcturbo") { Remove-Item -LiteralPath "$d.pcturbo" -Recurse -Force -ErrorAction SilentlyContinue }
    for ($i = 0; $i -lt 5; $i++) {
      try { Rename-Item -LiteralPath $d "$(Split-Path $d -Leaf).pcturbo" -ErrorAction Stop; if ($d -eq $sd) { $feito = $true }; break }
      catch { foreach ($s in 'wuauserv','bits','cryptsvc') { Stop-Service $s -Force -ErrorAction SilentlyContinue }; Start-Sleep -Seconds 2 }
    }
  }
} finally { foreach ($s in $svc + 'UsoSvc') { Start-Service $s -ErrorAction SilentlyContinue } }
$bad = @($svc | Where-Object { (Get-Service $_).Status -ne 'Running' -and $_ -ne 'bits' -and $_ -ne 'wuauserv' })
foreach ($s in 'bits','wuauserv') { try { Start-Service $s -ErrorAction Stop } catch { $bad += $s } }
if ($bad) {
  foreach ($d in $sd, $cr) { if ((Test-Path -LiteralPath "$d.pcturbo") -and -not (Test-Path -LiteralPath $d)) { Rename-Item -LiteralPath "$d.pcturbo" (Split-Path $d -Leaf) -ErrorAction SilentlyContinue } }
  "NOSTART=$($bad -join ', ')"; exit
}
if (-not $feito) { 'LOCKED'; exit }
foreach ($d in $sd, $cr) { Remove-Item -LiteralPath "$d.pcturbo" -Recurse -Force -ErrorAction SilentlyContinue }
'OK'
"""

# Só placas de verdade (PCI): as virtuais, de acesso remoto, ficam de fora.
VIDEO_FIX_PS = r"""
$g = @(Get-PnpDevice -Class Display -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -like 'PCI\*' -and [string]$_.Status -eq 'OK' })
if (-not $g) { 'NODEVICE'; exit }
$bad = $false
foreach ($d in $g) { & pnputil.exe /restart-device $d.InstanceId | Out-Null; if ($LASTEXITCODE -eq 3010) { $reboot = $true } elseif ($LASTEXITCODE -ne 0) { $bad = $true } }
Start-Sleep -Seconds 4
foreach ($d in $g) { if ([string](Get-PnpDevice -InstanceId $d.InstanceId -ErrorAction SilentlyContinue).Status -ne 'OK') { & pnputil.exe /enable-device $d.InstanceId | Out-Null; $reboot = $true } }
if ($reboot) { 'REBOOT' } elseif ($bad) { 'FAIL' } else { 'OK' }
"""

GPU_INFO_PS = r"""
@(Get-CimInstance Win32_VideoController | ForEach-Object { [pscustomobject]@{ name=[string]$_.Name; version=[string]$_.DriverVersion; date=$(if ($_.DriverDate) { $_.DriverDate.ToString('dd/MM/yyyy') } else { '' }) } }) | ConvertTo-Json -Compress
"""

def read_gpus():
    ok, rows = _ps_json_list(GPU_INFO_PS, timeout=60)
    return {"ok": ok, "items": [r for r in rows if r.get("name")]}

QUICK_FIXES = {
    "som": {"icon": "audio", "chip": ("#402A16", "warn"), "title": "Som que sumiu", "button": "Consertar o som", "script": SOUND_FIX_PS, "timeout": 120,
            "desc": "Para quando o PC fica mudo, o microfone para ou a caixa de som não aparece. Reinicia o sistema de som do Windows.",
            "confirm": "O som para por alguns segundos. Chamadas e gravações abertas podem ficar mudas até você abrir o programa de novo.",
            "ok": "Som reiniciado. Se continuar mudo, confira a saída escolhida no ícone de volume.",
            "NODEVICE": "O som foi reiniciado, mas o Windows não achou nenhuma placa de som. Procure o driver na tela Drivers."},
    "bluetooth": {"icon": "bluetooth", "chip": ("#1B3350", "blue"), "title": "Bluetooth que não conecta", "button": "Consertar o Bluetooth", "script": BLUETOOTH_FIX_PS, "timeout": 180,
                  "desc": "Para quando o fone, o mouse ou o controle não aparece ou não conecta. Reinicia o Bluetooth; os aparelhos pareados continuam salvos.",
                  "confirm": "Tudo que usa Bluetooth desconecta por alguns segundos. Se o seu mouse ou teclado é Bluetooth, ele para e volta sozinho.",
                  "ok": "Bluetooth reiniciado. Desligue e ligue o aparelho para ele conectar de novo.",
                  "NODEVICE": "O Windows não achou Bluetooth neste PC. Se deveria ter, ligue-o no teclado ou na BIOS, ou procure o driver na tela Drivers."},
    "loja": {"icon": "loja", "chip": ("#123528", "ok"), "title": "Microsoft Store que não abre", "button": "Consertar a loja", "script": STORE_FIX_PS, "timeout": 300,
             "desc": "Para quando a loja não abre ou o download trava. Limpa só o cache dela: sua conta e seus aplicativos continuam.",
             "confirm": "A loja fecha, limpa o cache e abre de novo no fim. Leva até 2 minutos.",
             "ok": "Cache da loja limpo. Ela abre sozinha no fim.",
             "NODEVICE": "A Microsoft Store não está instalada neste PC, e o Windows não tem uma cópia para recuperar."},
    "atualizacoes": {"icon": "atualizar", "chip": ("#2E1F42", "secondary"), "title": "Windows Update travado", "button": "Consertar as atualizações", "script": WU_FIX_PS, "timeout": 600,
                     "desc": "Para quando a atualização fica parada em uma porcentagem ou dá sempre o mesmo erro. Apaga os downloads pela metade e começa do zero.",
                     "confirm": "O que já foi baixado e não instalado é baixado de novo, e a lista de histórico de atualizações do Windows recomeça vazia. As atualizações instaladas continuam. Isso não tem desfazer.",
                     "ok": "Windows Update limpo. Agora use Procurar atualizações, em Atualizações do Windows."},
    "video": {"icon": "gpu", "chip": ("#123528", "ok"), "title": "Imagem travada ou com falhas", "button": "Reiniciar o driver de vídeo", "script": VIDEO_FIX_PS, "timeout": 120,
              "desc": "Para quando a imagem trava, pisca ou fica com defeito depois de um jogo. Reinicia a placa de vídeo sem reiniciar o PC.",
              "confirm": "A tela apaga por alguns segundos e volta. Feche antes os jogos e os editores de vídeo ou 3D: eles podem fechar sozinhos, e o que não foi salvo se perde.",
              "ok": "Driver de vídeo reiniciado.",
              "NODEVICE": "O Windows não achou nenhuma placa de vídeo funcionando com driver próprio. Procure o driver na tela Drivers."},
}

def parse_quick_fix(out):
    """(resultado, detalhe) da última linha conhecida: OK, REBOOT, NODEVICE, SLOW, PENDING, BUSY, LOCKED, DISABLED=serviços, NOSTART=serviços. Senão FAIL."""
    for line in reversed((out or "").splitlines()):
        m = re.fullmatch(r"(OK|REBOOT|NODEVICE|SLOW|PENDING|BUSY|LOCKED)|(DISABLED|NOSTART)=([\w ,.-]+)", line.strip())
        if m: return (m.group(1), "") if m.group(1) else (m.group(2), m.group(3).strip())
    return "FAIL", ""

def quick_fix_message(key, status, detail=""):
    """(texto, "ok" ou "warn") para mostrar no cartão."""
    f = QUICK_FIXES[key]
    if status == "OK": return f["ok"], "ok"
    return f.get(status) or {
        "REBOOT": "Feito, mas o Windows pede para reiniciar o PC para terminar.",
        "SLOW": "A limpeza demorou mais que o normal e continua em segundo plano. Espere a loja abrir.",
        "PENDING": "O Windows está esperando reiniciar para terminar uma atualização. Reinicie o PC e tente de novo. Nada foi mudado.",
        "BUSY": "O Windows está instalando uma atualização agora. Espere terminar e tente de novo; se ficar horas assim, reinicie o PC. Nada foi mudado.",
        "LOCKED": "O Windows não soltou os arquivos da atualização. Reinicie o PC e tente de novo.",
        "DISABLED": f"Este serviço do Windows está desativado: {detail}. Reative em Serviços e tente de novo. Nada foi mudado.",
        "NOSTART": f"O serviço não voltou a ligar: {detail}. Reinicie o PC.",
    }.get(status, "Não deu para consertar. Veja o Registro."), "warn"

def run_quick_fix(key, log):
    f = QUICK_FIXES[key]
    code, out = ps(f["script"], timeout=f["timeout"])
    if code == -2:   # tempo esgotado: o PowerShell foi encerrado sem passar pelo finally, e os serviços podem ter ficado parados
        ps("foreach ($s in 'AudioEndpointBuilder','Audiosrv','bthserv','cryptsvc','bits','wuauserv') { Start-Service $s -ErrorAction SilentlyContinue }", timeout=90)
    log(f"{f['title']}: código {code} {(out or '').strip()[-300:]}")
    return parse_quick_fix(out)


# --------------------------------------------------------------------------
# Saúde da bateria (notebooks) — powercfg /batteryreport, só leitura
# --------------------------------------------------------------------------
def parse_battery_report(xml_text):
    """Baterias do relatório XML do powercfg: [{'name', 'design', 'full', 'cycles', 'health'}] (mWh e %)."""
    import xml.etree.ElementTree as ET
    try: root = ET.fromstring(xml_text)
    except ET.ParseError: return None
    out = []
    for el in root.iter():
        if el.tag.split("}")[-1] != "Battery": continue
        val = {c.tag.split("}")[-1]: (c.text or "").strip() for c in el}
        num = lambda k: int(val[k]) if val.get(k, "").isdigit() else 0
        design, full = num("DesignCapacity"), num("FullChargeCapacity")
        name = " ".join(x for x in (val.get("Manufacturer"), val.get("Id")) if x) or "Bateria"
        out.append({"name": name, "design": design, "full": full, "cycles": num("CycleCount"),
                    "health": round(100 * full / design) if design and full else None})
    return out

def battery_verdict(health):
    if health is None: return "info", "Sem leitura", "O Windows não informou a capacidade desta bateria."
    if health >= 80: return "ok", "Boa", "A bateria guarda quase toda a carga de quando era nova."
    if health >= 60: return "warn", "Desgastada", "Dura menos que quando era nova. Ainda dá para usar, mas a autonomia caiu."
    return "err", "Fraca", "Guarda bem menos carga que o original. Vale pensar em trocar a bateria."

def read_battery():
    """{'ok', 'batteries', 'error'}. Lista vazia = PC sem bateria (desktop). Em PC sem bateria o powercfg
    nem gera o relatório, então primeiro pergunta ao Windows se existe bateria (Win32_Battery, sem administrador)."""
    code, out = ps("@(Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue).Count", timeout=30)
    if code == 0 and (out or "").strip().splitlines()[-1:] == ["0"]: return {"ok": True, "batteries": [], "error": ""}
    path = os.path.join(tempfile.gettempdir(), f"pcturbo_bateria_{os.getpid()}.xml")
    try:
        code, out = run(["powercfg", "/batteryreport", "/xml", "/output", path], timeout=60)
        if not os.path.isfile(path):
            why = "Abra o PC Turbo como administrador para ler a bateria." if not is_admin() else "O Windows não gerou o relatório da bateria."
            return {"ok": False, "batteries": [], "error": why}
        with open(path, encoding="utf-8", errors="replace") as f: bats = parse_battery_report(f.read())
        return {"ok": bats is not None, "batteries": bats or [], "error": "" if bats is not None else "O relatório da bateria veio ilegível."}
    finally:
        try: os.remove(path)
        except OSError: pass

# --------------------------------------------------------------------------
# Velocidade do disco — grava e lê um arquivo temporário sem o cache do Windows
# --------------------------------------------------------------------------
SPEED_FILE = "pcturbo_teste_velocidade.tmp"

def fixed_drives():
    """Letras dos discos fixos do PC (C:\\, D:\\...). Pen drive, rede e CD ficam de fora."""
    if not IS_WIN: return []
    k32 = ctypes.windll.kernel32; mask = k32.GetLogicalDrives(); out = []
    for i in range(26):
        if mask & (1 << i):
            root = f"{chr(65 + i)}:\\"
            if k32.GetDriveTypeW(root) == 3: out.append(root)   # DRIVE_FIXED
    return out

def speed_test_path(root):
    """Arquivo do teste: na pasta temporária quando ela fica nesse disco; senão na raiz dele."""
    tmp = tempfile.gettempdir()
    base = tmp if os.path.splitdrive(tmp)[0].upper() == os.path.splitdrive(root)[0].upper() else root
    return os.path.join(base, SPEED_FILE)

def speed_class(read_mbs):
    """Que tipo de disco a velocidade de leitura sequencial lembra."""
    if not read_mbs: return ""
    if read_mbs >= 1500: return "rápido como um SSD NVMe"
    if read_mbs >= 350: return "na faixa de um SSD SATA"
    if read_mbs >= 150: return "na faixa de um SSD SATA simples ou de um HD rápido"   # as duas faixas se encontram aqui
    if read_mbs >= 60: return "na faixa de um HD comum"
    return "lento, abaixo de um HD comum"

def disk_speed_test(root, size_mb=512, clock=time.perf_counter):
    """{'ok', 'write', 'read', 'error'} em MB/s. Grava size_mb em blocos de 4 MB direto no disco
    (FILE_FLAG_NO_BUFFERING + WRITE_THROUGH: o cache do Windows não infla o número), lê de volta e apaga.
    Dados aleatórios, para SSD que comprime dados não parecer mais rápido do que é."""
    if not IS_WIN: return {"ok": False, "error": "Só funciona no Windows."}
    from ctypes import wintypes as W
    k32 = ctypes.windll.kernel32; H = ctypes.c_void_p
    k32.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, H, W.DWORD, W.DWORD, H]; k32.CreateFileW.restype = H
    k32.WriteFile.argtypes = [H, H, W.DWORD, ctypes.POINTER(W.DWORD), H]; k32.ReadFile.argtypes = [H, H, W.DWORD, ctypes.POINTER(W.DWORD), H]
    k32.CloseHandle.argtypes = [H]; k32.FlushFileBuffers.argtypes = [H]
    k32.VirtualAlloc.argtypes = [H, ctypes.c_size_t, W.DWORD, W.DWORD]; k32.VirtualAlloc.restype = H
    k32.VirtualFree.argtypes = [H, ctypes.c_size_t, W.DWORD]
    path = speed_test_path(root); chunk = 4 * 1024 * 1024; n = max(1, size_mb * 1024 * 1024 // chunk)
    try:
        if shutil.disk_usage(root).free < n * chunk * 3: return {"ok": False, "error": "Pouco espaço livre nesse disco para o teste."}
    except OSError as ex: return {"ok": False, "error": f"Não deu para ler o disco: {ex}"}
    buf = k32.VirtualAlloc(None, chunk, 0x3000, 0x04)   # alinhado à página, exigência do NO_BUFFERING
    if not buf: return {"ok": False, "error": "Sem memória para o teste."}
    INVALID = H(-1).value; done = W.DWORD(0); h = None
    try:
        ctypes.memmove(buf, os.urandom(chunk), chunk)
        h = k32.CreateFileW(path, 0x40000000, 0, None, 2, 0x20000000 | 0x80000000, None)   # GENERIC_WRITE, CREATE_ALWAYS
        if not h or h == INVALID: return {"ok": False, "error": "Sem permissão para gravar nesse disco (abra o PC Turbo como administrador)."}
        t0 = clock()
        for _ in range(n):
            if not k32.WriteFile(h, buf, chunk, ctypes.byref(done), None) or done.value != chunk:
                return {"ok": False, "error": "A gravação parou no meio (disco cheio ou com erro)."}
        k32.FlushFileBuffers(h); w_secs = clock() - t0
        k32.CloseHandle(h); h = None
        h = k32.CreateFileW(path, 0x80000000, 0, None, 3, 0x20000000 | 0x08000000, None)   # GENERIC_READ, OPEN_EXISTING, sequencial
        if not h or h == INVALID: return {"ok": False, "error": "Não deu para ler o arquivo do teste."}
        t0 = clock()
        for _ in range(n):
            if not k32.ReadFile(h, buf, chunk, ctypes.byref(done), None) or done.value == 0: break
        r_secs = clock() - t0
        mb = n * chunk / 1024 / 1024
        return {"ok": True, "write": round(mb / max(w_secs, 1e-6)), "read": round(mb / max(r_secs, 1e-6)), "size_mb": int(mb), "error": ""}
    finally:
        if h and h != INVALID: k32.CloseHandle(h)
        k32.VirtualFree(buf, 0, 0x8000)   # MEM_RELEASE
        try: os.remove(path)
        except OSError: pass


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
# --------------------------------------------------------------------------
# Programas pesados agora (Painel)
# --------------------------------------------------------------------------
# Partes do Windows e do antivírus: aparecem na lista, mas sem o botão Fechar (fechar trava ou reinicia o PC).
PROTECTED_PROCS = {"system", "idle", "registry", "smss", "csrss", "wininit", "winlogon", "services", "lsass", "lsaiso", "svchost",
                   "dwm", "fontdrvhost", "memory compression", "msmpeng", "nissrv", "securityhealthservice", "mpdefendercoreservice",
                   "explorer", "sihost", "ctfmon", "spoolsv", "audiodg", "conhost", "runtimebroker", "taskhostw", "searchindexer",
                   "searchhost", "startmenuexperiencehost", "shellexperiencehost", "textinputhost", "wudfhost", "dllhost", "smartscreen"}

def _f(v):
    try: return None if v is None or v == "" else float(v)
    except (TypeError, ValueError): return None

def group_processes(rows, prev, dt, ncpu, own_pid=None):
    """Junta processos de mesmo nome (o Chrome abre dezenas). CPU% = tempo de processador gasto desde a leitura
    anterior (prev: {pid: segundos}), dividido pelos núcleos, como o Gerenciador de Tarefas. Devolve (grupos, novo prev)."""
    groups, seen = {}, {}
    for r in rows or ():
        name = str(r.get("name") or "").strip()
        if not name: continue
        pid = int(_f(r.get("id")) or 0); cpu = _f(r.get("cpu")); mem = _f(r.get("mem")) or 0.0
        g = groups.setdefault(name.lower(), {"name": name, "label": "", "path": "", "pids": [], "mem": 0.0, "cpu": None})
        g["pids"].append(pid); g["mem"] += mem
        if not g["path"] and r.get("path"): g["path"] = str(r["path"])
        if not g["label"] and str(r.get("desc") or "").strip(): g["label"] = str(r["desc"]).strip()
        if cpu is None: continue
        seen[pid] = cpu
        if pid in prev and dt > 0: g["cpu"] = (g["cpu"] or 0.0) + max(0.0, cpu - prev[pid]) / dt / max(1, ncpu) * 100
    for g in groups.values():
        g["label"] = (g["label"] or g["name"])[:42]
        g["protected"] = g["name"].lower() in PROTECTED_PROCS or (own_pid in g["pids"])
        if g["cpu"] is not None: g["cpu"] = min(100.0, g["cpu"])
    return list(groups.values()), seen

def top_processes(groups, n=5):
    """(mais processador, mais memória), cada um com até n grupos."""
    by_cpu = sorted((g for g in groups if g["cpu"] is not None), key=lambda g: -g["cpu"])[:n]
    return by_cpu, sorted(groups, key=lambda g: -g["mem"])[:n]

def fmt_mem(b):
    mb = (b or 0) / 1048576
    return f"{mb / 1024:.1f} GB" if mb >= 1024 else f"{mb:.0f} MB"

_DESC_CACHE = {}

def file_description(path):
    """Nome amigável do .exe ("Google Chrome"), lido das propriedades do arquivo. Guardado por caminho."""
    if not IS_WIN or not path: return ""
    if path in _DESC_CACHE: return _DESC_CACHE[path]
    from ctypes import wintypes
    desc = ""
    try:
        v = ctypes.windll.version; size = v.GetFileVersionInfoSizeW(path, None)
        if size:
            buf = ctypes.create_string_buffer(size); p = ctypes.c_void_p(); n = wintypes.UINT()
            if v.GetFileVersionInfoW(path, 0, size, buf) and v.VerQueryValueW(buf, "\\VarFileInfo\\Translation", ctypes.byref(p), ctypes.byref(n)) and n.value >= 4:
                lang, cp = struct.unpack("<HH", ctypes.string_at(p.value, 4))
                if v.VerQueryValueW(buf, f"\\StringFileInfo\\{lang:04x}{cp:04x}\\FileDescription", ctypes.byref(p), ctypes.byref(n)) and n.value:
                    desc = ctypes.wstring_at(p.value, n.value).rstrip("\0").strip()
    except Exception: desc = ""
    if len(_DESC_CACHE) > 600: _DESC_CACHE.clear()
    _DESC_CACHE[path] = desc
    return desc

def read_processes():
    """Lista de processos direto da API do Windows (sem abrir PowerShell a cada 3 s, que pesaria mais que o próprio painel):
    [{id, name, path, desc, cpu (segundos de processador desde que abriu), mem (bytes na memória)}]. None se falhar."""
    if not IS_WIN: return None
    from ctypes import wintypes
    class PE(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("pid", wintypes.DWORD), ("heap", ctypes.c_size_t),
                    ("mod", wintypes.DWORD), ("threads", wintypes.DWORD), ("ppid", wintypes.DWORD), ("prio", ctypes.c_long),
                    ("flags", wintypes.DWORD), ("exe", ctypes.c_wchar * 260)]
    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [(f, ctypes.c_size_t) for f in (
            "peak_ws", "ws", "qpp", "qp", "qpnp", "qnp", "pagefile", "peak_pagefile")]
    k32 = ctypes.windll.kernel32; H = wintypes.HANDLE
    k32.CreateToolhelp32Snapshot.restype = H; k32.OpenProcess.restype = H
    snap = k32.CreateToolhelp32Snapshot(2, 0)   # TH32CS_SNAPPROCESS
    if not snap or snap == H(-1).value: return None
    rows = []
    ft = lambda f: (f.dwHighDateTime << 32 | f.dwLowDateTime) / 1e7
    try:
        e = PE(); e.dwSize = ctypes.sizeof(PE); ok = k32.Process32FirstW(H(snap), ctypes.byref(e))
        while ok:
            if e.pid > 4:
                exe = e.exe; row = {"id": int(e.pid), "name": exe[:-4] if exe.lower().endswith(".exe") else exe, "path": "", "desc": "", "cpu": None, "mem": None}
                h = k32.OpenProcess(0x1000, False, e.pid)   # PROCESS_QUERY_LIMITED_INFORMATION: só leitura
                if h:
                    try:
                        c, x, kt, ut = (wintypes.FILETIME() for _ in range(4))
                        if k32.GetProcessTimes(H(h), ctypes.byref(c), ctypes.byref(x), ctypes.byref(kt), ctypes.byref(ut)): row["cpu"] = ft(kt) + ft(ut)
                        pm = PMC(); pm.cb = ctypes.sizeof(PMC)
                        if k32.K32GetProcessMemoryInfo(H(h), ctypes.byref(pm), pm.cb): row["mem"] = pm.ws
                        buf = ctypes.create_unicode_buffer(1024); n = wintypes.DWORD(1024)
                        if k32.QueryFullProcessImageNameW(H(h), 0, buf, ctypes.byref(n)): row["path"] = buf.value
                    finally: k32.CloseHandle(H(h))
                rows.append(row)
            ok = k32.Process32NextW(H(snap), ctypes.byref(e))
    finally: k32.CloseHandle(H(snap))
    for r in rows: r["desc"] = file_description(r["path"])
    return rows

def kill_processes(pids):
    """Encerra na hora (taskkill /F). Quem chama já pediu confirmação."""
    args = ["taskkill", "/F"]
    for p in pids: args += ["/PID", str(int(p))]
    return run(args, timeout=30)

__all__ = [n for n in list(globals()) if not n.startswith("__")]
