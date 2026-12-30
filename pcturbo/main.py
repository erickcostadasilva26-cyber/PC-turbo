# -*- coding: utf-8 -*-
"""Início do programa: avisos de erro, instância única e main()."""
from .core import *  # noqa: F401,F403
from .system import *  # noqa: F401,F403
from .tasks import *  # noqa: F401,F403
from .diagnostics import *  # noqa: F401,F403
from .inventory import *  # noqa: F401,F403
from .theme import *  # noqa: F401,F403
from .widgets import *  # noqa: F401,F403
from .tools import *  # noqa: F401,F403
from .maintenance import *  # noqa: F401,F403
from .report import *  # noqa: F401,F403
from .updates import *  # noqa: F401,F403
from .app import *  # noqa: F401,F403
from .selftest import *  # noqa: F401,F403

_LAST_CRASH_DIALOG = 0.0
def log_exception(where, exc_type, exc, tb):
    """Grava a exceção completa no log (não depende de console, que não existe no .exe final)."""
    try: write_log(f"ERRO INESPERADO em {where}:\n" + "".join(traceback.format_exception(exc_type, exc, tb)).rstrip())
    except Exception: pass

def install_crash_handlers(root):
    """Exceções em callbacks do Tk e em threads vão para o log; o usuário vê um único aviso (no máx. 1 a cada 2 min)."""
    def notify():
        global _LAST_CRASH_DIALOG
        if time.time() - _LAST_CRASH_DIALOG < 120: return
        _LAST_CRASH_DIALOG = time.time()
        try:
            messagebox.showwarning(APP, "Ocorreu um erro inesperado, mas o programa continua funcionando.\n\n"
                                   f"Os detalhes foram salvos em:\n{LOG_FILE}\n\n"
                                   "Se o problema se repetir, envie esse arquivo ao suporte." + (f"\n\nContato: {CUSTOM['support']}" if CUSTOM.get("support") else ""), parent=root)
        except Exception: pass
    def tk_hook(exc_type, exc, tb): log_exception("interface", exc_type, exc, tb); notify()
    def thread_hook(args):
        log_exception(f"thread {getattr(args.thread, 'name', '?')}", args.exc_type, args.exc_value, args.exc_traceback)
        try: root.after(0, notify)
        except Exception: pass
    root.report_callback_exception = tk_hook
    threading.excepthook = thread_hook
    sys.excepthook = lambda t, e, tb: (log_exception("principal", t, e, tb), notify())

def main():
    if "--self-test" in sys.argv: raise SystemExit(self_test())
    hold_running_exe()
    ensure_dirs()
    if "--uninstall" in sys.argv: return uninstall_flow()   # chamado por Configurações > Aplicativos (pede administrador lá dentro)
    if "--auto-clean" in sys.argv: return auto_clean_run()   # tarefa agendada: limpa sem abrir janela e sem pedir administrador
    write_log(f"abrindo {VERSION} · admin={is_admin()} · {sys.executable}")
    if REDIRECT_SID: write_log("aberto com a senha de outro administrador: ajustes de usuário vão para a conta de origem")
    if IS_WIN:
        # O PC Turbo trabalha com registro, serviços, energia e restauração.
        # Por isso a janela já começa elevada, em vez de interromper o usuário
        # no meio da otimização para pedir UAC.
        if not is_admin():
            ok = relaunch_as_admin(); write_log(f"pedindo administrador (UAC): {'ok' if ok else 'recusado ou falhou'}")
            if ok: return
            try: ctypes.windll.user32.MessageBoxW(None, "O PC Turbo precisa ser iniciado como administrador para funcionar corretamente.", APP, 0x30)
            except Exception: pass
            return
        close_extract_dir()
        protect_journal()   # antes de qualquer uso do histórico de desfazer
        try: ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try: ctypes.windll.user32.SetProcessDPIAware()
            except Exception: pass
    if reopen_after_update(sys.argv):
        # Versões até a 6.1.1 reabrem a nova herdando a pasta temporária delas, que é apagada enquanto esta abre.
        write_log("aberto pela versão anterior; abrindo de novo do zero")
        if relaunch(sys.executable, "--after-update --fresh"):
            if not running_installed(): time.sleep(3)   # segura a tranca até a outra cópia abrir a dela
            return
    if not acquire_single_instance(wait=15 if "--after-update" in sys.argv else 0):
        try: ctypes.windll.user32.MessageBoxW(None, f"O {APP} já está aberto.", APP, 0x40)
        except Exception: pass
        return
    root = tk.Tk()
    install_crash_handlers(root)
    if IS_WIN:
        ico = resource_path("pc_turbo.ico")
        if os.path.exists(ico):
            try: root.iconbitmap(default=ico)
            except Exception: pass
    App(root)
    root.mainloop()

def auto_clean_run():
    """Limpeza semanal pela tarefa agendada: só os temporários (o mesmo de "Limpar arquivos temporários"). O resultado aparece ao abrir o app."""
    items, freed = clean_temp_count(write_log)
    save_settings(last_auto_clean={"at": datetime.now().isoformat(timespec="seconds"), "items": items, "bytes": freed, "seen": False})
    write_log(f"limpeza semanal: {items} itens, {human(freed)}")

def uninstall_flow():
    """Desinstalar pelo Windows: confirma, pergunta sobre os dados e tira atalhos, registro e a pasta do programa."""
    if IS_WIN and not is_admin():   # a pasta fica em Arquivos de Programas: sem administrador não dá para apagar
        relaunch_as_admin(); return
    root = tk.Tk(); root.withdraw()
    if not messagebox.askyesno(APP, f"Desinstalar o {APP}?\n\nOs ajustes do Windows continuam como estão. "
                               "Para voltar ao que era, cancele e use Restauração > Desfazer tudo antes.", parent=root):
        root.destroy(); return
    remove_data = messagebox.askyesno(APP, "Apagar também o histórico, os registros e as preferências do PC Turbo?\n\n"
                                      "Sem eles, não dá mais para desfazer os ajustes pelo PC Turbo.", default="no", parent=root)
    # A mensagem vem antes: a pasta só pode ser apagada depois que esta janela fechar.
    messagebox.showinfo(APP, f"O {APP} vai ser removido quando você fechar esta mensagem.", parent=root)
    root.destroy(); uninstall_app(remove_data, write_log)

def run_app():
    """Chamado pelo PC_Turbo_v6.py."""
    try: main()
    except SystemExit: raise
    except BaseException:
        # Antes da janela existir não há outro lugar para o erro aparecer (o console é fechado no início).
        write_log("ERRO AO ABRIR:\n" + traceback.format_exc())
        try: ctypes.windll.user32.MessageBoxW(None, f"O {APP} não conseguiu abrir.\n\nDetalhes em:\n{LOG_FILE}", APP, 0x10)
        except Exception: pass


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
