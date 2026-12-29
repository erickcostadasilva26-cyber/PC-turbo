# -*- coding: utf-8 -*-
"""Aplica, confere e desfaz de verdade tudo o que o PC Turbo muda como administrador.
Só roda no Windows descartável do GitHub (Actions) ou numa máquina virtual do Hyper-V: em PC de verdade ele se recusa,
porque mexe em serviços, energia, rede e registro. Na máquina virtual, abra "Testar na maquina virtual.bat": são 3 etapas, com reinício entre elas."""
import ctypes, json, os, shutil, subprocess, sys, tempfile, time, traceback
GITHUB = os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
def _model():
    try: return subprocess.run(["powershell", "-NoProfile", "-Command", "$c=Get-CimInstance Win32_ComputerSystem; $c.Manufacturer+'|'+$c.Model"], capture_output=True).stdout.decode("utf-8", "replace").strip()
    except OSError: return ""
if not GITHUB and _model() != "Microsoft Corporation|Virtual Machine":
    raise SystemExit("Este teste só roda no Windows do GitHub ou numa máquina virtual do Hyper-V. Nada foi feito.")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if os.name == "nt": ctypes.windll.kernel32.FreeConsole = lambda: 1   # o PC Turbo fecha o terminal ao carregar; aqui o resultado sai nele
from pcturbo import selftest as S
G = lambda n: S.__dict__[n]
R, LOG, OUT = [], [], None; log = lambda l: LOG.append(str(l)); J = G("JOURNAL")

def cmd(*a): p = subprocess.run(a, capture_output=True); return p.returncode, p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")
def psx(s): return cmd("powershell", "-NoProfile", "-Command", s)[1].strip()

def case(name, f):
    t = time.time(); LOG.clear()
    try: r = f(); ok, info = r if isinstance(r, tuple) else (r, "")
    except Exception: ok, info = False, traceback.format_exc()[-800:]
    R.append((name, bool(ok))); line = f"{name} [{time.time() - t:.0f}s] {str(info)[:500]}"
    print(("OK    " if ok else "FALHA ") + line, flush=True)
    if OUT: OUT.write(("OK    " if ok else "FALHA ") + line + ("" if ok else "\n      registro: " + " | ".join(LOG)[-1500:]) + "\n"); OUT.flush()
    if not ok:
        extra = " | ".join(LOG)[-900:]; print("      registro: " + extra, flush=True)
        if GITHUB: print("::error title=" + name + "::" + (line + " || " + extra).replace("%", "%25").replace("\r", " ").replace("\n", "%0A"), flush=True)

SVCS = sorted({e[0] for e in G("SERVICE_CATALOG")} | {"SysMain", "Spooler", "PrintNotify", "WerSvc", "DiagTrack"})
def scm(names=SVCS):
    """O que o Windows acha dos serviços (não o registro): {nome: (início, situação)}."""
    q = ",".join(f"'{n}'" for n in names); out = psx(f"Get-Service {q} -EA SilentlyContinue | % {{ $_.Name + '=' + $_.StartType + '/' + $_.Status }}")
    return dict(l.split("=", 1) for l in out.splitlines() if "=" in l)
def delayed(): return {n: G("reg_get")(rf"HKLM\SYSTEM\CurrentControlSet\Services\{n}", "DelayedAutostart") for n in SVCS}
def power(): return cmd("powercfg", "/getactivescheme")[1], cmd("powercfg", "/qh", "SCHEME_CURRENT")[1]
def tcp(): return psx("Get-NetTCPSetting -SettingName Internet | select CongestionProvider,EcnCapability,AutoTuningLevelLocal | ConvertTo-Json -Compress")
def regs(t): return {(p, n): G("reg_get_typed")(p, n) for p, n, _, _ in t.ops}

def task(t):
    before = regs(t), scm(), delayed(), power(); aid = J.begin_action(t.title); was = t.check() if t.check else None
    ok, msg = t.apply(log); J.end_action(aid); state = t.check() if t.check else None
    if t.id == "cs2cfg" and not G("cs2_dir")(): return not ok and "não foi encontrado" in msg, msg   # sem o jogo, o certo é avisar
    if not t.reversible: return ok and state is not False, (was, msg, state)
    undone = J.undo_action(aid, log); time.sleep(2); after = regs(t), scm(), delayed(), power()
    diff = [k for k in before[0] if before[0][k] != after[0][k]] + [f"{n}: {before[1][n]} -> {after[1].get(n)}" for n in before[1] if before[1][n].split("/")[0] != (after[1].get(n) or "/").split("/")[0]
            or (before[1][n].endswith("Running") and not after[1].get(n, "").endswith("Running"))] + [f"atraso {n}: {before[2][n]} -> {after[2][n]}" for n in SVCS if before[2][n] != after[2][n]] + (["energia"] if before[3] != after[3] else [])
    return ok and state in (True, None) and undone[0] and not diff, {"antes": was, "aplicou": msg, "ficou": state, "desfez": undone[1], "diferente": diff}

def service():
    """Desligar vale para o Windows na hora; religar também, e o serviço volta a rodar."""
    G("svc_set_start")("Spooler", 2); G("svc_start")("Spooler"); time.sleep(2); a = scm(["Spooler"])["Spooler"]
    aid = J.begin_action("Spooler"); J.record_service("Spooler", 2); G("svc_set_start")("Spooler", 4); G("svc_stop_wait")("Spooler"); J.end_action(aid); b = scm(["Spooler"])["Spooler"]
    J.undo_action(aid, log); time.sleep(2); c = scm(["Spooler"])["Spooler"]
    return (a, b, c) == ("Automatic/Running", "Disabled/Stopped", "Automatic/Running"), (a, b, c)

def weekly():
    exe = os.path.join(os.environ["SystemRoot"], "System32", "whoami.exe"); T = G("AUTO_CLEAN_TASK"); on = G("auto_clean_set")(exe, True)
    info = json.loads(psx(f"$t=Get-ScheduledTask -TaskName '{T}'; @{{nivel=[string]$t.Principal.RunLevel;dia=$t.Triggers[0].DaysOfWeek;args=$t.Actions[0].Arguments}} | ConvertTo-Json -Compress"))
    off = G("auto_clean_set")(exe, False); again = G("auto_clean_set")(exe, False); return on and info["nivel"] == "Highest" and info["args"] == "--auto-clean" and off and again, info

def winget_cycle():
    pid = "7zip.7zip"; inst = lambda: any(x["id"] == pid for x in G("winget_installed")()["items"])
    if inst(): G("winget_run")(G("winget_uninstall_cmd")(pid), log, "tirar")
    run = lambda c: G("winget_run")(c, log, "winget"); old = ["winget", "install", "--id", pid, "--exact", "--source", "winget", "--version", "24.08", "--silent", "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity"]
    a = run(old); up = [i for i in G("read_winget_upgrades")()["items"] if i["id"] == pid]
    done, failed = G("run_winget_updates")(up, log); left = G("confirm_updates")(done, G("read_winget_upgrades")()["items"]); again = run(G("winget_install_cmd")(pid, "winget"))
    out = run(G("winget_uninstall_cmd")(pid)); time.sleep(6); return a and len(up) == 1 and len(left[0]) == 1 and not left[1] and again and out and not inst(), (a, up, failed, [len(x) for x in left], again, out)

def install_cycle():
    exe = os.path.join(tempfile.mkdtemp(), "PC_Turbo_6.exe"); shutil.copy(sys.executable, exe);   # um .exe de verdade: o Windows recusa atalho para arquivo inválido
    g = G("install_app").__globals__; old = g["running_exe"]; g["running_exe"] = lambda: exe
    try: ok = G("install_app")(True, log)[0]
    finally: g["running_exe"] = old
    lnk = [os.path.join(G("start_menu_dir")(), "PC Turbo.lnk"), os.path.join(G("desktop_dir")(), "PC Turbo.lnk")]; made = [os.path.isfile(x) for x in lnk]; reg = G("reg_get")(G("UNINSTALL_KEY"), "DisplayName")[1]
    G("uninstall_app")(False, log); time.sleep(12); left = [os.path.exists(G("INSTALL_DIR")), *map(os.path.exists, lnk), G("reg_key_exists")(G("UNINSTALL_KEY"))]
    return ok and all(made) and reg and not any(left), (ok, made, reg, left)

def game():
    aid = J.begin_action("jogo"); ok, msg = G("apply_game_optimizations")("jogo_teste_pcturbo.exe", log); J.end_action(aid); key = r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options\jogo_teste_pcturbo.exe\PerfOptions"
    v = G("reg_get")(key, "CpuPriorityClass"); u = J.undo_action(aid, log); return ok and v[1] == 3 and u[0] and not G("reg_get")(key, "CpuPriorityClass")[0], (msg, v, u)

def undo_all():
    a = J.begin_action("limpeza"); J.end_action(a); r = J.undo_all(log); return next(x for x in J.actions if x["id"] == a)["status"] == "completed", r

# ---------------------------------------------------------------- só na máquina virtual: o que precisa de reinício ou mexe demais
STATE = os.path.join(os.environ.get("ProgramData", ""), "pcturbo_teste_vm.json")

def restore_point():
    a = G("create_restore_point")(log); n = psx("@(Get-ComputerRestorePoint).Count"); b = G("create_restore_point")(log)
    return a[0] and int(n or 0) > 0 and b[0] and "24 horas" in b[1], (a, n, b)

def one_update():
    found = G("read_windows_updates")(); items = sorted((i for i in found["items"] if not i["optional"]), key=lambda i: i["mb"])
    if not items: return found["ok"], "nada para instalar: só a procura foi testada"
    r = G("install_windows_updates")([items[0]["title"]], log); return bool(r["ok"]), (items[0], r)

def keep_tasks():
    """Aplica tudo o que tem volta e guarda como estava, para conferir depois de reiniciar."""
    ts = [t for t in G("build_tasks")() if t.reversible and t.check and t.check() is False]
    old = {"regs": {t.id: [[p, n, repr(v)] for (p, n), v in regs(t).items()] for t in ts}, "scm": scm()}; done = {}
    for t in ts: aid = J.begin_action(t.title); done[t.id] = t.apply(log)[0]; J.end_action(aid)
    old["tasks"] = [k for k, ok in done.items() if ok]; save(2, old); return done and all(done.values()), done

def save(step, data): json.dump({"etapa": step, **data}, open(STATE, "w", encoding="utf-8"))

def kept(old):
    by = {t.id: t for t in G("build_tasks")()}; st = {k: by[k].check() if k in by else "sumiu" for k in old["tasks"]}; return all(v is True for v in st.values()), {k: v for k, v in st.items() if v is not True} or f"{len(st)} continuam aplicados"

def back(old):
    r = J.undo_all(log); by = {t.id: t for t in G("build_tasks")()}; now = scm()
    diff = [f"{p}\\{n}: {v} -> {G('reg_get_typed')(p, n)!r}" for k in old["regs"] if k in by for p, n, v in old["regs"][k] if repr(G("reg_get_typed")(p, n)) != v]
    diff += [f"{n}: {v} -> {now.get(n)}" for n, v in old["scm"].items() if v.split("/")[0] != now.get(n, "/").split("/")[0]]; return r[0] and not diff, (r, diff)

def github_cases():
    case("administrador", lambda: (G("is_admin")(), ""))
    G("protect_journal")()
    case("servico: desligar, religar e desfazer na hora", service)
    for t in G("build_tasks")(): case(f"ajuste {t.id}", lambda t=t: task(t))
    case("jogo: prioridade alta e desfazer", game)
    case("limpeza semanal: tarefa com permissao de administrador", weekly)
    case("winget: instalar, atualizar, instalar de novo e desinstalar", winget_cycle)
    case("instalar e desinstalar o PC Turbo", install_cycle)
    case("impressao: destravar", lambda: (lambda r: (r[0] == "ok", r))(G("fix_print_queue")(log)))
    case("disco: procurar erros", lambda: (lambda r: (r["kind"] in ("ok", "err", "warn"), r))(G("scan_disk_errors")("C:\\", log)))
    case("disco: saude lida como administrador", lambda: (lambda d: (len(d) > 0, d))(G("read_disk_health")()))
    case("conserto: Windows Update travado", lambda: (lambda r: (r[0] in ("OK", "PENDING", "BUSY"), r))(G("run_quick_fix")("atualizacoes", log)))
    case("conserto: som (sem placa de som no GitHub)", lambda: (lambda r: (r[0] in ("OK", "NODEVICE"), r))(G("run_quick_fix")("som", log)))
    case("historico: desfazer tudo", undo_all)

def finish(next_step=""):
    bad = [n for n, ok in R if not ok]; print(f"\n{len(R) - len(bad)} de {len(R)} funções passaram. Falharam: " + ("; ".join(bad) or "nenhuma"))
    if GITHUB: print("::notice title=Resultado::" + f"{len(R) - len(bad)} de {len(R)}. Falharam: " + ("; ".join(bad) or "nenhuma"))
    if next_step: print("\n" + next_step)
    raise SystemExit(1 if bad else 0)

if GITHUB: github_cases(); finish()
if not G("is_admin")(): raise SystemExit("Abra pelo arquivo \"Testar na maquina virtual.bat\" e aceite o pedido de administrador.")
OUT = open(os.path.join(G("desktop_dir")(), "resultado do teste.txt"), "a", encoding="utf-8")
old = json.load(open(STATE, encoding="utf-8")) if os.path.isfile(STATE) else {"etapa": 1}
OUT.write(f"\n===== etapa {old['etapa']} de 3, versão {G('VERSION')}, {_model()} =====\n")
if old["etapa"] == 1:
    print("ETAPA 1 de 3. Aplica e desfaz tudo, e repara o Windows. Leva de 30 minutos a 1 hora e meia. Deixe a janela aberta.\n", flush=True)
    case("ponto de restauracao: criar, e o aviso das 24 horas", restore_point)
    github_cases()
    case("conserto: Microsoft Store", lambda: (lambda r: (r[0] in ("OK", "SLOW"), r))(G("run_quick_fix")("loja", log)))
    case("Defender: atualizar definicoes", lambda: (lambda r: (r[0] == "ok", r))(G("defender_update_signatures")(log)))
    case("Windows Update: instalar uma atualizacao", one_update)
    case("reparar o Windows (DISM e SFC)", lambda: (lambda r: (r["kind"] != "err", r))(G("run_windows_repair")(log)))
    case("aplicar os ajustes para conferir depois do reinicio", keep_tasks)
    finish("AGORA: reinicie a máquina virtual e abra este mesmo arquivo de novo (etapa 2).")
if old["etapa"] == 2:
    print("ETAPA 2 de 3. Confere depois do reinício, desfaz e repara a rede. Uns 5 minutos.\n", flush=True)
    case("os ajustes continuam depois de reiniciar", lambda: kept(old))
    case("desfazer tudo depois de reiniciar", lambda: back(old))
    case("reparar a rede", lambda: (G("repair_network")(log), list(LOG)))
    save(3, {}); finish("AGORA: reinicie de novo e abra este mesmo arquivo (etapa 3, a última).")
print("ETAPA 3 de 3. Confere se a internet voltou depois do reparo.\n", flush=True)
case("a internet funciona depois do reparo da rede", lambda: (lambda r: (r["ok"] and bool(r.get("mbps")), r))(G("run_network_test")()))
os.remove(STATE); finish("ACABOU. O resultado completo está em \"resultado do teste.txt\", na Área de Trabalho.")
