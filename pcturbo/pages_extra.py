# -*- coding: utf-8 -*-
"""Telas Diagnóstico e Programas, as seções novas da Limpeza e o PC Turbo neste PC (instalar e atualizar).
É uma classe-mãe da App: os métodos usam self.btn, self.surface, self.show etc. da janela."""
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

KIND_COLORS = {"ok": (C["ok"], "#123528"), "warn": (C["warn"], "#402A16"), "err": (C["risk"], "#4A1A22"), "info": (C["dim"], C["raised"])}

def open_in_explorer(path, select=False):
    """Abre pelo Explorer: o navegador ou programa que abre o arquivo não herda o administrador do PC Turbo."""
    if not IS_WIN or not path: return
    try:
        # Entre aspas à mão: o Explorer corta o caminho na vírgula, e em lista o Python só põe aspas quando há espaço.
        subprocess.Popen(f'"{tool_path("explorer")}" {"/select," if select else ""}"{os.path.normpath(path)}"')
    except OSError: pass


def changelog_since(text, last, current):
    """Seções do CHANGELOG mais novas que `last` e até `current`, da mais nova para a mais velha: [(versão, linhas)]."""
    out, cur = [], None
    for line in str(text or "").splitlines():
        m = re.match(r"##\s+(\d+(?:\.\d+)+)", line)
        if m:
            v = m.group(1)
            cur = [] if version_tuple(last) < version_tuple(v) <= version_tuple(current) else None
            if cur is not None: out.append((v, cur))
        elif cur is not None and line.strip(): cur.append(line.rstrip())
    return out


def health_alerts(disks, space, defender):
    """Avisos da abertura: [(tela do menu, texto curto)]. space: [(letra, livre, total) em bytes].
    Só acusa o que é certo: leitura que falhou não vira aviso."""
    out = []
    for d in disks or ():
        kind, label, _ = disk_verdict(d)
        if kind in ("warn", "err"): out.append(("sistema", f"disco {d['name']}: {label.lower()}"))
    for root, free, total in space or ():
        if total and free / total < 0.10: out.append(("limpeza", f"pouco espaço em {root.rstrip(chr(92))} ({free / total:.0%} livre)"))
    if defender and defender.get("ok"):
        kind, label, _ = defender_verdict(defender)
        if kind in ("warn", "err"): out.append(("diagnostico", label[:1].lower() + label[1:]))
    return out

def read_space():
    out = []
    for root in fixed_drives():
        try: u = shutil.disk_usage(root); out.append((root, u.free, u.total))
        except OSError: pass
    return out


class MaintenancePages:
    # ------------------------------------------------------------ apoio
    def _flag(self, name): return getattr(self, "_xflags", {}).get(name, False)

    def _rerender(self, page):
        """Redesenha a tela sem perder o ponto da rolagem (resultado que chega de uma thread)."""
        if self.current_page != page: return
        # Sem voltar ao topo e sem o fade de entrada: antes a tela piscava e subia ao clicar em Verificar.
        c = self.page.canvas; top = c.canvasy(0)
        self._quiet_render = True
        self.freeze_page(True)   # a posição é acertada antes de soltar a pintura
        try:
            self.show(page)
            c.update_idletasks(); bb = c.bbox("all")
            if bb and bb[3] > 0:
                # Se a tela encolheu (seção lendo some com a lista), um espaço no fim segura a posição;
                # sem isso o Tk sobe a rolagem até o novo fim da página.
                short = int(top + c.winfo_height() - bb[3])
                if short > 0:
                    tk.Frame(self.page.body, bg=C["bg"], height=short).pack(fill="x")
                    c.update_idletasks(); bb = c.bbox("all")
                c.configure(scrollregion=bb); c.yview_moveto(top / bb[3])
        finally:
            self._quiet_render = False; self.freeze_page(False)

    def _run_bg(self, flag, page, work, on_done=None):
        """Roda work() fora da janela; marca a seção como ocupada e redesenha quando termina."""
        flags = self.__dict__.setdefault("_xflags", {})
        if flags.get(flag): return
        flags[flag] = True; self._rerender(page)
        def thread():
            try: res, err = work(), None
            except Exception as ex:
                res, err = None, ex; self.console(f"erro em {flag}: {ex}")
            def finish():
                flags[flag] = False
                try:
                    if on_done: on_done(res, err)
                finally: self._rerender(page)
            self.ui(finish)
        threading.Thread(target=thread, daemon=True).start()

    def _reread(self, flag, read):
        """Depois de mudar algo, lê de novo. Se uma leitura começou antes da mudança, espera ela sair: o resultado dela já é velho."""
        if self._flag(flag): self.root.after(400, lambda: self._reread(flag, read))
        else: read()

    def _section(self, parent, icon, fill, color, title, desc, pady=(0, 8)):
        """Cartão padrão das seções novas: ícone, título, descrição que quebra com a largura e uma linha de botões."""
        box = self.surface(parent=parent, pad=20, pady=pady, hover=C["ember"])
        head = tk.Frame(box, bg=C["surface"]); head.pack(fill="x")
        self.icon_chip(head, icon, fill, color).pack(side="left", padx=(0, 12), anchor="n")
        ht = tk.Frame(head, bg=C["surface"]); ht.pack(side="left", fill="x", expand=True)
        t = tk.Label(ht, text=title, bg=C["surface"], fg=C["text"], font=(self.font, 13, "bold"), justify="left"); t.pack(anchor="w"); self.fluid_wrap(t, ht, margin=4)
        d = tk.Label(ht, text=desc, bg=C["surface"], fg=C["dim"], font=(self.font, 9), wraplength=620, justify="left")
        d.pack(anchor="w", pady=(3, 0)); self.fluid_wrap(d, ht, margin=10)
        actions = tk.Frame(box, bg=C["surface"]); actions.pack(anchor="w", padx=(self._indent(box), 0), pady=(12, 0)); self.flow_row(actions, box)
        return box, actions

    def _note(self, box, text, color=None, bold=False, pady=(12, 0)):
        lbl = tk.Label(box, text=text, bg=C["surface"], fg=color or C["faint"], font=(self.font, 9, "bold" if bold else "normal"), justify="left")
        lbl.pack(anchor="w", pady=pady, padx=(self._indent(box), 0)); self.fluid_wrap(lbl, box, margin=self._indent(box) + 30)
        return lbl

    def _skeleton(self, box, rows=2):
        """Enquanto lê: linhas cinza no formato do resultado, com um brilho que vai e volta (no lugar de só "Lendo…")."""
        base, hi = _lerp_color(C["raised"], C["border"], 0.9), _lerp_color(C["border"], C["dim"], 0.35)
        cvs = []
        for i in range(rows):
            cv = tk.Canvas(box, height=44, bg=C["surface"], highlightthickness=0); cv.pack(fill="x", pady=(8, 0), padx=(self._indent(box), 0)); cvs.append(cv)
            def draw(_e=None, cv=cv, i=i):
                w = max(200, cv.winfo_width()); cv.delete("all")
                cv.create_polygon(_round_pts(0, 0, w, 44, 8), smooth=True, fill=C["raised"], outline="")
                for x0, y0, x1, y1, r in ((14, 11, 14 + min(260, w * 0.4) - i * 40, 19, 4), (14, 26, 14 + min(180, w * 0.28) - i * 30, 32, 3), (w - 82, 12, w - 14, 32, 10)):
                    cv.create_polygon(_round_pts(x0, y0, x1, y1, r), smooth=True, fill=base, outline="", tags="bar")
            cv.bind("<Configure>", draw)
        def pulse(t=0):
            if not cvs[0].winfo_exists(): return
            k = (1 - math.cos(t)) / 2
            for cv in cvs:
                try: cv.itemconfig("bar", fill=_lerp_color(base, hi, k))
                except tk.TclError: return
            cvs[0].after(50, lambda: pulse(t + 0.18))
        pulse()

    def _row(self, box, title, lines=(), pill=None, kind="info", button=None):
        """Linha de resultado: título, linhas pequenas, etiqueta à direita e um botão opcional."""
        fg, fill = KIND_COLORS.get(kind, KIND_COLORS["info"])
        row = tk.Frame(box, bg=C["raised"]); row.pack(fill="x", pady=(8, 0), padx=(self._indent(box), 0))
        info = tk.Frame(row, bg=C["raised"])
        title = tk.Label(info, text=title, bg=C["raised"], fg=C["text"], font=(self.font, 10, "bold"), anchor="w", justify="left"); title.pack(anchor="w")
        self.fluid_wrap(title, info, margin=10, minimum=100)
        for text, color in lines:
            l = tk.Label(info, text=text, bg=C["raised"], fg=color or C["faint"], font=(self.font, 9), justify="left", anchor="w")
            l.pack(anchor="w", pady=(2, 0)); self.fluid_wrap(l, info, margin=10, minimum=100)
        if button and pill and self._indent(box) == 0: self.btn(info, button[0], button[1], button[2]).pack(anchor="w", pady=(8, 2)); button = None   # cartão estreito: o botão desce
        if button: self.btn(row, button[0], button[1], button[2]).pack(side="right", padx=12)
        if pill: pill_tag(row, pill, fg, bg=C["raised"], fill=fill, font=(self.font, 9, "bold"), mark=("check" if kind == "ok" else "dot" if kind in ("err", "warn") else None)).pack(side="right", padx=(0, 12) if button else 14)
        info.pack(side="left", fill="x", expand=True, padx=14, pady=9)   # por último: a etiqueta e o botão reservam o lugar deles antes do texto
        return row

    # ------------------------------------------------------------ ícone de programa
    AVATAR_COLORS = (("#1B3350", "#4EA8FF"), ("#123528", "#35C77F"), ("#2E1F42", "#B98CFF"), ("#402A16", "#FFC246"), ("#4A1A22", "#FB7185"))

    def _program_icon(self, parent, it, size=24):
        """Ícone do programa (extraído do .exe) ou, enquanto não há, a inicial num quadrado colorido."""
        return self._icon_canvas(parent, getattr(self, "_prog_icons", {}).get(it.get("id")), it.get("name"), size)

    def _exe_icon(self, parent, exe, name, size=32, page=None):
        """Ícone de um .exe. Na primeira vez mostra a inicial e extrai o ícone numa thread (fica em cache)."""
        cache = self.__dict__.setdefault("_exe_icons", {})
        key = os.path.normcase(os.path.abspath(exe)) if exe else ""
        if key and key not in cache and IS_WIN:
            cache[key] = None   # já pedido
            def work():
                png = icon_png_for_file(exe if os.path.isfile(exe) else "")
                def done():
                    cache[key] = png
                    if png and page: self._rerender(page)
                self.ui(done)
            threading.Thread(target=work, daemon=True).start()
        return self._icon_canvas(parent, cache.get(key), name, size)

    def _icon_canvas(self, parent, path, name, size):
        bg = _bg_of(parent)
        cv = tk.Canvas(parent, width=size, height=size, bg=bg, highlightthickness=0)
        if path:
            try:
                img = fit_icon(tk.PhotoImage(file=path), size)
                cv.create_image(size / 2, size / 2, image=img); cv._img = img   # guarda a referência, senão a imagem some
                return cv
            except tk.TclError: pass
        name = str(name or "?").strip()
        fill, fg = self.AVATAR_COLORS[int(hashlib.md5(name.lower().encode()).hexdigest(), 16) % len(self.AVATAR_COLORS)]
        cv.create_polygon(_round_pts(0, 0, size, size, max(7, size // 4)), smooth=True, fill=fill, outline="")
        cv.create_text(size / 2, size / 2 + 1, text=(name[:1] or "?").upper(), fill=fg, font=(self.font, max(10, size // 3), "bold"))
        return cv

    def _load_program_icons(self, items, page="programas", tag=None):
        """Busca os ícones numa thread (o primeiro carregamento leva alguns segundos; depois fica no cache)."""
        tried = self.__dict__.setdefault("_prog_icons_tried", set())
        if not IS_WIN or getattr(self, "_prog_icons_loading", False) or (tag and tag in tried): return
        if tag: tried.add(tag)   # não pede de novo a cada redesenho (programa sem ícone continua sem)
        self._prog_icons_loading = True
        def work():
            try: icons = resolve_program_icons(items)
            except Exception as ex: self.console(f"ícones dos programas: {ex}"); icons = {}
            def done():
                self._prog_icons_loading = False
                self._prog_icons = {**getattr(self, "_prog_icons", {}), **icons}
                if icons: self._rerender(page)
            self.ui(done)
        threading.Thread(target=work, daemon=True).start()

    def _need_admin(self):
        if is_admin() or SIM: return False
        self.elevate(); return True

    # ================================================================ Diagnóstico
    def page_diagnostico(self):
        self.header("Diagnóstico", "Procura problemas no Windows e conserta o que parou de funcionar.")
        dev, d, pr, wu = (getattr(self, k, None) for k in ("devices_result", "defender_result", "print_result", "wu_result"))
        reading = any(r is None or self._flag(f) for r, f in ((dev, "devices"), (d, "defender"), (pr, "print")))
        bad, good = [], []   # bad: (nome, texto, botão ou None)
        dv_busy = self._flag("defender_scan") or self._flag("defender_sig")
        renew = ("Atualizando…" if self._flag("defender_sig") else "Atualizar definições", self.defender_signatures, dv_busy)
        if d:
            kind, title, note = defender_verdict(d)
            if kind == "ok": good.append((title, note, [self._done_label("✓ Protegido"), self._act("Atualizando…" if self._flag("defender_sig") else "Atualizar", "ghost", *renew[1:])]))
            else:
                tried = getattr(self, "defender_sig_result", None)
                if tried in ("igual", "falhou") and d.get("realtime"):
                    note = (f"O Windows aceitou o pedido, mas as definições continuam com {d.get('sig_age')} dias." if tried == "igual" else f"O Windows não conseguiu baixar, e as definições continuam com {d.get('sig_age')} dias.")
                    note += " Em PC de empresa, quem libera é o TI. Em casa, confira a internet e o Windows Update."
                bad.append((title, note, (renew[0], "go", *renew[1:]) if d.get("realtime") else None))
        if dev and dev["ok"]:
            for x in dev["items"]:
                if x["kind"] == "disabled": good.append((x["name"], "Alguém desativou este dispositivo. Se foi você, está certo.", [self._done_label("Desativado", C["dim"])]))
                elif self._is_ignored(x): good.append((x["name"], "Você pediu para ignorar. Não conta como problema.", [self._done_label("Ignorado", C["dim"]), self._act("Mostrar de novo", "ghost", lambda x=x: self.ignore_device(x, False))]))
                else:
                    main = {"driver": ("Procurar driver", "danger", lambda: self.show("drivers"), False), "usb": ("Resolver", "danger", lambda x=x: self.fix_usb(x), False)}.get(x["kind"])
                    many = f" São {len(x['ids'])} iguais." if len(x["ids"]) > 1 else ""
                    bad.append((x["name"], f"{x['why']} {x['tip']}{many} (código {x['code']})", main, [self._act("Ignorar", "ghost", lambda x=x: self.ignore_device(x))] if main else []))
            if not dev["items"]: good.append(("Dispositivos", "Nenhuma peça com erro.", [self._done_label("✓ Certo")]))
        elif dev: good.append(("Dispositivos", "O Windows não respondeu. Use Verificar de novo.", [self._done_label("Sem leitura", C["dim"])]))
        off = bool(pr and pr.get("start") == "Disabled"); fixing = self._flag("printfix")
        if off: good.append(("Impressoras", "A fila de impressão está desligada. Para voltar a imprimir, desfaça \"Desligar a fila de impressão\" em Restauração.", [self._done_label("Desligada", C["dim"])]))
        elif pr and not pr["ok"]: good.append(("Impressoras", "Não deu para ler a fila de impressão.", [self._done_label("Sem leitura", C["dim"])]))
        elif pr:
            for x in pr["printers"]:
                if x["stuck"]: bad.append((x["name"], f"Impressão travada, com {_count(x['jobs'], 'documento', 'documentos')} na fila.", ("Destravando…" if fixing else "Destravar", "danger", self.fix_print, fixing)))
            free = sum(not x["stuck"] for x in pr["printers"])
            if free: good.append(("Impressoras", f"{_count(free, 'impressora', 'impressoras')} sem nada travado.", [self._done_label("✓ Livre")]))
        if wu and wu.get("ok") and not wu["items"]:
            good.append(("Atualizações do Windows", "Falta só reiniciar o PC para terminar.", [self._done_label("Reinicie", C["warn"])]) if getattr(self, "_wu_done", None)
                        else ("Atualizações do Windows", "O Windows está em dia.", [self._done_label("✓ Em dia")]))
        again = ("Verificar de novo", "info", lambda: (self.check_devices(), self.check_defender(), self.check_print()))
        if bad: self._band("r", f"{_count(len(bad), 'problema encontrado', 'problemas encontrados')}", "; ".join(b[0] for b in bad), bad[0][2][:3] if len(bad) == 1 and bad[0][2] else again)
        elif reading: self._band("b", "Verificando seu PC…", "Leva alguns segundos. Nada é alterado.")
        else: self._band("g", "Nenhum problema encontrado", "Dispositivos, proteção contra vírus e impressão conferidos agora.", again)
        self._lanes([(1, [("r", "Precisa de você", "Comece por aqui.", [(n, t, (more[0] if more else []) + ([self._act(*b)] if b else [])) for n, t, b, *more in bad]),
                          ("g", "Está tudo bem", "Nada para fazer.", good), ("b", "Procurar e guardar", "Não muda nada no PC.", self._look_rows(wu))]),
                     (1, [("y", "Consertos", "Use quando algo parar. Cada um explica o que vai fazer e pergunta antes.", self._fix_rows(off))])])
        if self._flag("wu") or self._flag("wu_install") or getattr(self, "wu_install_result", None) or (wu and wu.get("items")): self.section_grid([(self._build_wu_section, True)])
        tk.Frame(self.page.body, bg=C["bg"], height=24).pack()
        # leituras rápidas e que não mudam nada já começam ao abrir a tela, logo depois da animação de entrada (0,3 s)
        if dev is None and not self._flag("devices"): self.root.after(360, self.check_devices)
        if d is None and not self._flag("defender"): self.root.after(380, self.check_defender)
        if pr is None and not self._flag("print"): self.root.after(400, self.check_print)

    def _look_rows(self, wu):
        """Linhas do Diagnóstico que só leem ou juntam informação."""
        busy = self._flag("wu") or self._flag("wu_install"); scan = self._flag("defender_scan"); last = getattr(self, "defender_scan_result", None); rep = self._flag("report") or self._flag("support")
        n = len(wu["items"]) if wu and wu.get("ok") else 0
        wu_text = f"{_count(n, 'encontrada', 'encontradas')}: escolha na lista abaixo." if n else "O Windows Update não respondeu. Confira a internet." if wu and not wu.get("ok") else "Correções de segurança e melhorias do próprio Windows."
        rows = [("Atualizações do Windows", wu_text, [self._act("Procurando…" if self._flag("wu") else "Procurar", "info", self.check_wu, busy)]),
                ("Procurar vírus", "De 5 a 30 minutos, com o Microsoft Defender. Dá para usar o PC." if scan or not last else last[0], [self._act("Verificando…" if scan else "Verificação rápida", "info", self.defender_scan, scan or self._flag("defender_sig"))]),
                ("Relatório do PC", "O estado do PC num arquivo, em Documentos\\PC Turbo. Antes de mandar, confira se não há nada pessoal.", [self._act("Gerando…" if self._flag("report") else "Gerar", "info", self.make_report, rep)]),
                ("Pacote de suporte", "O relatório mais os registros do PC Turbo, para quem vai ajudar você.", [self._act("Montando…" if self._flag("support") else "Montar", "info", self.make_support_pack, rep)]),
                ("Gerenciador de Dispositivos", "A lista de peças do próprio Windows.", [self._act("Abrir", "info", lambda: subprocess.Popen([tool_path("mmc"), os.path.join(SYSTEM_DIR, "devmgmt.msc")]) if IS_WIN else None)])]
        report = SETTINGS.get("last_report")
        if report and os.path.isfile(report): rows[2][2].insert(0, self._act("Abrir último", "ghost", lambda: open_in_explorer(report)))
        return rows

    def _fix_rows(self, print_off):
        """Consertos do Diagnóstico. O resultado do último fica embaixo da descrição."""
        rows = []
        for key, f in QUICK_FIXES.items():
            busy = self._flag("fix_" + key); last = getattr(self, "quick_fix_results", {}).get(key)
            rows.append((f["title"], f["desc"] + (f"\nÚltimo resultado: {last[0]}" if last else ""), [self._act("Consertando…" if busy else "Consertar", "caution", lambda key=key: self.quick_fix(key), busy)]))
        busy = self._flag("printfix"); last = getattr(self, "printfix_result", None)
        rows.append(("Impressão travada", "Apaga os documentos presos na fila e liga a impressão de novo. Eles precisam ser mandados outra vez." + (f"\nÚltimo resultado: {last[0]}" if last else ""),
                     [self._act("Destravando…" if busy else "Destravar", "caution", self.fix_print, busy or print_off)]))
        last = SETTINGS.get("last_repair") if isinstance(SETTINGS.get("last_repair"), dict) else None
        rows.append(("Reparar o Windows", "Procura arquivos do sistema corrompidos e troca por cópias boas. Leva de 15 a 60 minutos." + (f"\nÚltimo resultado: {last.get('title', '')}" if last else ""),
                     [self._act("Reparar", "caution", self.run_windows_repair)]))
        return rows

    def check_devices(self):
        self._run_bg("devices", "diagnostico", read_problem_devices, lambda r, e: setattr(self, "devices_result", r or {"ok": False, "items": []}))

    def _is_ignored(self, x):
        """Ignorado só quando todos os iguais foram ignorados: um aparelho novo com o mesmo erro volta a avisar."""
        return set(x["keys"]) <= set(SETTINGS.get("ignored_devices") or [])

    def ignore_device(self, x, on=True):
        now = [k for k in (SETTINGS.get("ignored_devices") or []) if k not in x["keys"]]
        save_settings(ignored_devices=(now + x["keys"] if on else now)[-200:])
        self.toast("Aviso ignorado. Para voltar atrás, use Mostrar de novo em \"Está tudo bem\"." if on else "O aviso voltou.", "info"); self._rerender(self.current_page)

    def _card_open(self, *names):
        """O cartão preso que está aberto (relato ou USB), ou None. Avisos e busca esperam ele fechar."""
        for n in names or ("_report_card", "_usb_card"):
            card = getattr(self, n, None)
            if card is not None and card.winfo_exists(): return card
        return None

    USB_STEPS = (("Reiniciar a conexão", "O PC Turbo desliga e liga só este aparelho no Windows."),
                 ("Tirar o hub ou a extensão", "Se você usa, desligue do PC e clique em Verificar de novo. O aviso sumiu? O problema é o hub ou algo ligado nele."),
                 ("Achar o aparelho", "Desligue os aparelhos USB, um por vez, verificando de novo a cada um. Quando o aviso sumir, é o último que você tirou."),
                 ("Trocar a porta e o cabo", "Ligue esse aparelho direto no PC, em outra porta. Se falhar em outro PC também, o defeito é nele."),
                 ("Procurar driver", "É raro, mas o driver USB da placa-mãe pode ser a causa. O botão abaixo pergunta ao Windows Update."))

    def fix_usb(self, x):
        """Aparelho USB que não respondeu: tenta reiniciar a conexão e, se não bastar, mostra o que testar. Não há driver que resolva."""
        if self._card_open("_usb_card") or self._need_admin(): return
        bg, host = C["surface"], self.page.master; st = {"x": x, "phase": "fix"}
        card = Card(host, bg=bg, border=C["blue"], radius=18, pad=24, outer_bg=C["bg"]); self._usb_card = card; box = card.content
        head = tk.Label(box, text=x["name"], bg=bg, fg=C["text"], font=(self.font, 15, "bold"), justify="left"); head.pack(anchor="w"); self.fluid_wrap(head, box, margin=4)
        foot = tk.Frame(box, bg=bg); foot.pack(side="bottom", fill="x", pady=(14, 0))
        note = tk.Label(box, text="", bg=bg, fg=C["warn"], font=(self.font, 9), justify="left"); note.pack(side="bottom", anchor="w", pady=(8, 0))
        scroll = Scrollable(box, bg, slim=True); scroll.pack(fill="both", expand=True, pady=(4, 0)); body = scroll.body; wrapped = []
        def close(_e=None):
            card.destroy(); return "break"
        def ignore(): close(); self.ignore_device(st["x"])
        def drivers(): close(); self.show("drivers")
        def label(parent, text, color, size=10, bold=False, **pk):
            l = tk.Label(parent, text=text, bg=bg, fg=color, font=(self.font, size, "bold") if bold else (self.font, size), justify="left"); l.pack(anchor="w", **pk); wrapped.append(l); return l
        def draw():
            if not card.winfo_exists(): return
            for w in body.winfo_children() + foot.winfo_children(): w.destroy()
            wrapped.clear(); busy, buttons = st["phase"] in ("fix", "check"), []
            if st["phase"] == "gone":
                label(body, "✓ O aviso sumiu", C["ok"], 12, True, pady=(4, 4))
                label(body, "O aparelho voltou a responder." if st.get("auto") else "Se você acabou de desligar um aparelho ou o hub, é ele que está com problema. Tente ligar direto no PC, em outra porta ou com outro cabo.", C["dim"])
                buttons = [("Entendi", "go", close)]
            else:
                label(body, "Faça na ordem. Depois de cada passo, clique em Verificar de novo.", C["dim"], 9, pady=(0, 8))
                for i, (title, text) in enumerate(self.USB_STEPS):
                    row = tk.Frame(body, bg=bg); row.pack(fill="x", pady=5)
                    done = i == 0 and st["phase"] != "fix"; color = (C["ok"] if st.get("retry") in ("OK", "REBOOT") else C["warn"]) if done else C["blue"] if i == 0 or st["phase"] != "fix" else C["faint"]
                    mark = tk.Canvas(row, width=26, height=26, bg=bg, highlightthickness=0); mark.pack(side="left", anchor="n", padx=(0, 12))
                    mark.create_oval(2, 2, 24, 24, outline=color, width=2); mark.create_text(13, 13, text=("✓" if st.get("retry") in ("OK", "REBOOT") else "!") if done else str(i + 1), fill=color, font=(self.font, 10, "bold"))
                    col = tk.Frame(row, bg=bg); col.pack(side="left", fill="x", expand=True)
                    label(col, title, C["text"], 10, True); label(col, {"OK": "Feito, mas o aparelho continua sem responder.", "REBOOT": "Feito, mas o Windows pede para reiniciar o PC antes de seguir."}.get(st.get("retry"), "O Windows não deixou reiniciar por aqui. Siga para o próximo passo.") if done else text, C["dim"], 9)
                label(body, "Nada ligado no USB? Pode ser peça interna, como câmera ou Bluetooth de notebook. Desligue o PC, tire da tomada por um minuto e ligue de novo.", C["faint"], 9, pady=(10, 0))
                buttons = [("Verificando…" if st["phase"] == "check" else "Reiniciando a conexão…" if busy else "Verificar de novo", "info", check), ("Procurar driver", "drivers", drivers), ("Ignorar", "ghost", ignore), ("Fechar", "ghost", close)]
            made = [self.btn(foot, t, k, c, big=True, disabled=busy and c is check) for t, k, c in buttons]
            for i, b in enumerate(made): b.pack(side="right", padx=(8 if i < len(made) - 1 else 0, 0))
            note.configure(text=st.get("msg") or "" if st["phase"] == "steps" else "")
            order = made[::-1]   # o Tab dá a volta dentro do cartão
            for i, b in enumerate(order):
                b.bind("<Tab>", lambda _e, i=i: (order[(i + 1) % len(order)].focus_set(), "break")[1]); b.bind("<Shift-Tab>", lambda _e, i=i: (order[i - 1].focus_set(), "break")[1]); b.bind("<Escape>", close, add="+")
            card.bind("<Tab>", lambda _e: (order[-1].focus_set(), "break")[1]); fit(); card.focus_set()   # o anel de foco só aparece para quem usa o Tab
        def fit(_e=None):
            if not card.winfo_exists(): return
            width = max(360, min(round(620 * TEXT_SCALE), host.winfo_width() - 40))
            for l in wrapped: l.configure(wraplength=width - (120 if l.master is not body else 76))
            card.update_idletasks(); rest = card.winfo_reqheight() - scroll.canvas.winfo_reqheight()
            scroll.canvas.configure(height=max(60, min(body.winfo_reqheight(), host.winfo_height() - 40 - rest)))
            card.place(relx=0.5, rely=0.48, anchor="center", width=width)
        def after(auto):
            def done(r, _err):
                read = bool(r and r.get("ok"))
                if auto: st["retry"] = (r or {}).get("retry")
                if read: self.devices_result = r
                now = same_problem(st["x"], r["items"], SETTINGS.get("ignored_devices") or []) if read else st["x"]
                if now: st.update(x=now, phase="steps", msg=(None if auto else f"Às {datetime.now():%H:%M:%S}, continua lá.") if read else "O Windows não respondeu. Tente de novo.")
                else: st.update(phase="gone", auto=auto)
                draw()
            return done
        def check():
            if st["phase"] != "steps" or self._flag("usbfix"): return
            st["phase"] = "check"; draw(); self._run_bg("usbfix", "diagnostico", read_problem_devices, after(False))
        def start():
            if not card.winfo_exists(): return
            if self._flag("usbfix"): self.root.after(400, start); return   # a tentativa anterior ainda não acabou
            self._run_bg("usbfix", "diagnostico", lambda ids=list(x["ids"]): retry_usb(ids), after(True))
        draw(); self._keep_fit("usb", fit); card.lift(); card.bind("<Escape>", close, add="+"); card.update_idletasks()
        try: card.grab_set()
        except tk.TclError: pass   # janela minimizada: abre sem prender
        start(); return card

    # ---------------------------------------------------------------- Defender
    def check_defender(self):
        self._run_bg("defender", "diagnostico", read_defender, lambda r, e: self._set_defender(r or {"ok": False}))

    def _set_defender(self, d):
        self.defender_result = d; self._render_defender_pill()   # a etiqueta do Painel acompanha

    def defender_signatures(self):
        if self._need_admin(): return
        def done(res, err):
            st, d = res or ("falhou", None); self.defender_sig_result = st
            if d: self._set_defender(d)   # a leitura feita depois da tentativa: a tela muda junto com o aviso
            self.toast({"ok": "Definições de vírus atualizadas.", "igual": "O Windows aceitou, mas as definições não mudaram. Veja em Diagnóstico."}.get(st, "Não foi possível atualizar as definições. Veja o Registro."), "ok" if st == "ok" else "warn")
        self._run_bg("defender_sig", "diagnostico", lambda: defender_update_signatures(self.console), done)

    def defender_scan(self):
        if self._need_admin(): return
        if not messagebox.askyesno(APP, "Fazer uma verificação rápida com o Microsoft Defender?\n\nLeva de 5 a 30 minutos. Dá para usar o PC enquanto isso.", parent=self.root): return
        def done(res, err):
            ok, threats = res if res else (False, None)
            if not ok: msg, kind = "A verificação não terminou. Veja o Registro.", "warn"
            elif threats: msg, kind = f"O Defender encontrou {threats} {'ameaça' if threats == 1 else 'ameaças'}. Abra Segurança do Windows para ver o que fazer.", "err"
            else: msg, kind = "Verificação rápida concluída: nenhuma ameaça encontrada.", "ok"
            self.defender_scan_result = (msg, {"ok": C["ok"], "warn": C["warn"], "err": C["risk"]}[kind]); self.toast(msg, kind); self._reread("defender", self.check_defender)
        self._run_bg("defender_scan", "diagnostico", lambda: defender_quick_scan(self.console), done)

    # ---------------------------------------------------------------- Windows Update
    def check_wu(self):
        def done(r, e):
            r = r or {"ok": False, "items": []}; waiting = getattr(self, "_wu_done", ())   # instaladas que esperam o reinício: o Windows ainda lista
            self.wu_result = dict(r, items=[it for it in r["items"] if it["title"] not in waiting]); self._wu_sel = set()
        self._run_bg("wu", "diagnostico", read_windows_updates, done)

    def _build_wu_section(self, parent):
        box, actions = self._section(parent, "atualizar", "#2E1F42", "#B98CFF", "Atualizações do Windows",
                                     "Correções de segurança e melhorias do próprio Windows. Os drivers ficam na tela Drivers.")
        busy, installing = self._flag("wu"), self._flag("wu_install"); res = getattr(self, "wu_result", None)
        items = res["items"] if res and res.get("ok") and not busy else []
        sel = self.__dict__.setdefault("_wu_sel", set()); sel &= {it["title"] for it in items}
        if items:
            self.btn(actions, "Instalando…" if installing else f"Instalar selecionadas ({len(sel)})", "go" if sel else "ghost",
                     lambda: self.install_wu([it for it in items if it["title"] in self._wu_sel]), big=True, disabled=installing or not sel).pack(side="left", padx=(0, 12))
            self.btn(actions, "Instalar todas", "apply", lambda: self.install_wu(list(items)), big=True, disabled=installing).pack(side="left", padx=(0, 12))
        self.btn(actions, "Procurando…" if busy else ("Procurar de novo" if res is not None else "Procurar atualizações"), "info", self.check_wu, big=True,
                 disabled=busy or installing).pack(side="left")
        if busy: self._note(box, "Consultando o Windows Update. Pode levar alguns minutos."); self._skeleton(box); return
        if installing: self._note(box, "Baixando e instalando. Não desligue o PC. O Registro mostra o andamento.")
        last = getattr(self, "wu_install_result", None)
        if last: self._note(box, last[0], last[1], bold=True)
        if res is None: return
        if not res.get("ok"): self._note(box, "O Windows Update não respondeu. Confira a internet e tente de novo.", C["warn"]); return
        if not items: self._note(box, *(("Falta só reiniciar o PC para terminar.", C["warn"]) if getattr(self, "_wu_done", None) else ("O Windows está em dia.", C["ok"])), bold=True); return
        lst = tk.Frame(box, bg=C["raised"]); lst.pack(fill="x", padx=(self._indent(box), 0), pady=(10, 0))
        for it in items:
            row = tk.Frame(lst, bg=C["raised"]); row.pack(fill="x", padx=(10, 14), pady=3)
            var = tk.BooleanVar(value=it["title"] in sel)
            var.trace_add("write", lambda *_, t=it["title"], v=var: ((self._wu_sel.add if v.get() else self._wu_sel.discard)(t), self.root.after_idle(lambda: self._rerender("diagnostico"))))
            CheckBadge(row, var, bg=C["raised"], size=22).pack(side="left", padx=(0, 10))
            title = it["title"] if len(it["title"]) <= 90 else it["title"][:88] + "…"
            tk.Label(row, text=title, bg=C["raised"], fg=C["text"], font=(self.font, 9, "bold"), anchor="w").pack(side="left")
            size = (human(it["mb"] * 2**20) if it["mb"] else "") + (" · opcional" if it["optional"] else "")
            if size:   # tamanho numa pílula com borda laranja, fácil de achar na linha
                StatusBadge(row, size, bg=C["raised"], fill=C["raised"], fg=C["warn"], outline=C["warn"], height=24).pack(side="right", padx=(0, 10))

    def install_wu(self, items):
        if not items or self._flag("wu_install"): return
        if self._need_admin(): return
        names = "\n".join(f"• {it['title'][:80]}" for it in items[:8]) + (f"\n… e mais {len(items) - 8}" if len(items) > 8 else "")
        if not messagebox.askyesno(APP, f"Instalar {len(items)} {'atualização' if len(items) == 1 else 'atualizações'} do Windows?\n\n{names}\n\n"
                                   "Pode levar bastante tempo e o Windows pode pedir para reiniciar no fim. Atualização do Windows não é desfeita pela Restauração do PC Turbo.", parent=self.root): return
        if not self.console_visible: self.toggle_console()
        def done(res, err):
            if not res or res.get("result") is None: msg, color = "A instalação não terminou. Veja o Registro.", C["warn"]
            else:
                msg = f"{len(res['ok'])} instaladas" + (f", {len(res['failed'])} falharam" if res["failed"] else "") + (". Reinicie o PC para terminar." if res["reboot"] else ".")
                color = C["ok"] if not res["failed"] else C["warn"]
            self.wu_install_result = (msg, color); self.toast(msg, "ok" if color == C["ok"] else "warn")
            if res and res["reboot"]: self._wu_done = getattr(self, "_wu_done", set()) | set(res["ok"])
            self._reread("wu", self.check_wu); self._reread("defender", self.check_defender)   # as definições de vírus também vêm por aqui
        self._run_bg("wu_install", "diagnostico", lambda: install_windows_updates([it["title"] for it in items], self.console), done)

    # ---------------------------------------------------------------- Consertos rápidos
    def quick_fix(self, key):
        if self._flag("fix_" + key) or self._need_admin(): return
        f = QUICK_FIXES[key]; results = self.__dict__.setdefault("quick_fix_results", {})
        if key == "loja" and REDIRECT_SID:   # o cache da loja é de cada conta: aqui seria limpo o do administrador
            results[key] = ("O PC Turbo foi aberto com a senha de outro administrador, e a loja só pode ser consertada pela conta que a usa. Peça para ele rodar wsreset nesta conta.", "warn")
            self._rerender("diagnostico"); return
        page = self.current_page   # o conserto de vídeo aparece em duas telas
        if not messagebox.askyesno(APP, f"{f['button']}?\n\n{f['confirm']}", parent=self.root): return
        def done(res, err):
            results[key] = quick_fix_message(key, *(res or ("FAIL", "")))
            self.toast(results[key][0], results[key][1])
            if key == "atualizacoes" and res and res[0] == "OK": self.wu_result = None   # a lista antiga já não vale
            self._reread("devices", self.check_devices)
        self._run_bg("fix_" + key, page, lambda: run_quick_fix(key, self.console), done)

    # ================================================================ Placa de vídeo
    def page_gpu(self):
        self.header("Placa de vídeo", "Ajustes para a marca da sua placa.")
        r = getattr(self, "gpu_result", None); items = r["items"] if r else []; safe = "O driver, as cores e o painel da placa não são alterados."
        if self._flag("gpuinfo") or r is None: self._band("b", "Lendo sua placa de vídeo…", safe)
        elif not items: self._band("b", "O Windows não respondeu", "Não deu para ler o modelo da placa. Tente de novo.", ("Verificar de novo", "info", self.check_gpus))
        else:
            driver = " ".join(f"Driver {g.get('version') or '—'}" + (f", de {g['date']}." if g.get("date") else ".") for g in items)
            self._band("g", " e ".join(g["name"] for g in items), f"{driver} {safe}", ("Procurar driver novo", "info", lambda: self.show("drivers")))
        tasks = [t for t in self.tasks if t.group == "gpu"]
        absent = [t for t in tasks if t.checked and t.state is None]   # lido e sem nada para mudar: outra marca, sem suporte ou não instalado
        visible, hidden = self._split_by_mode([t for t in tasks if t not in absent])
        busy = self._flag("shaders"); last = getattr(self, "shader_result", None)
        self._task_lanes(visible, extra={"y": [("Cache de sombreadores", "Para jogo que trava ou mostra defeito depois de trocar o driver. O jogo refaz, mas pode engasgar na primeira vez." + (f"\nÚltimo resultado: {last[0]}" if last else ""),
                                                [self._act("Limpando…" if busy else "Limpar", "caution", self.clean_shaders, busy)])]})
        if absent:
            n = tk.Label(self.page.body, text=f"Não servem para este PC: {', '.join(t.title for t in absent)}.", bg=C["bg"], fg=C["dim"], font=(self.font, 9), justify="left")
            n.pack(anchor="w", padx=34, pady=(8, 0)); self.fluid_wrap(n, self.page.body, margin=76)
        self._render_hidden_note(self.page.body, hidden)
        tk.Frame(self.page.body, bg=C["bg"], height=24).pack()
        if r is None and not self._flag("gpuinfo"): self.root.after(360, self.check_gpus)

    def check_gpus(self):
        self._run_bg("gpuinfo", "gpu", read_gpus, lambda r, e: setattr(self, "gpu_result", r or {"ok": False, "items": []}))

    def clean_shaders(self):
        if not messagebox.askyesno(APP, "Limpar o cache de sombreadores?\n\nFeche os jogos antes. Os arquivos não voltam, mas a placa de vídeo refaz o cache enquanto você joga.", parent=self.root): return
        def done(r, err):
            if err: msg = ("Não deu para limpar. Veja o Registro.", "warn")
            else:
                left = sum(len(a["failed"]) for a in r["apps"])
                msg = ("O cache já estava vazio." if not r["apps"] else f"{human(r['bytes'])} liberados." + (f" {_count(left, 'arquivo ficou', 'arquivos ficaram')} porque está em uso." if left else ""), "ok")
            self.shader_result = msg; self.toast(msg[0], msg[1])
        self._run_bg("shaders", "gpu", lambda: clean_shader_cache(self.console), done)

    # ---------------------------------------------------------------- Impressão travada
    def check_print(self):
        self._run_bg("print", "diagnostico", read_print_queue, lambda r, e: setattr(self, "print_result", r or {"ok": False, "start": "", "printers": []}))

    def fix_print(self):
        if self._flag("printfix") or self._need_admin(): return
        if not messagebox.askyesno(APP, "Destravar a impressão?\n\nTodos os documentos que estão na fila agora são apagados e precisam ser mandados de novo. Isso não tem desfazer.", parent=self.root): return
        if not self.console_visible: self.toggle_console()
        def done(res, err):
            st, n = res or ("fail", 0)
            msg, color = {"ok": (f"Impressão destravada: {n} {'documento apagado' if n == 1 else 'documentos apagados'} da fila.", C["ok"]),
                          "disabled": ("A fila de impressão está desligada. Nada foi mudado.", C["warn"]),
                          "nostart": ("A fila parou e não voltou a ligar. Reinicie o PC.", C["risk"]),
                          "fail": ("Não deu para destravar. Veja o Registro.", C["warn"])}[st]
            self.printfix_result = (msg, color); self.toast(msg, "ok" if color == C["ok"] else "warn")
            self.print_result = None; self.root.after(400, self.check_print)
        self._run_bg("printfix", "diagnostico", lambda: fix_print_queue(self.console), done)

    # ---------------------------------------------------------------- Rede
    def test_network(self):
        self._run_bg("nettest", "rede", run_network_test, lambda r, e: setattr(self, "net_result", r or {"ok": False, "pings": {}}))

    def page_rede(self):
        self.header("Rede", "Teste sua conexão e veja de onde vem o problema.")
        busy = self._flag("nettest"); r = getattr(self, "net_result", None)
        if busy: self._band("b", "Testando sua conexão…", "Leva uns 20 segundos.")
        elif r is None: self._band("b", "Sua conexão ainda não foi testada", "O teste só mede, não muda nada. Gasta até 100 MB de internet.", ("Testar a conexão", "info", self.test_network))
        else:
            kind, msg = network_verdict(r)
            title = {"ok": "Sua conexão está boa", "warn": "Sua conexão pede atenção", "err": "Sua conexão está com problema"}[kind]
            self._band({"ok": "g", "warn": "y", "err": "r"}[kind], title, msg, ("Testar de novo", "info", self.test_network))
            self._stat_tiles(network_tiles(r))
        fixing = self._flag("netfix"); last = getattr(self, "netfix_result", None)
        visible, hidden = self._split_by_mode([t for t in self.tasks if t.group == "rede"]); battery = has_battery()
        rows = {k: [self._task_row(t, k) for t in visible if task_safety(t, battery) == k] for k in "gyr"}
        rows["r"].append(("Reparar a rede", "Só se a internet parou e o resto não resolveu. O PC precisa reiniciar no fim, e IP fixo e VPN podem precisar de ajuste depois." + (f"\nÚltimo resultado: {last[0]}" if last else ""),
                          [self._act("Reparando…" if fixing else "Reparar", "danger", self.repair_net, fixing)]))
        self._lanes([(1, [("g", "Melhora e é seguro", "Pode aplicar sem medo.", rows["g"]), ("y", "Pense antes", "Funciona, mas depende do seu PC.", rows["y"]),
                          ("r", "Atenção", "O PC Turbo não desfaz sozinho.", rows["r"])])])
        self._render_hidden_note(self.page.body, hidden)
        tk.Frame(self.page.body, bg=C["bg"], height=24).pack()

    def repair_net(self):
        if self._flag("netfix") or self._need_admin(): return
        if self.busy: self.toast("Aguarde a tarefa atual terminar.", "info"); return
        if not messagebox.askyesno(APP, "Reparar a rede?\n\nReseta o Winsock, o TCP/IP e o cache de DNS. A internet pode cair por alguns segundos "
                                   "e o PC precisa reiniciar para terminar. IP fixo e alguns VPNs precisam ser configurados de novo. Isso não tem desfazer.", parent=self.root): return
        if not self.console_visible: self.toggle_console()
        self.busy = True
        def work():
            try:
                aid = JOURNAL.begin_action("Reparar a rede")
                ok = repair_network(self.console)
                JOURNAL.end_action(aid, "completed" if ok else "failed", "Winsock, TCP/IP e cache de DNS")
                return ok
            finally: self.busy = False
        def done(ok, err):
            msg, color = ("Rede reparada. Reinicie o PC para terminar.", C["ok"]) if ok else ("Parte do reparo falhou. Veja o Registro.", C["warn"])
            if ok: self.net_result = None   # a medição de antes do reparo já não vale
            self.netfix_result = (msg, color); self.toast(msg, "ok" if ok else "warn")
        self._run_bg("netfix", "rede", work, done)

    # ---------------------------------------------------------------- Sistema: bateria e velocidade do disco
    def page_sistema(self):
        self.header("Sistema", "Saúde das peças do PC e o que o Windows coleta sobre você.")
        disks, reading, admin = getattr(self, "disk_health", None), getattr(self, "_disk_reading", False), is_admin()
        bat, scans, speeds = getattr(self, "battery_result", None), getattr(self, "chkdsk_result", None) or [], getattr(self, "disk_speeds", {})
        bad, worst, good = [], [], []
        def add(kind, name, text, label, controls=()):
            if kind in ("warn", "err"): bad.append((name, text, [self._done_label(label, C["risk"] if kind == "err" else C["warn"]), *controls])); worst.append(kind)
            else: good.append((name, text, [self._done_label(("✓ " if kind == "ok" else "") + label, C["ok"] if kind == "ok" else C["dim"])]))
        for d in disks or ():
            kind, label, note = disk_verdict(d)
            add(kind, d["name"], f"{disk_kind_label(d)}. {disk_details(d, admin)}" + (f"\n{note}" if note else ""), label)
        if bat and not bat["ok"]: good.append(("Bateria", bat.get("error") or "O Windows não gerou o relatório da bateria.", [self._act("Tentar de novo", "info", self.check_battery)]))
        elif bat and not bat["batteries"]: good.append(("Bateria", "Este PC não tem bateria: é um computador de mesa.", []))
        for b in bat["batteries"] if bat and bat["ok"] else ():
            kind, label, why = battery_verdict(b["health"])
            if b["design"] and b["full"]: why += f" Guarda {b['full'] / 1000:.1f} de {b['design'] / 1000:.1f} Wh ({b['health']}%)" + (f", {b['cycles']} ciclos." if b["cycles"] else ".")
            add(kind, f"Bateria {b['name']}", why, label)
        fixing = self._flag("chkdsk_fix") or self._flag("chkdsk")
        for r in scans:
            if r["scheduled"]: add("warn", f"Disco {r['drive']}", "O conserto começa quando você reiniciar o PC (Reiniciar, não Desligar).", "Marcado")
            elif r["fixable"]: add("err", f"Disco {r['drive']}", r["note"], r["label"], [self._act("Consertar ao reiniciar", "danger", lambda r=r: self.fix_disk_errors(r), fixing)])
        again = ("Verificar de novo", "info", lambda: (self.check_disks(), self.check_battery()))
        if bad: self._band("r" if "err" in worst else "y", f"{_count(len(bad), 'item precisa', 'itens precisam')} de atenção", "; ".join(b[0] for b in bad), again)
        elif reading or disks is None: self._band("b", "Conferindo seus discos…", "Só lê. Nada é alterado.")
        elif not disks or any(disk_verdict(d)[0] != "ok" for d in disks): self._band("b", "Não deu para ler todos os discos", "O Windows não informou o estado de algum disco. Tente de novo.", again)
        else: self._band("g", "Seus discos estão saudáveis", "Nada para fazer.", again)
        # por disco: velocidade e erros
        tools = []; measuring, checking = self._flag("diskspeed"), self._flag("chkdsk")
        for root in self._chkdsk_drives()[:6]:
            r = speeds.get(root); now = measuring and getattr(self, "_speed_drive", "") == root
            text = "Grava um arquivo de 512 MB, lê de volta e apaga." if not r else r.get("error") or "O teste não terminou." if not r.get("ok") else f"Leitura {r['read']} MB/s, gravação {r['write']} MB/s. {speed_class(r['read'])[:1].upper()}{speed_class(r['read'])[1:]}."
            tools.append((f"Velocidade do {root[:2]}", text, [self._act("Medindo…" if now else "Medir de novo" if r else "Medir", "info", lambda root=root: self.test_disk_speed(root), measuring)]))
            r = next((x for x in scans if x["drive"] == root[:2]), None); now = checking and root in self._chkdsk_sel
            text = ("SSD leva poucos minutos. HD grande pode passar de uma hora." if now else r["note"] or r["label"] if r else "Arquivo corrompido, travamento, pasta que não abre. Erro simples o Windows já conserta na hora.")
            tools.append((f"Erros no disco {root[:2]}", text, [self._act("Procurando…" if now else "Procurar de novo" if r else "Procurar", "info", lambda root=root: (setattr(self, "_chkdsk_sel", {root}), self.check_disk_errors()), checking or self._flag("chkdsk_fix"))]))
        visible, hidden = self._split_by_mode([t for t in self.tasks if t.group == "sistema"]); battery = has_battery()
        rows = {k: [self._task_row(t, k) for t in sorted(visible, key=lambda t: t.state is True) if task_safety(t, battery) == k] for k in "gyr"}
        self._lanes([(1, [("r" if "err" in worst else "y", "Precisa de você", "Comece por aqui.", bad), ("g", "Saúde", "O que já foi conferido.", good), ("g", "Melhora e é seguro", "Pode aplicar sem medo.", rows["g"]), ("y", "Pense antes", "Dá para desfazer, mas depende do que você usa.", rows["y"]), ("r", "Atenção", "O PC Turbo não desfaz sozinho.", rows["r"])]),
                     (1, [("b", "Medir e procurar", "Dá para usar o PC enquanto isso.", tools)])])
        self._render_hidden_note(self.page.body, hidden)
        tk.Frame(self.page.body, bg=C["bg"], height=24).pack()
        if disks is None and not reading: self.root.after(360, self.check_disks)
        if bat is None and not self._flag("battery"): self.root.after(400, self.check_battery)

    def check_battery(self):
        self._run_bg("battery", "sistema", read_battery, lambda r, e: setattr(self, "battery_result", r or {"ok": False, "batteries": [], "error": ""}))

    def test_disk_speed(self, root):
        if self._flag("diskspeed"): return
        if not messagebox.askyesno(APP, f"Testar a velocidade do disco {root[:2]}?\n\nO PC Turbo grava um arquivo temporário de 512 MB, lê de volta e apaga. "
                                   "Leva de alguns segundos a meio minuto. Evite usar o disco pesado enquanto isso.", parent=self.root): return
        self._speed_drive = root
        def done(r, e):
            self.__dict__.setdefault("disk_speeds", {})[root] = r or {"ok": False, "error": str(e) if e else ""}
        self._run_bg("diskspeed", "sistema", lambda: disk_speed_test(root), done)

    # ---------------------------------------------------------------- Sistema: erros no disco (chkdsk)
    def check_disk_errors(self):
        if self._flag("chkdsk"): return
        roots = [d for d in self._chkdsk_drives() if d in self._chkdsk_sel]
        if not roots: return
        if not is_admin() and not SIM: self.elevate(); return
        # Só o resultado dos discos escolhidos é refeito; o dos outros continua na tela.
        self.chkdsk_result = [r for r in getattr(self, "chkdsk_result", None) or [] if r["drive"] + "\\" not in roots]
        def work():
            for root in roots:
                r = scan_disk_errors(root, self.console)
                self.ui(lambda r=r: (self.chkdsk_result.append(r), self._rerender("sistema")))   # cada disco aparece assim que termina
        def done(_r, e):
            res = [r for r in self.chkdsk_result if r["drive"] + "\\" in roots]
            if e: self.toast("A verificação do disco não terminou. Veja o Registro.", "err")
            elif any(r["fixable"] for r in res): self.toast("O Windows achou problemas no disco. Veja em Sistema.", "warn")
            elif any(r["kind"] != "ok" for r in res): self.toast("Algum disco não pôde ser verificado. Veja em Sistema.", "warn")
            else: self.toast("Nenhum erro pendente no que foi verificado.", "ok")
        self._run_bg("chkdsk", "sistema", work, done)

    def fix_disk_errors(self, r):
        d = r["drive"]
        if not messagebox.askyesno(APP, f"Consertar o disco {d} ao reiniciar?\n\nNo próximo reinício, o Windows verifica e conserta o disco antes de abrir. "
                                   "Leva de alguns minutos a algumas horas em HD grande, e o PC não pode ser desligado no meio.\n\n"
                                   "Se o disco tem arquivos importantes, faça uma cópia deles antes. Depois de marcar, não dá para cancelar pelo PC Turbo.",
                                   icon="warning", parent=self.root): return
        def done(ok, _e):
            r["scheduled"] = bool(ok)
            if ok: self.toast(f"Disco {d} marcado. Use Reiniciar no menu Iniciar (não Desligar) para o conserto começar.", "ok")
            else: self.toast(f"O Windows não aceitou marcar o disco {d}. Veja o Registro.", "err")
        self._run_bg("chkdsk_fix", "sistema", lambda: schedule_disk_fix(d, self.console), done)

    def _chkdsk_drives(self):
        """Discos que dá para escolher. Na primeira vez só o do Windows vem marcado: HD grande demora."""
        drives = fixed_drives() or ["C:\\"]
        if not hasattr(self, "_chkdsk_sel"):
            system = os.environ.get("SystemDrive", "C:").upper() + "\\"
            self._chkdsk_sel = {system if system in drives else drives[0]}
        return drives

    # ---------------------------------------------------------------- Perfis prontos (Otimizações)
    PROFILE_CHIPS = {"jogos": ("#123528", "ok"), "trabalho": ("#1B3350", "blue"), "pcfraco": ("#402A16", "warn")}

    def _build_ready_profiles(self, parent):
        tk.Label(parent, text="Perfis prontos", bg=C["bg"], fg=C["text"], font=(self.font, 14, "bold")).pack(anchor="w", padx=34, pady=(16, 2))
        sub = tk.Label(parent, text="Um conjunto de ajustes de uma vez. Antes de aplicar você revisa e desmarca o que não quiser, e tudo tem desfazer em Restauração.",
                       bg=C["bg"], fg=C["dim"], font=(self.font, 9), justify="left")
        sub.pack(anchor="w", padx=34); self.fluid_wrap(sub, parent, margin=70)
        grid = CardGrid(parent, min(3, self._cols_current))
        for key, icon, name, desc, ids in READY_PROFILES:
            def build(cell, key=key, icon=icon, name=name, desc=desc, ids=ids):
                card = Card(cell, bg=C["surface"], hover_border=C["ember"], pad=16); card.pack(fill="both", expand=True)
                inner = card.content
                top = tk.Frame(inner, bg=C["surface"]); top.pack(fill="x")
                fill, color = self.PROFILE_CHIPS[key]
                self.icon_chip(top, icon, fill, C[color]).pack(side="left", padx=(0, 12))
                tk.Label(top, text=name, bg=C["surface"], fg=C["text"], font=(self.font, 12, "bold")).pack(side="left")
                d = tk.Label(inner, text=desc, bg=C["surface"], fg=C["dim"], font=(self.font, 9), justify="left", anchor="w")
                d.pack(fill="x", pady=(10, 0)); self.fluid_wrap(d, inner, margin=4)
                ts = [self.by_id[i] for i in ids if i in self.by_id]; done = sum(t.state is True for t in ts)
                foot = tk.Frame(inner, bg=C["surface"]); foot.pack(fill="x", side="bottom", pady=(14, 0))
                full = done == len(ts)
                self.btn(foot, "Aplicado" if full else "Aplicar perfil", "go", lambda: self.apply_ready_profile(key), disabled=full).pack(side="right")
                n = tk.Label(foot, text=f"{done} de {len(ts)} ajustes já aplicados", bg=C["surface"], fg=C["ok"] if full else C["faint"],
                             font=(self.font, 9, "bold" if full else "normal"), justify="left", anchor="w", wraplength=100)
                n.pack(side="left", fill="x", expand=True); self.fluid_wrap(n, n, margin=6, minimum=60)
            grid.add(build)
        grid.pack(fill="x", padx=28, pady=(8, 4))

    # ---------------------------------------------------------------- Relatório e suporte
    def _report_data(self):
        """Junta o que já foi lido e lê o que falta (discos, dispositivos, Defender). Roda numa thread."""
        disks = getattr(self, "disk_health", None)
        if disks is None: disks = read_disk_health(); self.disk_health = disks
        dev = getattr(self, "devices_result", None) or read_problem_devices(); self.devices_result = dev
        sec = getattr(self, "defender_result", None) or read_defender(); self.defender_result = sec
        metrics = dict(getattr(self, "metrics", {}) or {})
        if not metrics: metrics = collect_system_metrics() or {}
        progs = getattr(self, "program_updates", None)
        return {"app": APP, "version": VERSION, "when": datetime.now().strftime("%d/%m/%Y às %H:%M"), "computer": platform.node(),
                "info": dict(self.info or {}), "metrics": metrics, "disks": disks, "devices": dev["items"] if dev.get("ok") else None,
                "defender": sec, "startup_count": getattr(self, "startup_count", None),
                "applied": [t.title for t in self.tasks if t.state is True],
                "history": history_numbers(JOURNAL.get_actions(), SETTINGS.get("freed_total")),
                "outdated": progs["items"] if progs and progs.get("ok") else None}

    def make_report(self):
        def done(path, err):
            if path: self.toast("Relatório salvo em Documentos\\PC Turbo.", "ok"); open_in_explorer(path)
            else: self.toast("Não foi possível gerar o relatório. Veja o Registro.", "err")
        self._run_bg("report", "diagnostico", lambda: save_report(self._report_data()), done)

    def make_support_pack(self):
        def done(path, err):
            if path: self.toast("Pacote de suporte salvo em Documentos\\PC Turbo.", "ok"); open_in_explorer(path, select=True)
            else: self.toast("Não foi possível montar o pacote. Veja o Registro.", "err")
        self._run_bg("support", "diagnostico", lambda: build_support_pack(extra_files=[SETTINGS.get("last_report")]), done)

    # ================================================================ Programas
    def page_programas(self):
        self.header("Programas", "Atualize, instale e desinstale programas. Tudo vem do winget, o instalador da Microsoft.")
        res = getattr(self, "program_updates", None); reading = getattr(self, "_programs_reading", False); updating = getattr(self, "_programs_updating", False)
        items = res["items"] if res and res.get("ok") and not reading else []; n = len(items); again = ("Procurar de novo", "info", self.check_programs)
        waiting = [] if reading or updating else getattr(self, "programs_waiting", [])
        if updating: self._band("b", "Atualizando seus programas…", "Os grandes podem levar vários minutos. Não desligue o PC.")
        elif reading or res is None: self._band("b", "Procurando versões novas…", "Leva de 10 segundos a 1 minuto. Nada é instalado agora.")
        elif not res.get("ok"): self._band("b", "Não deu para procurar versões novas", res.get("error") or "O winget não respondeu.", again)
        elif n: self._band("g", f"{_count(n, 'programa tem', 'programas têm')} versão nova", "Salve o que estiver aberto: alguns programas fecham para atualizar.", ("Atualizar" if n == 1 else f"Atualizar os {n}", "go", lambda: self.update_programs(list(items))))
        elif waiting: self._band("y", "Falta fechar o programa", "A atualização só termina quando o programa é fechado.", again)
        else: self._band("g", "Seus programas estão em dia", "Todos os que o winget conhece estão na versão mais nova.", again)
        if waiting: self._lanes([(1, [("y", "Falta fechar o programa", "O winget terminou, mas o Windows ainda mostra a versão antiga.",
            [(it["name"], f"De {it['current']} para {it['available']}. {self._waiting_text(it)}", [] if it.get("reboot") else [self._act("Já fechei, terminar", "go", lambda it=it: self.update_programs([it], ask=False))],
             lambda row, it=it: self._program_icon(row, it, 32)) for it in waiting])])])
        if items: self.section_grid([(self._build_programs_section, True)])
        saving = self._flag("backup"); last = getattr(self, "backup_result", None); keys = getattr(self, "_backup_keys", False)
        def key_box(row):
            var = tk.BooleanVar(value=keys); var.trace_add("write", lambda *_: setattr(self, "_backup_keys", var.get()))
            return CheckBadge(row, var, bg=C["surface"], size=24)
        care = [("Backup antes de formatar", last or "Guarda a lista de programas, as redes Wi-Fi, as impressoras e as unidades de rede. Não copia documentos nem fotos.",
                 [self._act("Salvando…" if saving else "Fazer backup", "go", lambda: self.make_backup(getattr(self, "_backup_keys", False)), saving)]),
                ("Incluir as senhas do Wi-Fi no backup", "Ficam em texto no arquivo. Guarde num lugar seguro.", [key_box])]
        finding, listing = self._flag("wsearch"), self._flag("wlist"); found, installed = getattr(self, "install_results", None), getattr(self, "installed_result", None)
        q = tk.StringVar(value=getattr(self, "_install_query", ""))
        def box(row):
            e = tk.Entry(row, textvariable=q, bg=C["raised"], fg=C["text"], insertbackground=C["text"], relief="flat", font=(self.font, 11), width=18, highlightthickness=1, highlightbackground=C["border"], highlightcolor=C["ember"])
            e.bind("<Return>", lambda _e: self._search_install(q.get())); return e
        self._lanes([(1, [("g", "Cuidar", "Bom antes de formatar ou trocar de PC.", care)]),
                     (1, [("b", "Instalar", "Só procura. Você escolhe depois.", [("Procurar um programa", "Chrome, VLC, Discord, 7-Zip…", [box, self._act("Procurando…" if finding else "Procurar", "info", lambda: self._search_install(q.get()), finding)])]),
                          ("r", "Desinstalar", "O programa sai do PC, e o PC Turbo não desfaz.", [("Remover um programa", "Mostra a lista do que está instalado. Peças do Windows não aparecem.",
                           [self._act("Carregando…" if listing else "Mostrar lista", "info", self._list_installed, listing)])])])])
        self.section_grid([(b, True) for b, show in ((self._build_install_section, finding or found), (self._build_uninstall_section, listing or installed)) if show])
        tk.Frame(self.page.body, bg=C["bg"], height=24).pack()
        # só lê. Com programa esperando ser fechado, confere a cada visita: o aviso some sozinho quando a versão muda
        if not reading and not updating and (res is None or (waiting and not getattr(self, "_quiet_render", False))): self.root.after(360, self.check_programs)

    def _search_install(self, text):
        self._install_query = text.strip()
        if self._install_query: self._run_bg("wsearch", "programas", lambda: winget_search(self._install_query), lambda r, e: setattr(self, "install_results", r or {"ok": False, "items": []}))

    def _list_installed(self):
        self._run_bg("wlist", "programas", winget_installed, lambda r, e: setattr(self, "installed_result", r or {"ok": False, "items": []}))

    def _build_install_section(self, parent):
        box = self.surface(parent=parent, pad=20)
        tk.Label(box, text=f"Resultados para \"{getattr(self, '_install_query', '')}\"", bg=C["surface"], fg=C["text"], font=(self.font, 13, "bold")).pack(anchor="w")
        res = getattr(self, "install_results", None)
        if self._flag("wsearch"): self._skeleton(box); return
        if res is None: return
        if not res.get("ok"): self._note(box, res.get("error") or "O winget não respondeu.", C["warn"]); return
        if not res["items"]: self._note(box, "Nada encontrado. Tente outro nome.", C["dim"]); return
        installing = getattr(self, "_installing_id", None)
        for it in res["items"][:12]:
            label = "Instalando…" if installing == it["id"] else "Instalar"
            if it["id"] in getattr(self, "_installed_now", ()): self._row(box, it["name"], [(f"{it['id']} · versão {it['version'] or '—'}", None)], "Instalado", "ok"); continue
            self._row(box, it["name"], [(f"{it['id']} · versão {it['version'] or '—'}", None)],
                      button=(label, "apply" if not installing else "ghost", (lambda it=it: self.install_program(it)) if not installing else (lambda: None)))

    def install_program(self, it):
        if getattr(self, "_installing_id", None): return
        if not messagebox.askyesno(APP, f"Instalar {it['name']}?\n\nVem pelo winget ({it['id']}). A instalação é silenciosa.", parent=self.root): return
        if not self.console_visible: self.toggle_console()
        self._installing_id = it["id"]
        def done(ok, err):
            self._installing_id = None
            self.toast(f"{it['name']} instalado." if ok else f"Não foi possível instalar {it['name']}. Veja o Registro.", "ok" if ok else "warn")
            if ok:
                self._installed_now = getattr(self, "_installed_now", set()) | {it["id"]}
                if getattr(self, "installed_result", None): self._reread("wlist", self._list_installed)
        self._run_bg("winstall", "programas", lambda: winget_run(winget_install_cmd(it["id"], it.get("source")), self.console, f"instalar {it['name']}"), done)

    def _build_uninstall_section(self, parent):
        box, actions = self._section(parent, "limpeza", "#4A1A22", C["risk"], "Desinstalar um programa",
                                     "Lista o que está instalado. Peças do Windows (Store, .NET, Visual C++, Edge) não aparecem, para não quebrar outros programas.")
        busy = self._flag("wlist"); res = getattr(self, "installed_result", None)
        self.btn(actions, "Carregando…" if busy else ("Recarregar" if res else "Mostrar programas instalados"), "info",
                 self._list_installed,
                 big=True, disabled=busy).pack(side="left", padx=(0, 12))
        if busy: self._note(box, "Lendo a lista. Leva de 10 segundos a 1 minuto."); self._skeleton(box); return
        if res is None: return
        if not res.get("ok"): self._note(box, res.get("error") or "O winget não respondeu.", C["warn"]); return
        f = tk.StringVar(value=getattr(self, "_uninstall_filter", ""))
        entry = tk.Entry(actions, textvariable=f, bg=C["raised"], fg=C["text"], insertbackground=C["text"], relief="flat", font=(self.font, 11), width=28,
                         highlightthickness=1, highlightbackground=C["border"], highlightcolor=C["ember"])
        entry.pack(side="left", ipady=7)
        tk.Label(actions, text="  filtrar pelo nome", bg=C["surface"], fg=C["faint"], font=(self.font, 9)).pack(side="left")
        lst = tk.Frame(box, bg=C["surface"]); lst.pack(fill="x")
        items = [it for it in res["items"] if not uninstall_protected(it)]
        removing = getattr(self, "_uninstalling_id", None)
        def fill(*_):
            self._uninstall_filter = f.get()
            for w in lst.winfo_children(): w.destroy()
            term = norm_text(f.get())
            shown = [it for it in items if term in norm_text(it["name"])] if term else items
            for it in shown[:30]:
                row = self._row(lst, it["name"], [(f"versão {it['version'] or '—'}", None)],
                                button=("Removendo…" if removing == it["id"] else "Desinstalar", "danger_ghost", (lambda it=it: self.uninstall_program(it)) if not removing else (lambda: None)))
                self._program_icon(row, it, 32).pack(side="left", padx=(12, 0), before=row.winfo_children()[0])
            missing = [it for it in shown[:30] if it["id"] not in getattr(self, "_prog_icons", {})]
            if missing: self._load_program_icons(missing, page="programas", tag=f"wl:{f.get()}")
            if len(shown) > 30: self._note(lst, f"Mostrando 30 de {len(shown)}. Digite parte do nome para achar o programa.")
            if not shown: self._note(lst, "Nenhum programa com esse nome.", C["dim"])
        f.trace_add("write", fill); fill()

    def uninstall_program(self, it):
        if getattr(self, "_uninstalling_id", None): return
        if not messagebox.askyesno(APP, f"Desinstalar {it['name']}?\n\nIsso não é desfeito pelo PC Turbo. Para ter o programa de volta, será preciso instalar de novo.", parent=self.root): return
        if not self.console_visible: self.toggle_console()
        self._uninstalling_id = it["id"]
        def work():
            ok = winget_run(winget_uninstall_cmd(it["id"]), self.console, f"desinstalar {it['name']}")
            for pause in (0, 5):   # quem decide é a lista: há desinstalador que termina depois, e há o que tira o programa e devolve erro
                time.sleep(pause); now = winget_installed()
                if not now.get("ok") or all(x["id"] != it["id"] for x in now["items"]): break
            self._refresh_space(); return ok, now
        def done(res, err):
            ok, now = res or (False, None); self._uninstalling_id = None
            if now and now.get("ok"):
                self.installed_result = now; left = any(x["id"] == it["id"] for x in now["items"]); stuck = ok and left; ok = not left
                if stuck:
                    self.toast(f"O desinstalador terminou, mas {it['name']} ainda aparece como instalado. Veja se ficou uma janela dele aberta e use Recarregar.", "warn"); return
            if ok:
                self._installed_now = getattr(self, "_installed_now", set()) - {it["id"]}
                if (getattr(self, "program_updates", None) or {}).get("ok"): self.program_updates["items"] = [x for x in self.program_updates["items"] if x["id"] != it["id"]]
                self.programs_waiting = [x for x in getattr(self, "programs_waiting", []) if x["id"] != it["id"]]
            self.toast(f"{it['name']} foi desinstalado." if ok else f"Não foi possível desinstalar {it['name']}. Alguns programas só saem pelo próprio desinstalador, em Configurações > Aplicativos.", "ok" if ok else "warn")
            if ok and getattr(self, "installed_result", None): self.installed_result["items"] = [x for x in self.installed_result["items"] if x["id"] != it["id"]]
        self._run_bg("wuninstall", "programas", work, done)

    def make_backup(self, with_keys):
        folder = os.path.join(output_folder(), f"Backup antes de formatar {datetime.now().strftime('%Y-%m-%d_%H%M')}")
        if with_keys and not messagebox.askyesno(APP, "As senhas do Wi-Fi vão ficar em texto dentro da pasta do backup.\nGuarde o backup num lugar seguro (pendrive seu, não na nuvem compartilhada).\n\nContinuar?", parent=self.root): return
        def done(items, err):
            if items is None: self.toast("O backup não terminou. Veja o Registro.", "err"); return
            self.backup_result = "Backup salvo com: " + (", ".join(items) if items else "nada") + ". A pasta foi aberta."
            open_in_explorer(folder)
        self._run_bg("backup", "programas", lambda: run_backup(folder, with_keys, self.console), done)

    # ================================================================ Limpeza: cache de navegadores e programas
    def _build_cache_section(self, parent):
        box, actions = self._section(parent, "limpeza", "#4B2B1B", C["risk"], "Cache de navegadores e programas",
                                     "Apaga cópias temporárias que cada programa refaz sozinho. Senhas, logins, histórico, favoritos e downloads não são tocados.", pady=(8, 8))
        busy = self._flag("caches"); apps = getattr(self, "caches_result", None); off = set(SETTINGS.get("cache_off") or [])
        chosen = [a for a in apps or () if a["name"] not in off]
        self.btn(actions, getattr(self, "_caches_doing", "Procurando…") if busy else ("Procurar de novo" if apps is not None else "Procurar caches"), "info",
                 self.find_caches, big=True, disabled=busy).pack(side="left", padx=(0, 12))
        if apps: self.btn(actions, f"Limpar caches ({human(sum(a['bytes'] for a in chosen))})" if chosen else "Limpar caches", "apply", self.clean_caches, big=True, disabled=busy or not chosen).pack(side="left", padx=(0, 12))
        if list_receipts(): self.btn(actions, "Ver último recibo", "details", self.show_last_receipt, big=True, disabled=busy).pack(side="left")
        if getattr(self, "cache_receipt", None): self._note(box, "Última limpeza: " + receipt_summary(self.cache_receipt), C["ok"], bold=True)
        if busy: self._skeleton(box); return
        if apps is None: return
        if not apps: self._note(box, "Nenhum cache para limpar nos programas que o PC Turbo conhece.", C["ok"], bold=True); return
        for a in apps:
            lines = [(f"{a['kind']}, {_count(len(a['files']), 'arquivo', 'arquivos')}", None)]
            row = self._row(box, a["name"], lines, human(a["bytes"]), "info", ("Ver arquivos", "info", lambda a=a: self.show_cache_files(a)))
            if a["pids"]: pill_tag(row, "Aberto agora", C["warn"], bg=C["raised"], fill=KIND_COLORS["warn"][1], font=(self.font, 9, "bold"), mark="dot").pack(side="right", padx=(0, 12), before=row.winfo_children()[0])
            var = tk.BooleanVar(value=a["name"] not in off)
            def toggle(*_, name=a["name"], v=var):
                now = set(SETTINGS.get("cache_off") or []); (now.discard if v.get() else now.add)(name)
                save_settings(cache_off=sorted(now)); self.root.after_idle(lambda: self._rerender("limpeza"))
            var.trace_add("write", toggle)
            first = row.winfo_children()[0]
            CheckBadge(row, var, bg=C["raised"], size=22).pack(side="left", padx=(12, 0), before=first)
            self._program_icon(row, {"id": "cache:" + a["name"], "name": a["name"]}, 32).pack(side="left", padx=(12, 0), before=first)
        self._load_program_icons([{"id": "cache:" + a["name"], "name": a["name"]} for a in apps], page="limpeza", tag="caches")

    def _caches_bg(self, doing, work, done=None):
        self._caches_doing = doing
        def finish(res, err):
            if err: self.toast("Não deu para concluir. Veja o Registro.", "err")
            if done: done(res)
        self._run_bg("caches", "limpeza", work, finish)

    def _scan_caches(self): self.caches_result = scan_app_caches(running_programs())

    def find_caches(self): self._caches_bg("Procurando…", self._scan_caches)

    def clean_caches(self):
        off = set(SETTINGS.get("cache_off") or [])
        chosen = [a for a in getattr(self, "caches_result", None) or () if a["name"] not in off]
        if not chosen: return
        opened = [a for a in chosen if a["pids"]]
        if opened: self._ask_close_and_clean(chosen, opened); return
        if messagebox.askyesno(APP, f"Apagar {human(sum(a['bytes'] for a in chosen))} de cache de {', '.join(a['name'] for a in chosen)}?\n\n"
                               "Os arquivos não voltam, mas cada programa refaz o cache. Sites e programas podem abrir um pouco mais devagar na primeira vez.", parent=self.root):
            self._clean_caches_go(chosen, [])

    def _ask_close_and_clean(self, chosen, opened):
        """Há programa aberto entre os marcados: fechar e limpar tudo, limpar só os fechados ou cancelar."""
        closed = [a for a in chosen if not a["pids"]]; one = len(opened) == 1
        w, body, footer = self._detail_shell("Limpar caches"); w.minsize(780, 360); self._fit_dialog(w, 780, 440)
        tk.Label(body, text=f"{_count(len(opened), 'programa está aberto', 'programas estão abertos')}", bg=C["detail"], fg=C["text"], font=(self.font, 16, "bold")).pack(anchor="w", padx=30, pady=(24, 8))
        self._bullets(body, [f"{a['name']}, {human(a['bytes'])}" for a in opened], mark="●", color=C["warn"])
        self._paragraph(body, f"Para limpar, {'ele precisa' if one else 'eles precisam'} ser {'fechado' if one else 'fechados'}. O PC Turbo fecha na hora: salve antes o que estiver aberto, como um texto pela metade ou uma janela anônima.", C["text"])
        self._paragraph(body, "Os arquivos apagados não voltam, mas cada programa refaz o próprio cache.")
        def go(apps, close): w.destroy(); self._clean_caches_go(apps, close)
        self.btn(footer, f"Fechar e limpar {'tudo' if len(chosen) > 1 else ''}".strip(), "caution", lambda: go(chosen, opened), big=True).pack(side="right", padx=(0, 16), pady=12)
        if closed: self.btn(footer, f"Limpar só os fechados ({human(sum(a['bytes'] for a in closed))})", "go", lambda: go(closed, []), big=True).pack(side="right", padx=12, pady=12)
        self.btn(footer, "Cancelar", "ghost", w.destroy, big=True).pack(side="left", padx=16, pady=12)
        w.bind("<Escape>", lambda _e: w.destroy())

    def _clean_caches_go(self, apps, close):
        """`close`: só os programas que a pessoa viu na pergunta. Um que abriu depois dela não é encerrado, é pulado."""
        def work():
            running = running_programs()
            if running is None: raise RuntimeError("não deu para ver quais programas estão abertos; nada foi apagado")
            pids = sorted({p for a in close for x in a["exes"] for p in running.get(x, ())})
            if pids:
                code, out = kill_processes(pids); self.console(f"fechar {', '.join(a['name'] for a in close)}: código {code} {str(out or '').strip()[:200]}")
                time.sleep(1.5)   # o Windows leva um instante para soltar os arquivos
                running = running_programs()
                if running is None: raise RuntimeError("não deu para confirmar que os programas fecharam; nada foi apagado")
            self.cache_receipt = clean_app_caches(apps, running, self.console)
            try: save_receipt(self.cache_receipt)
            except OSError as ex: self.console(f"o recibo não foi salvo: {ex}")
            self._scan_caches(); self._refresh_space()
            return self.cache_receipt
        def done(r):
            if r: self.toast(receipt_summary(r), "ok" if r["bytes"] else "warn", icon="limpeza")
        self._caches_bg("Fechando e limpando…" if close else "Limpando…", work, done)

    def show_cache_files(self, a):
        shown = a["files"][:5000]
        text = "Pastas\n" + "\n".join("  " + f for f in a["folders"]) + "\n\nArquivos, do maior para o menor\n" + "\n".join(f"{human(s):>10}  {p}" for s, p in shown)
        if len(a["files"]) > len(shown): text += f"\n\nE mais {len(a['files']) - len(shown)} arquivos menores nessas mesmas pastas."
        self._text_window(f"Cache: {a['name']}", f"{_count(len(a['files']), 'arquivo', 'arquivos')}, {human(a['bytes'])}. É só isto que a limpeza apaga.", text)

    def show_last_receipt(self):
        try:
            with open(list_receipts()[0], encoding="utf-8") as f: text = f.read()
        except (OSError, IndexError): self.toast("O recibo não pôde ser aberto.", "warn"); return
        self._text_window("Último recibo", "O que saiu e o que ficou na última limpeza de cache.", text)

    def _text_window(self, title, intro, text):
        """Janela só de leitura para listas longas (a rolagem é do próprio Text, que aguenta milhares de linhas)."""
        w = tk.Toplevel(self.root); w.title(title); w.configure(bg=C["detail"]); w.transient(self.root)
        self._fit_dialog(w, 900, 640, 560, 380)
        footer = tk.Frame(w, bg=C["sidebar"], height=66); self._dock_footer(footer); footer.pack_propagate(False)
        self.btn(footer, "Fechar", "ghost", w.destroy, big=True).pack(side="right", padx=16, pady=12)
        tk.Label(w, text=title, bg=C["detail"], fg=C["text"], font=(self.font, 16, "bold")).pack(anchor="w", padx=24, pady=(20, 2))
        tk.Label(w, text=intro, bg=C["detail"], fg=C["dim"], font=(self.font, 10)).pack(anchor="w", padx=24, pady=(0, 12))
        area = tk.Frame(w, bg=C["raised"]); area.pack(fill="both", expand=True, padx=24, pady=(0, 16))
        view = tk.Text(area, bg=C["raised"], fg=C["text"], bd=0, highlightthickness=0, font=("Consolas", 9), wrap="none", padx=14, pady=12)
        ys = tk.Scrollbar(area, orient="vertical", command=view.yview); xs = tk.Scrollbar(area, orient="horizontal", command=view.xview)
        view.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        ys.pack(side="right", fill="y"); xs.pack(side="bottom", fill="x"); view.pack(side="left", fill="both", expand=True)
        view.insert("1.0", text); view.configure(state="disabled")
        w.bind("<Escape>", lambda _e: w.destroy()); w.grab_set(); view.focus_set()

    # ================================================================ Limpeza
    CLEAN_TEXT = {"Temporários do usuário": "Sobras dos programas que você usa.", "Temporários do Windows": "Sobras do Windows e de instalações.",
                  "Relatórios de erro": "Registros de travamentos antigos.", "Cache de shaders": "Os jogos refazem, mas podem engasgar na primeira vez."}

    def _scan_cleanup(self):
        self._run_bg("cleanscan", "limpeza", builtin_cleanup_catalog, lambda r, e: setattr(self, "clean_data", r or []))

    def _clean_chosen(self):
        off = self.__dict__.setdefault("_clean_off", {"Cache de shaders"})   # começa desmarcado: apagar causa travadas nos jogos
        return [it for it in getattr(self, "clean_data", None) or () if it["safe"] and it["label"] not in off]

    def page_limpeza(self):
        self.header("Limpeza", "Libera espaço apagando só o que o Windows e os programas refazem.")
        data = getattr(self, "clean_data", None); chosen = self._clean_chosen(); total = sum(it["stats"]["bytes"] for it in chosen)
        if data is None: self._band("b", "Calculando quanto dá para liberar…", "Só lê o tamanho das pastas. Nada é apagado agora.")
        elif total: self._band("g", f"Dá para liberar {human(total)}", "São arquivos temporários. Documentos, fotos, downloads e jogos ficam.", (f"Limpar {human(total)}", "go", self._run_cleanup))
        elif chosen: self._band("g", "Nada para limpar agora", "Os temporários marcados já estão vazios.", ("Calcular de novo", "info", self._scan_cleanup))
        else: self._band("b", "Nenhum item marcado", "Marque abaixo o que você quer limpar.")
        def check(it):
            def make(row):
                var = tk.BooleanVar(value=it in chosen)
                def toggle(*_):
                    (self._clean_off.discard if var.get() else self._clean_off.add)(it["label"]); self.root.after_idle(lambda: self._rerender("limpeza"))
                var.trace_add("write", toggle)
                return CheckBadge(row, var, bg=C["surface"], size=24)
            return make
        safe = [(it["label"], self.CLEAN_TEXT.get(it["label"], ""), [self._act("Detalhes", "details", lambda it=it: self._clean_details(it)), self._size_label(human(it["stats"]["bytes"])), check(it)]) for it in data or () if it["safe"]]
        exe, on, last = running_installed(), bool(SETTINGS.get("auto_clean")), SETTINGS.get("last_auto_clean")
        text = "Toda segunda ao meio-dia. Se o PC estiver desligado, roda na próxima vez que você abrir o PC Turbo." if exe else "Só funciona no PC Turbo instalado. Instale em Restauração."
        if last: text += f"\nÚltima: {str(last.get('at', ''))[:16].replace('T', ' às ')}, {human(last.get('bytes', 0))} liberados."
        safe.append(("Limpar sozinho toda semana", text, ([self._done_label("✓ Ligado")] if on else []) + ([self._act("Desligar" if on else "Ligar", "ghost" if on else "go", lambda: self._set_auto_clean(not on))] if exe else [])))
        caches, space, dups = (getattr(self, k, None) for k in ("caches_result", "space_result", "dups_result"))
        doing = {k: self._flag(k) for k in ("caches", "space", "dups", "dups_del")}; root_dir = os.path.expanduser("~")
        look = [("Cache de navegadores e programas", "Senhas, logins, histórico e favoritos não são tocados.",
                 ([self._act("Ver recibo", "ghost", self.show_last_receipt)] if list_receipts() else []) + [self._act("Procurando…" if doing["caches"] else "Procurar", "info", self.find_caches, doing["caches"])]),
                ("Arquivos duplicados", "Acha cópias iguais numa pasta. As que você marcar vão para a Lixeira.", [self._act("Procurando…" if doing["dups"] else "Escolher pasta", "info", self.find_dups, doing["dups"] or doing["dups_del"])]),
                ("O que ocupa espaço", "As maiores pastas e arquivos da sua pasta de usuário.", [self._act("Analisando…" if doing["space"] else "Analisar", "info",
                 lambda: self._run_bg("space", "limpeza", lambda: analyze_space(root_dir), lambda r, e: setattr(self, "space_result", r)), doing["space"])])]
        # "Limpar arquivos temporários" fica de fora: é o mesmo que a coluna verde já faz.
        visible, hidden = self._split_by_mode([t for t in self.tasks if t.group == "limpeza" and t.id not in ONE_CLICK_CLEANUP])
        self._lanes([(1, [("g", "Limpeza segura", "O Windows e os programas refazem se precisar.", safe)]), (1, [("b", "Achar mais espaço", "Só procura. Você decide depois.", look),
                     ("r", "Atenção", "O PC Turbo não desfaz sozinho.", [self._task_row(t, "r") for t in visible])])])
        # o resultado de cada busca abre embaixo, na largura toda
        self.section_grid([(build, True) for build, show in ((self._build_cache_section, doing["caches"] or caches is not None or getattr(self, "cache_receipt", None)),
                           (self._build_duplicates_section, doing["dups"] or doing["dups_del"] or dups), (self._build_space_section, doing["space"] or space)) if show])
        self._render_hidden_note(self.page.body, hidden)
        tk.Frame(self.page.body, bg=C["bg"], height=24).pack()
        if not getattr(self, "_quiet_render", False) and not self._flag("cleanscan"): self.root.after(360, self._scan_cleanup)

    def _size_label(self, text):
        """Tamanho com largura fixa e alinhado à direita, para os botões Detalhes ficarem na mesma coluna."""
        return lambda row: tk.Label(row, text=text, bg=_bg_of(row), fg=C["text"], font=(self.font, 9, "bold"), width=9, anchor="e")

    def _clean_details(self, it):
        """Antes de limpar, mostra o que será apagado. Cada pasta abre para ver o que tem dentro, até o fim. Só lê, nada é apagado aqui."""
        old = getattr(self, "_clean_card", None)
        if old is not None and old.winfo_exists(): old.destroy()
        bg, host = C["surface"], self.page.master
        card = Card(host, bg=bg, border=C["blue"], radius=18, pad=24, outer_bg=C["bg"]); self._clean_card = card; box = card.content
        tk.Label(box, text="O que vai ser apagado", bg=bg, fg=C["text"], font=(self.font, 15, "bold")).pack(anchor="w")
        sub = tk.Label(box, text=f"{it['label']} — são arquivos temporários. O Windows e os programas refazem quando precisam. Documentos, fotos, downloads e jogos ficam.",
                       bg=bg, fg=C["dim"], font=(self.font, 9), justify="left"); sub.pack(anchor="w", pady=(2, 6)); self.fluid_wrap(sub, box, margin=4)
        tk.Label(box, text=f"{it['stats']['files']} arquivos \u00b7 {human(it['stats']['bytes'])} no total", bg=bg, fg=C["blue"], font=(self.font, 10, "bold")).pack(anchor="w", pady=(2, 2))
        tk.Label(box, text="Clique numa pasta para ver o que tem dentro.", bg=bg, fg=C["faint"], font=(self.font, 9)).pack(anchor="w", pady=(0, 8))
        foot = tk.Frame(box, bg=bg); foot.pack(side="bottom", fill="x", pady=(16, 0))
        scroll = Scrollable(box, bg, slim=True); scroll.pack(fill="both", expand=True); body = scroll.body
        names = []
        def refit():
            if not card.winfo_exists(): return
            card.update_idletasks(); rest_h = card.winfo_reqheight() - scroll.canvas.winfo_reqheight()
            scroll.canvas.configure(height=max(80, min(body.winfo_reqheight(), host.winfo_height() - 60 - rest_h, round(440 * TEXT_SCALE))))
        def add_entries(parent, dir_path, entries, depth):
            for name, size, is_dir in entries:
                row = tk.Frame(parent, bg=bg); row.pack(fill="x", pady=1)
                tk.Label(row, text=human(size), bg=bg, fg=C["dim"], font=(self.font, 9), width=9, anchor="e").pack(side="right", padx=(8, 2))
                if depth: tk.Frame(row, bg=bg, width=depth * 18, height=1).pack(side="left")
                mark = tk.Label(row, text=("\u25b8" if is_dir else "  "), bg=bg, fg=C["blue"] if is_dir else bg, font=(self.font, 9, "bold"), width=2)
                mark.pack(side="left")
                tk.Label(row, text=("\U0001F4C1" if is_dir else "\U0001F4C4"), bg=bg, fg=C["faint"], font=(self.font, 10)).pack(side="left", padx=(0, 8))
                lbl = tk.Label(row, text=name, bg=bg, fg=C["text"] if is_dir else C["dim"], font=(self.font, 10, "bold" if is_dir else "normal"), justify="left", anchor="w")
                lbl.pack(side="left", anchor="w"); names.append(lbl)
                if is_dir:
                    child = os.path.join(dir_path, name); st = {"open": False, "box": None}
                    def toggle(_e=None, row=row, child=child, mark=mark, st=st, parent=parent, depth=depth):
                        if st["box"] is None:
                            st["box"] = tk.Frame(parent, bg=bg)
                            kids = cleanup_entries(child)
                            if kids: add_entries(st["box"], child, kids, depth + 1)
                            else: tk.Label(st["box"], text=" " * (depth + 1) * 2 + "(pasta vazia)", bg=bg, fg=C["faint"], font=(self.font, 9)).pack(anchor="w")
                        if st["open"]: st["box"].pack_forget(); mark.configure(text="\u25b8")
                        else: st["box"].pack(fill="x", after=row); mark.configure(text="\u25be")
                        st["open"] = not st["open"]; refit()
                    for w in (mark, lbl): w.configure(cursor="hand2"); w.bind("<Button-1>", toggle)
        entries = cleanup_entries(it["path"]); shown = entries[:200]
        if not shown: tk.Label(body, text="Nada aqui agora.", bg=bg, fg=C["dim"], font=(self.font, 10)).pack(anchor="w", pady=6)
        else: add_entries(body, it["path"], shown, 0)
        if len(entries) > len(shown):
            tk.Label(body, text=f"e mais {len(entries) - len(shown)} itens\u2026", bg=bg, fg=C["faint"], font=(self.font, 9)).pack(anchor="w", pady=(6, 2))
        close = lambda _e=None: card.destroy()
        self.btn(foot, "Fechar", "ghost", close, big=True).pack(side="right")
        def fit(_e=None):
            if not card.winfo_exists(): return
            width = max(360, min(round(640 * TEXT_SCALE), host.winfo_width() - 40))
            for lbl in names: lbl.configure(wraplength=width - 170)
            refit(); card.place(relx=0.5, rely=0.48, anchor="center", width=width)
        fit(); self._keep_fit("cleandetails", fit); card.lift(); card.focus_set()
        card.bind("<Escape>", close, add="+")
        try: card.grab_set()
        except tk.TclError: pass
        return card

    def _set_auto_clean(self, on):
        if not auto_clean_set(running_exe(), on): self.toast("O Windows não aceitou a tarefa agendada. Veja o Registro.", "warn"); return
        save_settings(auto_clean=on); self.toast("Limpeza semanal ligada." if on else "Limpeza semanal desligada.", "ok", icon="limpeza"); self._rerender("limpeza")

    def _run_cleanup(self):
        if getattr(self, "busy", False): return
        selected = self._clean_chosen()
        names = "\n".join(f"• {it['label']} ({human(it['stats']['bytes'])})" for it in selected)
        if not selected or not messagebox.askyesno(APP, f"Apagar os arquivos temporários?\n\n{names}\n\nEles não voltam, mas são refeitos quando necessário.", parent=self.root): return
        self.busy = True; self.work_popup("Limpando o PC")
        def work():
            removed = freed = 0
            try:
                for index, item in enumerate(selected, 1):
                    self.ui(self.set_status, f"Limpando {item['label']}…", index * 100 / len(selected))
                    count, bytes_freed = purge_dir(item["path"], self.console, item["label"])
                    removed += count; freed += bytes_freed
                self.ui(self.toast, f"Limpeza concluída: {removed} itens removidos e {human(freed)} liberados.", "ok")
            except Exception as ex:
                self.console(f"falha na limpeza rápida: {ex}"); self.ui(self.toast, "Não foi possível concluir a limpeza.", "warn")
            finally:
                self._refresh_space(); self.busy = False; self.ui(self.set_status, "Pronto.", 0); self.ui(self._reread, "cleanscan", self._scan_cleanup)
        threading.Thread(target=work, daemon=True).start()

    def _build_space_section(self, parent):
        box, actions = self._section(parent, "disco", "#1B3350", C["blue"], "O que ocupa espaço",
                                     "Mostra as pastas e os arquivos maiores da sua pasta de usuário. Só lê; você decide o que apagar.", pady=(8, 8))
        busy = self._flag("space"); res = getattr(self, "space_result", None)
        root_dir = os.path.expanduser("~")
        self.btn(actions, "Analisando…" if busy else ("Analisar de novo" if res else "Analisar minha pasta"), "info",
                 lambda: self._run_bg("space", "limpeza", lambda: analyze_space(root_dir), lambda r, e: setattr(self, "space_result", r)), big=True, disabled=busy).pack(side="left")
        if busy: self._note(box, "Lendo as pastas. Leva até meio minuto."); self._skeleton(box); return
        if not res: return
        total = max(1, res["total"])
        self._note(box, f"{human(res['total'])} na sua pasta" + (" (leitura parcial: a pasta é muito grande)" if res["partial"] else ""), C["text"], bold=True)
        bars = tk.Frame(box, bg=C["surface"]); bars.pack(fill="x", padx=(self._indent(box), 0), pady=(6, 0))
        for name, size in res["folders"][:10]:
            r = tk.Frame(bars, bg=C["surface"]); r.pack(fill="x", pady=2)
            tk.Label(r, text=name, bg=C["surface"], fg=C["text"], font=(self.font, 9), width=26, anchor="w").pack(side="left")
            bar = tk.Canvas(r, height=10, bg=C["raised"], highlightthickness=0); bar.pack(side="left", fill="x", expand=True, padx=8)
            pct = size / total
            bar.bind("<Configure>", lambda ev, b=bar, p=pct: (b.delete("all"), b.create_rectangle(0, 0, max(2, ev.width * p), 10, fill=C["blue"], width=0)))
            tk.Label(r, text=human(size), bg=C["surface"], fg=C["dim"], font=("Consolas", 9), width=10, anchor="e").pack(side="right")
        if res["files"]:
            self._note(box, "Maiores arquivos", C["text"], bold=True, pady=(14, 0))
            for size, path in res["files"][:10]:
                self._row(box, os.path.basename(path), [(os.path.dirname(path), None)], human(size), "info",
                          ("Mostrar na pasta", "details", lambda p=path: open_in_explorer(p, select=True)))

    def _build_duplicates_section(self, parent):
        box, actions = self._section(parent, "copias", "#2E1F42", "#B98CFF", "Arquivos duplicados",
                                     "Acha arquivos com o mesmo conteúdo (não só o mesmo nome) numa pasta. As cópias que você marcar vão para a Lixeira: dá para recuperar.")
        busy = self._flag("dups") or self._flag("dups_del"); res = getattr(self, "dups_result", None)
        self.btn(actions, "Procurando…" if self._flag("dups") else "Escolher pasta e procurar", "info", self.find_dups, big=True, disabled=busy).pack(side="left", padx=(0, 12))
        sel = self.__dict__.setdefault("_dups_sel", set())
        if res and res["groups"]:
            self.btn(actions, f"Mandar para a Lixeira ({len(sel)})", "danger_ghost", self.trash_dups, big=True, disabled=busy or not sel).pack(side="left")
        if self._flag("dups"): self._note(box, f"Procurando em {getattr(self, '_dups_root', '')}. Pastas grandes levam até 1 minuto."); self._skeleton(box); return
        if not res: return
        if not res["groups"]: self._note(box, "Nenhum arquivo duplicado (a partir de 1 MB) nessa pasta.", C["ok"], bold=True); return
        self._note(box, f"{len(res['groups'])} grupos de arquivos iguais, {human(res['waste'])} em cópias" + (" (leitura parcial)" if res["partial"] else "")
                   + ". Marque as cópias que quer apagar; pelo menos uma de cada grupo sempre fica.", C["text"], bold=True)
        for g in res["groups"][:15]:
            grp = tk.Frame(box, bg=C["raised"]); grp.pack(fill="x", padx=(self._indent(box), 0), pady=(8, 0))
            tk.Label(grp, text=f"{human(g['size'])} cada · {len(g['paths'])} cópias", bg=C["raised"], fg=C["dim"], font=(self.font, 9, "bold")).pack(anchor="w", padx=14, pady=(8, 2))
            for p in g["paths"]:
                row = tk.Frame(grp, bg=C["raised"]); row.pack(fill="x", padx=(10, 14), pady=2)
                var = tk.BooleanVar(value=p in sel)
                def toggle(*_, p=p, v=var, paths=g["paths"]):
                    if v.get() and all(x in self._dups_sel or x == p for x in paths):
                        v.set(False); self.toast("Pelo menos uma cópia de cada grupo fica.", "info"); return
                    (self._dups_sel.add if v.get() else self._dups_sel.discard)(p); self.root.after_idle(lambda: self._rerender("limpeza"))
                var.trace_add("write", toggle)
                CheckBadge(row, var, bg=C["raised"], size=22).pack(side="left", padx=(0, 10))
                tk.Label(row, text=p, bg=C["raised"], fg=C["text"], font=(self.font, 9), anchor="w").pack(side="left")
            tk.Frame(grp, bg=C["raised"], height=6).pack()

    def find_dups(self):
        start = os.path.join(os.path.expanduser("~"), "Downloads")
        folder = filedialog.askdirectory(parent=self.root, title="Escolha a pasta para procurar duplicados", initialdir=start if os.path.isdir(start) else os.path.expanduser("~"))
        if not folder: return
        self._dups_root = folder; self._dups_sel = set()
        self._run_bg("dups", "limpeza", lambda: find_duplicates(folder), lambda r, e: setattr(self, "dups_result", r))

    def trash_dups(self):
        res = getattr(self, "dups_result", None)
        if not res: return
        chosen = []
        for g in res["groups"]: chosen += safe_to_remove(g["paths"], [p for p in g["paths"] if p in self._dups_sel])
        if not chosen: return
        if not messagebox.askyesno(APP, f"Mandar {len(chosen)} {'arquivo' if len(chosen) == 1 else 'arquivos'} para a Lixeira?\n\nDá para recuperar pela Lixeira enquanto ela não for esvaziada.", parent=self.root): return
        def done(n, err):
            self.toast(f"{n or 0} {'arquivo foi' if n == 1 else 'arquivos foram'} para a Lixeira.", "ok" if n else "warn")
            self.dups_result = None; self._dups_sel = set()
            root = getattr(self, "_dups_root", None)
            if root: self._run_bg("dups", "limpeza", lambda: find_duplicates(root), lambda r, e: setattr(self, "dups_result", r))
        self._run_bg("dups_del", "limpeza", lambda: send_to_recycle_bin(chosen), done)

    # ================================================================ PC Turbo neste PC
    def _self_rows(self):
        """Linhas do "PC Turbo neste PC", na Restauração: instalar e atualizar."""
        exe = running_exe(); busy = self._flag("upd_check") or self._flag("upd_apply"); st = getattr(self, "update_state", None) or {}; rows = []
        if exe and not running_installed(): rows.append(("Instalar neste PC", "Fica no Menu Iniciar e em Configurações > Aplicativos.", [self._act("Instalar", "go", self.install_self)]))
        if not exe: text = "Instalar e atualizar sozinho funcionam no PC_Turbo_6.exe. Aqui o programa está rodando pelo Python."
        elif not update_url(): text = "A atualização automática ainda não está ligada."
        else: text = "Procura no endereço oficial do PC Turbo e confere a assinatura antes de instalar."
        text = {"none": "Você está na versão mais nova.", "error": f"Não deu para procurar: {st.get('error')}", "available": f"Versão {st.get('version')} disponível. {st.get('notes', '')}"}.get(st.get("state"), text)
        controls = []
        if update_url():
            controls.append(self._act("Procurando…" if self._flag("upd_check") else "Procurar", "info", self.check_self_update, busy))
            if st.get("state") == "available": controls.append(self._act("Atualizando…" if self._flag("upd_apply") else f"Atualizar para {st['version']}", "go", self.apply_update, busy))
        return rows + [("Versão nova", text, controls)]

    def check_self_update(self, quiet=False):
        def done(st, err):
            self.update_state = st or {"state": "error", "error": str(err)}
            if st and st.get("state") == "available":
                if not quiet: self.toast(f"Versão {st['version']} do PC Turbo disponível em Restauração.", "info")
                if self.current_page != "restauracao": self.nav["restauracao"].set_badge(True)
                if quiet and getattr(self, "_update_popup_shown", None) != st["version"]:   # ao abrir: aviso no meio da tela (no lugar da notificação)
                    self._update_popup_shown = st["version"]; self._update_popup(st)
        if quiet:
            threading.Thread(target=lambda: self.ui(done, check_update(), None), daemon=True).start()
        else:
            self._run_bg("upd_check", "restauracao", check_update, done)

    def _update_popup(self, st):
        """Aviso de versão nova ao abrir: cartão arredondado com o que mudou e o botão para instalar ali mesmo.
        Verde = instalar (algo bom, que conclui); neutro = deixar para depois."""
        if self._card_open(): self.root.after(3000, lambda: self._update_popup(st)); return   # não cobre quem está escrevendo um relato
        old = getattr(self, "_upd_card", None)
        if old is not None:
            try: old.destroy()
            except tk.TclError: pass
        bg = C["surface"]
        card = Card(self.page.master, bg=bg, border=C["ok"], radius=18, pad=24, outer_bg=C["bg"]); self._upd_card = card
        box = card.content
        logo = asset_img("logo_64.png")
        if logo: tk.Label(box, image=logo, bg=bg).pack(pady=(0, 10))
        head = tk.Frame(box, bg=bg); head.pack(fill="x")
        if not logo: self.icon_chip(head, "atualizar", "#123528", C["ok"], size=44).pack(side="left", padx=(0, 14))
        tt = tk.Frame(head, bg=bg); tt.pack(side="left", fill="x", expand=True)
        tk.Label(tt, text="Versão nova do PC Turbo", bg=bg, fg=C["text"], font=(self.font, 15, "bold")).pack(anchor="w")
        tk.Label(tt, text="Está pronta para instalar, sem perder nada do que você já configurou.", bg=bg, fg=C["dim"], font=(self.font, 9)).pack(anchor="w", pady=(2, 0))
        vers = tk.Frame(box, bg=bg); vers.pack(anchor="w", pady=(16, 4))
        StatusBadge(vers, f"Você tem a {VERSION}", bg=bg, fill=C["raised"], fg=C["dim"], outline=C["border"], height=26).pack(side="left")
        tk.Label(vers, text="→", bg=bg, fg=C["faint"], font=(self.font, 12, "bold")).pack(side="left", padx=8)
        StatusBadge(vers, f"Nova: {st['version']}", bg=bg, fill="#123528", fg=C["ok_hi"], outline=C["ok"], height=26).pack(side="left")
        notes = [n for n in str(st.get("notes") or "").splitlines() if n.strip() and "página de versões" not in n]
        if notes:
            tk.Label(box, text="O que tem de novo", bg=bg, fg=C["text"], font=(self.font, 10, "bold")).pack(anchor="w", pady=(12, 4))
            for n in notes[:4]:
                row = tk.Frame(box, bg=bg); row.pack(fill="x", pady=2)
                tk.Label(row, text="•", bg=bg, fg=C["ok"], font=(self.font, 10, "bold")).pack(side="left", anchor="n", padx=(2, 8))
                tk.Label(row, text=n, bg=bg, fg=C["dim"], font=(self.font, 9), wraplength=380, justify="left").pack(side="left", anchor="w")
        tk.Label(box, text="Leva menos de um minuto: o PC Turbo baixa, confere o arquivo e abre de novo sozinho.", bg=bg, fg=C["faint"],
                 font=(self.font, 9), wraplength=420, justify="left").pack(anchor="w", pady=(14, 0))
        foot = tk.Frame(box, bg=bg); foot.pack(fill="x", pady=(16, 0))
        self.btn(foot, "Instalar agora", "go", lambda: (card.destroy(), self.apply_update(confirm=False)), big=True).pack(side="right")
        self.btn(foot, "Depois", "ghost", card.destroy, big=True).pack(side="right", padx=(0, 10))
        card.place(relx=0.5, rely=0.45, anchor="center", width=480); card.lift()

    def apply_update(self, confirm=True):
        st = getattr(self, "update_state", None); exe = running_exe()
        if not st or st.get("state") != "available" or not exe: return
        if self.busy: self.toast("Aguarde a tarefa atual terminar.", "info"); return
        if confirm and not messagebox.askyesno(APP, f"Atualizar o PC Turbo para a versão {st['version']}?\n\nO arquivo baixado é conferido (SHA-256) antes de trocar. O programa fecha e abre de novo sozinho.", parent=self.root): return
        def work():
            lock = install_update(download_verified(st), st["sha256"], exe)
            for key in (UNINSTALL_KEY, UNINSTALL_KEY + "_is1"):   # Configurações > Aplicativos mostra a versão nova
                if run(["reg", "query", key], timeout=15)[0] == 0: reg_set(key, "DisplayVersion", "sz", st["version"])
            return lock
        def done(lock, err):
            if not lock:
                self.update_state = {"state": "error", "error": str(err)}; self.toast(f"A atualização não foi feita: {err}", "err"); return
            write_log(f"atualizado para {st['version']}")
            # Abre ainda trancado, e este só sai depois que a versão nova já abriu e se trancou sozinha.
            try: relaunch(lock.path, "--after-update --fresh")   # --fresh: abre uma vez só, sem procurar o arquivo de novo
            finally: self.root.withdraw(); self._update_lock = lock; self.root.after(3000, self.root.destroy)
        self._run_bg("upd_apply", "restauracao", work, done)

    def install_self(self):
        if not messagebox.askyesno(APP, "Instalar o PC Turbo neste PC?\n\nEle vai para Arquivos de Programas (só administrador consegue trocar o programa ali), "
                                   "ganha atalho no Menu Iniciar e aparece em Configurações > Aplicativos para desinstalar.", parent=self.root):
            save_settings(install_declined=True); return
        desk = messagebox.askyesno(APP, "Criar um atalho na Área de Trabalho também?", parent=self.root)
        ok, msg = install_app(desk, self.console)
        if not ok: messagebox.showwarning(APP, msg, parent=self.root); return
        if messagebox.askyesno(APP, msg + "\n\nAbrir a versão instalada agora? (esta janela fecha)", parent=self.root):
            relaunch(os.path.join(INSTALL_DIR, EXE_NAME)); self.root.after(300, self.root.destroy)
        else:
            self._rerender("restauracao")

    # ------------------------------------------------------------ programas pesados agora (Painel)
    def _build_top_processes(self, parent):
        wrap = tk.Frame(parent, bg=C["bg"]); wrap.pack(fill="x", padx=34, pady=(4, 4))
        card = Card(wrap, bg=C["surface"], hover_border=C["ember"], pad=14, outer_bg=C["bg"]); card.pack(fill="x")
        box = card.content
        tk.Label(box, text="Programas pesados agora", bg=C["surface"], fg=C["text"], font=(self.font, 10, "bold")).pack(anchor="w")
        note = tk.Label(box, text="Atualiza a cada 3 segundos. Fechar encerra o programa na hora: o que não foi salvo nele se perde.",
                        bg=C["surface"], fg=C["faint"], font=(self.font, 9), justify="left")
        note.pack(anchor="w", pady=(2, 8)); self.fluid_wrap(note, box, margin=4)
        cols = tk.Frame(box, bg=C["surface"]); cols.pack(fill="x")
        tp = {"cpu": [], "mem": []}
        for kind, title in (("cpu", "Mais processador"), ("mem", "Mais memória")):
            col = tk.Frame(cols, bg=C["surface"]); col.pack(side="left", fill="both", expand=True, padx=(0, 12 if kind == "cpu" else 0))
            tk.Label(col, text=title, bg=C["surface"], fg=C["dim"], font=(self.font, 9, "bold")).pack(anchor="w", pady=(0, 4))
            for i in range(5):
                row = tk.Frame(col, bg=C["raised"]); row.pack(fill="x", pady=2)
                icon = tk.Canvas(row, width=22, height=22, bg=C["raised"], highlightthickness=0); icon.pack(side="left", padx=(10, 8), pady=5)
                name = tk.Label(row, text="Medindo…" if i == 0 else "", bg=C["raised"], fg=C["text"], font=(self.font, 9), anchor="w")
                name.pack(side="left", fill="x", expand=True)
                r = {"icon": icon, "name": name, "g": None}
                r["bar"] = tk.Frame(row, height=3, bg=C["raised"])   # barrinha do consumo, no pé da linha
                r["btn"] = self.btn(row, "Fechar", "danger_ghost", lambda r=r: self._close_proc(r["g"]), height=24, padx=10, disabled=True)
                r["val"] = tk.Label(row, text="", bg=C["raised"], fg=C["ember"] if kind == "cpu" else C["ok"], font=(self.font, 9, "bold"), width=8, anchor="e")
                r["val"].pack(side="right")
                tp[kind].append(r)
        self._topproc = tp
        self._start_top_processes()

    def _start_top_processes(self):
        t = getattr(self, "_topproc_thread", None)
        if t and t.is_alive(): return
        if not hasattr(self, "_proc_icons"): self._proc_icons, self._proc_photos = {}, {}
        def loop():
            prev, t_prev, ncpu, me = {}, None, os.cpu_count() or 1, os.getpid()
            while True:
                if getattr(self, "current_page", "") != "painel" or not getattr(self, "_topproc", None):
                    prev, t_prev = {}, None; time.sleep(1); continue
                rows = read_processes(); now = time.monotonic()
                if rows is not None:
                    groups, prev = group_processes(rows, prev, (now - t_prev) if t_prev else 0, ncpu, me); t_prev = now
                    by_cpu, by_mem = top_processes(groups)
                    for g in by_cpu + by_mem:   # ícone do .exe, extraído uma vez por programa
                        if g["path"] and g["path"] not in self._proc_icons: self._proc_icons[g["path"]] = icon_png_for_file(g["path"])
                    self.ui(self._render_top_processes, by_cpu, by_mem)
                time.sleep(3)
        self._topproc_thread = threading.Thread(target=loop, daemon=True); self._topproc_thread.start()

    def _proc_photo(self, g):
        png = self._proc_icons.get(g["path"]) if g["path"] else ""
        if not png: return None
        if png not in self._proc_photos:
            try:
                self._proc_photos[png] = fit_icon(tk.PhotoImage(file=png), 22)
            except tk.TclError: self._proc_photos[png] = None
        return self._proc_photos[png]

    def _render_top_processes(self, by_cpu, by_mem):
        tp = getattr(self, "_topproc", None)
        if not tp or not tp["cpu"][0]["name"].winfo_exists(): return
        heat = ("#FB7185", "#F97316", "#FFC246", "#FFC246", "#FFC246")   # quem pesa mais fica mais quente
        for kind, items in (("cpu", by_cpu), ("mem", by_mem)):
            top = max([g["cpu" if kind == "cpu" else "mem"] for g in items] or [0]) or 1
            for i, r in enumerate(tp[kind]):
                g = items[i] if i < len(items) else None; r["g"] = g; c = r["icon"]; c.delete("all")
                if not g:
                    r["name"].configure(text="Medindo…" if i == 0 and kind == "cpu" else ""); r["val"].configure(text=""); r["btn"].pack_forget()
                    r["bar"].place_forget(); continue
                v = g["cpu" if kind == "cpu" else "mem"]
                r["bar"].configure(bg=heat[i]); r["bar"].place(relx=0, rely=1.0, anchor="sw", relwidth=max(0.03, v / top), height=3)
                r["val"].configure(fg=heat[i])
                if not r["btn"].winfo_ismapped(): r["btn"].pack(side="right", padx=(6, 8), before=r["val"])   # linha vazia não mostra botão
                r["name"].configure(text=g["label"] + (f"  ({len(g['pids'])})" if len(g["pids"]) > 1 else ""))
                r["val"].configure(text=f"{g['cpu']:.1f}%" if kind == "cpu" else fmt_mem(g["mem"]))
                r["btn"].set_enabled(not g["protected"])
                img = self._proc_photo(g)
                if img: c.create_image(11, 11, image=img)
                else:
                    c.create_polygon(_round_pts(1, 1, 21, 21, 6), smooth=True, fill=C["border"], outline="")
                    c.create_text(11, 11, text=g["label"][:1].upper(), fill=C["dim"], font=(self.font, 9, "bold"))

    def _close_proc(self, g):
        if not g or g["protected"]: return
        n = len(g["pids"])
        if not messagebox.askyesno(APP, f"Fechar {g['label']}{f' ({n} processos)' if n > 1 else ''}?\n\nO programa é encerrado na hora: o que não foi salvo nele se perde.", parent=self.root): return
        def work():
            code, out = kill_processes(g["pids"])
            self.console(f"fechar {g['name']} ({n}): código {code} {str(out or '').strip()[:200]}")
            if code:   # o taskkill reclama dos processos que já caíram junto com o principal: vale o que sobrou
                time.sleep(1); rows = read_processes()
                if rows is not None and not {r["id"] for r in rows if r["name"].lower() == g["name"].lower()} & set(g["pids"]): code = 0
            self.toast(f"{g['label']} foi fechado." if code == 0 else f"Não deu para fechar tudo de {g['label']}. Veja o Registro.", "ok" if code == 0 else "warn")
        threading.Thread(target=work, daemon=True).start()

    # ------------------------------------------------------------ novidades da versão
    def _show_whats_new(self):
        """Depois de atualizar, mostra o que mudou (do CHANGELOG que vai dentro do .exe). Instalação nova não mostra nada."""
        last = SETTINGS.get("last_seen_version")
        if last != VERSION: save_settings(last_seen_version=VERSION)
        if not last:   # versões até a 6.1.8 não gravavam: só sabemos que atualizou pelo --after-update
            if "--after-update" not in sys.argv: return
            last = "0"
        if version_tuple(last) >= version_tuple(VERSION): return
        sections = changelog_since(self._read_changelog(), last, VERSION)
        if last == "0": sections = sections[:1]
        if sections: self._whats_new_dialog(sections)

    def _read_changelog(self):
        try:
            with open(resource_path("CHANGELOG.md"), encoding="utf-8") as fh: return fh.read()
        except OSError: return ""

    # ================================================================ Sobre
    def page_sobre(self):
        self.header("Sobre", "A versão do programa e um canal direto com quem faz.")
        S = C["surface"]
        card = Card(self.page.body, bg=S, pad=20, outer_bg=C["bg"]); card.pack(fill="x", padx=34, pady=(16, 6)); box = card.content
        who = tk.Frame(box, bg=S); who.pack(side="right", padx=(16, 4))
        line = tk.Frame(who, bg=S); line.pack()
        tk.Label(line, text="Criado por:", bg=S, fg=C["dim"], font=(self.font, 10)).pack(side="left")
        name = tk.Label(line, text="Erick_cs", bg=S, fg=C["text"], font=(self.font, 10, "bold"), cursor="hand2"); name.pack(side="left", padx=(5, 0))
        photo = tk.Label(who, image=asset_img("autor_56.png" if TEXT_SCALE >= 1.2 else "autor_44.png") or "", bg=S, bd=0, cursor="hand2"); photo.pack(pady=(8, 0))
        for w in (name, photo): w.bind("<Button-1>", lambda _e: self._open_author()); Tooltip(w, "Abre o perfil no GitHub")
        keyboard_focusable(name, lambda _e=None: self._open_author(), S)
        tk.Label(box, image=asset_img("logo_46.png") or "", bg=S, bd=0).pack(side="left", padx=(2, 16))
        side = tk.Frame(box, bg=S); side.pack(side="left", fill="x", expand=True)
        tk.Label(side, text=APP, bg=S, fg=C["text"], font=(self.font, 16, "bold")).pack(anchor="w")
        sub = tk.Label(side, text=f"Versão {VERSION}, gratuito e de código aberto", bg=S, fg=C["dim"], font=(self.font, 10), justify="left"); sub.pack(anchor="w", pady=(3, 0)); self.fluid_wrap(sub, side, margin=4)
        host = tk.Frame(self.page.body, bg=C["bg"]); host.pack(fill="x", padx=28, pady=(0, 24)); host.grid_columnconfigure((0, 1), weight=1, uniform="about")
        for i, (title, desc, text, cmd) in enumerate((
                ("Relatar problema", "Algo deu errado? Conte o que aconteceu.", "Relatar problema", self._report_dialog),
                ("Novidades", "O que mudou em cada versão.", "Ver novidades", self._all_news))):
            c = Card(host, bg=S, pad=20, outer_bg=C["bg"]); c.grid(row=0, column=i, sticky="nsew", padx=6, pady=6)
            tk.Label(c.content, text=title, bg=S, fg=C["text"], font=(self.font, 13, "bold")).pack(anchor="w")
            lbl = tk.Label(c.content, text=desc, bg=S, fg=C["dim"], font=(self.font, 10), justify="left"); lbl.pack(anchor="w", pady=(4, 14)); self.fluid_wrap(lbl, c.content, margin=4)
            self.btn(c.content, text, "info", cmd).pack(anchor="w")

    def _open_author(self):
        """Pelo Explorer, como em open_in_explorer: o navegador não herda o administrador."""
        if not IS_WIN: return
        try: subprocess.Popen([tool_path("explorer"), REPO_URL.rsplit("/", 1)[0]])
        except OSError: self.toast("Não deu para abrir o navegador.", "warn")

    def _all_news(self):
        sections = changelog_since(self._read_changelog(), "0", VERSION)[:10]
        if sections: self._whats_new_dialog(sections, "Novidades do PC Turbo", "O que mudou nas últimas versões, da mais nova para a mais antiga.")
        else: self.toast("A lista de novidades não pôde ser aberta.", "warn")

    def _keep_fit(self, key, fit):
        """Refaz o tamanho do cartão aberto quando a janela muda. Um só bind, para não acumular a cada abertura."""
        fits = self.__dict__.setdefault("_card_fits", {})
        if not fits: self.page.master.bind("<Configure>", lambda _e: [f() for f in list(fits.values())], add="+")
        fits[key] = fit

    def _report_dialog(self):
        """Cartão arredondado como o de novidades, mas preso: enquanto está aberto, o resto do programa não recebe clique."""
        if self._card_open("_report_card"): return self._report_card
        bg, host = C["surface"], self.page.master
        card = Card(host, bg=bg, border=C["blue"], radius=18, pad=24, outer_bg=C["bg"]); self._report_card = card; box = card.content
        logo = tk.Label(box, image=asset_img("logo_64.png") or "", bg=bg); logo.pack(pady=(0, 8))
        head = tk.Label(box, text="Relatar problema", bg=bg, fg=C["text"], font=(self.font, 15, "bold")); head.pack(anchor="w")
        tip = tk.Label(box, text="Conte o que aconteceu. Não escreva senhas nem documentos.", bg=bg, fg=C["dim"], font=(self.font, 9), justify="left"); tip.pack(anchor="w", pady=(2, 10)); self.fluid_wrap(tip, box, margin=4)
        foot = tk.Frame(box, bg=bg); foot.pack(side="bottom", fill="x", pady=(12, 0))
        info_row = tk.Frame(box, bg=bg); info_row.pack(side="bottom", fill="x", pady=(6, 0))
        field = dict(bg=C["bg"], fg=C["text"], insertbackground=C["text"], relief="flat", bd=0, highlightthickness=1, highlightbackground=C["border"], highlightcolor=C["blue"], font=(self.font, 11))
        saved = getattr(self, "_report_draft", ("", ""))
        tk.Label(box, text="Seu nome", bg=bg, fg=C["text"], font=(self.font, 10, "bold")).pack(anchor="w", pady=(0, 4))
        name_var = tk.StringVar(card, value=saved[0]); name_box = tk.Frame(box, bg=C["bg"], highlightthickness=1, highlightbackground=C["border"]); name_box.pack(fill="x")
        name = tk.Entry(name_box, textvariable=name_var, **{**field, "highlightthickness": 0}); name.pack(fill="x", padx=10, ipady=7)   # o campo do Tk não tem margem interna: a moldura faz esse papel
        tk.Label(box, text="O que aconteceu", bg=bg, fg=C["text"], font=(self.font, 10, "bold")).pack(anchor="w", pady=(10, 4))
        text = tk.Text(box, wrap="word", height=3, width=20, padx=10, pady=8, undo=True, **field); text.pack(fill="both", expand=True); text.insert("1.0", saved[1]); text.edit_reset()
        # O exemplo é um rótulo por cima, não texto da caixa: assim não vai no relato nem volta com Ctrl+Z.
        hint = tk.Label(text, text="Ex.: cliquei em Limpar e a tela fechou", bg=C["bg"], fg=C["faint"], font=(self.font, 11), cursor="xterm", bd=0, padx=0, pady=0); hint.bind("<Button-1>", lambda _e: text.focus_set())
        count = tk.Label(info_row, bg=bg, fg=C["faint"], font=(self.font, 9)); count.pack(side="right", anchor="n")
        info = tk.Label(info_row, text="Vão junto o seu nome e a versão do PC Turbo e do Windows. O serviço de entrega (Web3Forms) pode registrar o seu endereço IP.", bg=bg, fg=C["faint"], font=(self.font, 9), justify="left")
        info.pack(side="left"); self.fluid_wrap(info, info_row, margin=100)
        status = tk.Label(foot, text="", bg=bg, fg=C["dim"], font=(self.font, 10), justify="left"); state = {"busy": False, "bad": None}
        typed = lambda: text.get("1.0", "end-1c")
        def say(msg, color=C["dim"], bad=None):
            status.configure(text=msg, fg=color)
            state["bad"] = bad; paint()
            if bad is not None: bad.focus_set()
        def paint(focus=None):
            """Moldura: amarela no campo com problema, azul no que está em uso."""
            edge = C["warn"] if state["bad"] is name else C["blue"] if focus is name or (focus is None and card.focus_get() is name) else C["border"]
            name_box.configure(highlightbackground=edge, highlightcolor=edge)
            text.configure(**{k: C["warn"] if state["bad"] is text else c for k, c in (("highlightbackground", C["border"]), ("highlightcolor", C["blue"]))})
        def changed(_e=None):
            if not text.edit_modified(): return
            if len(typed()) > REPORT_MAX: text.delete(f"1.0+{REPORT_MAX}c", "end"); text.edit_reset()   # sem isso o Ctrl+Z traria o excesso de volta, para sempre
            n = len(typed()); count.configure(text=f"{min(n, REPORT_MAX)} de {REPORT_MAX}"); say("")
            if n: hint.place_forget()
            else: hint.place(x=11, y=9, bordermode="outside")
            text.edit_modified(False)
        def paste(_e=None):
            """Cola só o que cabe: um texto enorme inteiro na caixa travava a tela."""
            try: clip = text.clipboard_get()
            except tk.TclError: return "break"   # imagem ou nada copiado
            if text.tag_ranges("sel"): text.delete("sel.first", "sel.last")
            text.insert("insert", clip[:max(0, REPORT_MAX - len(typed()))].replace("\r\n", "\n").replace("\x00", "")); text.see("insert"); return "break"
        def name_changed(*_):
            if len(name_var.get()) > REPORT_NAME_MAX: name_var.set(name_var.get()[:REPORT_NAME_MAX])
            say("")
        def close(_e=None):
            if state["busy"]: return "break"
            self._report_draft = (name_var.get(), typed()); card.destroy(); return "break"   # reabrir traz de volta o que foi escrito
        def send(_e=None):
            if state["busy"]: return "break"
            try: report_name(name_var.get())
            except ValueError as ex: say(str(ex), C["warn"], name); return "break"
            try: fields = build_problem_report(name_var.get(), typed())
            except ValueError as ex: say(str(ex), C["warn"], text); return "break"
            if time.monotonic() - getattr(self, "_report_at", -60) < 60: say("Você acabou de enviar um relato. Espere um minuto.", C["warn"]); return "break"
            say(""); state["busy"] = True; started = time.monotonic(); ended = [False]
            # Cobre a caixa inteira: enquanto envia, não dá para clicar em Enviar de novo nem mexer no texto.
            veil = tk.Frame(box, bg=bg); veil.place(x=0, y=0, relwidth=1, relheight=1); veil.lift(); veil.focus_set()
            pop = tk.Frame(veil, bg=bg); pop.place(relx=.5, rely=.5, anchor="center")
            Spinner(pop, bg, size=32, color=C["blue"]).pack()
            tk.Label(pop, text="Enviando seu relato…", bg=bg, fg=C["text"], font=(self.font, 13, "bold")).pack(pady=(12, 2))
            tk.Label(pop, text="Só um instante.", bg=bg, fg=C["dim"], font=(self.font, 10)).pack()
            for seq in ("<Tab>", "<Shift-Tab>"): veil.bind(seq, lambda _e: "break")
            def done(ok):
                if ended[0]: return   # a resposta e o prazo podem chegar os dois: vale o primeiro
                left = 0.8 - (time.monotonic() - started)   # o aviso fica tempo de ser lido, em vez de piscar
                if left > 0: self.root.after(int(left * 1000) + 1, lambda: done(ok)); return
                ended[0] = True; state["busy"] = False; alive = card.winfo_exists()
                if ok:
                    self._report_at = time.monotonic(); self._report_draft = (fields["Nome"], ""); self.toast("Relato enviado. Obrigado por avisar!", "ok")
                    if alive: card.destroy()
                elif alive: veil.destroy(); say("Não foi enviado. Confira a internet e tente de novo.", C["risk"]); text.focus_set()   # o texto fica na caixa
            self.root.after(45000, lambda: done(False))   # prazo final: o "Enviando" nunca fica preso
            threading.Thread(target=lambda: self.ui(done, send_problem_report(fields)), daemon=True).start()
            return "break"
        go = self.btn(foot, "Enviar", "go", send, big=True); go.pack(side="right", padx=(8, 0))
        cancel = self.btn(foot, "Cancelar", "ghost", close, big=True); cancel.pack(side="right")
        status.pack(side="left"); self.fluid_wrap(status, foot, margin=250, minimum=120)
        text.bind("<<Modified>>", changed); text.bind("<<Paste>>", paste); name_var.trace_add("write", name_changed); name.bind("<FocusIn>", lambda _e: paint(name), add="+"); name.bind("<FocusOut>", lambda _e: paint(text), add="+"); name.bind("<Return>", lambda _e: (text.focus_set(), "break")[1])
        order = [name, text, cancel, go]   # o Tab dá a volta dentro do cartão, sem ir para a tela de trás
        def step(i, d): return lambda _e: (order[(i + d) % 4].focus_set(), "break")[1]
        for i, w in enumerate(order): w.bind("<Tab>", step(i, 1)); w.bind("<Shift-Tab>", step(i, -1))
        for w in (card, *order): w.bind("<Escape>", close, add="+")
        def fit(_e=None):
            if not card.winfo_exists(): return
            room = host.winfo_height() - 24
            if room < 560 * TEXT_SCALE: logo.pack_forget()   # janela baixa: o espaço vai para a caixa de texto
            elif not logo.winfo_manager(): logo.pack(pady=(0, 8), before=head)
            card.place(relx=0.5, rely=0.5, anchor="center", width=max(360, min(round(600 * TEXT_SCALE), host.winfo_width() - 40)), height=min(round(620 * TEXT_SCALE), room))
        text.edit_modified(True); changed(); fit(); self._keep_fit("report", fit); card.lift(); card.update_idletasks()
        try: card.grab_set()
        except tk.TclError: pass   # janela minimizada: abre sem prender
        (text if name_var.get() else name).focus_set()
        return card

    def _whats_new_dialog(self, sections, title=None, intro=None):
        """Mesmo cartão arredondado do aviso de versão nova (_update_popup), com a lista rolando dentro."""
        old = getattr(self, "_news_card", None)
        if old is not None and old.winfo_exists(): old.destroy()
        bg, host = C["surface"], self.page.master
        card = Card(host, bg=bg, border=C["ok"], radius=18, pad=24, outer_bg=C["bg"]); self._news_card = card; box = card.content
        logo = asset_img("logo_64.png")
        if logo: tk.Label(box, image=logo, bg=bg).pack(pady=(0, 10))
        tk.Label(box, text=title or f"O que há de novo na versão {VERSION}", bg=bg, fg=C["text"], font=(self.font, 15, "bold")).pack(anchor="w")
        sub = tk.Label(box, text=intro or "O PC Turbo foi atualizado. Veja o que mudou:", bg=bg, fg=C["dim"], font=(self.font, 9), justify="left"); sub.pack(anchor="w", pady=(2, 10)); self.fluid_wrap(sub, box, margin=4)
        foot = tk.Frame(box, bg=bg); foot.pack(side="bottom", fill="x", pady=(16, 0))
        scroll = Scrollable(box, bg, slim=True); scroll.pack(fill="both", expand=True); body = scroll.body
        clean = lambda s: s.replace("**", "").replace("`", ""); wrapped = []
        for i, (ver, lines) in enumerate(sections):
            keep, out = True, []
            for ln in lines:   # "Projeto" é assunto de quem desenvolve (GitHub, testes): não aparece para quem usa
                st = ln.strip()
                if st.startswith("**") and st.endswith("**"): keep = clean(st).lower() != "projeto"
                if keep: out.append(st)
            if len(sections) > 1:
                StatusBadge(body, f"Versão {ver}", bg=bg, fill="#123528" if i == 0 else C["raised"], fg=C["ok_hi"] if i == 0 else C["dim"], outline=C["ok"] if i == 0 else C["border"], height=26).pack(anchor="w", pady=(14 if i else 2, 2))
            for st in out:
                if st.startswith("**") and st.endswith("**"):
                    tk.Label(body, text=clean(st), bg=bg, fg=C["text"], font=(self.font, 10, "bold")).pack(anchor="w", pady=(8, 2))
                else:
                    row = tk.Frame(body, bg=bg); row.pack(fill="x", pady=2)
                    tk.Label(row, text="•", bg=bg, fg=C["ok"], font=(self.font, 10, "bold")).pack(side="left", anchor="n", padx=(2, 8))
                    lbl = tk.Label(row, text=clean(st.lstrip("-* ").strip()), bg=bg, fg=C["dim"], font=(self.font, 10), justify="left"); lbl.pack(side="left", anchor="w"); wrapped.append(lbl)
        close = lambda _e=None: card.destroy()
        ok = self.btn(foot, "Entendi", "go", close, big=True); ok.pack(side="right")
        def fit(_e=None):
            """Altura do conteúdo, até onde a janela deixa: o botão nunca sai da tela."""
            if not card.winfo_exists(): return
            width = max(360, min(round(600 * TEXT_SCALE), host.winfo_width() - 40))
            for lbl in wrapped: lbl.configure(wraplength=width - 100)
            card.update_idletasks(); rest = card.winfo_reqheight() - scroll.canvas.winfo_reqheight()
            scroll.canvas.configure(height=max(80, min(body.winfo_reqheight(), host.winfo_height() - 60 - rest, round(400 * TEXT_SCALE))))
            card.place(relx=0.5, rely=0.48, anchor="center", width=width)
        fit(); self._keep_fit("news", fit); card.lift(); card.focus_set()
        for w in (card, ok): w.bind("<Escape>", close, add="+")

    def _check_health_alerts(self):
        """Ao abrir, em segundo plano: disco, espaço livre e Defender. O que piorou acende a bolinha da tela certa."""
        def work():
            try: disks = read_disk_health()
            except Exception: disks = None
            try: defender = read_defender()
            except Exception: defender = None
            return disks, read_space(), defender
        def done(res):
            disks, space, defender = res
            if disks is not None and getattr(self, "disk_health", None) is None: self.disk_health = disks   # a tela já abre com a leitura
            if defender is not None and getattr(self, "defender_result", None) is None: self._set_defender(defender)
            alerts = health_alerts(disks, space, defender)
            for page, text in alerts:
                self.console(f"aviso na abertura: {text}")
                if page in self.nav and self.current_page != page: self.nav[page].set_badge(True)
            if alerts: self.toast("Seu PC precisa de atenção: " + "; ".join(t for _, t in alerts) + ". Veja as bolinhas verdes no menu.", "warn")
        threading.Thread(target=lambda: self.ui(done, work()), daemon=True).start()

    # ---------------------------------------------------------------- Limpeza automática (semanal)
    def _auto_clean_on_open(self):
        """Ao abrir: mostra o que a limpeza semanal fez; se ela atrasou (PC desligado), roda agora em segundo plano."""
        if SETTINGS.get("auto_clean") and running_installed():   # refaz a tarefa: até a 6.6.2 ela era criada sem o que o Windows exige para rodar
            threading.Thread(target=lambda: auto_clean_set(running_exe(), True), daemon=True).start()
        last = SETTINGS.get("last_auto_clean") or {}
        if last and not last.get("seen"):
            save_settings(last_auto_clean=dict(last, seen=True))
            self.toast(f"A limpeza semanal liberou {human(last.get('bytes', 0))} ({last.get('items', 0)} itens).", "ok", icon="limpeza")
        elif SETTINGS.get("auto_clean") and auto_clean_due(last.get("at"), datetime.now()):
            def work():
                items, freed = clean_temp_count(self.console)
                save_settings(last_auto_clean={"at": datetime.now().isoformat(timespec="seconds"), "items": items, "bytes": freed, "seen": True})
                self.toast(f"A limpeza semanal atrasada rodou agora: {human(freed)} liberados.", "ok", icon="limpeza")
            threading.Thread(target=work, daemon=True).start()

    def _startup_self_checks(self):
        """Ao abrir: apaga o .exe antigo de uma atualização, oferece instalar (uma vez) e procura versão nova sem atrapalhar."""
        if running_old_install() and is_admin() and migrate_install(self.console):
            # 6.3.1: a cópia em AppData passa para Arquivos de Programas; abre a de lá e fecha esta
            if SETTINGS.get("auto_clean"): auto_clean_set(os.path.join(INSTALL_DIR, EXE_NAME), True)
            relaunch(os.path.join(INSTALL_DIR, EXE_NAME)); self.root.after(300, self.root.destroy); return
        remove_old_install_leftover(self.console)
        self._show_whats_new()
        self._auto_clean_on_open()
        self._check_health_alerts()
        cleanup_old_exe()
        if running_exe() and not running_installed() and not is_installed() and not SETTINGS.get("install_declined"): self.install_self()
        if update_url() and running_exe(): self.check_self_update(quiet=True)


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
