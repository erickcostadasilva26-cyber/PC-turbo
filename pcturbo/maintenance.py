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

def problem_devices(rows):
    """Só os dispositivos com defeito de verdade, com a explicação em português e o que fazer."""
    out, seen = [], set()
    for r in rows:
        try: code = int(r.get("code") or 0)
        except (TypeError, ValueError): continue
        if code == 0 or code in DEVICE_IGNORED: continue
        name = str(r.get("name") or "").strip() or "Dispositivo sem nome"
        key = (name, code)
        if key in seen: continue
        seen.add(key)
        why, kind = DEVICE_ERRORS.get(code, (f"O Windows informa o erro {code}.", "driver"))
        tip = {"driver": "Procure um driver novo em Drivers ou reinstale pelo Gerenciador de Dispositivos.",
               "reboot": "Reinicie o PC.", "disabled": "Se foi de propósito, está tudo certo. Para ligar, use o Gerenciador de Dispositivos."}[kind]
        out.append({"name": name, "cls": str(r.get("cls") or ""), "code": code, "why": why, "tip": tip, "kind": kind})
    order = {"driver": 0, "reboot": 1, "disabled": 2}
    return sorted(out, key=lambda d: (order[d["kind"]], d["name"].lower()))

def read_problem_devices():
    ok, rows = _ps_json_list(DEVICES_PS, timeout=60)
    return {"ok": ok, "items": problem_devices(rows) if ok else []}

# --------------------------------------------------------------------------
# Microsoft Defender
# --------------------------------------------------------------------------
DEFENDER_PS = r"""
$st = $null; try { $st = Get-MpComputerStatus -ErrorAction Stop } catch {}
$av = @(); try { $av = @(Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntiVirusProduct -ErrorAction Stop | ForEach-Object { [string]$_.displayName }) } catch {}
[pscustomobject]@{
  ok = [bool]$st
  enabled = $(if($st){[bool]$st.AntivirusEnabled}else{$null})
  realtime = $(if($st){[bool]$st.RealTimeProtectionEnabled}else{$null})
  mode = $(if($st){[string]$st.AMRunningMode}else{""})
  sig_age = $(if($st){[int]$st.AntivirusSignatureAge}else{$null})
  quick_age = $(if($st){[int]$st.QuickScanAge}else{$null})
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

def defender_update_signatures(log):
    code, out = ps("Update-MpSignature -ErrorAction Stop; 'OK'", timeout=600)
    log(f"Defender: atualizar definições: {'ok' if code == 0 else out}")
    return code == 0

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

def read_windows_updates():
    ok, rows = _ps_json_list(WU_SEARCH_PS, timeout=600)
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

NET_REPAIR_STEPS = [(["netsh", "winsock", "reset"], "Winsock"), (["netsh", "int", "ip", "reset"], "TCP/IP"), (["ipconfig", "/flushdns"], "cache de DNS")]

def repair_network(log):
    """Reseta Winsock, TCP/IP e o cache de DNS. Não tem desfazer; termina com reinício."""
    ok_all = True
    for cmd, label in NET_REPAIR_STEPS:
        code, out = run(cmd, timeout=90, encoding="utf-8")
        last = ((out or "").strip().splitlines() or [""])[-1]
        log(f"{'ok         ' if code == 0 else 'falhou     '}{label}: {last[:160]}")
        ok_all = ok_all and code == 0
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


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
