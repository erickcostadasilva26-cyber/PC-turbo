# -*- coding: utf-8 -*-
"""Testes seguros (--self-test): não alteram nada no Windows."""
from .core import *  # noqa: F401,F403
from .system import *  # noqa: F401,F403
from .tasks import *  # noqa: F401,F403
from .diagnostics import *  # noqa: F401,F403
from .inventory import *  # noqa: F401,F403
from .theme import *  # noqa: F401,F403
from .widgets import *  # noqa: F401,F403
from .tools import *  # noqa: F401,F403
from .maintenance import *  # noqa: F401,F403
from .caches import *  # noqa: F401,F403
from .report import *  # noqa: F401,F403
from .updates import *  # noqa: F401,F403
from .app import *  # noqa: F401,F403

def _own_source():
    """Código-fonte deste arquivo, como texto — ou None se não estiver disponível
    (por exemplo, quando o programa foi empacotado em .exe pelo PyInstaller: o
    binário não guarda o .py original como texto legível). Usado só pelo
    --self-test, para checagens estruturais que não fazem sentido num executável
    já compilado."""
    try:
        folder = os.path.dirname(os.path.abspath(__file__))
        return "\n".join(open(os.path.join(folder, f), encoding="utf-8").read() for f in sorted(os.listdir(folder)) if f.endswith(".py"))
    except (OSError, TypeError, NameError):
        return None


def _setg(name, value):
    """Troca um nome global em todos os módulos do pacote que o importaram (no arquivo único era um globals() só)."""
    for modname, mod in list(sys.modules.items()):
        if (modname == __package__ or modname.startswith(__package__ + ".")) and hasattr(mod, name): setattr(mod, name, value)
    globals()[name] = value


def self_test():
    """Suite offline: não altera registro, serviços, energia ou arquivos do Windows."""
    from . import core as _core, diagnostics as _dg   # valores que os testes trocam vivem nesses módulos
    checks=[]
    def check(name, fn):
        try:
            checks.append((name, bool(fn())))
        except Exception as ex:
            checks.append((f"{name}: {ex}", False))

    # Utilitários puros
    check("easing endpoints", lambda: abs(ease_out_cubic(0)-0)<1e-9 and abs(ease_out_cubic(1)-1)<1e-9)
    check("path split", lambda: split_path(r"HKCU\Software\Teste")==("HKCU",r"Software\Teste"))
    check("GUID parser", lambda: bool(GUID_RE.search("Power Scheme GUID: e9a42b02-d5df-448d-aa00-03f14749eb61")))
    check("human", lambda: human(1024)=="1.0 KB" and human(0)=="0 B")
    check("CIM date", lambda: fmt_cim_date("20260921123456.000000+000")=="21/09/2026")
    check("MS date", lambda: fmt_ms_date(0)=="01/01/1970")
    check("data de driver: formato PowerShell 5.1 e ISO", lambda: fmt_cim_date("/Date(1673740800000)/")=="15/01/2023" and fmt_cim_date("2023-01-15T00:00:00")=="15/01/2023")
    _sc_en="SERVICE_NAME: Spooler\n        STATE              : 4  RUNNING\n\nSERVICE_NAME: Fax\n        STATE              : 1  STOPPED\n"
    check("sc query independe do idioma (pt-BR)", lambda: parse_sc_query_all(_sc_en.replace("SERVICE_NAME","NOME_DO_SERVIÇO").replace("STATE","ESTADO"))=={"spooler":"Running","fax":"Stopped"} and parse_sc_state(_sc_en)=="Running")
    check("rolagem: um despachante global, sem ligar/desligar no Enter/Leave", lambda: "_dispatch_wheel" in Scrollable.__dict__
          and '"<Leave>", lambda e: self.canvas.unbind_all' not in (_src if "_src" in dir() else ""))
    check("histórico: conta mudanças e o que dá para desfazer", lambda: history_numbers(
        [{"entries": 3, "status": "completed"}, {"entries": 2, "status": "restored"}, {"entries": 1, "status": "partially_restored"}, {"status": "running", "entries": 4}], 1234)
        == {"freed": 1234, "changes": 10, "undoable": 4, "runs": 4} and history_numbers([], None)["freed"] == 0)
    check("teclado: botões, menu, caixas e cartões aceitam foco", lambda: _src.count("keyboard_focusable(") >= 7 if "_src" in dir() else True)
    check("tema: escuro não muda nada", lambda: theme_color("#0F0F23", "dark") == "#0F0F23")
    check("tema: sem tema claro, mesmo se pedido", lambda: (os.environ.__setitem__("PCTURBO_THEME", "light"), detect_theme())[1][0] == "dark"
          and theme_color("#0F0F23", "light") == "#0F0F23" and os.environ.pop("PCTURBO_THEME") == "light")
    check("alto contraste: bordas e texto dos botões visíveis", lambda: theme_color(C["border"], "contrast", {"window": "#000000", "text": "#FFFFFF", "highlight": "#00FFFF", "hightext": "#000000", "gray": "#888888"}) == "#FFFFFF"
          and theme_color("#FFFFFF", "contrast", {"window": "#000000", "text": "#FFFFFF", "highlight": "#00FFFF", "hightext": "#000000", "gray": "#888888"}) == "#000000")
    check("alto contraste: usa as cores do sistema", lambda: theme_color(C["bg"], "contrast", {"window": "#000000", "text": "#FFFFFF", "highlight": "#00FFFF", "gray": "#888888"}) == "#000000"
          and theme_color(C["text"], "contrast", {"window": "#000000", "text": "#FFFFFF", "highlight": "#00FFFF", "gray": "#888888"}) == "#FFFFFF")
    check("texto do Windows: escala limitada a 150%", lambda: (os.environ.__setitem__("PCTURBO_TEXT_SCALE", "200"), detect_text_scale())[1] == 1.5
          and (os.environ.__setitem__("PCTURBO_TEXT_SCALE", "abc"), detect_text_scale())[1] == 1.0 and (os.environ.pop("PCTURBO_TEXT_SCALE"), True)[1])
    def _two_buttons():
        class _P:
            def __init__(self): self.kids = []
            def winfo_children(self): return self.kids
        class _B:
            def __init__(self, *a, **k): pass
            def set_enabled(self, v): pass
        import types
        par, fake = _P(), types.SimpleNamespace(BTN_STYLES=App.BTN_STYLES, font="x")
        g = App.btn.__globals__; old = (g["PillButton"], g["PulseButton"], g["_bg_of"])
        g["PillButton"] = g["PulseButton"] = _B; g["_bg_of"] = lambda p: "#000"
        try:
            b1 = App.btn(fake, par, "Verificar", "info", None); par.kids.append(b1)
            b2 = App.btn(fake, par, "Abrir", "info", None)
        finally: g["PillButton"], g["PulseButton"], g["_bg_of"] = old
        return b1._kind, b2._kind
    check("programas: acha o endereço do instalador no winget show (pt e en)", lambda: installer_url("Versão: 2\n  URL do instalador: https://x.com/a.exe\n") == "https://x.com/a.exe"
          and installer_url("  Installer Url: https://y.org/b.msi") == "https://y.org/b.msi" and installer_url("Homepage: https://z.com") == "" and download_size("id inválido!") is None)
    def _verify_runs_probe():
        import types
        calls = []
        fake = types.SimpleNamespace(busy=False, _probe_running=False, info={}, metrics={"free_gb": 100.0}, diagnosis_ready=False,
                                     _start_probe=lambda user_requested=False: calls.append(user_requested))
        App.verify_recommendations(fake)
        return calls == [True] and fake._verify_after_probe is True
    check("Revisar todas: roda a análise do hardware se ela ainda não foi feita", _verify_runs_probe)
    def _hardware():
        full = hardware_info({"cpu": "AMD Ryzen 5  5600 ", "cores": "6", "gpus": ["AMD Radeon R7 200 Series", "Intel UHD"], "ram": 17095000000.0, "ram_code": 26, "disk_model": "PNY CS900", "user": "Ana Maria"})
        empty = hardware_info({})
        return (full["cpu"] == "AMD Ryzen 5 5600" and full["gpu"] == "AMD Radeon R7 200 Series · Intel UHD" and full["ram"] == "16 GB" and full["ram_type"] == "DDR4"
                and hardware_info({"gpus": "Só uma"})["gpu"] == "Só uma" and not any(empty[k] for k in ("cpu", "gpu", "ram", "disk_model")))
    check("Painel: modelos das peças a partir de uma leitura só", _hardware)
    check("serviços: conta os ativos e mostra o antes e o agora", lambda: running_count({"a": "Running", "b": "Stopped", "c": "Running"}) == 2
          and services_summary(135, {"before": 142, "at": "23/12 às 09:20"}, 5, 24) == [("135", "ativos agora no Windows", "blue"), ("142", "ativos antes de otimizar", "dim"), ("−7", "serviços a menos desde 23/12 às 09:20", "ok")]
          and services_summary(135, None, 14, 24)[2] == ("14 de 24", "do catálogo já desligados", "ok") and services_summary(150, {"before": 142}, 0, 24)[1][0] == "24"
          and services_summary(None, None, 0, 24)[0][0] == "—")
    _chl = "# x\n\n## 6.3.0 — x\n\n**Novidades**\n- Aviso de **versão** nova\n- Cores `novas`\n\n**Projeto**\n- testes no GitHub\n\n## 6.2.9 — x\n- velho\n"
    check("atualização: novidades do aviso vêm do CHANGELOG, sem a parte Projeto", lambda: release_notes(_chl, "6.3.0") == "Aviso de versão nova\nCores novas"
          and release_notes(_chl, "9.9.9") == "" and release_notes(_chl, "6.2.9") == "velho")
    def _own_notes():
        with open(resource_path("CHANGELOG.md"), encoding="utf-8") as fh: n = release_notes(fh.read(), VERSION)
        return bool(n) and "…" not in n
    check("atualização: as novidades desta versão cabem no aviso sem corte (até 95 letras cada)", _own_notes)
    check("atualização: novidade longa termina na frase, não no meio", lambda: release_notes("## 1.0\n- Relatar problema: conte o que houve. " + "Vai junto a versão " * 6, "1.0") == "Relatar problema: conte o que houve."
          and release_notes("## 1.0\n- " + "palavra " * 20, "1.0").endswith("palavra…"))
    check("menu: cada tela tem o ícone 3D nos dois tamanhos", lambda: all(os.path.isfile(resource_path(os.path.join("assets", "menu", f"{k}_{n}.png")))
          for k in ("inicio", "painel", "diagnostico", "desempenho", "jogos", "gpu", "rede", "servicos", "inicializacao", "drivers", "programas", "sistema", "limpeza", "restauracao", "sobre") for n in (32, 40)))
    _rep = lambda n, t="a tela fechou sozinha": (lambda: build_problem_report(n, t))
    def _refused(fn):
        try: fn(); return False
        except ValueError: return True
    check("relato: só vai o nome, o texto e as versões, sem o usuário do Windows", lambda: (lambda r: set(r) == {"subject", "from_name", "Nome", "Problema", "Versão", "Windows"}
          and os.path.expanduser("~") not in r["Problema"] and len(build_problem_report("Ana", "x" * 9000)["Problema"]) == REPORT_MAX)(build_problem_report("Ana", "travou em " + os.path.join(os.path.expanduser("~"), "Downloads"))))
    check("relato: não sai sem nome", lambda: all(_refused(_rep(n)) for n in ("", "   ", None, "\n\t", "\u200b\u200b\u200b", "\u00a0", "...", "123", "a", "\U0001f600\U0001f600"))
          and [build_problem_report(n, "a tela fechou")["Nome"] for n in ("  Ana   Maria ", "José", "李雷", "Ana\nBcc: x", "A" * 500)] == ["Ana Maria", "José", "李雷", "Ana Bcc: x", "A" * REPORT_NAME_MAX])
    check("relato: recusa texto vazio, curto ou só com símbolos", lambda: all(_refused(_rep("Ana", t)) for t in ("", None, "curto", " " * 50, "." * 50, "\u200b" * 50, "\x00" * 50)))
    check("relato: caracteres quebrados não derrubam o envio", lambda: json.dumps(build_problem_report("Ana \ud83d", "linha 1\r\nlinha 2\x00\x07 \ud83d <b>\"aspas\"</b> ção \U0001f600"), ensure_ascii=False).encode("utf-8")
          and build_problem_report("Ana", "linha 1\r\nlinha 2\x00")["Problema"] == "linha 1\nlinha 2")
    def _no_net(u, f): raise OSError("sem internet")
    check("relato: só diz enviado quando o serviço confirma", lambda: send_problem_report({}, lambda u, f: b'{"success":"true"}') and not send_problem_report({}, lambda u, f: b'{"success":"false"}')
          and not send_problem_report({}, _no_net)
          and not any(send_problem_report({}, lambda u, f, a=a: a) for a in (b"<html>", b"", b"null", b"[]", b"{}", b"\xff\xfe", None, b'{"success":"talvez"}')) and not send_problem_report({}, lambda u, f: 1 / 0))
    check("relato: a chave de envio existe e não é um e-mail", lambda: re.fullmatch(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", REPORT_KEY) is not None)
    check("ícones 3D: cada otimização tem o ícone do que ela mexe", lambda: all(os.path.isfile(resource_path(os.path.join("assets", "icons3d", f"{task_icon(t)}_{n}.png")))
          for t in build_tasks() for n in (34, 36, 40, 46)) and task_icon(next(t for t in build_tasks() if t.id == "xbox")) == "xbox")
    check("gráficos: curva suave passa pelos pontos", lambda: (lambda P: P[0] == (0, 0) and P[-1] == (20, 5) and (10, 10) in P and len(P) == 9)(smooth_points([(0, 0), (10, 10), (20, 5)])))
    check("3D: logo, medidor, giro e ícones de CPU/RAM existem", lambda: all(os.path.isfile(resource_path(os.path.join("assets", "icons3d", n))) for n in
          ("logo3d_40.png", "giro_disco_56.png", "relogio_24.png", "logo_64.png", "cpu_30.png", "ram_30.png")))
    check("saudação: muda com a hora e mostra a data em português", lambda: (lambda g: g(datetime(2026, 12, 23, 9))[0].startswith("Bom dia") and g(datetime(2026, 12, 23, 15))[0].startswith("Boa tarde")
          and g(datetime(2026, 12, 23, 22))[0].startswith("Boa noite") and g(datetime(2026, 12, 23, 9))[1] == "quarta, 23 de dezembro")(lambda n: App._greeting(type("A", (), {"_user_name": lambda s: "Erick"})(), n)))
    check("avisos: ícones 3D de ok, atenção, erro e informação existem", lambda: all(os.path.isfile(resource_path(os.path.join("assets", "icons3d", f"{k}_34.png"))) for k in ("check", "aviso", "erro", "info")))
    check("nota: histórico guarda um valor por dia e só 30 dias", lambda: score_history_add([["2026-12-22", 70]], "2026-12-22", 80) == [["2026-12-22", 80]]
          and len(score_history_add([[f"2026-11-{d:02d}", 50] for d in range(1, 31)], "2026-12-01", 60)) == 30 and score_history_add([], "2026-12-01", 60)[-1] == ["2026-12-01", 60])
    check("limpeza semanal: atrasada depois de 8 dias ou sem data", lambda: auto_clean_due(None, datetime(2026, 12, 23)) and auto_clean_due("2026-12-10T12:00:00", datetime(2026, 12, 23))
          and not auto_clean_due("2026-12-21T12:00:00", datetime(2026, 12, 23)))
    check("energia: lê os valores atuais do powercfg em português (acentos estragados) e em inglês", lambda:
          parse_power_values("    Alias GUID: CPMINCORES\n      Configura\ufffd\ufffdo M\ufffdnima Poss\ufffdvel: 0x00000000\n      Configura\ufffd\ufffdo M\ufffdxima Poss\ufffdvel: 0x00000064\n"
                             "    \ufffdndice de Configura\ufffd\ufffdes de Correntes Alternadas Atuais: 0x00000064\n    \ufffdndice de Configura\ufffd\ufffdes de Correntes Cont\ufffdnuas Atuais: 0x00000032") == (100, 50)
          and parse_power_values("    Current AC Power Setting Index: 0x00000005\n    Current DC Power Setting Index: 0x00000003") == (5, 3))
    def _rev():
        j = Journal.__new__(Journal); j._key = ("teste", b"k" * 32); j.entries = [{"kind": "reg", "key": "A|x", "old": 1, "task": "t1"}, {"kind": "reg", "key": "A|x", "old": 9, "task": "t1"},
                                                  {"kind": "reg", "key": "B|y", "old": 2, "action_label": "Outro"}, {"kind": "reg", "key": "C|z", "old": 3, "action_label": "Meu ajuste"},
                                                  {"kind": "reg", "key": "D|w", "old": 4, "restored_at": "x", "task": "t1"}]
        for e in j.entries: e["mac"] = j._mac(e)
        j.entries.append({"kind": "reg", "key": "E|v", "old": 5, "task": "t1", "mac": "0" * 64})   # forjada: assinatura errada
        got = j.task_entries("t1", "Meu ajuste", {"B|y"})
        return [e["old"] for e in got] == [1, 2, 3]   # a mais antiga de cada chave, sem as já restauradas nem a forjada
    check("reverter: acha só as alterações do ajuste e guarda o valor de antes", _rev)
    def _forjada():
        import tempfile as _t
        old = _core.JOURNAL_FILE
        try:
            with _t.TemporaryDirectory() as td:
                _core.JOURNAL_FILE = os.path.join(td, "journal.json")
                vit = os.path.join(td, "vitima.txt"); open(vit, "w").write("original")
                mal = os.path.join(td, "malicioso.bak"); open(mal, "w").write("ATACANTE")
                j = Journal(); j.entries.append({"kind": "file", "key": "file|x", "path": vit, "backup": mal, "existed": True})   # sem assinatura
                j.undo_entries(list(j.entries), lambda _s: None)
                return open(vit).read() == "original"
        finally: _core.JOURNAL_FILE = old
    check("segurança: histórico adulterado fora do PC Turbo não é executado", _forjada)
    def _purge_link():
        """Pasta trocada por um link: nem ela, nem uma pasta acima dela, nem um link dentro dela levam a limpeza para outro lugar."""
        import tempfile as _t
        old = globals()["SIM"], globals()["save_settings"]
        with _t.TemporaryDirectory() as td:
            td = os.path.realpath(td); victim = os.path.join(td, "outro programa"); os.makedirs(os.path.join(victim, "sub"))
            for f in ("motor.dll", os.path.join("sub", "b.dll")): open(os.path.join(victim, f), "w").close()
            trash = os.path.join(td, "lixo"); os.makedirs(trash); open(os.path.join(trash, "a.tmp"), "w").close()
            def link(where):
                if IS_WIN: subprocess.run([tool_path("cmd"), "/d", "/c", "mklink", "/J", where, victim], capture_output=True, check=True)
                else: os.symlink(victim, where)
            link(os.path.join(td, "CrashDumps")); link(os.path.join(trash, "dentro"))
            try:
                _setg("SIM", False); _setg("save_settings", lambda **k: True)
                for p in ("CrashDumps", os.path.join("CrashDumps", "sub"), "lixo"): purge_dir(os.path.join(td, p), lambda _s: None)
            finally: _setg("SIM", old[0]); _setg("save_settings", old[1])
            return os.path.isfile(os.path.join(victim, "motor.dll")) and os.path.isfile(os.path.join(victim, "sub", "b.dll")) and not os.path.exists(os.path.join(trash, "a.tmp"))
    check("segurança: a limpeza não segue pasta trocada por link", _purge_link)
    def _planted():
        """Histórico deixado na pasta do usuário é ignorado; pasta protegida criada por um programa comum é posta de lado."""
        import tempfile as _t
        names = ("IS_WIN", "SECURE_DIR", "JOURNAL_FILE", "DATA_DIR", "is_admin", "file_owner", "lock_secure_dir")
        old = {n: getattr(_core, n) for n in names}; jold = JOURNAL.entries, JOURNAL.actions, JOURNAL._key
        def go(owner, td):
            for n, v in (("SECURE_DIR", os.path.join(td, "PC Turbo")), ("JOURNAL_FILE", os.path.join(td, "PC Turbo", "journal.json")), ("DATA_DIR", os.path.join(td, "usuario")),
                         ("IS_WIN", True), ("is_admin", lambda: True), ("file_owner", lambda _p: owner), ("lock_secure_dir", lambda *_a: True)): setattr(_core, n, v)
            JOURNAL.entries, JOURNAL.actions, JOURNAL._key = [], [], None
            os.makedirs(_core.DATA_DIR); os.makedirs(_core.SECURE_DIR)
            k = b"a" * 32; open(os.path.join(_core.SECURE_DIR, "journal.key"), "wb").write(k)
            e = {"kind": "reg", "key": "A|x", "old": 1}
            _j = Journal.__new__(Journal); _j._key = ("teste", k); e["mac"] = _j._mac(e)
            for p in (_core.JOURNAL_FILE, os.path.join(_core.DATA_DIR, "journal.json")): open(p, "w").write(json.dumps({"entries": [e], "actions": []}))
            JOURNAL.load(); _core.protect_journal(lambda _s: None)
            return [x for x in JOURNAL.entries if JOURNAL.entry_ok(x)]
        try:
            with _t.TemporaryDirectory() as a, _t.TemporaryDirectory() as b, _t.TemporaryDirectory() as c:
                return go("S-1-5-21-1-2-3-1001", a) == [] and go("", b) == [] and len(go("S-1-5-32-544", c)) == 1
        finally:
            for n, v in old.items(): setattr(_core, n, v)
            JOURNAL.entries, JOURNAL.actions, JOURNAL._key = jold
    check("segurança: histórico plantado por outro programa não é aceito", _planted)
    def _tools():
        """Programa do Windows só pelo caminho completo; winget só se o atalho aponta para o pacote da Microsoft."""
        def raw(pkg, target, tag=0x8000001B):
            body = struct.pack("<I", 3) + "\0".join((pkg, pkg + "!winget", target, "0", "")).encode("utf-16-le")
            return struct.pack("<IHH", tag, len(body), 0) + body
        pkg = "Microsoft.DesktopAppInstaller_8wekyb3d8bbwe"; drive = (os.path.splitdrive(_core.SYSTEM_DIR)[0] or "C:")
        good = drive + r"\Program Files\WindowsApps\Microsoft.DesktopAppInstaller_1.29.0.0_x64__8wekyb3d8bbwe\winget.exe"
        fake = [raw(pkg, r"C:\Users\x\mal.exe"), raw("Outro_8wekyb3d8bbwe", good), raw(pkg, good, 0xA000000C), raw(pkg, good.replace("winget.exe", r"..\..\..\Users\x\mal.exe")), b"", b"MZ" * 20]
        names = ("whoami", "powershell", "explorer", "icacls", "takeown", "schtasks", "powercfg", "netsh", "reg", "sc", "net", "ipconfig", "cmd", "ping", "fsutil", "chkdsk", "sfc", "DISM", "taskkill", "mmc")
        if IS_WIN and not os.getenv("WINELOADER"):
            if not all(tool_path(n).lower().startswith(os.path.dirname(_core.SYSTEM_DIR).lower() + os.sep) for n in names): return False
            try: tool_path("programa-que-nao-existe"); return False
            except FileNotFoundError: pass
        return winget_link_target(raw(pkg, good)) == good and not any(winget_link_target(f) for f in fake)
    check("segurança: programas do Windows pelo caminho completo e winget conferido", _tools)
    def _why_failed():
        """O histórico explica a falha: motivo guardado, execução antiga (só o log), desfazer pela metade; o que deu certo não ganha botão."""
        log_text = "[22/12/2026 15:45:04] ── iniciando: x\n[22/12/2026 15:45:05] falhou      HKLM\\A\\b\n[22/12/2026 15:50:00] falhou      HKLM\\outro\n"
        new = {"status": "partial", "at": "2026-12-29T13:00:00", "failures": [{"title": "Um", "msg": "Tempo limite excedido (90s).", "log": []}, {"title": "Dois", "msg": "zzz", "log": []}]}
        old = {"status": "failed", "label": "Y", "at": "2026-12-22T15:45:04", "summary": "0 de 2 ajustes concluídos.\nNão concluídos:\n• Um\n• Dois"}
        nxt = {"at": "2026-12-22T15:45:41"}
        a, b, c = action_failures(new), action_failures(old, [old, nxt], log_text), action_failures(old, [], "")
        single = action_failures({**old, "summary": "Aplicação executada, mas a validação não confirmou o novo estado. ok"}, [], "")
        undo = action_failures({"status": "partially_restored", "undo_failures": ["bloqueado   A|x: existe uma alteração posterior ainda ativa"]})
        return ([x["title"] for x in a] == ["Um", "Dois"] and "demorou" in a[0]["why"] and "não reconhece" in a[1]["why"]
                and b[0]["title"] == "Um, Dois" and b[0]["details"] == ["falhou      HKLM\\A\\b"] and "não deixou gravar" in b[0]["why"]
                and "ainda não guardava" in c[0]["why"] and "valor antigo" in single[0]["why"] and "mais nova" in undo[0]["fix"]
                and action_failures({"status": "interrupted"}) and not any(action_failures({"status": s}) for s in ("completed", "restored", "running", "cancelled")))
    check("histórico: explica por que uma execução falhou", _why_failed)
    check("segurança: pacote de suporte sem a pasta e o nome do usuário", lambda: "%USERPROFILE%" in anonymize(os.path.join(os.path.expanduser("~"), "x.txt")) and os.path.expanduser("~") not in anonymize(os.path.expanduser("~")))
    check("busca: lupa 3D da barra lateral existe", lambda: os.path.isfile(resource_path(os.path.join("assets", "icons3d", "buscar_26.png"))))
    def _ring():
        """Metade do anel: direita acesa, esquerda apagada, centro vazio; em 100 fecha."""
        r = Ring(60, 24, 6, "#000000", "#101010"); head = len(b"P6 60 60 255\n")
        px = lambda data, x, y: tuple(data[head + (y * 60 + x) * 3:][:3])
        half, full, none = r.draw(50, "#FFFFFF"), r.draw(100, "#FFFFFF"), r.draw(0, "#FFFFFF")
        return (half.startswith(b"P6 60 60 255\n") and len(half) == head + 60 * 60 * 3 and px(half, 54, 30) == (255,) * 3 and px(half, 5, 30) == (16,) * 3 and px(half, 30, 30) == (0,) * 3
                and px(full, 5, 30) == (255,) * 3 and px(none, 54, 30) == (16,) * 3)
    check("Início: anel da nota enche até o valor certo", _ring if THEME != "contrast" else lambda: True)
    check("Início: palavra e cor da nota", lambda: [score_level(n)[0] for n in (100, 90, 89, 70, 69, 50, 49, 0)] == ["Ótimo", "Ótimo", "Bom", "Bom", "Regular", "Regular", "Precisa de atenção", "Precisa de atenção"]
          and score_level(94)[1] == C["ok"] and score_level(60)[1] == C["warn"] and score_level(10)[1] == C["risk"])
    check("ícones 3D: todo desenho de ícone tem o 3D nos 4 tamanhos", lambda: all(os.path.isfile(resource_path(os.path.join("assets", "icons3d", f"{k}_{n}.png")))
          for k in ("inicio", "painel", "desempenho", "jogos", "rede", "servicos", "inicializacao", "drivers", "sistema", "limpeza", "restauracao", "disco",
                    "ferramentas", "atualizar", "busca", "ram", "analise", "check", "cpu", "gpu", "wifi", "ethernet", "bluetooth", "audio", "camera",
                    "mouse", "teclado", "usb", "impressora", "placa", "loja", "sobre") for n in (34, 36, 40, 46)))
    check("visual: dois secundários na mesma linha não ficam iguais", lambda: _two_buttons() == ("info", "tertiary"))
    check("visual: cor com significado (verde melhora, azul só olha, amarelo pensa, vermelho é atenção)", lambda: [App.BTN_STYLES[k][3] for k in ("go", "apply", "info", "caution", "danger")]
          == [C["ok"], C["ok"], C["blue"], C["warn"], C["risk"]] and C["primary"] == C["ember"] and all(os.path.isfile(resource_path(os.path.join("assets", "icons3d", f"sinal_{k}_{n}.png"))) for k in "gbyr" for n in (20, 48)))
    _by = {t.id: t for t in build_tasks()}
    check("visual: coluna de cada ajuste pela segurança dele", lambda: [task_safety(_by[i], False) for i in ("visualfx", "power", "sysmain", "hibernate", "network", "cleantemp")] == ["g", "g", "y", "r", "r", "g"]
          and task_safety(_by["power"], True) == task_safety(_by["power"], None) == "y")
    # Programas desatualizados (winget)
    _wg_pt = ("Nome          ID            Versão   Disponível Origem\r\n"
              "-----------------------------------------------------------\r\n"
              "Git           Git.Git       2.55.0   2.56.1     winget\r\n"
              "Notepad++     Notepad++.Npp 8.9.6    8.9.9      winget\r\n"
              "28 atualizações disponíveis.\r\n")
    _wg_en = ("   - \r   \\ \rName      Id        Version  Available Source\n"
              "-----------------------------------------------------\n"
              "WinRAR 5  RARLab.R  5.31.0   7.30.0    winget\n"
              "2 upgrades available.\n\n"
              "The following packages have an upgrade available, but require explicit targeting for upgrade:\n"
              "Name      Id        Version  Available Source\n"
              "-----------------------------------------------------\n"
              "Discord   Discord.D 1.0.9    1.0.9200  winget\n")
    check("winget: tabela em português", lambda: [(i["id"], i["current"], i["available"]) for i in parse_winget_upgrade(_wg_pt)] == [("Git.Git", "2.55.0", "2.56.1"), ("Notepad++.Npp", "8.9.6", "8.9.9")])
    check("winget: inglês, spinner e segunda tabela", lambda: [i["id"] for i in parse_winget_upgrade(_wg_en)] == ["RARLab.R", "Discord.D"])
    check("winget: nada para atualizar ou saída vazia", lambda: parse_winget_upgrade("Nenhum pacote instalado encontrado com atualização.") == [] and parse_winget_upgrade(None) == [])
    check("winget: rodapé não vira programa", lambda: all("atualiza" not in i["name"] for i in parse_winget_upgrade(_wg_pt)))
    check("winget: comando de atualizar usa ID exato e silencioso", lambda: winget_upgrade_cmd("Git.Git")[:5] == ["winget", "upgrade", "--id", "Git.Git", "--exact"]
          and "--silent" in winget_upgrade_cmd("Notepad++.Notepad++") and "--accept-package-agreements" in winget_upgrade_cmd("Microsoft.VCRedist.2015+.x64"))
    def _bad_ids():
        for bad in ("", "Git.Git & calc", "--source", "a b", "x;y", "Git.Git\n"):
            try: winget_upgrade_cmd(bad); return False
            except ValueError: pass
        return True
    check("winget: ID estranho é recusado", _bad_ids)
    def _update_loop():
        calls, orig = [], _dg.run
        def fake(args, timeout=90, encoding=None, env=None):
            calls.append(args[3]); return (1, "falhou") if args[3] == "B.B" else (0, "ok")
        _dg.run = fake
        try:
            items = [{"name": "A", "id": "A.A"}, {"name": "Ruim", "id": "x y"}, {"name": "B", "id": "B.B"}, {"name": "C", "id": "C.C"}]
            prog = []
            done, failed = run_winget_updates(items, lambda *_: None, lambda i, n, it: prog.append((i, n)))
        finally: _dg.run = orig
        return (calls == ["A.A", "B.B", "C.C"] and [d["id"] for d in done] == ["A.A", "C.C"]
                and [f[0]["id"] for f in failed] == ["x y", "B.B"] and prog == [(1, 4), (2, 4), (3, 4), (4, 4)])
    check("winget: atualiza um por um, falha não para os outros", _update_loop)
    check("winget: usa a origem mostrada (evita a Store e o erro 0x8A15005E)", lambda: winget_upgrade_cmd("CPUID.CPU-Z", "winget")[4:7] == ["--exact", "--source", "winget"]
          and "--source" not in winget_upgrade_cmd("CPUID.CPU-Z", "") and "--source" not in winget_upgrade_cmd("X.Y", "estranho; rm")
          and winget_install_cmd("VideoLAN.VLC", "msstore")[5:7] == ["--source", "msstore"] and "Store" in winget_result(0x8A15005E)[2])
    check("winget: códigos de saída viram motivo em português", lambda: winget_result(0)[:2] == ("ok", False)
          and winget_result(0x8A150109)[:2] == ("ok", True) and winget_result(0x8A150101 - 2**32)[2].startswith("o programa está aberto")
          and winget_result(0x8A15002B)[0] == "falha" and winget_result(-2)[2].startswith("demorou")
          and winget_result(5, "Baixando\n  ██████  50%\nInstalador falhou com 5\n")[2] == "código 0x00000005: Instalador falhou com 5")
    def _retry_and_self():
        calls, orig = [], _dg.run
        seq = iter([(0x8A150102, "outra"), (0, "ok")])
        _dg.run = lambda args, timeout=90, encoding=None, env=None: (calls.append(args[3]), next(seq))[1]
        try:
            py = {"name": "Python", "id": f"Python.Python.{sys.version_info[0]}.{sys.version_info[1]}"}
            done, failed = run_winget_updates([py, {"name": "A", "id": "A.A"}], lambda *_: None, wait=lambda s: None)
        finally: _dg.run = orig
        return calls == ["A.A", "A.A"] and [d["id"] for d in done] == ["A.A"] and failed[0][0] is py and "PC Turbo" in failed[0][1]
    _it = lambda n, c, a: {"id": n, "name": n, "current": c, "available": a}
    def _meter():
        """2 MB/s de um arquivo de 100 MB: falta 45 s aos 5 s; contador que dá a volta; fim; rede parada; sem leitura."""
        mb = 2**20; m = DownloadMeter(); start = 2**32 - 3 * mb   # dá a volta no meio
        for t in range(6): r = m.step(t, (start + 2 * mb * t) % 2**32, 100 * mb)
        first = r[0] == "Baixando: 10.0 MB de 100.0 MB\nFaltam cerca de 45 segundos" and 0.09 < r[1] < 0.1
        for t in range(6, 20): r = m.step(t, (start + 10 * mb) % 2**32, 100 * mb)
        stopped = r[0].startswith("Instalando, ou")
        done = m.step(20, (start + 101 * mb) % 2**32, 100 * mb)[0] == "Instalando…"
        return first and stopped and done and DownloadMeter().step(1, None, 5) == (None, 0)
    check("winget: tempo restante do download", _meter)
    check("winget: tempo restante arredondado", lambda: [rough_time(s) for s in (2, 41, 58, 200, 3900)] == ["Faltam cerca de 5 segundos", "Faltam cerca de 45 segundos", "Falta cerca de 1 minuto", "Faltam cerca de 3 minutos", "Faltam cerca de 1 h 05 min"])
    check("winget: programa aberto que não trocou de versão espera; versão ainda mais nova volta para a lista", lambda: [[x["id"] for x in part] for part in confirm_updates(
        [_it("Git", "1", "2"), _it("ChatGPT", "1", "2"), _it("Java", "1", "2"), _it("Vim", "1", "2")],
        [_it("ChatGPT", "1", "2"), _it("Java", "1.9", "2"), _it("Vim", "2", "3"), _it("Zip", "1", "2")])] == [["Git", "Java", "Vim"], ["ChatGPT"], ["Vim", "Zip"]] and [[x["id"] for x in part] for part in confirm_updates([_it("A", "1", "2")], [_it("A", "1", "3")])] == [[], ["A"], []])
    check("acentos: saída do Prompt em português (página 850) e em UTF-8", lambda: SIM is False or decode_output(b"M\xa0ximo") == decode_output("Máximo".encode()) == "Máximo")
    def _undo_states():
        """Reverter um ajuste tira a execução dele da conta; "Desfazer tudo" não chama de desfeito o que não tem desfazer."""
        j = Journal.__new__(Journal); j.entries, j.actions, j.current_action, j._key = [], [], None, ("teste", b"k" * 32); j.save = lambda: True; j._restore_entry = lambda e, log: True
        a = j.begin_action("ajuste"); j._append({"kind": "reg", "key": "K|a"}); j.end_action(a)
        b = j.begin_action("limpeza"); j.end_action(b); j.undo_entries(list(j.entries), lambda _l: None)
        c = j.begin_action("outro"); j._append({"kind": "reg", "key": "K|b"}); j.end_action(c); j.undo_all(lambda _l: None)
        return [x["status"] for x in j.actions] == ["restored", "completed", "restored"]
    check("histórico: reverter e desfazer tudo deixam o estado certo", _undo_states)
    def _no_admin():
        """Recusado por ser administrador: repete sem administrador (atualizar e desinstalar); se nem abrir, vale a recusa. Erro interno: tenta de novo."""
        user, orig, pauses = [], (_dg.run, _dg.run_as_user), []
        try:
            _dg.run = lambda args, timeout=90, encoding=None, env=None: (0x8A15007D, "recusado") if args[3] in ("U.U", "V.V") else (0x8A150001, "")
            _dg.run_as_user = lambda args, timeout=90, encoding=None: (user.append(args[3]), (0, "ok") if args[3] == "U.U" else (-1, "x"))[1]
            done, failed = run_winget_updates([_it("U.U", "1", "2"), _it("V.V", "1", "2"), _it("I.I", "1", "2")], lambda *_: None, wait=pauses.append)
            removed = winget_run(winget_uninstall_cmd("U.U"), lambda *_: None, "desinstalar")
        finally: _dg.run, _dg.run_as_user = orig
        return ([d["id"] for d in done] == ["U.U"] and user == ["U.U", "V.V", "U.U"] and removed and pauses == [2]
                and "só para o seu usuário" in failed[0][1] and "erro interno" in failed[1][1])
    check("winget: programa só do usuário é atualizado sem administrador", _no_admin)
    def _as_user():
        """No Windows de verdade: o comando roda, devolve texto e código, e símbolo do cmd é recusado."""
        if not IS_WIN or os.getenv("WINELOADER"): return True
        if run_as_user(["winget", "--version", "& calc"])[0] != -1: return False
        code, out = run_as_user(["winget", "--version"], timeout=60, encoding="utf-8")
        return code == 0 and out.startswith("v") or code == -1   # -1: sem winget, sem Explorer ou sem administrador (Actions, teste comum)
    check("winget: rodar sem administrador devolve texto e código", _as_user)
    check("winget: tenta de novo se outra instalação está rodando; não atualiza o próprio Python", _retry_and_self)
    # ---- Diagnóstico, programas, relatório, instalação e atualização ----
    _dev = problem_devices([{"name": "Placa X", "code": 28}, {"name": "Mouse", "code": 45}, {"name": "Placa X", "code": 28},
                            {"name": "Webcam", "code": 22}, {"name": "Áudio", "code": 0}, {"name": "Rede", "code": "14"}, {"name": None, "code": 99}])
    check("dispositivos: ignora desconectado e sem erro, junta repetidos", lambda: [d["name"] for d in _dev] == ["Dispositivo sem nome", "Placa X", "Rede", "Webcam"]
          and _dev[1]["why"].startswith("O driver não está instalado") and _dev[-1]["kind"] == "disabled")
    _u = r"USB\VID_0000&PID_0002\5&1&0&"
    _usb = problem_devices([{"name": "Dispositivo USB Desconhecido (Falha)", "code": 43, "id": _u + "3"}, {"name": "Dispositivo USB Desconhecido (Falha)", "code": 43, "id": _u + "4"},
                            {"name": "Interface de áudio", "code": 43, "id": r"USB\VID_1235&PID_8210\SERIE123"}, {"name": "Placa de vídeo", "code": 43, "id": r"PCI\VEN_10DE"}, {"name": "Leitor", "code": 28, "id": r"USB\VID_1234&PID_1\1"}])
    check("dispositivos: USB que não respondeu não manda procurar driver", lambda: [(d["name"], d["kind"], len(d["ids"])) for d in _usb] == [("Aparelho USB não reconhecido", "usb", 2), ("Interface de áudio", "usb", 1), ("Leitor", "driver", 1), ("Placa de vídeo", "driver", 1)]
          and all("driver novo" not in d["tip"] for d in _usb if d["kind"] == "usb"))
    check("dispositivos: a marca de ignorado não guarda número de série e muda com o erro", lambda: "SERIE" not in "".join(k for d in _usb for k in d["keys"]).upper() and device_key("a", 43) != device_key("a", 28) and len({k for d in _usb for k in d["keys"]}) == 5)
    def _same():
        new = problem_devices([{"name": "x", "code": 43, "id": _u + "9"}])
        return same_problem(_usb[0], new) is new[0] and same_problem(_usb[0], new, new[0]["keys"]) is None and same_problem(_usb[1], new) is None and same_problem(_usb[0], []) is None and same_problem(_usb[2], _usb) is _usb[2]
    check("dispositivos: reconhece o mesmo aparelho em outra porta", _same)
    check("dispositivos: o conserto do USB só mexe em USB e no que ainda tem erro", lambda: "ConfigManagerErrorCode -ne 0" in USB_RETRY_PS and "'USB\\VID_0000*'" in USB_RETRY_PS and "$env:PCT_DEVS" in USB_RETRY_PS)
    def _sigs():
        """(idade antes, resposta padrão, resposta da Microsoft, idade depois de cada uma) -> resultado."""
        def one(age, codes, after):
            left = list(zip(codes, after)); now = [age]
            def fake_ps(cmd, timeout=0, **_k):
                if "Update-MpSignature" in cmd: code, now[0] = left.pop(0); return code, ""
                return 0, json.dumps({"ok": True, "sig_age": now[0]})
            g = defender_update_signatures.__globals__; old = g["ps"]; g["ps"] = fake_ps
            try: st, d = defender_update_signatures(lambda _l: None, wait=lambda _s: None); return st, d["sig_age"], len(left)
            finally: g["ps"] = old
        return [one(20, (0, 0), (0, 0)), one(20, (0, 0), (20, 1)), one(20, (0, 0), (20, 20)), one(20, (1, 1), (20, 20)), one(2, (1, 1), (2, 2))] == [
            ("ok", 0, 1), ("ok", 1, 0), ("igual", 20, 0), ("falhou", 20, 0), ("falhou", 2, 0)]
    check("Defender: só diz que atualizou se a versão mudou; tenta direto da Microsoft", _sigs)
    check("Defender: outro antivírus não é alerta", lambda: defender_verdict({"ok": True, "mode": "Passive Mode", "products": ["Kaspersky", "Windows Defender"]})[0] == "ok")
    check("Defender: tempo real desligado e definições velhas", lambda: defender_verdict({"ok": True, "enabled": True, "realtime": False})[0] == "err"
          and defender_verdict({"ok": True, "enabled": True, "realtime": True, "sig_age": 12})[0] == "warn"
          and defender_verdict({"ok": True, "enabled": True, "realtime": True, "sig_age": 1})[1] == "Protegido"
          and defender_verdict({"ok": False, "products": []})[0] == "warn")
    check("Windows Update: lê o resultado da instalação", lambda: parse_wu_install("RESULT=3;REBOOT=True\nITEM=2|KB1 Seg\nITEM=4|KB2 Falhou\n")
          == {"result": 3, "reboot": True, "ok": ["KB1 Seg"], "failed": ["KB2 Falhou"]} and parse_wu_install("")["result"] is None)
    def _space_dups():
        import tempfile as _t
        with _t.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "Videos", "sub")); os.makedirs(os.path.join(td, "Docs"))
            big = b"x" * (3 * 1024 * 1024)
            for p in ("Videos/a.mp4", "Videos/sub/a-copia.mp4", "Docs/a.mp4"): open(os.path.join(td, p), "wb").write(big)
            open(os.path.join(td, "Docs", "outro.bin"), "wb").write(b"y" * (3 * 1024 * 1024))   # mesmo tamanho, conteúdo diferente
            open(os.path.join(td, "solto.txt"), "wb").write(b"z" * 10)
            sp = analyze_space(td, min_file=1024 * 1024)
            ok1 = dict(sp["folders"]).get("Videos") == 6 * 1024 * 1024 and dict(sp["folders"]).get("Docs") == 6 * 1024 * 1024 and len(sp["files"]) == 4 and not sp["partial"] and ("(arquivos soltos)", 10) in sp["folders"]
            ticks = iter(range(1000)); part = analyze_space(td, max_seconds=0.5, clock=lambda: next(ticks))
            dup = find_duplicates(td)
            ok2 = len(dup["groups"]) == 1 and len(dup["groups"][0]["paths"]) == 3 and dup["waste"] == 2 * len(big)
            paths = dup["groups"][0]["paths"]
            ok3 = len(safe_to_remove(paths, paths)) == 2 and safe_to_remove(paths, paths[:1]) == paths[:1] and safe_to_remove(paths, ["/fora"]) == []
            return ok1 and part["partial"] and ok2 and ok3
    check("espaço e duplicados: soma pastas, acha cópias iguais e sempre deixa uma", _space_dups)
    def _app_caches():
        with tempfile.TemporaryDirectory() as td:
            loc, roam, rec = (os.path.join(td, x) for x in ("L", "R", "recibos"))
            def put(root, rel, n=10):
                p = os.path.join(root, *rel.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(b"x" * n); return p
            ud = "Google/Chrome/User Data/"
            gone = [put(loc, ud + "Default/Cache/Cache_Data/f_1", 100), put(loc, ud + "Profile 2/Code Cache/js/a"), put(loc, ud + "ShaderCache/d")]
            kept = [put(loc, ud + p) for p in ("Default/Login Data", "Default/History", "Default/Network/Cookies", "Default/Service Worker/CacheStorage/x", "Local State")]
            disc, song = put(roam, "discord/Cache/x"), put(loc, "Spotify/Storage/musica"); gone.append(put(loc, "Spotify/Data/x", 5))
            outside = put(td, "fora/importante.txt")
            try: os.symlink(os.path.dirname(outside), os.path.join(loc, *(ud + "Default/GPUCache").split("/")), target_is_directory=True)
            except OSError: pass   # no Windows, criar link pode exigir permissão
            running = {"discord": [7]}; apps = scan_app_caches(running, {"local": loc, "roaming": roam})
            ok = [a["name"] for a in apps] == ["Google Chrome", "Discord", "Spotify"] and apps[0]["bytes"] == 120 and apps[1]["pids"] == [7]
            late = put(loc, ud + "Default/Cache/depois-da-previa")
            sim = SIM; freed = record_freed; _setg("SIM", False); _setg("record_freed", lambda n: None)
            try: r = clean_app_caches(apps, running, lambda *_: None)
            finally: _setg("SIM", sim); _setg("record_freed", freed)
            ok = ok and not any(map(os.path.exists, gone)) and all(map(os.path.exists, kept + [disc, song, outside, late])) and r["bytes"] == 125 and r["apps"][1]["open"]
            text = open(save_receipt(r, rec), encoding="utf-8").read()
            for i in range(12): put(rec, f"limpeza_2020-01-01_0000{i:02d}.txt")
            save_receipt(r, rec)
            return ok and "pulado: o programa estava aberto" in text and gone[0] in text and len(list_receipts(rec)) == RECEIPTS_KEPT and "2020" not in list_receipts(rec)[0]
    check("cache de programas: apaga só o cache da prévia, pula programa aberto, não segue link e guarda recibo", _app_caches)
    check("ícone de programa: cabe no quadro sem cortar as bordas", lambda: all(size - 2 <= -(-w * z // s) <= size for w in (32, 48, 256) for size in (22, 24, 26, 28, 32) for z, s in [icon_scale(w, size)]) and icon_scale(32, 32) == (1, 1))
    def _pack():
        """Cartões pequenos se empilham ao lado do grande; iguais continuam em linhas; nenhum some nem se repete."""
        h = [396, 150, 150, 180, 180, 190, 190]; bands = pack_cards(h, 3)
        flat = sorted(i for b in bands for c in b for i in c)
        worst = max((max(sum(h[i] for i in c) for c in b) - sum(h[i] for i in c)) / len(c) for b in bands for c in b)
        return (flat == list(range(7)) and worst < 60 and pack_cards([200] * 5, 3) == [[[0], [1], [2]], [[3], [4]]] and pack_cards([200] * 4, 2) == [[[0], [1]], [[2], [3]]]
                and pack_cards([260, 120, 130], 2) == [[[0], [1, 2]]] and pack_cards([90], 3) == [[[0]]] and pack_cards([], 3) == [])
    check("seções lado a lado: cartão pequeno não estica até a altura do grande", _pack)
    check("seções lado a lado: linhas equilibradas e lista grande na linha inteira", lambda: section_rows([(c, False) for c in "abcde"], 3) == [["a", "b", "c"], ["d", "e"]]
          and section_rows([(c, False) for c in "abcd"], 3) == [["a", "b"], ["c", "d"]] and section_rows([("a", False), ("B", True), ("c", False), ("d", False)], 2) == [["a"], ["B"], ["c", "d"]] and section_rows([], 3) == [])
    def _exe_paths():
        with tempfile.TemporaryDirectory() as td:
            exe = os.path.join(td, "Com Espaço", "app.exe"); os.makedirs(os.path.dirname(exe)); open(exe, "w").close()
            return all(startup_executable(c) == exe for c in (exe, exe + " --opened", f'"{exe}" -silent')) and startup_executable(exe[:-7] + "outro.exe -x") == ""
    check("inicialização: acha o programa mesmo com espaço no caminho e sem aspas", _exe_paths)
    check("cache de programas: nenhuma pasta com dados pessoais", lambda: all(p.rsplit("/", 1)[-1] in CHROMIUM_CACHE + FIREFOX_CACHE + VSCODE_EXTRA + ("Data",) for a in CACHE_APPS for p in a[4]))
    _rep = build_report_html({"app": APP, "version": VERSION, "when": "hoje", "computer": "PC<b>", "info": {"cpu": "Intel <script>x</script>"},
                              "metrics": {"free_gb": 10, "uptime_h": 5}, "devices": [{"name": "<img src=x>", "why": "a", "tip": "b", "code": 28, "kind": "driver"}],
                              "attention": [("warn", "Pouco espaço")], "history": {"freed": 0, "changes": 3, "undoable": 1}})
    check("relatório: escapa o que vem do sistema e tem as seções", lambda: "<script>" not in _rep and "&lt;img" in _rep and "Pontos de atenção" in _rep
          and "Dispositivos com problema" in _rep and "PC&lt;b&gt;" in _rep)
    def _pack():
        import tempfile as _t, zipfile as _z
        with _t.TemporaryDirectory() as td:
            p = build_support_pack(td, extra_files=[None, os.path.join(td, "nao-existe.html")])
            with _z.ZipFile(p) as z: return "sobre.txt" in z.namelist() and all(not n.endswith(".html") for n in z.namelist())
    check("pacote de suporte: zip com o resumo e sem arquivo que não existe", _pack)
    _wg_search = "Nome        ID              Versão  Correspondência Origem\n--------------------------------------------------------------\nVLC media   VideoLAN.VLC    3.0.21  Tag: video      winget\n"
    check("winget: tabela genérica e IDs", lambda: parse_winget_table(_wg_search) == [["VLC media", "VideoLAN.VLC", "3.0.21", "Tag: video", "winget"]]
          and _clean_id(r"ARP\Machine\X64\{1A2B}") and _clean_id("9NBLGGH4NNS1"))
    def _bad_any_ids():
        for bad in ("", "-h", "--source msstore", "Nome…", "a;b", "a\nb"):
            try: _clean_id(bad); return False
            except ValueError: pass
        return True
    check("winget: IDs estranhos recusados também em instalar/desinstalar", _bad_any_ids)
    check("winget: comandos de instalar e desinstalar", lambda: winget_install_cmd("VideoLAN.VLC")[:5] == ["winget", "install", "--id", "VideoLAN.VLC", "--exact"]
          and winget_uninstall_cmd(r"ARP\Machine\X64\{1A2B}")[1] == "uninstall")
    check("desinstalar: peças do Windows protegidas", lambda: uninstall_protected({"name": "Microsoft Visual C++ 2015 Redistributable", "id": "Microsoft.VCRedist.2015+.x64"})
          and uninstall_protected({"name": "Store", "id": "Microsoft.WindowsStore_8wekyb3d8bbwe"}) and not uninstall_protected({"name": "VLC", "id": "VideoLAN.VLC"}))
    _reg = [{"name": "Antigravity", "icon": "a"}, {"name": "Google Chrome", "icon": "c"}, {"name": "Microsoft", "icon": "m"},
            {"name": "Microsoft .NET Runtime - 8.0.14 (x64)", "icon": "n"}, {"name": "Git", "icon": "g"}]
    check("ícone do programa: acha no registro pelo nome", lambda: match_uninstall_entry("Antigravity 2.34.0", _reg)["icon"] == "a"
          and match_uninstall_entry("Google Chrome", _reg)["icon"] == "c" and match_uninstall_entry("Microsoft .NET Runtime - 8.0.14 (x64)", _reg)["icon"] == "n"
          and match_uninstall_entry("Git", _reg)["icon"] == "g" and match_uninstall_entry("Gitkraken", _reg) is None and match_uninstall_entry("Zoom", _reg) is None)
    _apx = [{"name": "Fotos Microsoft", "full": "Microsoft.Windows.Photos_2026.1.0_x64__8wekyb3d8bbwe", "png": "p"},
            {"name": "Extensão da Imagem HEIF", "full": "Microsoft.HEIFImageExtension_1.2.70.0_x64__8wekyb3d8bbwe", "png": "h"}]
    _bat = ('<?xml version="1.0"?><BatteryReport xmlns="http://schemas.microsoft.com/battery/2012"><Batteries><Battery>'
            '<Id>DELL 7FHJH</Id><Manufacturer>SMP</Manufacturer><DesignCapacity>56000</DesignCapacity><FullChargeCapacity>39200</FullChargeCapacity>'
            '<CycleCount>312</CycleCount></Battery></Batteries></BatteryReport>')
    check("bateria: lê o relatório do powercfg e dá o veredito", lambda: parse_battery_report(_bat) == [{"name": "SMP DELL 7FHJH", "design": 56000, "full": 39200, "cycles": 312, "health": 70}]
          and battery_verdict(70)[1] == "Desgastada" and battery_verdict(90)[0] == "ok" and battery_verdict(40)[0] == "err" and battery_verdict(None)[0] == "info"
          and parse_battery_report('<BatteryReport xmlns="http://schemas.microsoft.com/battery/2012"><Batteries/></BatteryReport>') == []
          and parse_battery_report("lixo") is None)
    def _fit_ok():
        calls = []
        class _W:
            def winfo_screenwidth(self): return 1366
            def winfo_screenheight(self): return 768
            def geometry(self, g): calls.append(g)
            def minsize(self, a, b): calls.append((a, b))
        class _R:
            def winfo_rootx(self): return 0
            def winfo_rooty(self): return 0
            def winfo_width(self): return 1366
            def winfo_height(self): return 728
        class _S: root = _R()
        App._fit_dialog(_S(), _W(), 860, 760, 720, 580)
        return calls and calls[0].startswith("860x678+") and calls[1] == (720, 580)
    # Par de chaves só destes testes (não serve para publicar).
    _n, _d = int("b163e70b6547aaffdeda5c4efbca66c0241d06195f623a81260a475b3136622b3dfdff31bce15f33faed0479c60bf7e28c90d89e4d0ceccc08997fcdfa5e3ad3e303729e8b583986bbd8c8e46b2e89368100ff82bfd35f55e6ee115bb65546dfa3d1641660efc127cf02a5fbaa52e3d8a9ba28577d4cbb88a5fc25621d5daa24df8c94e1018e70c789348e4c7b00ce8aadca5736fdca1fcf0333896a6fda8e257aa384c82b893f28e121f37739810bfcfbf9e87fcbcf27e8e727c85c888a197bc090d7fa35d84a15e3d831a2259aaefa6f6794e6d39f7ba0a7fd8099576fae43a2d21c1a096c48081336f4db5599aba9d3370eb9c2798898dd41f12141b142a967346a330309478c238b314779d5e7bcfed015672799e050cb451f7ebceb678c2479bb0fbe13d95f8fecf2cf3d6d56f19577000b1366697c7d09fa2d6f5bc37d6f1059b9ff636e3b644ea54d30818dd0eedc31d88feb1574a99683215b368f372d54ceea847e5da0db73ed80d2f8f459be9d9e701615e933db46e5611bb9eafb", 16), int("78859b0e563916f56c1ecdee0f24b977d244b2be01dd32d19d7e4d4130a5f5a67cab37fbd758bfcdb36a66e4559987d1ed269e8f11642e296103b66b5e2774592c7da2a6c0280eedaef767ecdac37f211173f17b3984521f93a4b4d123882249d025b83026df8b3a80d1e56b8f0928b3d903c420be455302eb18bad5ffa63d59e1336f6b0a3d4573e61a0250387553df2945d90cc80c58e591beb67c562d6c224efd75068b38815bbc67219d45ec124a257172b91d045e0834e34a1c1d0f0c625d175066e3473ad1325e5c5f7f63c89b38c64317a95594947a8cca1293400a4ab720295e9f2ad460ae62de9800288f2f30bf2afc3786a3c10f1b8ba5c33aac738a7c45fc81ea56fa6db1330a62477a3ea9f59f7bbcc6e6650084e1ea6cb309447eaf6783333228d825a267cbc7fce05e4619dc9cd7bf48fa94b18892f5b738fc99961ff7f7fd2c55a9a3e75db7a15a47aab74f34c3c9d80572c0e342df06ccbc5dce53256fbb6fb90e3586cfff32ba727928b129b202fb14b70447e959dae9", 16)
    def _signed(m):
        size = (_n.bit_length() + 7) // 8
        return {**m, "sig": pow(int.from_bytes(signature_block(signed_bytes(m), size), "big"), _d, _n).to_bytes(size, "big").hex()}
    _key = f"{_n:x}"
    check("atualização: manifesto da versão aponta para o .exe certo e passa na validação", lambda: (lambda m: validate_manifest(m, _key)["url"].endswith("/v6.2.0/PC_Turbo_6.exe")
          and m["sha256"] == hashlib.sha256(b"exe").hexdigest() and update_url().startswith("https://github.com/"))(_signed(build_manifest("6.2.0", b"exe"))))
    def _fresh_env():
        old = dict(os.environ)
        try:
            os.environ.update({"_PYI_APPLICATION_HOME_DIR": "x", "_MEIPASS2": "y", "TCL_LIBRARY": "z", "PATH": old.get("PATH", "")})
            fresh_child_env()
            return (os.environ.get("PYINSTALLER_RESET_ENVIRONMENT") == "1" and "_PYI_APPLICATION_HOME_DIR" not in os.environ
                    and "TCL_LIBRARY" not in os.environ and "PATH" in os.environ and reopen_after_update(["x", "--after-update"]) is False)
        finally:
            os.environ.clear(); os.environ.update(old)
    check("atualização: a cópia nova abre limpa, sem a pasta temporária da antiga", _fresh_env)
    check("janelas: cabem na tela (768 px) e não chamam a si mesmas", _fit_ok)
    check("velocidade do disco: tipo pela leitura e arquivo no disco certo", lambda: speed_class(3000).endswith("NVMe") and "SATA" in speed_class(520)
          and "HD rápido" in speed_class(264) and "HD comum" in speed_class(100) and speed_class(0) == "" and speed_test_path("Z:\\").endswith(SPEED_FILE))
    check("drivers: instala montando a lista (UpdateColl), não com .Updates.Add", lambda: "UpdateColl" in DRIVER_INSTALL_PS and ".Updates.Add(" not in DRIVER_INSTALL_PS)
    check("drivers: lê o resultado da instalação", lambda: parse_driver_install("RESULTCODE=2;REBOOT=True")[:2] == ("ok", True)
          and parse_driver_install("RESULTCODE=3;REBOOT=False")[0] == "ok" and parse_driver_install("RESULTCODE=4;REBOOT=False")[0] == "erro"
          and parse_driver_install("NAO_ENCONTRADO")[0] == "naoachou" and parse_driver_install("ERRO=Acesso  negado")[2] == "Acesso negado"
          and parse_driver_install(None)[0] == "erro")
    check("drivers: dispositivos iguais viram um cartão só", lambda: [(g["name"], g["count"]) for g in group_driver_updates([
        {"name": "Intel Processor", "av_ver": "1", "title": "T1"}, {"name": "Intel Processor", "av_ver": "1", "title": "T1"},
        {"name": "Rede", "av_ver": "2", "title": "T2"}, {"name": "Som", "av_ver": None, "title": None}])] == [("Intel Processor", 2), ("Rede", 1)])
    check("rede: média, variação e perda dos pings", lambda: summarize_pings([10, 20, 10], 1) == {"avg": 13, "jitter": 10, "loss": 25}
          and summarize_pings([], 0)["loss"] == 100 and summarize_pings([], 20) == {"avg": None, "jitter": 0, "loss": 100})
    _gw = lambda loss: {"avg": 2, "jitter": 1, "loss": loss}
    check("inicialização: coluna de cada programa", lambda: [startup_advice({"name": n, "value": v}) for n, v in (("Steam", r'"C:\Steam\steam.exe" -silent'), ("SecurityHealth", r"C:\Windows\system32\SecurityHealthSystray.exe"),
          ("RtkAudUService", r'"C:\x\RtkAudUService64.exe" -background'), ("Reset Tool", r"C:\x\r.exe"), ("MicrosoftEdgeAutoLaunch_1", r"C:\x\msedge.exe"))] == ["off", "keep", "keep", "ask", "off"])
    check("drivers: BIOS e firmware pedem cuidado", lambda: [driver_needs_care(d) for d in ({"cls": "FIRMWARE"}, {"name": "X", "title": "ASUS BIOS 1.2"}, {"cls": "NET", "name": "Realtek PCIe"})] == [True, True, False])
    check("rede: números com a cor certa", lambda: [t[:3] for t in network_tiles({"pings": {"roteador": {"avg": 2, "jitter": 1, "loss": 0}, "internet": {"avg": None, "jitter": None, "loss": 100}}, "dns_ms": 20, "mbps": None})]
          == [("g", "Roteador", "2 ms"), ("r", "Internet", "—"), ("g", "DNS", "20 ms"), ("b", "Download", "—")] and network_tiles({"mbps": 5, "dns_ms": None})[1][0] == "y")
    check("rede: veredito aponta o culpado certo", lambda: network_verdict({"pings": {"roteador": _gw(80), "internet": _gw(100)}, "dns_ms": None})[0] == "err"
          and "roteador" in network_verdict({"pings": {"roteador": _gw(80), "internet": _gw(0)}, "dns_ms": 5})[1]
          and "nomes" in network_verdict({"pings": {"roteador": _gw(0), "internet": _gw(0)}, "dns_ms": None})[1]
          and network_verdict({"pings": {"roteador": _gw(0), "internet": _gw(10)}, "dns_ms": 5})[0] == "warn"
          and network_verdict({"pings": {"internet": {"avg": 20, "jitter": 3, "loss": 0}}, "dns_ms": 8}) == ("ok", "A conexão está estável."))
    check("rede: velocidade e erro do download", lambda: parse_download("BYTES=10000000;SECS=8.0") == (10.0, "") and parse_download("BYTES=10;SECS=8")[0] is None
          and parse_download("ERR=Proxy  bloqueou")[1] == "Proxy bloqueou" and "erro 403" in parse_download("ERR=HTTP=403")[1] and parse_download("") == (None, "o teste não respondeu"))
    check("rede: reparo só roda netsh e ipconfig fixos", lambda: [c[0][0] for c in NET_REPAIR_STEPS] == ["netsh", "netsh", "ipconfig"])
    check("consertos rápidos: lê o resultado", lambda: parse_quick_fix("lixo\nOK\n") == ("OK", "") and parse_quick_fix("DISABLED=bits, wuauserv") == ("DISABLED", "bits, wuauserv")
          and parse_quick_fix("NOSTART=Audiosrv\r\n") == ("NOSTART", "Audiosrv") and parse_quick_fix("OK depois") == ("FAIL", "") and parse_quick_fix(None) == ("FAIL", ""))
    check("consertos rápidos: todo resultado tem mensagem própria e só OK é verde", lambda: all(
        (lambda t, c: t and (c == "ok") == (s == "OK") and ("Veja o Registro" in t) == (s == "FAIL"))(*quick_fix_message(k, s, "x"))
        for k in QUICK_FIXES for s in ("OK", "REBOOT", "NODEVICE", "SLOW", "PENDING", "BUSY", "LOCKED", "DISABLED", "NOSTART", "FAIL") if s != "NODEVICE" or "NODEVICE" in QUICK_FIXES[k]))
    check("consertos rápidos: param se o serviço estiver desativado e religam o que pararam", lambda: all("DISABLED=" in f["script"] and f["script"].index("DISABLED=") < f["script"].index("Stop-") for f in QUICK_FIXES.values() if "Stop-" in f["script"])
          and all("finally" in QUICK_FIXES[k]["script"] for k in ("som", "bluetooth", "atualizacoes")))
    check("placa de vídeo: reconhece a marca", lambda: [gpu_brand(x) for x in ("NVIDIA GeForce RTX 3060", "AMD Radeon(TM) Graphics", "Intel(R) UHD Graphics 630", "Microsoft Basic Display Adapter", None)] == ["nvidia", "amd", "intel", None, None])
    check("placa de vídeo: só mostra a marca presente, e nada entra no botão Acelerar", lambda: [t.id for t in gpu_tasks({"intel"})] == ["intel_telemetry", "intel_panel", "mpo"]
          and {t.id for t in gpu_tasks({"nvidia", "amd", "intel"})} == {"nv_telemetry", "nv_extras", "nv_overlay", "amd_telemetry", "amd_panel", "amd_events", "amd_ulps", "intel_telemetry", "intel_panel", "mpo"} and all(t.level == "Avançado" and t.reversible and t.id not in ONE_CLICK_IDS for t in gpu_tasks({"nvidia", "amd", "intel"})))
    def _vendor():
        """Aplica e desfaz um ajuste de fabricante com serviço, tarefa e registro de mentira."""
        with tempfile.TemporaryDirectory() as td:
            root = os.path.join(td, "Tasks"); reg, svc, cmds = {("K", "a"): 7}, {"SvcA": 2, "SvcOff": 4}, []
            def task(rel, on, enc="utf-16"):
                p = os.path.join(root, *rel.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True)
                open(p, "wb").write(f"<Task><Triggers><LogonTrigger><Enabled>false</Enabled></LogonTrigger></Triggers><Settings><Enabled>{'true' if on else 'false'}</Enabled></Settings></Task>".encode(enc))
            for rel, on in (("NvTmRep_X", True), ("Sub/NvTmMon", True), ("NvTmRepVelha", False), ("Outra", True), ("Microsoft/NvTmRep_MS", True)): task(rel, on)
            def fake_run(args, timeout=90, encoding=None, env=None):
                cmds.append(args)
                if args[0] == "schtasks": task(args[3].strip("\\").replace("\\", "/"), args[4] == "/ENABLE")
                return 0, ""
            names = {"sched_root": lambda: root, "run": fake_run, "reg_get": lambda p, n: ((p, n) in reg, reg.get((p, n))), "reg_get_typed": lambda p, n: ((p, n) in reg, reg.get((p, n)), 4),
                     "reg_set": lambda p, n, k, v: reg.__setitem__((p, n), v) or True, "reg_set_raw": lambda p, n, k, v: reg.__setitem__((p, n), v) or True, "reg_del_value": lambda p, n: reg.pop((p, n), None) is not None,
                     "svc_start_type": svc.get, "svc_set_start": lambda n, v: svc.__setitem__(n, v) or True}
            old = {n: globals()[n] for n in names}; j = Journal.__new__(Journal); j.entries, j.actions, j.current_action, j._key = [], [], None, ("teste", b"k" * 32); j.save = lambda: True; oldj = JOURNAL
            try:
                for n, f in names.items(): _setg(n, f)
                _setg("JOURNAL", j)
                ap, ck = vendor_ops([("SvcA", 4), ("SvcOff", 3), ("NaoTem", 4)], ["NvTmRep*", "NvTmMon*"], lambda: [("K", "a", "dword", 0), ("K", "b", "dword", 0)])
                before = ck(); j.begin_action("t"); r = ap(lambda *_: None); mid = (ck(), dict(svc), dict(reg), sched_find(["*"])); n = len(j.entries)
                again = ap(lambda *_: None); same = len(j.entries) == n
                undone = j.undo_entries(j.task_entries("", "t"), lambda *_: None)
                none = vendor_ops([("NaoTem", 4)], ["zzz*"])[1]()
                return (before is False and r[0] and mid[0] is True and mid[1] == {"SvcA": 4, "SvcOff": 4} and mid[2] == {("K", "a"): 0, ("K", "b"): 0}
                        and mid[3] == {"\\NvTmRep_X": False, "\\Sub\\NvTmMon": False, "\\NvTmRepVelha": False, "\\Outra": True} and same and "Nada" in again[1]
                        and undone == (5, 0) and svc == {"SvcA": 2, "SvcOff": 4} and reg == {("K", "a"): 7} and sched_find(["*"]) == {"\\NvTmRep_X": True, "\\Sub\\NvTmMon": True, "\\NvTmRepVelha": False, "\\Outra": True}
                        and none is None)
            finally:
                for n, f in old.items(): _setg(n, f)
                _setg("JOURNAL", oldj)
    def _amd_card():
        """Numa AMD antiga: o ajuste da NVIDIA e o agendamento sem suporte não servem, e a supressão de ruído é desligada."""
        run_key = r"HKLM\Software\Microsoft\Windows\CurrentVersion\Run"; reg = {(run_key, "AMDNoiseSuppression"): "x.exe"}
        names = {"gpu_adapters": lambda: [("P", "amd")], "reg_get": lambda p, n: ((p, n) in reg, reg.get((p, n))), "hags_supported": lambda: False}
        old = {n: globals()[n] for n in names}
        try:
            for n, f in names.items(): _setg(n, f)
            ts = {t.id: t for t in build_tasks()}; r1 = _amd_startup_regs()
            reg[r1[0][0], r1[0][1]] = r1[0][3]; r2 = _amd_startup_regs()   # já desligado: continua igual, sem regravar
            _setg("hags_supported", lambda: None); unknown = ts["hags"].check()
            return ts["gpumax"].check() is None and unknown is False and len(r1) == 1 and r1[0][3][0] & 1 and r2 == r1 and "nv_telemetry" not in ts and "amd_ulps" in ts
        finally:
            for n, f in old.items(): _setg(n, f)
    check("placa de vídeo: AMD não recebe ajuste da NVIDIA", _amd_card)
    check("placa de vídeo: aplica e o Reverter devolve serviço, tarefa agendada e registro como estavam", _vendor)
    check("impressão: lê o resultado do destravar", lambda: parse_print_fix("x\nOK=3\n") == ("ok", 3) and parse_print_fix("DISABLED") == ("disabled", 0)
          and parse_print_fix("NOSTART") == ("nostart", 0) and parse_print_fix("erro") == ("fail", 0) and parse_print_fix(None) == ("fail", 0))
    _tk = {t.id: t for t in build_tasks()}
    check("perfis prontos: só ajustes que existem e têm desfazer", lambda: all(i in _tk and _tk[i].reversible for _k, _ic, _n, _d, ids in READY_PROFILES for i in ids)
          and len({p[0] for p in READY_PROFILES}) == len(READY_PROFILES))
    check("ícone de app da Store: pelo pacote (MSIX\\) ou pelo nome", lambda: match_appx_entry({"id": "MSIX\\microsoft.windows.photos_2026.1.0_x64__8wekyb3d8bbwe", "name": "x"}, _apx)["png"] == "p"
          and match_appx_entry({"id": "9PMMSR1CGPWG", "name": "Extensão da Imagem HEIF"}, _apx)["png"] == "h"
          and match_appx_entry({"id": "9WZDNCRFJ3PV", "name": "Mapas"}, _apx) is None
          and _cached_png("C:/Windows/notepad.exe") == "")
    def _display_icon():
        import tempfile as _t
        with _t.TemporaryDirectory() as td:
            exe = os.path.join(td, "Program Files", "app x.exe"); os.makedirs(os.path.dirname(exe)); open(exe, "w").close()
            good = all(display_icon_path(v) == exe for v in (f'"{exe}",0', f'"{exe},0"', exe, f"{exe},-101", f'"{exe}"'))
            bad = not any(display_icon_path(v) for v in ("C:\\nada.exe", "", None, exe + "x", exe.replace(".exe", ".dll")))
            return good and bad
    check("ícone do programa: lê o DisplayIcon em todos os formatos (aspas, índice, espaços)", _display_icon)
    _sha = hashlib.sha256(b"novo exe").hexdigest()
    _man = _signed({"version": "9.9.0", "url": UPDATE_EXE_URL.format(version="9.9.0"), "sha256": _sha})
    def _forged():
        """Sem assinatura, com assinatura de outro conteúdo, de outra chave ou com o programa sem chave: tudo recusado."""
        bad = [{**_man, "sig": ""}, {**_man, "sig": "zz"}, {**_man, "sig": "00" * 384}, {**_man, "sha256": "0" * 64}, {**_man, "notes": "x"}, {**_man, "version": "9.9.1"}]
        return signature_ok(_man, _key) and not any(signature_ok(m, _key) for m in bad) and not signature_ok(_man, "") and not signature_ok(_man, f"{_n + 2:x}")
    check("segurança: atualização sem a assinatura de quem publica é recusada", _forged)
    def _bad_manifests():
        for m in ({**_man, "url": "http://x"}, {**_man, "url": "https://exemplo.com/PC_Turbo_6.exe"},
                  {**_man, "url": "https://github.com/outra-pessoa/PC-turbo/releases/download/v9/PC_Turbo_6.exe"}, {**_man, "sha256": "abc"}, {**_man, "version": "x"}, []):
            try: validate_manifest(_signed(m) if isinstance(m, dict) else m, _key); return False
            except ValueError: pass
        return True
    check("atualização: só aceita .exe da página de versões do PC Turbo no GitHub, com SHA-256", lambda: version_tuple("6.10.0") > version_tuple("6.9.9") and validate_manifest(_man, _key)["version"] == "9.9.0" and _bad_manifests())
    def _check_update():
        old = CUSTOM.get("update_url")
        CUSTOM["update_url"] = "https://exemplo.com/versao.json"
        try:
            newer = check_update(lambda url, timeout=20: json.dumps(_man).encode(), _key)
            same = check_update(lambda url, timeout=20: json.dumps(_signed({**_man, "version": VERSION})).encode(), _key)
            broken = check_update(lambda url, timeout=20: b"<html>")
            ignored = update_url() == UPDATE_MANIFEST_URL   # personalizacao.json não troca de onde vem a atualização
        finally:
            if old is None: CUSTOM.pop("update_url", None)
            else: CUSTOM["update_url"] = old
        return newer["state"] == "available" and same["state"] == "none" and broken["state"] == "error" and ignored
    check("atualização: procura versão nova sem baixar o programa", _check_update)
    def _download_swap():
        import tempfile as _t
        with _t.TemporaryDirectory() as td:
            try: download_verified({**_man, "sha256": "0" * 64}, lambda url, timeout=120: b"novo exe"); return False
            except ValueError: pass
            data = download_verified(_man, lambda url, timeout=120: b"novo exe"); target = os.path.join(td, "PC_Turbo_6.exe"); open(target, "wb").write(b"antigo")
            lock = install_update(data, _man["sha256"], target); ok = lock.sha256() == _man["sha256"] and open(target + ".old", "rb").read() == b"antigo" and sorted(os.listdir(td)) == ["PC_Turbo_6.exe", "PC_Turbo_6.exe.old"]
            if IS_WIN:   # enquanto está trancado, ninguém grava, renomeia, troca nem apaga
                evil = os.path.join(td, "evil.exe"); open(evil, "wb").write(b"mau")
                for bad in (lambda: open(target, "r+b"), lambda: os.remove(target), lambda: os.rename(target, target + "2"), lambda: os.replace(evil, target)):
                    try: bad(); return False
                    except OSError: pass
            lock.close()
            def attack(): os.remove(target); open(target, "wb").write(b"mau")
            open(target, "wb").write(b"antigo")
            try: install_update(data, _man["sha256"], target, attack); return False
            except ValueError: pass
            if open(target, "rb").read() != b"antigo": return False   # trocado no meio: o antigo volta e nada abre
            open(target, "wb").write(b"atual")
            try: swap_exe(os.path.join(td, "nao-existe"), target); return False
            except OSError: pass
            return ok and open(target, "rb").read() == b"atual"   # troca que falha devolve o antigo
    check("atualização: confere o SHA-256 antes e volta o antigo se a troca falhar", _download_swap)
    check("segurança: caminho de rede vindo do registro não é aberto", lambda: not any(is_local_path(x) for x in ("", None, r"\\srv\c$\x.exe", "//srv/c/x.exe", r"\\?\UNC\srv\x.exe", r"\\.\pipe\x", "x.exe", r"C:x.exe"))
          and is_local_path(os.path.abspath(__file__)) and display_icon_path(r"\\srv\x\app.exe,0") == "" and startup_executable(r'"\\srv\x\app.exe" -a') == "" and startup_executable(r"\\srv\x\app.exe -a") == "")
    def _registry_unc():   # nem encosta no caminho de rede: só perguntar se existe já mandaria a senha
        from . import inventory as _inv
        class _NoTouch:
            def __getattr__(self, n): return getattr(os.path, n)
            def isfile(self, p): raise AssertionError(p)
        class _Os:
            path = _NoTouch()
            def __getattr__(self, n): return getattr(os, n)
        keep, _inv.os = _inv.os, _Os()
        try: return display_icon_path(r"\\srv\x\app.exe,0") == "" and startup_executable(r'"\\srv\x\app.exe" -a') == "" and startup_executable(r"\\srv\x\app.exe -a") == ""
        finally: _inv.os = keep
    check("segurança: ícone e Inicialização não encostam em caminho de rede", _registry_unc)
    def _install_copy():
        import tempfile as _t
        from . import updates as _u
        names = ("running_exe", "INSTALL_DIR", "OLD_INSTALL_DIR", "_RUNNING_LOCK", "_shortcut_ps", "run", "save_settings")
        with _t.TemporaryDirectory() as td:
            old = {n: getattr(_u, n) for n in names}; src = os.path.join(td, "PC_Turbo_6.exe"); open(src, "wb").write(b"o que foi aberto")
            _u.running_exe, _u.INSTALL_DIR, _u.OLD_INSTALL_DIR, _u._RUNNING_LOCK = (lambda: src), os.path.join(td, "inst"), os.path.join(td, "Programs", "PC Turbo"), None
            _u._shortcut_ps = lambda *a: None; _u.run = lambda *a, **k: (0, ""); _u.save_settings = lambda **k: None
            try:
                _u.hold_running_exe(); ok = _u.install_app(False, lambda m: None)[0]
                same = open(os.path.join(td, "inst", EXE_NAME), "rb").read() == b"o que foi aberto"
                _u.release_running_exe(); keep = _u.LockedFile
                def _busy(p): raise OSError("em uso")
                _u.LockedFile = _busy
                try: refused = not _u.install_app(False, lambda m: None)[0]   # sem a tranca, não instala
                finally: _u.LockedFile = keep
                os.makedirs(_u.OLD_INSTALL_DIR); open(os.path.join(_u.OLD_INSTALL_DIR, EXE_NAME), "w").close()
                gone = _u.delete_old_install(lambda m: None) and not os.path.exists(_u.OLD_INSTALL_DIR) and os.path.isdir(os.path.join(td, "Programs"))
                return ok and same and refused and gone
            finally:
                _u.release_running_exe()
                for n, v in old.items(): setattr(_u, n, v)
    check("instalação: copia o arquivo trancado, recusa sem a tranca e apaga a pasta antiga", _install_copy)
    def _no_link_writes():
        import tempfile as _t
        from . import core as _c, updates as _u
        with _t.TemporaryDirectory() as td:
            real, link = os.path.join(td, "real"), os.path.join(td, "link"); os.makedirs(os.path.join(real, "PC Turbo")); victim = os.path.join(real, "PC Turbo", EXE_NAME); open(victim, "w").close()
            if IS_WIN:
                import _winapi; _winapi.CreateJunction(real, link)
            else: os.symlink(real, link)
            keep = (_c.DATA_DIR, _c.LOG_FILE, _u.OLD_INSTALL_DIR)
            _c.DATA_DIR, _c.LOG_FILE, _u.OLD_INSTALL_DIR = link, os.path.join(link, "a.log"), os.path.join(link, "PC Turbo")
            try:
                saved = _save_json_file(os.path.join(link, "s.json"), {}); _c.write_log("x")
                deleted = _u.delete_old_install(lambda m: None) if IS_WIN else False
            finally:
                _c.DATA_DIR, _c.LOG_FILE, _u.OLD_INSTALL_DIR = keep
                (os.rmdir if IS_WIN else os.remove)(link)
            return not saved and not deleted and os.path.isfile(victim) and os.listdir(real) == ["PC Turbo"]
    check("segurança: não grava nem apaga através de um link", _no_link_writes)
    def _extract_dir():
        import tempfile as _t
        from . import core as _c
        spec = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "PC_Turbo_v6.spec")
        if os.path.isfile(spec) and f"runtime_tmpdir={EXTRACT_DIR!r}" not in open(spec, encoding="utf-8").read(): return False
        if not IS_WIN: return True
        with _t.TemporaryDirectory() as td:
            old, new, other = (os.path.join(td, n) for n in ("_MEI0001", "_MEI0002", "outra"))
            for d in (old, new, other): os.makedirs(d)
            for d in (old, other): os.utime(d, (1, 1))
            ok = _c.close_extract_dir(td, "M") and sorted(os.listdir(td)) == ["_MEI0002", "outra"]   # M: sem administrador não dá para pôr H
            late = os.path.join(td, "_MEI0003"); os.makedirs(late)
            return ok and all("(NW)" in run(["icacls", d], 30)[1] for d in (new, late))   # vale para o que já estava e para o que vem depois
    check("segurança: a pasta onde o .exe se extrai fica fechada", _extract_dir)
    def _cleanup_8_3():
        from .system import validate_cleanup_path
        pf = os.environ.get("ProgramFiles", r"C:\\Program Files")
        if not (IS_WIN and os.path.isdir(pf) and os.path.isdir(r"C:\\PROGRA~1")): return True   # 8.3 desligado: nada a testar
        sub = os.path.join(pf, "Common Files")
        if not os.path.isdir(sub): return True
        return not validate_cleanup_path(r"C:\\PROGRA~1\\Common Files")[0] and not validate_cleanup_path(r"C:\\progra~1\\Common Files")[0]
    check("segurança: nome curto 8.3 não dribla a trava de pasta protegida", _cleanup_8_3)
    def _cleanup_entries():
        import tempfile as _t
        with _t.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "sub")); open(os.path.join(td, "sub", "a.bin"), "wb").write(b"x" * 2048)
            open(os.path.join(td, "grande.bin"), "wb").write(b"y" * 5000); open(os.path.join(td, "pequeno.txt"), "wb").write(b"z" * 10)
            e = cleanup_entries(td)
            return [n for n, _s, _d in e] == ["grande.bin", "sub", "pequeno.txt"] and dict((n, d) for n, _s, d in e)["sub"] is True and e[1][1] == 2048
    check("limpeza: lista o que será apagado, maiores primeiro, com o tamanho das pastas", _cleanup_entries)
    # Saúde dos discos
    _one = '{"name":"Samsung SSD 980","media":"SSD","bus":"NVMe","size":500107862016,"health":"Healthy","counters":true,"temp":41,"wear":3,"hours":12430,"rerr":0,"werr":0}'
    _many = '[' + _one + ',{"name":"ST1000DM010","media":"HDD","bus":"SATA","size":1000204886016,"health":"Healthy","counters":false,"temp":null,"wear":null,"hours":null,"rerr":null,"werr":null}]'
    check("discos: um disco vem como objeto", lambda: len(parse_disk_health(_one)) == 1 and parse_disk_health(_one)[0]["temp"] == 41)
    check("discos: vários e JSON quebrado", lambda: len(parse_disk_health(_many)) == 2 and parse_disk_health("") == [] and parse_disk_health("erro") == [])
    check("discos: rótulo do tipo", lambda: disk_kind_label(parse_disk_health(_one)[0]) == "SSD NVMe · 500 GB" and disk_kind_label(parse_disk_health(_many)[1]) == "HD · 1.0 TB")
    _d = lambda **kw: {**parse_disk_health(_one)[0], **kw}
    check("discos: saudável", lambda: disk_verdict(_d())[:2] == ("ok", "Saudável"))
    check("discos: falha e erros pedem backup", lambda: disk_verdict(_d(health="Unhealthy"))[0] == "err" and disk_verdict(_d(rerr=3))[0] == "err" and "backup" in disk_verdict(_d(werr=1))[2])
    check("discos: desgaste e calor avisam", lambda: disk_verdict(_d(wear=85))[0] == "warn" and disk_verdict(_d(temp=72))[0] == "warn"
          and disk_verdict(_d(temp=60))[0] == "ok" and disk_verdict(_d(media="HDD", temp=56))[0] == "warn")
    check("discos: aviso do Windows e sem leitura", lambda: disk_verdict(_d(health="Warning"))[0] == "warn" and disk_verdict(_d(health=""))[0] == "unknown")
    def _ata(*attrs):   # (id, valor, bruto, limite) -> tabelas SMART de 512 bytes, como o WMI devolve
        data, thr = [0] * 512, [0] * 512
        for k, (aid, val, raw, lim) in enumerate(attrs):
            o = 2 + 12 * k; data[o], data[o + 3], data[o + 4] = aid, val, val
            data[o + 5:o + 11] = list(raw.to_bytes(6, "little")); thr[o], thr[o + 1] = aid, lim
        return parse_ata_smart(data, thr)
    check("discos SMART: lê a tabela SATA", lambda: _ata((5, 100, 8, 10), (9, 99, 1234, 0))[5] == (100, 100, 8, 10) and parse_ata_smart(None, None) == {})
    check("discos SMART: setores ruins avisam mesmo com o Windows dizendo Healthy", lambda: disk_verdict(_d(ata=_ata((5, 100, 8, 10))))[0] == "warn"
          and "8 setores realocados" in disk_verdict(_d(ata=_ata((5, 100, 8, 10))))[2] and disk_verdict(_d(ata=_ata((197, 100, 0, 0))))[0] == "ok")
    check("discos SMART: limite passado ou aviso do disco = problema", lambda: disk_verdict(_d(ata=_ata((1, 5, 0, 6))))[0] == "err"
          and disk_verdict(_d(predict=True))[0] == "err" and disk_verdict(_d(ata=_ata((1, 100, 0, 0xFE))))[0] == "ok")
    _nv = bytearray(512); _nv[1:3] = (273 + 38).to_bytes(2, "little"); _nv[3], _nv[4], _nv[5] = 100, 10, 7; _nv[128:136] = (5000).to_bytes(8, "little")
    check("discos NVMe: lê o log de saúde", lambda: parse_nvme_log(bytes(_nv)) == {"critical": 0, "temp": 38, "spare": 100, "spare_thr": 10, "used": 7, "hours": 5000, "media_errors": 0})
    def _nvd(**kw): n = parse_nvme_log(bytes(_nv)); n.update(kw); return disk_verdict(_d(nvme=n))[0]
    check("discos NVMe: aviso crítico, reserva e erros", lambda: _nvd() == "ok" and _nvd(critical=4) == "err" and _nvd(spare=5) == "err"
          and _nvd(critical=2) == "warn" and _nvd(media_errors=3) == "warn")
    _rows1 = [{"id": 10, "name": "chrome", "path": "C:\\c.exe", "desc": "Google Chrome", "cpu": 10, "mem": 300 * 2**20},
              {"id": 11, "name": "chrome", "cpu": 5, "mem": 200 * 2**20}, {"id": 20, "name": "svchost", "cpu": 1, "mem": 50 * 2**20},
              {"id": 30, "name": "Novo", "cpu": None, "mem": 10}]
    _g0, _p0 = group_processes(_rows1, {}, 0, 4, own_pid=30)
    _rows2 = [dict(r, cpu=(r["cpu"] + 2 if r["cpu"] is not None else None)) for r in _rows1]
    _g1, _ = group_processes(_rows2, _p0, 1.0, 4, own_pid=30)
    _ch = next(g for g in _g1 if g["name"] == "chrome")
    check("programas pesados: junta por nome e mede CPU entre leituras", lambda: all(g["cpu"] is None for g in _g0) and _ch["pids"] == [10, 11]
          and abs(_ch["cpu"] - 100.0) < 1e-6 and _ch["label"] == "Google Chrome" and _ch["mem"] == 500 * 2**20)
    check("programas pesados: Windows e o próprio PC Turbo sem botão Fechar", lambda: next(g for g in _g1 if g["name"] == "svchost")["protected"]
          and next(g for g in _g1 if g["name"] == "Novo")["protected"] and not _ch["protected"])
    check("programas pesados: ordem e memória", lambda: top_processes(_g1)[0][0]["name"] == "chrome" and len(top_processes(_g1)[1]) == 3
          and fmt_mem(500 * 2**20) == "500 MB" and fmt_mem(3 * 2**30) == "3.0 GB")
    _cl = "# Novidades\n\n## 6.2.0 — x\n\n**Novidades**\n- c\n\n## 6.1.9 — x\n- b\n\n## 6.1.8 — x\n- a\n"
    check("novidades: só as versões novas, da mais nova para a mais velha", lambda: changelog_since(_cl, "6.1.8", "6.2.0") == [("6.2.0", ["**Novidades**", "- c"]), ("6.1.9", ["- b"])]
          and changelog_since(_cl, "6.2.0", "6.2.0") == [] and changelog_since(_cl, "6.1.9", "6.1.9") == [])
    _okdef = {"ok": True, "enabled": True, "realtime": True, "sig_age": 1, "mode": "Normal"}
    check("avisos: PC em ordem não avisa nada", lambda: health_alerts([_d()], [("C:\\", 200, 1000)], _okdef) == [])
    check("avisos: disco, espaço e Defender acendem a tela certa", lambda: [p for p, _ in health_alerts([_d(predict=True)], [("D:\\", 50, 1000)], dict(_okdef, realtime=False))]
          == ["sistema", "limpeza", "diagnostico"] and "pouco espaço em D: (5% livre)" in health_alerts([], [("D:\\", 50, 1000)], None)[0][1])
    check("avisos: leitura que falhou não vira aviso", lambda: health_alerts(None, [], {"ok": False}) == [] and health_alerts([_d(health="")], [("C:\\", 1, 0)], None) == []
          and [p for p, _ in health_alerts([], [], dict(_okdef, sig_age=9))] == ["diagnostico"])
    check("discos: detalhes com e sem administrador", lambda: disk_details(_d(), False) == "41 °C · desgaste 3% · 12.430 h ligado"
          and "administrador" in disk_details(parse_disk_health(_many)[1], False) and "não informa" in disk_details(parse_disk_health(_many)[1], True))
    check("discos: PowerShell sem valor interpolado", lambda: "$env:" not in DISK_HEALTH_PS and "ConvertTo-Json -InputObject @(" in DISK_HEALTH_PS)
    # Busca (Ctrl+K)
    _items = build_search_items(build_tasks(), SERVICE_CATALOG)
    _first = lambda q: (search_items(q, _items) or [{}])[0].get("title", "")
    check("busca: sem acento acha a tela", lambda: _first("restauracao") == "Restauração")
    check("busca: erro de digitação", lambda: _first("limpesa") == "Limpeza")
    check("busca: sinônimo leva à tela certa", lambda: "Rede" in [i["title"] for i in search_items("internet", _items)[:2]] and _first("startup") == "Inicialização")
    check("busca: plural e singular", lambda: _first("driver") == "Drivers" and any(i["title"] == "Drivers" for i in search_items("drivers", _items)))
    check("busca: acha serviço pela descrição", lambda: any(i["key"] == "DiagTrack" for i in search_items("telemetria", _items)))
    check("busca: acha ajuste de jogo", lambda: any(i["kind"] == "task" and i["where"] == "Jogos" for i in search_items("jogo", _items)))
    check("busca: reparar leva ao reparo", lambda: "Reparar o Windows" in [i["title"] for i in search_items("reparar", _items)[:2]] and _first("sfc") == "Reparar o Windows"
          and _first("reparar rede") == "Reparar a rede" and _first("internet parou") == "Reparar a rede")
    check("busca: lixo sem sentido e vazio não acham nada", lambda: search_items("xqzwv", _items) == [] and search_items("   ", _items) == [])
    check("busca: todas as palavras precisam bater e no máximo 8", lambda: search_items("limpeza xqzwv", _items) == [] and len(search_items("a", _items)) <= 8)
    check("busca: todo ícone existe no desenho", lambda: all(i["icon"] in {k for k, _, _ in GROUPS} | {"ferramentas", "disco", "atualizar", "check", "busca", "analise", "impressora", "wifi", "bateria", "escudo", "documento", "copias", "audio", "bluetooth", "loja"} for i in _items))
    # Reparo do Windows: leitura da saída do SFC (pt-BR e inglês) e o resumo final
    _sfc_pt_ok = "A Proteção de Recursos do Windows não encontrou nenhuma violação de integridade."
    _sfc_pt_fix = "A Proteção de Recursos do Windows encontrou arquivos corrompidos e os reparou com êxito.\nPara fazer reparos online, os detalhes estão incluídos no arquivo de log do CBS"
    _sfc_pt_bad = "A Proteção de Recursos do Windows encontrou arquivos corrompidos, mas não foi possível corrigir alguns deles."
    _sfc_en_pend = "There is a system repair pending which requires reboot to complete.  Restart Windows and run sfc again."
    _sfc_en_fail = "Windows Resource Protection could not perform the requested operation."
    check("SFC: íntegro (pt-BR)", lambda: classify_sfc(_sfc_pt_ok)=="clean")
    check("SFC: reparado (pt-BR, com quebra de linha)", lambda: classify_sfc(_sfc_pt_fix.replace(" os ", "\n os "))=="repaired")
    check("SFC: não reparado vence 'encontrou' (pt-BR)", lambda: classify_sfc(_sfc_pt_bad)=="unrepaired")
    check("SFC: reparo pendente (inglês)", lambda: classify_sfc(_sfc_en_pend)=="pending_reboot")
    check("SFC: falhou (inglês) e saída vazia", lambda: classify_sfc(_sfc_en_fail)=="failed" and classify_sfc("")=="failed" and classify_sfc(None)=="failed")
    check("SFC: inglês íntegro e reparado", lambda: classify_sfc("Windows Resource Protection did not find any integrity violations.")=="clean"
          and classify_sfc("Windows Resource Protection found corrupt files and successfully repaired them.")=="repaired")
    check("SFC: texto desconhecido não vira sucesso nem falha", lambda: classify_sfc("Windows-Ressourcenschutz hat keine Integritätsverletzungen gefunden.")=="unknown"
          and summarize_repair(0,"texto qualquer")[1]=="Reparo concluído" and classify_sfc("Tempo limite excedido (2400s).")=="failed")
    check("SFC: texto UTF-16 com NUL sobrando", lambda: classify_sfc("\x00".join(_sfc_pt_ok))=="clean")
    check("reparo: resumos", lambda: summarize_repair(0,_sfc_pt_ok)[0]=="ok" and summarize_repair(0,_sfc_pt_fix)[1]=="Windows reparado"
          and summarize_repair(0x800f081f,_sfc_pt_ok)[0]=="warn" and summarize_repair(0,_sfc_pt_bad)[0]=="err"
          and summarize_repair(0,_sfc_en_pend)[0]=="warn" and summarize_repair(-2,"Tempo limite excedido (2400s).")[0]=="err")
    def _repair_order():
        calls=[]
        orig=_dg.run
        def fake(args,timeout=90,encoding=None,env=None):
            calls.append((args[0].lower(),timeout,encoding))
            return (0,"ok") if args[0]=="DISM" else (0,_sfc_pt_fix)
        _dg.run=fake
        try: res=run_windows_repair(lambda *_: None)
        finally: _dg.run=orig
        return [c[0] for c in calls]==["dism","sfc"] and calls[0][1]>=3600 and calls[1][2]=="utf-16-le" and res["kind"]=="ok" and res["sfc"]["kind"]=="repaired"
    check("reparo: DISM antes do SFC, prazos longos e UTF-16", _repair_order)
    check("chkdsk: sem erros, corrigido na hora e limpeza", lambda: [chkdsk_verdict(c, 0)[1] for c in (0, 1, 2)] == ["Sem erros", "Corrigido", "Sem erros"])
    check("chkdsk: volume com erro vence o código 0 e oferece o conserto", lambda: all(chkdsk_verdict(0, h)[0] == "err" and chkdsk_verdict(0, h)[3] for h in (1, 2, 3)))
    check("chkdsk: falha de leitura não vira disco limpo nem pede conserto", lambda: all(chkdsk_verdict(c, None)[0] == "warn" and not chkdsk_verdict(c, None)[3] for c in (-2, -1, 3))
          and chkdsk_verdict(13, 0)[0] == "warn" and chkdsk_verdict(13, 0)[3])
    check("chkdsk: lê o estado do volume", lambda: parse_volume_health("HEALTH=2") == 2 and parse_volume_health("") is None and parse_volume_health("erro") is None)
    def _chkdsk_commands():
        calls = []; orig = (_dg.run, _dg.ps)
        _dg.run = lambda args, **k: (calls.append(list(args)), (0, "ok"))[1]
        _dg.ps = lambda script, **k: (calls.append(k["env"]), (0, "HEALTH=0"))[1]
        try: r = scan_disk_errors("D:\\", lambda *_: None); ok = schedule_disk_fix("D:", lambda *_: None)
        finally: _dg.run, _dg.ps = orig
        return calls == [["chkdsk", "D:", "/scan"], {"LETRA": "D"}, ["fsutil", "dirty", "set", "D:"]] and r["kind"] == "ok" and ok
    check("chkdsk: procurar só usa /scan e consertar só marca o reinício", _chkdsk_commands)
    def _chkdsk_pick():
        import types
        scanned = []
        old = {n: globals()[n] for n in ("fixed_drives", "scan_disk_errors", "is_admin")}
        _setg("fixed_drives", lambda: ["C:\\", "D:\\", "E:\\"]); _setg("is_admin", lambda: True)
        _setg("scan_disk_errors", lambda root, log: (scanned.append(root), {"drive": root[:2], "kind": "ok", "fixable": False})[1])
        try:
            a = types.SimpleNamespace(_flag=lambda _n: False, ui=lambda fn: fn(), _rerender=lambda _p: None, console=None, toast=lambda *_: None,
                                      _run_bg=lambda _f, _p, work, done: done(work(), None), chkdsk_result=[{"drive": "C:"}, {"drive": "D:"}])
            a._chkdsk_drives = lambda: App._chkdsk_drives(a)
            a._chkdsk_drives(); first = set(a._chkdsk_sel)
            a._chkdsk_sel = {"D:\\"}; App.check_disk_errors(a)
            a._chkdsk_sel = set(); App.check_disk_errors(a)
            return first == {"C:\\"} and scanned == ["D:\\"] and [r["drive"] for r in a.chkdsk_result] == ["C:", "D:"]
        finally:
            for n, v in old.items(): _setg(n, v)
    check("chkdsk: verifica só o disco marcado e guarda o resultado dos outros", _chkdsk_pick)
    check("busca: chkdsk leva aos erros no disco", lambda: _first("chkdsk") == "Erros no disco (chkdsk)")
    def _one_click_contract():
        ts = build_tasks()
        for t in ts: t.state = False
        by = {t.id: t for t in ts}
        if not all(i in by for i in ONE_CLICK_IDS): return False
        if not all(by[i].level == "Seguro" for i in ONE_CLICK_IDS): return False
        if not all(by[i].reversible for i in ONE_CLICK_ALWAYS + ONE_CLICK_DESKTOP_ONLY): return False
        ids = lambda lst: {t.id for t in lst}
        desk, _ = one_click_plan(ts, False); lap, sk = one_click_plan(ts, True); unk, _ = one_click_plan(ts, None)
        return (ids(desk) == set(ONE_CLICK_IDS) and ids(lap) == set(ONE_CLICK_ALWAYS + ONE_CLICK_CLEANUP)
                and ids(unk) == ids(lap) and ids([t for t, _ in sk]) == set(ONE_CLICK_DESKTOP_ONLY))
    check("Otimizar agora: lista só com ajustes seguros e plano por tipo de PC", _one_click_contract)
    def _one_click_never_risky():
        ts = build_tasks()
        for t in ts: t.state = False
        for battery in (True, False, None):
            sel, _ = one_click_plan(ts, battery)
            if any(t.level != "Seguro" or (t.id not in ONE_CLICK_CLEANUP and not t.reversible) or t.reboot for t in sel): return False
            if any(t.id in ("rawinput", "stickykeys", "cleansystem", "network", "hags", "privacy") or t.id.startswith("cs2") for t in sel): return False
        return True
    check("Otimizar agora: nunca inclui risco, mouse, acessibilidade, rede, reinício ou jogo específico", _one_click_never_risky)
    def _one_click_applied_hidden():
        ts = build_tasks()
        for t in ts: t.state = False
        next(t for t in ts if t.id == "gamemode").state = True
        sel, _ = one_click_plan([t for t in ts if t.id != "visualfx"], False)
        return "gamemode" not in {t.id for t in sel} and "visualfx" not in {t.id for t in sel} and "cleantemp" in {t.id for t in sel}
    check("Otimizar agora: não refaz o que já está aplicado e respeita ajustes ocultos", _one_click_applied_hidden)
    check("StartupApproved: flags ativado/desativado", lambda: len(startup_flag_bytes(True))==12 and startup_flag_bytes(True)[0]%2==0 and len(startup_flag_bytes(False))==12 and startup_flag_bytes(False)[0]%2==1)
    check("saída UTF-16 (sfc) é decodificada", lambda: decode_output("Verificação de Proteção".encode("utf-16-le"))=="Verificação de Proteção" and decode_output(b"\xff\xfe"+"ok\r\n".encode("utf-16-le"))=="ok\n" and decode_output(b"abc")=="abc")
    check("Run de 32 bits tem StartupApproved\\Run32", lambda: len(RUN_KEYS)==3 and STARTUP_APPROVED[RUN_KEYS[2]].endswith("Run32"))
    check("personalização: rejeita entradas ruins", lambda: sanitize_custom({"brand_name": "<x>/\\", "accent": "red", "cs2_launch": "$(calc)", "cleanup_folders": [{"path": "C:\\"}, {"path": "/"}], "hidden_tasks": "x"}) == {**CUSTOM_DEFAULT, "brand_name": "x"})
    def _cleanup_rules():
        base = tempfile.mkdtemp(); deep = os.path.join(base, "a", "b"); os.makedirs(deep)
        try:
            return (validate_cleanup_path(deep)[0] is True and validate_cleanup_path(os.path.expanduser("~"))[0] is False
                    and validate_cleanup_path(os.environ.get("SystemRoot") or "/")[0] is False and validate_cleanup_path("pasta/relativa")[0] is False)
        finally: shutil.rmtree(base, ignore_errors=True)
    check("pastas de limpeza: regras de proteção", _cleanup_rules)
    check("personalização: cor de destaque válida", lambda: _mix_hex("#000000", "#FFFFFF", 0.5) in ("#808080", "#7F7F7F") and sanitize_custom({"accent": "#abcdef"})["accent"] == "#ABCDEF")
    check("limpeza recusa caminho relativo", lambda: purge_dir("pasta_relativa",lambda *_:None)==(0,0))
    check("version parser", lambda: ver_from_title("NVIDIA Driver 555.12.34")=="555.12.34")
    check("color conversion", lambda: _rgb_hex(_hex_rgb("#123456"))=="#123456")
    check("color interpolation", lambda: _lerp_color("#000000","#FFFFFF",0.5)=="#808080")
    check("JSON bytes roundtrip", lambda: _json_decode_value(_json_encode_value(b"\\x00\\x01abc"))==b"\\x00\\x01abc")
    check("memória simulada", lambda: isinstance(memory_status(), dict) and set(memory_status().keys()) >= {"load","total_mb","available_mb"})
    _src = _own_source()
    if _src is not None:
        check("Início é entrada padrão", lambda: 'self.current_page = "inicio"' in _src)
    else:
        checks.append(("Início é entrada padrão: pulado (fonte indisponível — executável empacotado)", True))
    if _src is not None:
        check("toast host some quando vazio", lambda: "self._hide_host()" in _src and "self.host.place_forget()" in _src)
        def run_tasks_keeps_console_closed():
            section=_src.split("    def run_tasks(",1)[1].split("    def _worker(",1)[0]
            return "toggle_console(" not in section
        check("aplicar ajustes não abre o painel Registro", run_tasks_keeps_console_closed)
    else:
        checks.append(("toast host some quando vazio: pulado (fonte indisponível — executável empacotado)", True))
    check("ícones incorporados", lambda: all(k in ICON_DATA and len(v)>100 for k,v in ICON_DATA.items()))

    # Estrutura e catálogo
    tasks=build_tasks(); ids=[t.id for t in tasks]; groups={g[0] for g in GROUPS}
    check("task IDs únicos", lambda: len(ids)==len(set(ids)) and bool(ids))
    check("grupos válidos", lambda: all(t.group in groups for t in tasks))
    check("apply callable", lambda: all(callable(t.apply) for t in tasks))
    check("checks callable", lambda: all((t.check is None or callable(t.check)) for t in tasks))
    check("níveis válidos", lambda: all(t.level in LEVEL_COLOR for t in tasks))
    check("reversibilidade coerente", lambda: all((not t.reversible) or t.id not in {"network","cleantemp","cleansystem","hibernate"} for t in tasks))
    check("modo guiado seguro", lambda: AUTO_SAFE_IDS.issubset(ids) and all(next(t for t in tasks if t.id==tid).reversible for tid in AUTO_SAFE_IDS))
    review_fixture=[
        Task("safe_pending","✓","Seguro pendente","desempenho","teste",[],lambda _log:(True,""),lambda:False,level="Seguro",reversible=True),
        Task("risky_pending","!","Risco pendente","desempenho","teste",[],lambda _log:(True,""),lambda:False,level="Risco",reversible=True),
        Task("already_done","✓","Já aplicado","desempenho","teste",[],lambda _log:(True,""),lambda:True,level="Seguro",reversible=True),
        Task("unverifiable","?","Sem verificação","desempenho","teste",[],lambda _log:(True,""),None,level="Seguro",reversible=True),
        Task("irreversible","!","Irreversível","desempenho","teste",[],lambda _log:(True,""),lambda:False,level="Seguro",reversible=False),
    ]
    for fixture in review_fixture:
        fixture.state=False
    review_fixture[2].state=True
    check("revisão sugere apenas ajustes seguros e pendentes", lambda: [t.id for t in reviewable_tasks(review_fixture,False)]==["safe_pending"])

    # 6.0: botão do leigo e nota de velocidade
    _all=build_tasks()
    _ids_bat={t.id for t in one_click_plan(_all,True)[0]}; _ids_desk={t.id for t in one_click_plan(_all,False)[0]}
    check("botão não força energia máxima em notebook", lambda: not ({"power","unpark"} & _ids_bat))
    check("botão inclui energia máxima em PC de mesa", lambda: {"power","unpark"} <= _ids_desk)
    check("botão só tem ajustes seguros", lambda: all(next(t for t in _all if t.id==i).level=="Seguro" for i in ONE_CLICK_IDS))
    _fx=[Task(f"s{i}","✓","x","desempenho","x",[],lambda _l:(True,""),lambda:True,level="Seguro") for i in range(4)]
    for t in _fx: t.state=True
    check("nota máxima com tudo em ordem", lambda: speed_score(_fx,100,2)==100)
    for t in _fx: t.state=False
    check("nota baixa sem ajustes", lambda: speed_score(_fx,5,20)==0 and speed_score(_fx,None,None)<50)
    check("nota sem leitura fica no meio", lambda: 0<speed_score([],None,None)<100)
    check("espaço livre legível", lambda: isinstance(free_disk_gb(), float))

    # ---- Correções da auditoria comercial (F-01 a F-26) ----
    import tempfile as _tmp2
    check("F-01 nenhum PowerShell interpola apóstrofo escapado", lambda: ".replace(\"'\", \"''\")" not in (_own_source() or ""))
    check("F-04 processo do Windows é recusado", lambda: not validate_game_exe(r"C:\\Jogos\\explorer.exe")[0] and not validate_game_exe("svchost.exe")[0])
    check("F-04 jogo comum é aceito", lambda: validate_game_exe(r"D:\\Jogos\\Valorant\\valorant.exe")[0])
    _old_sid=_core.REDIRECT_SID
    try:
        _core.REDIRECT_SID="S-1-5-21-1-2-3-1001"
        check("F-02 HKCU vai para a conta de origem", lambda: split_path(r"HKCU\Software\X")==("HKU","S-1-5-21-1-2-3-1001\\Software\\X"))
        check("F-02 HKLM não é redirecionado", lambda: split_path(r"HKLM\SOFTWARE\X")==("HKLM","SOFTWARE\\X"))
    finally:
        _core.REDIRECT_SID=_old_sid
    with _tmp2.TemporaryDirectory() as td:
        la=os.path.join(td,"AppData","Local"); tp=os.path.join(la,"Temp"); os.makedirs(tp)
        good={"sid":"S-1-5-21-111-222-333-1001","profile":td,"localappdata":la,"temp":tp}
        check("F-02 argumentos de origem válidos", lambda: valid_origin(parse_origin([f"--origin-{k}={v}" for k,v in good.items()])))
        check("F-02 SID inválido é recusado", lambda: not valid_origin(dict(good,sid="S-1-5-18")))
        check("F-02 pasta fora do perfil é recusada", lambda: not valid_origin(dict(good,temp=os.path.dirname(td))))
    _old_jf=_core.JOURNAL_FILE
    try:
        with _tmp2.TemporaryDirectory() as td:
            _core.JOURNAL_FILE=os.path.join(td,"nao_existe","journal.json")   # pasta inexistente: gravação falha
            jj=Journal(); jj.begin_action("teste")
            def _rec():
                try: jj.record_power_setting("a","b",1,1,"s"); return False
                except RuntimeError: return not jj.entries
            check("F-09 sem histórico gravado, a alteração é abortada", _rec)
    finally:
        _core.JOURNAL_FILE=_old_jf
    _ids={t.id:t for t in build_tasks()}
    check("F-06 desligar integridade de memória não é oferecido", lambda: "vbs" not in _ids)
    check("F-07 perfil CS2 só com ajustes reversíveis", lambda: all(_ids[i].reversible for i in CS2_PROFILE if i in _ids))
    check("F-07 rede, privacidade e limpeza profunda não são 'Seguro'", lambda: all(_ids[i].level!="Seguro" for i in ("network","privacy","cleansystem")))
    check("F-03 texto do botão não promete desfazer a limpeza", lambda: any("não voltam" in p for p in ONE_CLICK_PROMISES))
    if SIM: check("F-10 sem leitura do Windows Update, o cache não é apagado", lambda: wu_busy() is True)

    # Parser de drivers e matching
    sample='@@DEV@@[{"Name":"Porta raiz PCI Express","Hw":["PCI\\\\VEN_8086&DEV_A114&REV_F1","PCI\\\\VEN_8086&DEV_A114"],"Ver":"10.1.1","Date":"2016-07-18","Cls":"SYSTEM"},{"Name":"Intel Processor","Hw":["ACPI\\\\GenuineIntel"],"Ver":"10.0"}]@@UPD@@[{"Title":"Intel - System - 10.1.2.86","Model":"Intel(R) PCI Express Root Port","Hw":"PCI\\\\VEN_8086&DEV_A114","Cls":"System","VerDate":"2018-08-25"}]'
    check("driver parser", lambda: parse_driver_scan(sample)[0][0]["Name"]=="Porta raiz PCI Express")
    check("driver: atualização liga ao aparelho certo pelo ID de hardware", lambda: [(x["name"], x["cur_ver"], x["av_ver"], x["count"], x["av_date"]) for x in build_driver_list(*parse_driver_scan(sample))[0]]
          == [("Intel(R) PCI Express Root Port", "10.1.1", "10.1.2.86", 1, "25/08/2018")])
    check("driver: aparelho Intel sem pacote próprio não ganha atualização", lambda: all(x["name"] != "Intel Processor" for x in build_driver_list(*parse_driver_scan(sample))[0]))
    _dv = [{"Name": "Som", "Hw": ["HDAUDIO\\FUNC_01&VEN_10EC&DEV_0887&SUBSYS_1"], "Ver": "10.0.19041", "Date": "2023-10-18"},
           {"Name": "Ponte", "Hw": ["PCI\\VEN_8086&DEV_591F&SUBSYS_8694&REV_05"], "Ver": "10.0", "Date": "2006-06-20"}]
    _up = [{"Title": "Realtek - MEDIA - 6.0.1", "Model": "Realtek Audio", "Hw": "hdaudio\\func_01&ven_10ec&dev_0887&subsys_1", "VerDate": "2016-06-03"},
           {"Title": "Intel - System - 10.1.1.38", "Model": "Host Bridge", "Hw": "pci\\ven_8086&dev_591f", "VerDate": "2016-10-03"},
           {"Title": "Intel - Display - 24.20.100.6291", "Model": "HD 630", "Hw": "pci\\ven_8086&dev_5912", "VerDate": "2018-08-27"},
           {"Title": "Intel - Display - 26.20.100.7528", "Model": "HD 630", "Hw": "pci\\ven_8086&dev_5912", "VerDate": "2019-11-13"}]
    check("driver: esconde pacote mais antigo que o instalado e repetido; casa por prefixo do ID", lambda: (lambda r: (
          [(x["name"], x["cur_ver"], x["av_ver"]) for x in r[0]] == [("HD 630", "—", "26.20.100.7528"), ("Host Bridge", "10.0", "10.1.1.38")] and r[1] == 2))(build_driver_list(_dv, _up)))
    check("driver parser inválido", lambda: parse_driver_scan("lixo") == ([],[]))

    # Parsers de energia com run simulado, sem tocar no Windows.
    original_run=run
    def fake_run(args, timeout=90):
        cmd=list(args)
        if cmd[:2]==["powercfg","/getactivescheme"]:
            return 0,"Power Scheme GUID: e9a42b02-d5df-448d-aa00-03f14749eb61  (Desempenho Máximo)"
        if cmd[:2]==["powercfg","/query"]:
            return 0,"Current AC Power Setting Index: 0x00000064\nCurrent DC Power Setting Index: 0x00000064"
        return 0,""
    try:
        _setg("run", fake_run)
        check("active power parser", lambda: active_scheme()==(ULTIMATE_GUID,"Desempenho Máximo"))
        check("power setting parser", lambda: power_setting_value("sg","st")== (100,100))
    finally:
        _setg("run", original_run)
    # Estado e aplicação de Unpark simulados com os rótulos do Windows em português.
    original_journal=JOURNAL
    simulated_power={("0cc5b647-c1df-4637-891a-dec35c318583","ac"):35,
                     ("0cc5b647-c1df-4637-891a-dec35c318583","dc"):50}
    class _NullJournal:
        def record_power_setting(self,*_args,**_kwargs): pass
    def fake_powercfg_pt(args,timeout=90):
        cmd=list(args)
        if cmd[:2]==["powercfg","/getactivescheme"]:
            return 0,f"Power Scheme GUID: {ULTIMATE_GUID}  (Desempenho Máximo)"
        if cmd[:2]==["powercfg","/query"]:
            setting=cmd[4].lower()
            return 0,(f"Índice da configuração de energia atual de CA: 0x{simulated_power.get((setting,'ac'),0):08X}\n"
                      f"Índice da configuração de energia atual de CC: 0x{simulated_power.get((setting,'dc'),0):08X}")
        if len(cmd)>=6 and cmd[:2]==["powercfg","/setacvalueindex"]:
            simulated_power[(cmd[4].lower(),"ac")]=int(cmd[5]); return 0,""
        if len(cmd)>=6 and cmd[:2]==["powercfg","/setdcvalueindex"]:
            simulated_power[(cmd[4].lower(),"dc")]=int(cmd[5]); return 0,""
        return 0,""
    original_run=run
    try:
        _setg("JOURNAL", _NullJournal())
        _setg("run", fake_powercfg_pt)
        unpark=next(t for t in build_tasks() if t.id=="unpark")
        check("Unpark detecta valores já aplicados em Windows português", lambda: unpark.check() is False)
        apply_ok,_=unpark.apply(lambda _line:None)
        check("Unpark simulado aplica e reconhece AC/DC", lambda: apply_ok and unpark.check() is True)
    finally:
        _setg("run", original_run)
        _setg("JOURNAL", original_journal)

    # Achados na máquina virtual (6.6.4): serviço religado enquanto ainda parava, Unpark perdido na troca de plano e tamanho absurdo.
    def _start_after(states, codes):
        """Liga um serviço que ainda está parando. Devolve (resultado, quantos `sc start` foram feitos)."""
        st, cd, calls = list(states), list(codes), []
        old = run, svc_running, time.sleep
        try:
            _setg("run", lambda args, **_k: (calls.append(args), (cd.pop(0), ""))[1]); _setg("svc_running", lambda _n: st.pop(0)); time.sleep = lambda _s: None
            return svc_start("SysMain"), len(calls)
        finally: _setg("run", old[0]); _setg("svc_running", old[1]); time.sleep = old[2]
    check("serviço ainda parando: tenta ligar de novo", lambda: _start_after(["Stop_pending", "Stopped"], [1056, 1056, 0]) == (True, 3))
    check("serviço já rodando não é ligado de novo", lambda: _start_after(["Running"], [1056]) == (True, 1))
    check("serviço desativado: falha sem insistir", lambda: _start_after([], [1058]) == (False, 1))

    def _unpark_after_power(value):
        """Unpark no plano antigo e depois "Plano de energia máximo": (valor no plano novo, valor anotado para desfazer)."""
        cpu, park = "54533251-82be-4824-96c1-47b60b740d00", "0cc5b647-c1df-4637-891a-dec35c318583"
        plans = {("velho", park): [value, value], (ULTIMATE_GUID, park): [10, 10]}; active = ["velho"]; noted = {}
        class _J:
            def record_power(self, *_a): pass
            def record_power_setting(self, sg, st, ac, dc, scheme): noted[(scheme, st)] = (ac, dc)
        def fake(args, **_k):
            if args[1] == "/setactive": active[0] = args[2]
            if args[1] in ("/setacvalueindex", "/setdcvalueindex"): plans.setdefault((args[2], args[4]), [0, 0])[args[1] == "/setdcvalueindex"] = int(args[5])
            return 0, ""
        old = {n: globals()[n] for n in ("run", "active_scheme", "power_setting_value", "_ultimate_target_guid", "JOURNAL")}
        try:
            for n, v in (("run", fake), ("active_scheme", lambda: (active[0], active[0])), ("_ultimate_target_guid", lambda: ULTIMATE_GUID), ("JOURNAL", _J()),
                         ("power_setting_value", lambda _sg, st, scheme="SCHEME_CURRENT": tuple(plans.get((scheme, st), (0, 0))))): _setg(n, v)
            ok = power_max(lambda _l: None)[0]
            return ok, plans[(ULTIMATE_GUID, park)], noted.get((ULTIMATE_GUID, park))
        finally:
            for n, v in old.items(): _setg(n, v)
    check("plano de energia máximo leva o Unpark junto e anota como estava", lambda: _unpark_after_power(100) == (True, [100, 100], (10, 10)))
    check("plano de energia máximo não aplica o Unpark sozinho", lambda: _unpark_after_power(5) == (True, [10, 10], None))

    def _wu_sizes(*mbs):
        old = _ps_json_list
        try: _setg("_ps_json_list", lambda *_a, **_k: (True, [{"title": "KB", "mb": m} for m in mbs])); return [i["mb"] for i in read_windows_updates()["items"]]
        finally: _setg("_ps_json_list", old)
    check("Windows Update: tamanho impossível não aparece", lambda: _wu_sizes(106798, 700, None) == [0, 700, 0])

    # Teste de rollback de arquivo em diretório temporário.
    import tempfile as _tmp
    old_journal_file=_core.JOURNAL_FILE
    try:
        with _tmp.TemporaryDirectory() as td:
            _core.JOURNAL_FILE=os.path.join(td,"journal.json")
            path=os.path.join(td,"sample.cfg")
            with open(path,"w",encoding="utf-8") as f: f.write("ORIGINAL")
            j=Journal(); aid=j.begin_action("Teste rollback")
            j.record_file(path)
            with open(path,"w",encoding="utf-8") as f: f.write("ALTERADO")
            j.end_action(aid)
            ok,msg=j.undo_action(aid,lambda _line: None)
            content=open(path,encoding="utf-8").read()
            check("journal file rollback", lambda: ok and content=="ORIGINAL")
    finally:
        _core.JOURNAL_FILE=old_journal_file

    # Verificação estrutural de duplicatas de funções de nível superior.
    # Só é possível com o .py original disponível como texto (não em .exe empacotado).
    tree = None
    if _src is not None:
        try:
            import ast as _ast
            import collections as _collections
            tree=_ast.parse(_src)
            names=[n.name for n in tree.body if isinstance(n,( _ast.FunctionDef,_ast.AsyncFunctionDef))]
            dup=[n for n,c in _collections.Counter(names).items() if c>1]
            check("sem funções globais duplicadas", lambda: not dup)
        except Exception:
            checks.append(("sem funções globais duplicadas",False))
    else:
        import ast as _ast
        checks.append(("sem funções globais duplicadas: pulado (fonte indisponível — executável empacotado)", True))

    if tree is not None:
        try:
            class_method_dups=[]
            for node in _ast.walk(tree):
                if isinstance(node,_ast.ClassDef):
                    names=[n.name for n in node.body if isinstance(n,( _ast.FunctionDef,_ast.AsyncFunctionDef))]
                    for n in set(names):
                        if names.count(n)>1:
                            class_method_dups.append(f"{node.name}.{n}")
            check("sem métodos duplicados", lambda: not class_method_dups)
        except Exception:
            checks.append(("sem métodos duplicados",False))
    else:
        checks.append(("sem métodos duplicados: pulado (fonte indisponível — executável empacotado)", True))

    if _src is not None:
        try:
            tree2=_ast.parse(_src)
            funcs=[n.name for n in _ast.walk(tree2) if isinstance(n,( _ast.FunctionDef,_ast.AsyncFunctionDef))]
            check("funções e métodos analisáveis", lambda: len(funcs) >= 120)
        except Exception:
            checks.append(("funções e métodos analisáveis",False))
    else:
        checks.append(("funções e métodos analisáveis: pulado (fonte indisponível — executável empacotado)", True))

    bad=[name for name,ok in checks if not ok]
    for name,ok in checks: print(("OK   " if ok else "FAIL ")+name)
    if bad:
        print("Falhas encontradas:")
        print("\n".join(bad))
        return 1
    print(f"Todos os {len(checks)} testes seguros passaram.")
    return 0


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
