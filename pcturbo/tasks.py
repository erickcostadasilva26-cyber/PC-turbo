# -*- coding: utf-8 -*-
"""Catálogo de ajustes (Task), o botão Acelerar, a nota de velocidade e as métricas do sistema."""
from .core import *  # noqa: F401,F403
from .system import *  # noqa: F401,F403

# --------------------------------------------------------------------------
# Catálogo de tarefas
# --------------------------------------------------------------------------
GROUPS = [
    ("inicio", "", "Início"), ("painel", "", "Painel"), ("diagnostico", "", "Diagnóstico"), ("desempenho", "", "Otimizações"), ("jogos", "", "Jogos"),
    ("gpu", "", "Placa de vídeo"), ("rede", "", "Rede"), ("servicos", "", "Serviços"), ("inicializacao", "", "Inicialização"),
    ("drivers", "", "Drivers"), ("programas", "", "Programas"), ("sistema", "", "Sistema"), ("limpeza", "", "Limpeza"),
    ("restauracao", "", "Restauração"), ("sobre", "", "Sobre"),
]

class Task:
    def __init__(self, tid, icon, title, group, summary, details, apply, check=None, admin=True, level="Seguro", reboot=False, reversible=True, why="", gain=(0, 0), gain_note="", ops=(), cmds=(), services=(), paths=(), wont=(), revert=""):
        self.id = tid; self.icon = icon; self.title = title; self.group = group
        self.summary = summary; self.details = details; self.apply = apply; self.check = check
        self.admin = admin; self.level = level; self.reboot = reboot; self.reversible = reversible
        self.why = why; self.gain = gain; self.gain_note = gain_note
        self.ops = list(ops); self.cmds = list(cmds); self.services = list(services)
        self.paths = list(paths); self.wont = list(wont); self.revert = revert; self.state = None; self.checked = False
    def gain_label(self):
        if self.gain_note: return self.gain_note
        hi=self.gain[1]
        if hi>=10: return "Impacto esperado: variável · depende do cenário"
        if hi>=5: return "Impacto esperado: moderado · depende do cenário"
        if hi>0: return "Impacto esperado: baixo · depende do cenário"
        return "Impacto esperado: variável"

def fmt_value(kind, value):
    if kind == "dword" and isinstance(value, int): return f"0x{value:08X}" if value > 9 else str(value)
    return f'"{value}"'

MMCSS_GAMES = r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games"
SYSPROFILE = r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"
PRIO_CTL = r"HKLM\SYSTEM\CurrentControlSet\Control\PriorityControl"
GRAPHICS_DRV = r"HKLM\SYSTEM\CurrentControlSet\Control\GraphicsDrivers"
GAMEBAR = r"HKCU\Software\Microsoft\GameBar"
GAMEDVR_POLICY = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\GameDVR"
GAMEDVR_USER = r"HKCU\System\GameConfigStore"
EXPLORER_ADV = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
VISUALFX = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects"
DESKTOP = r"HKCU\Control Panel\Desktop"
MEMMGMT = r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management"
PREFETCH = MEMMGMT + r"\PrefetchParameters"
TELEMETRY = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DataCollection"
CONTENT = r"HKCU\Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
SEARCH = r"HKCU\Software\Microsoft\Windows\CurrentVersion\SearchSettings"


GPU_CLASS = r"HKLM\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
GPU_BRANDS = (("nvidia", r"nvidia|geforce|quadro"), ("amd", r"\bamd\b|radeon|\bati\b"), ("intel", r"intel"))

def gpu_brand(text): return next((b for b, rx in GPU_BRANDS if re.search(rx, str(text or ""), re.I)), None)

def gpu_adapters():
    """Chaves do registro das placas de vídeo instaladas: [(caminho, marca)]."""
    paths = [GPU_CLASS + "\\" + s for s in reg_subkeys(GPU_CLASS) if re.fullmatch(r"\d{4}", s)]
    return [(p, gpu_brand(reg_get(p, "DriverDesc")[1])) for p in paths]

def hags_supported():
    """O driver aceita agendamento por hardware? Pergunta ao próprio Windows (o mesmo dado que mostra a opção em Configurações).
    True, False ou None se não deu para saber."""
    if SIM or not IS_WIN: return None
    U = ctypes.c_uint32
    class Info(ctypes.Structure): _fields_ = [("h", U), ("luid", U * 2), ("sources", U), ("precise", U)]
    class Enum(ctypes.Structure): _fields_ = [("n", U), ("items", ctypes.POINTER(Info))]
    class Query(ctypes.Structure): _fields_ = [("h", U), ("type", U), ("data", ctypes.c_void_p), ("size", U)]
    try:
        gdi = ctypes.windll.gdi32; items = (Info * 32)(); e = Enum(32, items)
        if gdi.D3DKMTEnumAdapters2(ctypes.byref(e)) != 0: return None
        answers = []
        for a in items[:e.n]:
            caps = U(0); q = Query(a.h, 70, ctypes.cast(ctypes.byref(caps), ctypes.c_void_p), 4)   # 70 = KMTQAITYPE_WDDM_2_7_CAPS; bit 0 = HwSchSupported
            if gdi.D3DKMTQueryAdapterInfo(ctypes.byref(q)) == 0: answers.append(bool(caps.value & 1))
            gdi.D3DKMTCloseAdapter(ctypes.byref(U(a.h)))
        return any(answers) if answers else None
    except (AttributeError, OSError): return None   # Windows antigo, sem essas funções

def _amd_startup_regs():
    """Supressão de ruído da AMD abrindo com o Windows: desliga do mesmo jeito que o Gerenciador de Tarefas."""
    from .inventory import RUN_KEYS, STARTUP_APPROVED, startup_is_disabled, startup_flag_bytes   # import tardio: inventory importa tasks
    out = []
    for loc in RUN_KEYS:
        if not reg_get(loc, "AMDNoiseSuppression")[0]: continue
        path = STARTUP_APPROVED[loc]
        out.append((path, "AMDNoiseSuppression", "binary", reg_get(path, "AMDNoiseSuppression")[1] if startup_is_disabled(loc, "AMDNoiseSuppression") else startup_flag_bytes(False)))
    return out

def _ulps_regs():
    return [(p, "EnableUlps", "dword", 0) for p, brand in gpu_adapters() if brand == "amd" and reg_get(p, "EnableUlps")[0]]

SHADOWPLAY = r"HKCU\Software\NVIDIA Corporation\Global\ShadowPlay\NVSPCAPS"
def _shadowplay_regs():   # os valores existem depois que a sobreposição foi aberta uma vez
    return [(SHADOWPLAY, n, "binary", bytes(4)) for n in ("IsShadowPlayEnabled", "IsShadowPlayEnabledUser") if reg_get(SHADOWPLAY, n)[0]]

NVIDIA_KEY = r"HKLM\SOFTWARE\NVIDIA Corporation"
def _nvidia_telemetry_regs():
    if not reg_key_exists(NVIDIA_KEY): return []
    return [(NVIDIA_KEY + r"\NvControlPanel2\Client", "OptInOrOutPreference", "dword", 0)] + [
        (NVIDIA_KEY + r"\Global\FTS", n, "dword", 0) for n in ("EnableRID44231", "EnableRID64640", "EnableRID66610")]

INTEL_APPS = r"HKCU\Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\SystemAppData"
def _intel_panel_regs():
    """O painel da Intel é um app da Store: o "abrir com o Windows" dele é o valor State (1 = desligado pelo usuário)."""
    out = []
    for app in reg_subkeys(INTEL_APPS):
        if not app.lower().startswith("appup.intelgraphics"): continue
        for t in reg_subkeys(f"{INTEL_APPS}\\{app}"):
            path = f"{INTEL_APPS}\\{app}\\{t}"; ok, v = reg_get(path, "State")
            if ok: out.append((path, "State", "dword", v if v in (0, 1) else 1))
    return out

def gpu_tasks(brands):
    """Ajustes da tela Placa de vídeo para as marcas presentes, mais os que valem para qualquer uma."""
    out = []
    def add(brand, tid, icon, title, summary, details, why, ops, **kw):
        if brand and brand not in brands: return
        a, c = ops
        out.append(Task(tid, icon, title, "gpu", summary, details, a, c, level="Avançado", why=why, gain=(0, 1), gain_note=kw.pop("note", "menos coisas em segundo plano"), ops=kw.pop("ops_list", ()), **kw))
    add("nvidia", "nv_telemetry", "🔒", "NVIDIA: menos telemetria", "Desliga as tarefas, o serviço e as opções de envio de dados de uso da NVIDIA.",
        ["Desliga as tarefas agendadas NvTmRep e NvTmMon", "Desativa o serviço NvTelemetryContainer, se existir", "Marca a opção de não enviar dados do Painel de Controle da NVIDIA"],
        "O driver, o painel e o G-Sync continuam iguais. Uma parte da telemetria fica dentro do próprio driver e não dá para desligar por aqui.",
        vendor_ops([("NvTelemetryContainer", 4)], ["NvTmRep*", "NvTmMon*"], _nvidia_telemetry_regs))
    add("nvidia", "nv_extras", "⏱", "NVIDIA: sem tarefas extras", "Desliga as tarefas agendadas do NVIDIA app e do GeForce Experience.",
        ["Desliga a procura diária de driver, a atualização de perfis e o inicializador do NVIDIA app"],
        "Você deixa de receber sozinho o aviso de driver novo e os perfis de jogos novos: abra o NVIDIA app de vez em quando, ou use a tela Drivers.",
        vendor_ops([], ["NvDriverUpdateCheckDaily*", "NvProfileUpdater*", "NvBatteryBoostCheckOnLogon*", "NvNodeLauncher*", "NVIDIA GeForce Experience SelfUpdate*", "NVIDIA App SelfUpdate*", "NvAppUpdate*"]))
    add("nvidia", "nv_overlay", "🎥", "NVIDIA: sem gravação em segundo plano", "Desliga a sobreposição (Alt+Z) e a gravação instantânea da NVIDIA.",
        ["Desliga o ShadowPlay para o seu usuário"], "Gravar o tempo todo usa a placa de vídeo e o disco enquanto você joga. Não aplique se você grava seus jogos pelo Alt+Z.",
        vendor_ops(regs=_shadowplay_regs), reboot=True, note="menos trabalho para a placa durante o jogo")
    add("amd", "amd_telemetry", "🔒", "AMD: sem telemetria e programas extras", "Desliga o envio de dados de uso da AMD, os atualizadores extras e a supressão de ruído que abre com o Windows.",
        ["Desliga as tarefas do AMD User Experience Program, do AMD Link e do instalador", "Desativa o serviço AUEPLauncher", "Impede a supressão de ruído da AMD de abrir com o Windows"],
        "O driver, o Adrenalin e o FreeSync continuam funcionando.",
        vendor_ops([("AUEPLauncher", 4)], ["AUEP*", "*User Experience Program*", "AMDLinkUpdate*", "AMDInstallLauncher*"], _amd_startup_regs))
    add("amd", "amd_panel", "🪟", "AMD: Adrenalin não abre sozinho", "O painel Adrenalin e a gravação deixam de abrir junto com o Windows.",
        ["Desliga as tarefas StartCN, StartCNBM e StartDVR"], "Atalhos, gravação e perfis por jogo do Adrenalin só funcionam depois que você abrir o painel.",
        vendor_ops([], ["StartCN", "StartCNBM", "StartDVR"]))
    add("amd", "amd_events", "⚙", "AMD: External Events em manual", "O serviço AMD External Events só liga quando algum programa pedir.",
        ["Muda o serviço AMD External Events Utility para Manual"], "Não aplique se o seu monitor tem FreeSync: ele depende deste serviço.",
        vendor_ops([("AMD External Events Utility", 3)]), reboot=True)
    add("amd", "amd_ulps", "⚡", "AMD: placa sem sono profundo (ULPS)", "Impede a placa AMD dedicada de desligar quando está parada.",
        ["Grava EnableUlps = 0 nas placas AMD que têm essa opção"], "Ajuda em notebook com duas placas AMD e em CrossFire, quando a placa trava ao acordar. Gasta um pouco mais de energia.",
        vendor_ops(regs=_ulps_regs), reboot=True, note="menos travadinhas ao acordar a placa")
    add("intel", "intel_telemetry", "🔒", "Intel: sem telemetria", "Desliga o Intel Computing Improvement Program, que envia dados de uso.",
        ["Desativa os serviços ESRV_SVC_QUEENCREEK e SystemUsageReportSvc_QUEENCREEK", "Desliga as tarefas agendadas deles"], "O driver e o painel da Intel continuam iguais.",
        vendor_ops([("ESRV_SVC_QUEENCREEK", 4), ("SystemUsageReportSvc_QUEENCREEK", 4)], ["IntelSURQC*", "USER_ESRV_SVC_QUEENCREEK*"]))
    add("intel", "intel_panel", "🪟", "Intel: painel não abre com o Windows", "O painel de gráficos da Intel deixa de abrir junto com o Windows.",
        ["Desliga a inicialização do Intel Graphics Command Center para o seu usuário"], "Ele continua instalado e abre quando você clicar.", vendor_ops(regs=_intel_panel_regs), admin=False)
    mpo = [(r"HKLM\SOFTWARE\Microsoft\Windows\Dwm", "OverlayTestMode", "dword", 5)]
    add(None, "mpo", "🖥", "Corrigir tela piscando (MPO)", "Desliga a sobreposição de planos do Windows, que em alguns PCs causa piscadas e tela preta rápida.",
        ["Grava OverlayTestMode = 5, o mesmo ajuste que a NVIDIA publica"], "Use só se a tela pisca ou trava em vídeos, navegador ou jogos em janela. Sem esses sintomas, deixe como está: desligar pode aumentar o atraso em jogos em janela.",
        reg_ops(mpo, "MPO desligado. Reinicie o PC para valer."), reboot=True, ops_list=mpo, note="corrige piscadas; não aumenta FPS")
    return out

def build_tasks():
    t = []
    def unpark_apply(log):
        sg="54533251-82be-4824-96c1-47b60b740d00"; st="0cc5b647-c1df-4637-891a-dec35c318583"
        scheme,_=active_scheme(); scheme=scheme or "SCHEME_CURRENT"
        ac,dc=power_setting_value(sg,st,scheme); JOURNAL.record_power_setting(sg,st,ac,dc,scheme)
        failures=0
        for args in (["powercfg","/setacvalueindex",scheme,sg,st,"100"],["powercfg","/setdcvalueindex",scheme,sg,st,"100"],["powercfg","/setactive",scheme]):
            if run(args)[0]!=0: failures+=1
        return (False,"Não foi possível aplicar o CPU Unpark em todas as configurações.") if failures else (True,"CPU Unpark aplicado.")
    def unpark_check():
        scheme,_=active_scheme(); scheme=scheme or "SCHEME_CURRENT"
        sg="54533251-82be-4824-96c1-47b60b740d00"; st="0cc5b647-c1df-4637-891a-dec35c318583"
        ac,dc=power_setting_value(sg,st,scheme)
        if ac is None or dc is None: return None
        return ac==100 and dc==100
    t.append(Task("unpark", "🧠", "Desafogar núcleos da CPU (Unpark)", "desempenho", "Impede que o Windows desative núcleos do processador.", ["Define o mínimo de núcleos estacionados em 100%"], unpark_apply, unpark_check, level="Seguro", why="O Windows estaciona núcleos da CPU para economizar energia.", gain=(2, 5)))

    # São opções do driver da NVIDIA. Até a 6.5.0 iam também para placas AMD, onde não fazem nada.
    def gpu_max_regs():
        return [(p, n, "dword", v) for p, brand in gpu_adapters() if brand == "nvidia" for n, v in (("PerfLevelSrc", 2222), ("PowerMizerEnable", 1), ("PowerMizerLevel", 0))]
    gpu_max_apply, gpu_max_check = vendor_ops(regs=gpu_max_regs)
    t.append(Task("gpumax", "🎮", "NVIDIA em Modo de Desempenho Máximo", "gpu", "Força a placa NVIDIA a operar em modo de desempenho máximo.", ["Altera o registro das placas NVIDIA para PowerMizer nível 0"], gpu_max_apply, gpu_max_check, level="Avançado", why="Placas reduzem o clock em baixa carga; forçar desempenho elimina essa latência, com mais consumo e calor.", gain=(1, 4)))

    t.append(Task("power", "⚡", "Plano de energia máximo", "desempenho", "Libera o processador para trabalhar na frequência mais alta o tempo todo.", ["Ativa o plano Desempenho Máximo", "Desliga a suspensão seletiva das portas USB"], power_max, power_check, level="Seguro", why="No plano Equilibrado o Windows derruba a frequência do processador.", gain=(0, 4)))

    # Controle oficial do Windows para permitir que o processador entre nos
    # estados Turbo/Boost. Não altera tensão, multiplicador nem firmware.
    BOOST_SUBGROUP = "54533251-82be-4824-96c1-47b60b740d00"
    BOOST_SETTING = "be337238-0d82-4146-a960-4f3749d470c7"
    def turbo_boost_apply(log):
        scheme,_=active_scheme(); scheme=scheme or "SCHEME_CURRENT"
        ac,dc=power_setting_value(BOOST_SUBGROUP,BOOST_SETTING,scheme)
        JOURNAL.record_power_setting(BOOST_SUBGROUP,BOOST_SETTING,ac,dc,scheme)
        failures=0
        # 2 = Aggressive no AC; 1 = Enabled na bateria, preservando autonomia.
        for args in (["powercfg","/setacvalueindex",scheme,BOOST_SUBGROUP,BOOST_SETTING,"2"],
                     ["powercfg","/setdcvalueindex",scheme,BOOST_SUBGROUP,BOOST_SETTING,"1"],
                     ["powercfg","/setactive",scheme]):
            if run(args)[0]!=0: failures+=1
        if failures: return False,"O Windows não permitiu ativar o modo Turbo Boost neste plano."
        return True,"Turbo Boost habilitado pelo plano de energia. O processador ainda respeita temperatura e potência."
    def turbo_boost_check():
        scheme,_=active_scheme(); scheme=scheme or "SCHEME_CURRENT"
        ac,dc=power_setting_value(BOOST_SUBGROUP,BOOST_SETTING,scheme)
        if ac is None or dc is None: return None
        return ac in (1,2,3,4,5) and dc in (1,2,3,4,5)
    t.append(Task("turboboost", "🚀", "Turbo Boost do processador", "desempenho",
                   "Permite que o Windows use frequências Turbo quando houver carga e margem térmica.",
                   ["AC: modo de boost agressivo do Windows", "Bateria: boost habilitado com consumo mais equilibrado"],
                   turbo_boost_apply, turbo_boost_check, level="Seguro", why="O Turbo Boost é automático e limitado pelo próprio processador, temperatura e energia.", gain=(2, 8), gain_note="pico de desempenho variável; não é overclock manual"))

    FG_OPS = [(PRIO_CTL, "Win32PrioritySeparation", "dword", 0x26)]
    a_, c_ = reg_ops(FG_OPS, "O aplicativo em primeiro plano passa a receber mais tempo de processador.")
    t.append(Task("fgpriority", "🎯", "Prioridade para a janela ativa", "desempenho", "O jogo em foco recebe fatias maiores de processador.", ["Grava uma única chave de registro com o valor 0x26"], a_, c_, level="Seguro", why="0x26 usa fatias curtas e triplica a fatia da janela em foco.", gain=(1, 3), ops=FG_OPS))

    HAGS_OPS = [(GRAPHICS_DRV, "HwSchMode", "dword", 2)]
    a_, hags_on = reg_ops(HAGS_OPS, "Agendamento de GPU por hardware ativado.")
    def c_(): return True if hags_on() else (None if hags_supported() is False else False)   # placa sem suporte: não aparece nem conta na nota
    t.append(Task("hags", "🖥", "Agendamento de GPU por hardware", "gpu", "Deixa a própria GPU gerenciar sua fila de trabalho.", ["Grava HwSchMode = 2"], a_, c_, level="Seguro", reboot=True, why="A própria GPU assume o agendamento, tirando carga do processador.", gain=(0, 5), ops=HAGS_OPS))

    VFX_OPS = [(VISUALFX, "VisualFXSetting", "dword", 2), (DESKTOP, "UserPreferencesMask", "binary", bytes.fromhex("9012038010000000")), (DESKTOP, "MenuShowDelay", "sz", "0"), (EXPLORER_ADV, "TaskbarAnimations", "dword", 0), (EXPLORER_ADV, "ListviewAlphaSelect", "dword", 0), (r"HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency", "dword", 0), (r"HKCU\Software\Microsoft\Windows\DWM", "EnableAeroPeek", "dword", 0)]
    a_, c_ = user_ops(VFX_OPS, "Animações e transparências desligadas.")
    t.append(Task("visualfx", "✨", "Interface sem animações", "desempenho", "Desliga animações, sombras e transparência da área de trabalho.", ["Coloca os efeitos visuais no modo de melhor desempenho"], a_, c_, admin=False, level="Seguro", why="A transparência é desenhada pela GPU a cada quadro.", gain=(1, 4), ops=VFX_OPS))

    SYSMAIN_OPS = [(PREFETCH, "EnablePrefetcher", "dword", 0), (PREFETCH, "EnableSuperfetch", "dword", 0)]
    sys_a, sys_c = reg_ops(SYSMAIN_OPS, "Prefetch e Superfetch desligados.")
    def c_(): return sys_c() and svc_start_type("SysMain") in (None, 4)   # religado em Serviços: deixa de estar aplicado
    def sysmain_apply(log):
        cur=svc_start_type("SysMain")
        if cur is not None and cur!=4:
            JOURNAL.record_service("SysMain",cur)
            if not svc_set_start("SysMain",4): return False,"Não foi possível desativar o serviço SysMain."
            code,_=run(["sc","stop","SysMain"],timeout=30)
            if code!=0: log(f"atenção     SysMain: sc stop retornou {code}")
            if svc_start_type("SysMain")!=4: return False,"A validação do SysMain não confirmou a desativação."
        return sys_a(log)   # nome próprio: "a_" muda a cada ajuste abaixo, e aqui valia o último (teclas de acessibilidade)
    t.append(Task("sysmain", "💾", "Desligar o SysMain (Superfetch)", "desempenho", "Para o serviço que fica lendo o disco para adivinhar o que você vai abrir.", ["Desativa o serviço SysMain"], sysmain_apply, c_, level="Avançado", why="Em SSD ele só gera acesso a disco em segundo plano.", gain=(0, 2)))

    def hibernate_apply(log):
        code, out = run(["powercfg", "/hibernate", "off"])
        if code == 0:
            log("hibernação desativada")
            return True, "Hibernação desativada."
        return False, f"Não foi possível desativar a hibernação. {out}".strip()

    def hibernate_check():
        # Estado persistente e independente do idioma do Windows.
        ok, value = reg_get(r"HKLM\SYSTEM\CurrentControlSet\Control\Power", "HibernateEnabled")
        if ok:
            return int(value) == 0
        # Fallback: sem a chave, o arquivo normalmente também não existe.
        drive = os.getenv("SystemDrive", "C:")
        return not os.path.exists(os.path.join(drive + "\\", "hiberfil.sys"))

    t.append(Task("hibernate", "🛏", "Desativar a hibernação", "desempenho", "Remove o hiberfil.sys e libera espaço.", ["Executa um único comando do Windows"], hibernate_apply, hibernate_check, level="Avançado", reversible=False, why="O Windows reserva no disco um arquivo do tamanho da sua RAM.", gain=(0, 0), gain_note="libera de 4 GB a 32 GB no disco C:"))

    GM_OPS = [(GAMEBAR, "AllowAutoGameMode", "dword", 1), (GAMEBAR, "AutoGameModeEnabled", "dword", 1), (GAMEBAR, "ShowStartupPanel", "dword", 0), (GAMEBAR, "UseNexusForGameBarEnabled", "dword", 0), (GAMEDVR_USER, "GameDVR_Enabled", "dword", 0), (GAMEDVR_USER, "GameDVR_FSEBehaviorMode", "dword", 2), (GAMEDVR_USER, "GameDVR_HonorUserFSEBehaviorMode", "dword", 1), (GAMEDVR_USER, "GameDVR_DXGIHonorFSEWindowsCompatible", "dword", 1), (GAMEDVR_POLICY, "AllowGameDVR", "dword", 0), (r"HKCU\Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", "dword", 0)]
    a_, c_ = reg_ops(GM_OPS, "Modo de jogo ligado e gravação em segundo plano desligada.")
    t.append(Task("gamemode", "🎮", "Modo de jogo sem gravação de fundo", "jogos", "Liga o Game Mode e desliga o gravador do Xbox Game Bar.", ["Ativa o Modo de Jogo", "Desliga a gravação em segundo plano"], a_, c_, level="Seguro", why="A gravação em segundo plano codifica vídeo enquanto você joga.", gain=(3, 8), ops=GM_OPS))

    MM_OPS = [(SYSPROFILE, "SystemResponsiveness", "dword", 10), (MMCSS_GAMES, "GPU Priority", "dword", 8), (MMCSS_GAMES, "Priority", "dword", 6), (MMCSS_GAMES, "Scheduling Category", "sz", "High"), (MMCSS_GAMES, "SFIO Priority", "sz", "High"), (MMCSS_GAMES, "Affinity", "dword", 0), (MMCSS_GAMES, "Background Only", "sz", "False"), (MMCSS_GAMES, "Clock Rate", "dword", 10000)]
    a_, c_ = reg_ops(MM_OPS, "Perfil multimídia do Windows ajustado para jogos.")
    t.append(Task("mmcss", "🎚", "Perfil multimídia para jogos", "jogos", "Dá prioridade ao jogo no processador e na placa de vídeo, e diminui a fatia guardada para tarefas de fundo.", ["Reduz de 20% para 10% a fatia do processador guardada para tarefas de fundo (o mínimo que o Windows aceita)"], a_, c_, level="Seguro", why="Por padrão o Windows reserva parte da CPU para tarefas de fundo; o ajuste reduz essa reserva. O efeito varia por jogo e PC.", gain=(2, 6), ops=MM_OPS))

    t.append(Task("cs2prio", "🔫", "Prioridade permanente para o CS2", "jogos", "Faz o cs2.exe sempre iniciar em prioridade alta.", ["Define prioridade alta de processador para cs2.exe"], cs2_priority, cs2_priority_check, level="Seguro", why="As chaves fazem o Windows aplicar a prioridade sozinho.", gain=(1, 4)))
    t.append(Task("cs2cfg", "📄", "Criar autoexec do CS2", "jogos", "Grava um autoexec.cfg com limites de quadros e opções de rede.", ["Localiza o CS2 por todas as bibliotecas da Steam"], cs2_config, cs2_config_check, admin=False, level="Seguro", why="fps_max 0 tira o teto de quadros dentro da partida.", gain=(0, 5)))

    t.append(Task("network", "📡", "Rede com latência mínima", "rede", "Aplica ajustes de TCP para reduzir processamento de pacotes em cenários específicos.", ["Ajusta Nagle/TCP e parâmetros globais do Windows"], network_tune, network_check, level="Avançado", reboot=True, reversible=False, why="O efeito varia por rede, driver, servidor e jogo; não é uma garantia de redução de ping.", gain=(0, 0), gain_note="impacto variável na latência"))

    TELE_OPS = [(TELEMETRY, "AllowTelemetry", "dword", 0), (r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\DataCollection", "AllowTelemetry", "dword", 0), (CONTENT, "SilentInstalledAppsEnabled", "dword", 0), (CONTENT, "SystemPaneSuggestionsEnabled", "dword", 0), (CONTENT, "SubscribedContent-338388Enabled", "dword", 0), (CONTENT, "SubscribedContent-310093Enabled", "dword", 0), (SEARCH, "IsDynamicSearchBoxEnabled", "dword", 0), (r"HKLM\SOFTWARE\Policies\Microsoft\Windows\Windows Search", "AllowCortana", "dword", 0)]
    tele_apply, tele_check = reg_ops(TELE_OPS, "Telemetria e sugestões desligadas.")
    PRIV_SVCS = [("DiagTrack", "telemetria"), ("dmwappushservice", "mensagens WAP"), ("diagnosticshub.standardcollector.service", "coletor"), ("RetailDemo", "demonstração"), ("MapsBroker", "mapas"), ("Fax", "fax"), ("WerSvc", "relatório de erros"), ("PcaSvc", "compatibilidade")]   # controle dos pais fica de fora: é proteção de família, não telemetria
    svc_apply, svc_check = disable_services(PRIV_SVCS)
    def privacy_apply(log):
        ok1,msg1=tele_apply(log); ok2,msg2=svc_apply(log)
        if not ok1 or not ok2:
            return False,f"A aplicação de privacidade teve falhas. {msg1 if not ok1 else msg2}"
        return True,"Telemetria e sugestões desligadas."
    def privacy_check():
        a=tele_check(); b=svc_check()
        return a and b if b is not None else a
    t.append(Task("privacy", "🔒", "Desligar telemetria e sugestões", "sistema", "Corta a coleta de dados e os serviços de diagnóstico.", ["Reduz a telemetria ao mínimo permitido pela sua edição do Windows (no Home/Pro o mínimo é \"Obrigatório\")", "Desativa 8 serviços de diagnóstico, relatório de erros e mensagens"], privacy_apply, privacy_check, level="Avançado", why="O DiagTrack acorda em intervalos fixos mesmo durante a partida.", gain=(1, 3)))

    XBOX_SVCS = [("XblAuthManager", "autenticação Xbox"), ("XblGameSave", "save na nuvem"), ("XboxGipSvc", "acessórios Xbox"), ("XboxNetApiSvc", "rede Xbox")]
    xb_a, xb_c = disable_services(XBOX_SVCS)
    t.append(Task("xbox", "🎯", "Desligar os serviços do Xbox", "sistema", "Libera memória em quem não usa Game Pass nem controle de Xbox.", ["Desativa os quatro serviços do Xbox Live"], xb_a, xb_c, level="Avançado", why="Quatro serviços residentes aguardando um login que nunca acontece.", gain=(0, 2)))

    PR_SVCS = [("Spooler", "fila de impressão"), ("PrintNotify", "notificações")]
    pr_a, pr_c = disable_services(PR_SVCS)
    t.append(Task("printer", "🖨", "Desligar a fila de impressão", "sistema", "Só vale a pena se você não tem impressora conectada.", ["Desativa o spooler de impressão"], pr_a, pr_c, level="Avançado", why="O spooler roda mesmo sem impressora instalada.", gain=(0, 1)))

    t.append(Task("cleantemp", "🧹", "Limpar arquivos temporários", "limpeza", "Apaga o que Windows e programas deixaram para trás.", ["Percorre quatro pastas de temporários"], clean_temp, None, admin=False, level="Seguro", reversible=False, why="Instaladores e navegadores quase nunca limpam essas pastas.", gain=(0, 0), gain_note="libera espaço em disco"))
    t.append(Task("cleansystem", "🗑", "Limpeza profunda do sistema", "limpeza", "Remove caches grandes que o Windows mantém.", ["Apaga o cache de shaders do DirectX e da placa de vídeo", "Apaga os downloads do Windows Update, só se ele estiver parado", "Limpa o cache de DNS (a Lixeira não é esvaziada)"], clean_system, None, level="Avançado", reversible=False, why="Shaders corrompidos causam travadinha e tela preta.", gain=(0, 0), gain_note="libera espaço e corrige shaders"))

    MOUSE_KEY = r"HKCU\Control Panel\Mouse"
    RAW_OPS = [(MOUSE_KEY, "MouseSpeed", "sz", "0"), (MOUSE_KEY, "MouseThreshold1", "sz", "0"), (MOUSE_KEY, "MouseThreshold2", "sz", "0")]
    a_, c_ = user_ops(RAW_OPS, "Aceleração do ponteiro desativada.")
    t.append(Task("rawinput", "🖱", "Desativar aceleração do mouse", "jogos", "Faz o Windows mover o cursor de forma linear.", ["Desliga a opção 'Aprimorar precisão do ponteiro'"], a_, c_, admin=False, level="Seguro", why="Com aceleração, o mesmo movimento físico desloca o cursor por distâncias diferentes.", gain=(0, 0), gain_note="mira mais previsível", ops=RAW_OPS))

    HID_OPS = [(r"HKLM\SYSTEM\CurrentControlSet\Services\mouclass\Parameters", "MouseDataQueueSize", "dword", 20), (r"HKLM\SYSTEM\CurrentControlSet\Services\kbdclass\Parameters", "KeyboardDataQueueSize", "dword", 20)]
    a_, c_ = reg_ops(HID_OPS, "Fila de dados de mouse e teclado reduzida.")
    t.append(Task("hidqueue", "⌨", "Reduzir a fila de dados de mouse e teclado", "jogos", "Diminui o buffer de eventos de mouse e teclado.", ["Reduz o buffer de 100 para 20 posições"], a_, c_, level="Avançado", reboot=True, why="Fila menor entrega os eventos mais rápido.", gain=(0, 0), gain_note="reduz latência de entrada", ops=HID_OPS))

    def usb_suspend_apply(log):
        sg="2a737441-1930-4402-8d77-b2bebba308a3"; st="48e6b7a6-50f5-4782-a5d4-53bb8f07e226"
        scheme,_=active_scheme(); scheme=scheme or "SCHEME_CURRENT"
        ac,dc=power_setting_value(sg,st,scheme); JOURNAL.record_power_setting(sg,st,ac,dc,scheme)
        failures=0
        for args in (["powercfg","/setacvalueindex",scheme,sg,st,"0"],["powercfg","/setdcvalueindex",scheme,sg,st,"0"],["powercfg","/setactive",scheme]):
            if run(args)[0]!=0: failures+=1
        return (False,"Não foi possível aplicar a suspensão seletiva USB em todas as configurações.") if failures else (True,"Suspensão seletiva de USB desativada.")
    def usb_suspend_check():
        scheme,_=active_scheme(); scheme=scheme or "SCHEME_CURRENT"
        ac,dc=power_setting_value("2a737441-1930-4402-8d77-b2bebba308a3","48e6b7a6-50f5-4782-a5d4-53bb8f07e226",scheme)
        if ac is None or dc is None: return None
        return ac == 0 and dc == 0
    t.append(Task("usbsuspend", "🔌", "Impedir que o USB entre em economia", "jogos", "O Windows pode suspender portas USB ociosas por um instante.", ["Desativa a suspensão seletiva de USB"], usb_suspend_apply, usb_suspend_check, level="Seguro", why="Num mouse isso aparece como microtravada ao retomar o movimento.", gain=(0, 0), gain_note="pode reduzir microtravadas do mouse"))

    ACCESS_OPS = [(r"HKCU\Control Panel\Accessibility\StickyKeys", "Flags", "sz", "506"), (r"HKCU\Control Panel\Accessibility\ToggleKeys", "Flags", "sz", "58"), (r"HKCU\Control Panel\Accessibility\Keyboard Response", "Flags", "sz", "122")]
    a_, c_ = user_ops(ACCESS_OPS, "Atalhos de acessibilidade desativados.")
    t.append(Task("stickykeys", "⌨", "Impedir pop-ups de acessibilidade no jogo", "jogos", "Segurar Shift/WASD pode abrir aviso de Teclas de Aderência na partida.", ["Desativa os atalhos automáticos de acessibilidade"], a_, c_, admin=False, level="Seguro", why="O aviso rouba o foco da janela do jogo.", gain=(0, 0), gain_note="evita perder o foco", ops=ACCESS_OPS))
    t += gpu_tasks({b for _, b in gpu_adapters()})
    if CUSTOM.get("cleanup_folders"):
        t.append(Task("cleancustom", "📁", "Limpar minhas pastas", "limpeza", "Esvazia as pastas que você escolheu na tela Personalizar.",
                      [f"Apaga o CONTEÚDO de: {f['path']}" for f in CUSTOM["cleanup_folders"]], clean_custom, None, admin=False, level="Avançado",
                      reversible=False, why="São pastas escolhidas por você. O que for apagado não volta (não vai para a Lixeira).",
                      gain=(0, 0), gain_note="libera espaço em disco", paths=[f["path"] for f in CUSTOM["cleanup_folders"]]))
    return t

# Só ajustes reversíveis: rede e limpeza profunda (irreversíveis) ficam de fora do perfil de um clique.
CS2_PROFILE = ["power", "fgpriority", "gamemode", "mmcss", "cs2prio", "cs2cfg"]
# Perfis prontos (Otimizações): só ajustes que têm desfazer, para o perfil inteiro poder voltar atrás.
READY_PROFILES = [
    ("jogos", "jogos", "Jogos", "Energia no máximo, prioridade para o jogo, mouse sem aceleração e sem pop-ups no meio da partida.",
     ["power", "unpark", "fgpriority", "gamemode", "mmcss", "rawinput", "usbsuspend", "stickykeys"]),
    ("trabalho", "sistema", "Trabalho", "Menos coisas rodando por trás e prioridade para o programa que está na frente, sem mexer na aparência.",
     ["fgpriority", "privacy", "xbox"]),
    ("pcfraco", "desempenho", "PC fraco", "Tira animações e serviços que pesam em PC com pouca memória ou processador antigo.",
     ["visualfx", "sysmain", "privacy", "xbox", "power", "unpark", "fgpriority"]),
]
CS2_ONLY_TASKS = {"cs2cfg", "cs2prio"}
# Otimizações incluídas no modo guiado. Mudanças mais agressivas continuam manuais.
AUTO_SAFE_IDS = {"visualfx", "gamemode"}

def active_cs2_profile():
    """Perfil CS2 em uso: o montado pelo usuário na tela Personalizar ou o padrão."""
    p = CUSTOM.get("profile_cs2")
    return list(CS2_PROFILE) if p is None else list(p)

# --------------------------------------------------------------------------
# Botão "Otimizar agora" (1 clique)
# --------------------------------------------------------------------------
ONE_CLICK_LABEL = "Acelerar meu PC"
ONE_CLICK_BUTTON_TEXT = "Acelerar meu PC"
ONE_CLICK_PROMISES = ("Você vê a lista antes", "Ajustes têm como desfazer", "Só apaga temporários: não voltam")
# Regra de ouro: só entra aqui o que é SEGURO, REVERSÍVEL e NÃO muda o jeito de usar o PC. Ficam de fora de propósito:
# mouse e acessibilidade (mudam o comportamento), CS2/jogo específico, rede, limpeza profunda (apagar cache de shaders
# causa travadas nos jogos), serviços, e tudo que é "Avançado", "Risco" ou exige reiniciar.
ONE_CLICK_ALWAYS = ("gamemode", "visualfx", "mmcss", "fgpriority", "usbsuspend")
# Aumentam o consumo de energia e o calor: o botão só os aplica em PC de mesa (has_battery() is False).
# Em notebook ficam de fora; o usuário ainda pode aplicá-los na tela de otimizações.
ONE_CLICK_DESKTOP_ONLY = ("power", "unpark")
# Irreversível, mas só mexe em pastas temporárias (e o botão avisa antes).
ONE_CLICK_CLEANUP = ("cleantemp",)
ONE_CLICK_IDS = ONE_CLICK_ALWAYS + ONE_CLICK_DESKTOP_ONLY + ONE_CLICK_CLEANUP


class _SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte), ("BatteryLifePercent", ctypes.c_ubyte),
                ("SystemStatusFlag", ctypes.c_ubyte), ("BatteryLifeTime", ctypes.c_uint32), ("BatteryFullLifeTime", ctypes.c_uint32)]

def has_battery():
    """True = tem bateria (notebook/tablet), False = PC de mesa, None = não deu para saber."""
    if not IS_WIN: return None
    try:
        st = _SYSTEM_POWER_STATUS()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st)): return None
        if st.BatteryFlag == 255: return None          # desconhecido
        return not bool(st.BatteryFlag & 128)           # 128 = "sem bateria do sistema"
    except Exception: return None

def one_click_plan(tasks, battery):
    """Decide o que o botão "Otimizar agora" aplica. Retorna (selecionados, ignorados[(tarefa, motivo)]).

    - Só entram ajustes da lista fixa acima. Um ajuste oculto em Personalizar simplesmente não está em `tasks`.
    - Cinto e suspensório: mesmo estando na lista, só entra se for "Seguro" (e reversível, exceto a limpeza).
    - Ajuste já aplicado não é refeito. Estado desconhecido (None) é tentado: aplicar de novo é inofensivo.
    - `battery`: só PC de mesa (False) recebe os ajustes que gastam mais energia."""
    by_id = {t.id: t for t in tasks}
    selected, skipped = [], []
    for tid in ONE_CLICK_IDS:
        t = by_id.get(tid)
        if t is None: continue
        if t.level != "Seguro" or (tid not in ONE_CLICK_CLEANUP and not t.reversible):
            skipped.append((t, "fora da lista de ajustes seguros e reversíveis")); continue
        if t.check is not None and t.state is True: continue
        if tid in ONE_CLICK_DESKTOP_ONLY and battery is not False:
            skipped.append((t, "gastaria mais bateria (notebook)" if battery else "não deu para saber se é notebook; por precaução ficou de fora")); continue
        selected.append(t)
    return selected, skipped


ONE_CLICK_SHORT = {
    "gamemode": "Modo de jogo", "visualfx": "Efeitos visuais", "mmcss": "Prioridade para jogos",
    "fgpriority": "Janela em foco", "usbsuspend": "USB sem economia",
    "power": "Energia máxima", "unpark": "Núcleos da CPU", "cleantemp": "Arquivos temporários",
}

def task_safety(t, battery=None):
    """Cor do ajuste: "g" melhora e é seguro; "y" pense antes; "r" atenção (de risco, ou avançado que não dá para desfazer)."""
    if t.level == "Risco" or (t.level != "Seguro" and not t.reversible): return "r"
    return "y" if t.level != "Seguro" or (t.id in ONE_CLICK_DESKTOP_ONLY and battery is not False) else "g"

def speed_score(tasks, free_gb, startup_count):
    """Nota 0–100 de quanto o PC está otimizado. Não é promessa de FPS.
    70 pts: ajustes "Seguro" verificáveis já aplicados · 15: espaço livre em C: · 15: programas na inicialização.
    Valor desconhecido (None) vale meio-termo, para a nota não despencar por falta de leitura."""
    safe = [t for t in tasks if t.level == "Seguro" and t.check is not None and t.state is not None]
    tuned = 70 * sum(1 for t in safe if t.state) / len(safe) if safe else 35
    if not isinstance(free_gb, (int, float)): disk = 8
    else: disk = 15 if free_gb >= 40 else 10 if free_gb >= 20 else 5 if free_gb >= 10 else 0
    if not isinstance(startup_count, int): boot = 8
    else: boot = 15 if startup_count <= 5 else 10 if startup_count <= 8 else 5 if startup_count <= 12 else 0
    return max(0, min(100, round(tuned + disk + boot)))

def free_disk_gb(path=None):
    """Espaço livre direto do sistema (sem PowerShell, que às vezes falha e deixava "—")."""
    try: return round(shutil.disk_usage(path or (os.environ.get("SystemDrive", "C:") + "\\" if IS_WIN else "/")).free / 1024**3, 1)
    except Exception: return None

def reviewable_tasks(tasks, has_cs2):
    """Sugere apenas ajustes seguros, reversíveis, verificáveis e ainda pendentes."""
    return [
        task for task in tasks
        if task.check is not None
        and task.state is False
        and task.level == "Seguro"
        and task.reversible
        and not (task.id in CS2_ONLY_TASKS and not has_cs2)
    ]

def collect_system_metrics():
    """Métricas leves usadas somente para comparação antes/depois."""
    if SIM:
        return {"cpu":None,"ram":None,"processes":0,"free_gb":0.0,"uptime_h":0.0}
    script=r"""
$os=Get-CimInstance Win32_OperatingSystem
$cpu=Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average
$disk=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'" | Select-Object -First 1
$ramPct=if($os.TotalVisibleMemorySize){[math]::Round(100*(1-($os.FreePhysicalMemory/$os.TotalVisibleMemorySize)),1)}else{$null}
$up=if($os.LastBootUpTime){((Get-Date)-$os.LastBootUpTime).TotalHours}else{0}
[pscustomobject]@{
 cpu=if($cpu.Average -ne $null){[math]::Round($cpu.Average,1)}else{$null}
 ram=$ramPct
 processes=@(Get-Process).Count
 free_gb=if($disk.FreeSpace -ne $null){[math]::Round($disk.FreeSpace/1GB,1)}else{0}
 uptime_h=[math]::Round($up,1)
}|ConvertTo-Json -Compress
"""
    code,out=ps(script,timeout=45)
    if code!=0 or not out: return {}
    try:
        d=json.loads(out.strip().splitlines()[-1]); return d if isinstance(d,dict) else {}
    except Exception: return {}

# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
