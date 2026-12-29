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
                if on_done: on_done(res, err)
                self._rerender(page)
            self.ui(finish)
        threading.Thread(target=thread, daemon=True).start()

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
        self.header("Diagnóstico", "Veja o que está errado antes de mexer: dispositivos, proteção, atualizações do Windows e um relatório para guardar.")
        body = self.page.body
        wu = getattr(self, "wu_result", None)
        self.section_grid([(self._build_devices_section, False), (self._build_defender_section, False),
                           (self._build_wu_section, bool(wu and wu.get("items"))), (self._build_report_section, False)])
        tk.Label(body, text="Consertos rápidos", bg=C["bg"], fg=C["text"], font=(self.font, 14, "bold")).pack(anchor="w", padx=34, pady=(16, 2))
        sub = tk.Label(body, text="Quando algo parou de funcionar. Cada um explica o que vai fazer e pergunta antes.", bg=C["bg"], fg=C["dim"], font=(self.font, 9), justify="left")
        sub.pack(anchor="w", padx=34); self.fluid_wrap(sub, body, margin=70)
        self.section_grid([(lambda cell, k=k: self._build_quick_fix(cell, k), False) for k in QUICK_FIXES] + [(self._build_print_section, False)])
        tk.Frame(body, bg=C["bg"], height=24).pack()
        # leituras rápidas e que não mudam nada já começam ao abrir a tela, logo depois da animação de entrada (0,3 s)
        if getattr(self, "devices_result", None) is None and not self._flag("devices"): self.root.after(360, self.check_devices)
        if getattr(self, "defender_result", None) is None and not self._flag("defender"): self.root.after(380, self.check_defender)
        if getattr(self, "print_result", None) is None and not self._flag("print"): self.root.after(400, self.check_print)

    def check_devices(self):
        self._run_bg("devices", "diagnostico", read_problem_devices, lambda r, e: setattr(self, "devices_result", r or {"ok": False, "items": []}))

    def _build_devices_section(self, parent):
        box, actions = self._section(parent, "drivers", "#1B3350", C["blue"], "Dispositivos com problema",
                                     "Drivers e peças que o Windows marcou com erro no Gerenciador de Dispositivos. Só lê.", pady=(16, 8))
        busy = self._flag("devices"); res = getattr(self, "devices_result", None)
        self.btn(actions, "Lendo…" if busy else "Verificar de novo", "info", self.check_devices, big=True, disabled=busy).pack(side="left", padx=(0, 12))
        self.btn(actions, "Gerenciador de Dispositivos", "info", lambda: subprocess.Popen([tool_path("mmc"), os.path.join(SYSTEM_DIR, "devmgmt.msc")]) if IS_WIN else None, big=True).pack(side="left")
        if busy: self._skeleton(box); return
        if res is None: return
        if not res["ok"]: self._note(box, "O Windows não respondeu. Tente de novo.", C["warn"]); return
        if not res["items"]: self._note(box, "Nenhum dispositivo com erro.", C["ok"], bold=True); return
        for d in res["items"]:
            pill, kind = {"driver": ("Com erro", "err"), "reboot": ("Reiniciar", "warn"), "disabled": ("Desativado", "info")}[d["kind"]]
            btn = ("Procurar driver", "details", lambda: self.show("drivers")) if d["kind"] == "driver" else None
            self._row(box, d["name"], [(d["why"], C["dim"]), (f"{d['tip']} (código {d['code']})", None)], pill, kind, btn)

    # ---------------------------------------------------------------- Defender
    def check_defender(self):
        self._run_bg("defender", "diagnostico", read_defender, lambda r, e: setattr(self, "defender_result", r or {"ok": False}))

    def _build_defender_section(self, parent):
        box, actions = self._section(parent, "escudo", "#123528", C["ok"], "Proteção contra vírus",
                                     "Estado do Microsoft Defender, que já vem no Windows. Com outro antivírus ativo, ele fica de lado e isso é normal.")
        busy = self._flag("defender") or self._flag("defender_scan") or self._flag("defender_sig"); d = getattr(self, "defender_result", None)
        scan_running = self._flag("defender_scan")
        self.btn(actions, "Verificando…" if scan_running else "Verificação rápida", "info", self.defender_scan, big=True, disabled=busy).pack(side="left", padx=(0, 12))
        self.btn(actions, "Atualizando…" if self._flag("defender_sig") else "Atualizar definições", "info", self.defender_signatures, big=True, disabled=busy).pack(side="left")
        if scan_running: self._note(box, "A verificação rápida leva de 5 a 30 minutos. Dá para usar o PC enquanto isso.")
        if self._flag("defender"): self._skeleton(box, 1); return
        if d is None: return
        kind, title, note = defender_verdict(d)
        lines = [(note, C["dim"])]
        extra = []
        if isinstance(d.get("sig_age"), int): extra.append(f"definições com {d['sig_age']} {'dia' if d['sig_age'] == 1 else 'dias'}")
        if isinstance(d.get("quick_age"), int) and d["quick_age"] < 10000: extra.append(f"última verificação rápida há {d['quick_age']} {'dia' if d['quick_age'] == 1 else 'dias'}")
        if extra: lines.append((" · ".join(extra).capitalize(), None))
        last = getattr(self, "defender_scan_result", None)
        if last: lines.append(last)
        self._row(box, title, lines, {"ok": "Protegido", "warn": "Atenção", "err": "Desprotegido"}[kind], kind)

    def defender_signatures(self):
        if self._need_admin(): return
        self._run_bg("defender_sig", "diagnostico", lambda: defender_update_signatures(self.console),
                     lambda ok, e: (self.toast("Definições de vírus atualizadas." if ok else "Não foi possível atualizar as definições. Veja o Registro.", "ok" if ok else "warn"), self.check_defender()))

    def defender_scan(self):
        if self._need_admin(): return
        if not messagebox.askyesno(APP, "Fazer uma verificação rápida com o Microsoft Defender?\n\nLeva de 5 a 30 minutos. Dá para usar o PC enquanto isso.", parent=self.root): return
        def done(res, err):
            ok, threats = res if res else (False, None)
            if not ok: msg, kind = "A verificação não terminou. Veja o Registro.", "warn"
            elif threats: msg, kind = f"O Defender encontrou {threats} {'ameaça' if threats == 1 else 'ameaças'}. Abra Segurança do Windows para ver o que fazer.", "err"
            else: msg, kind = "Verificação rápida concluída: nenhuma ameaça encontrada.", "ok"
            self.defender_scan_result = (msg, {"ok": C["ok"], "warn": C["warn"], "err": C["risk"]}[kind]); self.toast(msg, kind); self.check_defender()
        self._run_bg("defender_scan", "diagnostico", lambda: defender_quick_scan(self.console), done)

    # ---------------------------------------------------------------- Windows Update
    def check_wu(self):
        self._run_bg("wu", "diagnostico", read_windows_updates, lambda r, e: (setattr(self, "wu_result", r or {"ok": False, "items": []}), setattr(self, "_wu_sel", set())))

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
        if not items: self._note(box, "O Windows está em dia.", C["ok"], bold=True); return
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
            self.wu_install_result = (msg, color); self.toast(msg, "ok" if color == C["ok"] else "warn"); self.wu_result = None
        self._run_bg("wu_install", "diagnostico", lambda: install_windows_updates([it["title"] for it in items], self.console), done)

    # ---------------------------------------------------------------- Consertos rápidos
    def _build_quick_fix(self, parent, key):
        f = QUICK_FIXES[key]; fill, color = f["chip"]; busy = self._flag("fix_" + key)
        box, actions = self._section(parent, f["icon"], fill, C[color], f["title"], f["desc"])
        self.btn(actions, "Consertando…" if busy else f["button"], "apply", lambda: self.quick_fix(key), big=True, disabled=busy).pack(side="left")
        if busy: self._skeleton(box, 1); return
        last = getattr(self, "quick_fix_results", {}).get(key)
        if last: self._note(box, last[0], C[last[1]], bold=True)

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
        self._run_bg("fix_" + key, page, lambda: run_quick_fix(key, self.console), done)

    # ================================================================ Placa de vídeo
    def page_gpu(self):
        self.header("Placa de vídeo", "Ajustes para a marca da sua placa. O driver, as cores e o painel continuam como estão, e cada ajuste tem Reverter.")
        body = self.page.body
        self.section_grid([(self._build_gpu_section, False), (self._build_shader_section, False), (lambda cell: self._build_quick_fix(cell, "video"), False)])
        tasks = [t for t in self.tasks if t.group == "gpu"]
        absent = [t for t in tasks if t.checked and t.state is None]   # lido e sem nada para mudar: outra marca, sem suporte ou não instalado
        visible, hidden = self._split_by_mode([t for t in tasks if t not in absent] + [t for t in self.tasks if t.id == "mmcss"])
        sel = self.__dict__.setdefault("_gpu_sel", set()); sel &= {t.id for t in visible}
        marked = [t for t in visible if t.id in sel]
        todo = [t for t in marked if t.state is not True]; done = [t for t in marked if t.state is True and self._revert_entries(t)]
        tk.Label(body, text="Ajustes", bg=C["bg"], fg=C["text"], font=(self.font, 14, "bold")).pack(anchor="w", padx=34, pady=(16, 2))
        sub = tk.Label(body, text="Aplique um por um, ou marque vários e use os botões abaixo.", bg=C["bg"], fg=C["dim"], font=(self.font, 9), justify="left")
        sub.pack(anchor="w", padx=34); self.fluid_wrap(sub, body, margin=76)
        bar = tk.Frame(body, bg=C["bg"]); bar.pack(fill="x", padx=34, pady=(10, 0))
        self.btn(bar, f"Aplicar marcados ({len(todo)})", "go", lambda: (self.run_tasks(todo), self.busy and sel.clear()), big=True, disabled=not todo).pack(side="left")
        self.btn(bar, f"Reverter marcados ({len(done)})", "danger_ghost", lambda: (self.revert_tasks(done), self.busy and sel.clear()), big=True, disabled=not done).pack(side="left")
        everything = len(marked) == len(visible)
        self.btn(bar, "Desmarcar todos" if everything else "Marcar todos", "tertiary",
                 lambda: (sel.clear() if everything else sel.update(t.id for t in visible), self._rerender("gpu")), big=True).pack(side="left")
        self.flow_row(bar, bar)
        self.section_grid([(lambda cell, t=t: self.task_card(cell, t, select=sel), False) for t in visible])
        if absent:
            n = tk.Label(body, text=f"Não servem para este PC: {', '.join(t.title for t in absent)}.", bg=C["bg"], fg=C["dim"], font=(self.font, 9), justify="left")
            n.pack(anchor="w", padx=34, pady=(8, 0)); self.fluid_wrap(n, body, margin=76)
        self.render_applied_summary(body, visible)
        self._render_hidden_note(body, hidden)
        tk.Frame(body, bg=C["bg"], height=24).pack()
        if getattr(self, "gpu_result", None) is None and not self._flag("gpuinfo"): self.root.after(360, self.check_gpus)

    def check_gpus(self):
        self._run_bg("gpuinfo", "gpu", read_gpus, lambda r, e: setattr(self, "gpu_result", r or {"ok": False, "items": []}))

    def _build_gpu_section(self, parent):
        box, actions = self._section(parent, "gpu", "#123528", C["ok"], "Sua placa de vídeo", "Marca, modelo e versão do driver instalado. Só lê.")
        busy = self._flag("gpuinfo"); r = getattr(self, "gpu_result", None)
        self.btn(actions, "Lendo…" if busy else "Verificar de novo", "info", self.check_gpus, big=True, disabled=busy).pack(side="left")
        self.btn(actions, "Procurar driver", "info", lambda: self.show("drivers"), big=True).pack(side="left")
        if busy: self._skeleton(box, 1); return
        if r is None: return
        if not r["items"]: self._note(box, "O Windows não respondeu. Tente de novo.", C["warn"]); return
        for g in r["items"]:
            self._row(box, g["name"], [(f"driver {g.get('version') or '—'}" + (f", de {g['date']}" if g.get("date") else ""), None)], {"nvidia": "NVIDIA", "amd": "AMD", "intel": "Intel"}.get(gpu_brand(g["name"])))

    def _build_shader_section(self, parent):
        box, actions = self._section(parent, "limpeza", "#4B2B1B", C["risk"], "Cache de sombreadores",
                                     "Para jogo que trava ou mostra defeito depois de trocar o driver. O cache é refeito sozinho; na primeira vez o jogo pode demorar mais e engasgar um pouco.")
        busy = self._flag("shaders")
        self.btn(actions, "Limpando…" if busy else "Limpar o cache", "apply", self.clean_shaders, big=True, disabled=busy).pack(side="left")
        if busy: self._skeleton(box, 1); return
        last = getattr(self, "shader_result", None)
        if last: self._note(box, last[0], C[last[1]], bold=True)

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

    def _build_print_section(self, parent):
        box, actions = self._section(parent, "impressora", "#1B3350", C["blue"], "Impressão travada",
                                     "Quando um documento empaca e nada mais imprime: o PC Turbo para a fila de impressão, apaga os trabalhos presos e liga a fila de novo.")
        busy = self._flag("print") or self._flag("printfix"); r = getattr(self, "print_result", None)
        off = bool(r and r.get("start") == "Disabled")
        self.btn(actions, "Destravando…" if self._flag("printfix") else "Destravar impressão", "apply", self.fix_print, big=True, disabled=busy or off).pack(side="left", padx=(0, 12))
        self.btn(actions, "Lendo…" if self._flag("print") else "Ver a fila de novo", "info", self.check_print, big=True, disabled=busy).pack(side="left")
        last = getattr(self, "printfix_result", None)
        if last: self._note(box, last[0], last[1], bold=True)
        if self._flag("print"): self._skeleton(box); return
        if r is None: return
        if off: self._note(box, "A fila de impressão está desligada. Para voltar a imprimir, desfaça \"Desligar a fila de impressão\" em Restauração.", C["warn"]); return
        if not r["ok"]: self._note(box, "Não deu para ler a fila de impressão. Tente de novo.", C["warn"]); return
        if not r["printers"]: self._note(box, "Nenhuma impressora instalada neste PC."); return
        for p in r["printers"]:
            jobs = f"{p['jobs']} {'documento' if p['jobs'] == 1 else 'documentos'} na fila" if p["jobs"] else "Fila vazia"
            pill, kind = ("Travada", "err") if p["stuck"] else (("Na fila", "info") if p["jobs"] else ("Livre", "ok"))
            self._row(box, p["name"], [(jobs, None)], pill, kind)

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

    def _build_net_test_section(self, parent):
        box, actions = self._section(parent, "wifi", "#1B3350", C["blue"], "Testar a conexão",
                                     "Mede a resposta do roteador e da internet, a perda de pacotes, o DNS e a velocidade de download. Só mede, não muda nada. Gasta até 100 MB de internet.", pady=(16, 8))
        busy = self._flag("nettest"); r = getattr(self, "net_result", None)
        self.btn(actions, "Testando…" if busy else ("Testar de novo" if r else "Testar a conexão"), "info", self.test_network, big=True, disabled=busy).pack(side="left")
        if busy: self._note(box, "Leva uns 20 segundos."); self._skeleton(box); return
        if r is None: return
        kind, msg = network_verdict(r)
        self._note(box, msg, {"ok": C["ok"], "warn": C["warn"], "err": C["risk"]}[kind], bold=True)
        grade = lambda bad, warn: ("Falha", "err") if bad else (("Atenção", "warn") if warn else ("Bom", "ok"))
        for key, label in (("roteador", "Roteador"), ("internet", "Internet")):
            p = r["pings"].get(key)
            if not p: continue
            line = (f"resposta em {p['avg']} ms, variação de {p['jitter']} ms, {p['loss']}% de perda" if p["avg"] is not None else "não respondeu")
            self._row(box, f"{label} ({p['host']})", [(line, None)], *grade(p["loss"] >= 50, p["loss"] >= 5 or p["jitter"] >= 30 or (p["avg"] or 0) >= 100))
        dns = r.get("dns_ms")
        self._row(box, "DNS (nomes dos sites)", [(f"respondeu em {dns} ms" if dns is not None else "não respondeu", None)], *grade(dns is None, (dns or 0) >= 300))
        mb = r.get("mbps")
        why = r.get("mbps_err") or ""
        # sem medida de download não é falha da conexão (rede de empresa costuma bloquear o site do teste)
        self._row(box, "Download", [(f"{mb:g} Mbps" if mb is not None else f"não deu para medir{': ' + why if why else ''}", None)],
                  *(grade(False, mb < 10) if mb is not None else ("Sem medida", "info")))

    def _build_net_repair_section(self, parent):
        box, actions = self._section(parent, "rede", "#2E1F42", "#B98CFF", "Reparar a rede",
                                     "Para quando a internet parou e o resto não resolveu: reseta o Winsock, a configuração de rede (TCP/IP) e o cache de DNS. "
                                     "Não tem desfazer e o PC precisa reiniciar no fim. Se você usa IP fixo ou VPN, confira depois.")
        busy = self._flag("netfix")
        self.btn(actions, "Reparando…" if busy else "Reparar a rede", "apply", self.repair_net, big=True, disabled=busy).pack(side="left")
        if busy: self._skeleton(box, 1); return
        last = getattr(self, "netfix_result", None)
        if last: self._note(box, last[0], last[1], bold=True)

    def repair_net(self):
        if self._flag("netfix") or self._need_admin(): return
        if not messagebox.askyesno(APP, "Reparar a rede?\n\nReseta o Winsock, o TCP/IP e o cache de DNS. A internet pode cair por alguns segundos "
                                   "e o PC precisa reiniciar para terminar. IP fixo e alguns VPNs precisam ser configurados de novo. Isso não tem desfazer.", parent=self.root): return
        if not self.console_visible: self.toggle_console()
        def work():
            aid = JOURNAL.begin_action("Reparar a rede")
            ok = repair_network(self.console)
            JOURNAL.end_action(aid, "completed" if ok else "failed", "Winsock, TCP/IP e cache de DNS")
            return ok
        def done(ok, err):
            msg, color = ("Rede reparada. Reinicie o PC para terminar.", C["ok"]) if ok else ("Parte do reparo falhou. Veja o Registro.", C["warn"])
            self.netfix_result = (msg, color); self.toast(msg, "ok" if ok else "warn")
        self._run_bg("netfix", "rede", work, done)

    # ---------------------------------------------------------------- Sistema: bateria e velocidade do disco
    def check_battery(self):
        self._run_bg("battery", "sistema", read_battery, lambda r, e: setattr(self, "battery_result", r or {"ok": False, "batteries": [], "error": ""}))

    def _build_battery_section(self, parent):
        box, actions = self._section(parent, "bateria", "#123528", C["ok"], "Saúde da bateria",
                                     "Para notebooks: quanto a bateria ainda guarda comparado com quando era nova, e quantos ciclos de carga já fez. Só lê.")
        busy = self._flag("battery"); r = getattr(self, "battery_result", None)
        self.btn(actions, "Lendo…" if busy else ("Verificar de novo" if r else "Verificar bateria"), "info", self.check_battery, big=True, disabled=busy).pack(side="left")
        if busy: self._skeleton(box); return
        if r is None: return
        if not r["ok"]: self._note(box, r.get("error") or "O Windows não gerou o relatório da bateria. Tente de novo.", C["warn"]); return
        if not r["batteries"]: self._note(box, "Este PC não tem bateria (é um computador de mesa). Nada para verificar aqui."); return
        for b in r["batteries"]:
            kind, label, why = battery_verdict(b["health"])
            lines = [(why, C["dim"])]
            if b["design"] and b["full"]:
                lines.append((f"Guarda {b['full'] / 1000:.1f} Wh de {b['design'] / 1000:.1f} Wh originais ({b['health']}%)" +
                              (f", {b['cycles']} ciclos de carga" if b["cycles"] else ""), None))
            self._row(box, b["name"], lines, f"{label}" + (f" · {b['health']}%" if b["health"] is not None else ""), kind)

    def test_disk_speed(self, root):
        if self._flag("diskspeed"): return
        if not messagebox.askyesno(APP, f"Testar a velocidade do disco {root[:2]}?\n\nO PC Turbo grava um arquivo temporário de 512 MB, lê de volta e apaga. "
                                   "Leva de alguns segundos a meio minuto. Evite usar o disco pesado enquanto isso.", parent=self.root): return
        self._speed_drive = root
        def done(r, e):
            self.disk_speed_result = dict(r or {"ok": False, "error": str(e) if e else "erro"}, drive=root)
        self._run_bg("diskspeed", "sistema", lambda: disk_speed_test(root), done)

    def _disk_speed_buttons(self, actions):
        """Botões de velocidade ao lado de "Verificar" na Saúde dos discos: um por disco fixo."""
        busy = self._flag("diskspeed"); drives = (fixed_drives() or ["C:\\"])[:6]
        for root in drives:
            label = ("Medindo…" if busy and getattr(self, "_speed_drive", "") == root else
                     "Verificar velocidade do disco" if len(drives) == 1 else f"Verificar velocidade do {root[:2]}")
            self.btn(actions, label, "info", lambda r=root: self.test_disk_speed(r), big=True, disabled=busy).pack(side="left", padx=(10, 0))

    def _disk_speed_rows(self, box):
        """Resultado da velocidade, dentro do mesmo cartão da Saúde dos discos."""
        if self._flag("diskspeed"): self._note(box, "Gravando e lendo o arquivo de teste…"); self._skeleton(box, 1); return
        r = getattr(self, "disk_speed_result", None)
        if not r: return
        if not r.get("ok"): self._note(box, f"Disco {r['drive'][:2]}: {r.get('error') or 'o teste não terminou.'}", C["warn"]); return
        self._row(box, f"Disco {r['drive'][:2]}", [(f"Leitura {r['read']} MB/s, gravação {r['write']} MB/s ({r['size_mb']} MB testados)", None),
                                                    (f"Leitura {speed_class(r['read'])}.", C["dim"])], "Medido", "ok")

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

    def _chkdsk_picker(self, box, actions, on_change):
        """Uma caixa de marcar por disco, acima do botão Procurar."""
        line = tk.Frame(box, bg=C["surface"]); line.pack(fill="x", padx=(self._indent(box), 0), pady=(12, 0), before=actions)
        tk.Label(line, text="Discos para verificar", bg=C["surface"], fg=C["text"], font=(self.font, 9, "bold")).pack(anchor="w", pady=(0, 6))
        discs = tk.Frame(line, bg=C["surface"]); discs.pack(anchor="w"); self.flow_row(discs, box, gap=24)
        for root in self._chkdsk_drives():
            cell = tk.Frame(discs, bg=C["surface"]); cell.pack(side="left")
            var = tk.BooleanVar(value=root in self._chkdsk_sel)
            def toggle(*_, root=root, var=var):
                (self._chkdsk_sel.add if var.get() else self._chkdsk_sel.discard)(root); on_change()
            var.trace_add("write", toggle)
            CheckBadge(cell, var, bg=C["surface"], size=26).pack(side="left", padx=(0, 8))
            try: size = f"  {human(shutil.disk_usage(root).total)}"
            except OSError: size = ""   # disco bloqueado pelo BitLocker
            name = tk.Label(cell, text=f"Disco {root[:2]}{size}", bg=C["surface"], fg=C["text"], font=(self.font, 10), cursor="hand2")
            name.pack(side="left"); name.bind("<Button-1>", lambda _e, var=var: var.set(not var.get()))

    def _build_chkdsk_section(self, parent):
        box, actions = self._section(parent, "disco", "#402A16", C["warn"], "Erros no disco (chkdsk)",
                                     "Procura erros no sistema de arquivos, que causam arquivo corrompido, travamento e pasta que não abre. "
                                     "Dá para usar o PC enquanto isso. Erro simples o Windows já conserta na hora; o resto você escolhe consertar ao reiniciar.")
        busy = self._flag("chkdsk"); res = getattr(self, "chkdsk_result", None)
        go = self.btn(actions, "Procurando…" if busy else ("Procurar de novo" if res else "Procurar erros"), "info", self.check_disk_errors, big=True)
        go.pack(side="left")
        def refresh(): go.set_enabled(bool(self._chkdsk_sel) and not busy and not self._flag("chkdsk_fix"))
        self._chkdsk_picker(box, actions, refresh); refresh()
        for r in res or ():
            if r["scheduled"]:
                self._row(box, f"Disco {r['drive']}", [("O conserto começa quando você reiniciar o PC (Reiniciar, não Desligar).", C["dim"])], "Marcado para o reinício", "warn"); continue
            self._row(box, f"Disco {r['drive']}", [(r["note"], C["dim"])], r["label"], r["kind"],
                      ("Consertar ao reiniciar", "apply", lambda r=r: self.fix_disk_errors(r)) if r["fixable"] and not busy and not self._flag("chkdsk_fix") else None)
        if busy: self._note(box, "SSD leva poucos minutos. HD grande pode passar de uma hora."); self._skeleton(box, 1)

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
    def _build_report_section(self, parent):
        box, actions = self._section(parent, "documento", "#402A16", C["warn"], "Relatório e suporte",
                                     "O relatório junta o estado do PC num arquivo para guardar ou mandar para quem vai ajudar. O pacote de suporte também leva os registros do PC Turbo.")
        busy = self._flag("report") or self._flag("support")
        self.btn(actions, "Gerando…" if self._flag("report") else "Gerar relatório", "info", self.make_report, big=True, disabled=busy).pack(side="left", padx=(0, 12))
        self.btn(actions, "Montando…" if self._flag("support") else "Pacote de suporte", "info", self.make_support_pack, big=True, disabled=busy).pack(side="left")
        if busy: self._skeleton(box, 1); return
        last = SETTINGS.get("last_report")
        if last and os.path.isfile(last):
            l = self._note(box, f"Último relatório: {os.path.basename(last)} (clique para abrir)", C["secondary"])
            l.configure(cursor="hand2"); l.bind("<Button-1>", lambda _e: open_in_explorer(last))
        self._note(box, "Salvos em Documentos\\PC Turbo. Antes de mandar para alguém, confira se não há nada pessoal.")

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
        self.header("Programas", "Atualize, instale e desinstale programas pelo winget, que já vem no Windows. E faça um backup antes de formatar.")
        body = self.page.body
        full = lambda name: bool((getattr(self, name, None) or {}).get("items"))   # com lista na tela, a seção usa a linha inteira
        self.section_grid([(self._build_programs_section, full("program_updates")), (self._build_install_section, full("install_results")),
                           (self._build_uninstall_section, full("installed_result")), (self._build_backup_section, False)])
        tk.Frame(body, bg=C["bg"], height=24).pack()

    def _build_install_section(self, parent):
        box, actions = self._section(parent, "busca", "#1B3350", C["blue"], "Instalar um programa",
                                     "Procure pelo nome (Chrome, VLC, Discord, 7-Zip…). A instalação é silenciosa, direto da fonte oficial do winget.")
        q = tk.StringVar(value=getattr(self, "_install_query", ""))
        entry = tk.Entry(actions, textvariable=q, bg=C["raised"], fg=C["text"], insertbackground=C["text"], relief="flat", font=(self.font, 11), width=32,
                         highlightthickness=1, highlightbackground=C["border"], highlightcolor=C["ember"])
        entry.pack(side="left", ipady=7, padx=(0, 12))
        def search(*_):
            self._install_query = q.get().strip()
            if not self._install_query: return
            self._run_bg("wsearch", "programas", lambda: winget_search(self._install_query), lambda r, e: setattr(self, "install_results", r or {"ok": False, "items": []}))
        entry.bind("<Return>", search)
        busy = self._flag("wsearch")
        self.btn(actions, "Procurando…" if busy else "Procurar", "info", search, big=True, disabled=busy).pack(side="left")
        res = getattr(self, "install_results", None)
        if busy: self._skeleton(box); return
        if res is None: return
        if not res.get("ok"): self._note(box, res.get("error") or "O winget não respondeu.", C["warn"]); return
        if not res["items"]: self._note(box, f"Nada encontrado para \"{self._install_query}\".", C["dim"]); return
        installing = getattr(self, "_installing_id", None)
        for it in res["items"][:12]:
            label = "Instalando…" if installing == it["id"] else "Instalar"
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
            if ok: self.installed_result = None
        self._run_bg("winstall", "programas", lambda: winget_run(winget_install_cmd(it["id"], it.get("source")), self.console, f"instalar {it['name']}"), done)

    def _build_uninstall_section(self, parent):
        box, actions = self._section(parent, "limpeza", "#4A1A22", C["risk"], "Desinstalar um programa",
                                     "Lista o que está instalado. Peças do Windows (Store, .NET, Visual C++, Edge) não aparecem, para não quebrar outros programas.")
        busy = self._flag("wlist"); res = getattr(self, "installed_result", None)
        self.btn(actions, "Carregando…" if busy else ("Recarregar" if res else "Mostrar programas instalados"), "info",
                 lambda: self._run_bg("wlist", "programas", winget_installed, lambda r, e: setattr(self, "installed_result", r or {"ok": False, "items": []})),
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
        def done(ok, err):
            self._uninstalling_id = None
            self.toast(f"{it['name']} foi desinstalado." if ok else f"Não foi possível desinstalar {it['name']}. Alguns programas só saem pelo próprio desinstalador, em Configurações > Aplicativos.", "ok" if ok else "warn")
            if ok and getattr(self, "installed_result", None): self.installed_result["items"] = [x for x in self.installed_result["items"] if x["id"] != it["id"]]
        self._run_bg("wuninstall", "programas", lambda: winget_run(winget_uninstall_cmd(it["id"]), self.console, f"desinstalar {it['name']}"), done)

    def _build_backup_section(self, parent):
        box, actions = self._section(parent, "restauracao", "#123528", C["ok"], "Backup antes de formatar",
                                     "Guarda a lista de programas (com um arquivo para reinstalar tudo pelo winget), as redes Wi-Fi, as impressoras e as unidades de rede. Não copia documentos nem fotos.")
        keys = tk.BooleanVar(value=False)
        busy = self._flag("backup")
        self.btn(actions, "Fazendo backup…" if busy else "Fazer backup", "apply", lambda: self.make_backup(keys.get()), big=True, disabled=busy).pack(side="left", padx=(0, 16))
        opt = tk.Frame(actions, bg=C["surface"]); opt.pack(side="left")   # juntos: a caixa não se separa do texto ao descer de linha
        CheckBadge(opt, keys, bg=C["surface"], size=22).pack(side="left", padx=(0, 8))
        tk.Label(opt, text="Incluir as senhas do Wi-Fi (ficam em texto no arquivo)", bg=C["surface"], fg=C["dim"], font=(self.font, 9)).pack(side="left")
        if busy: self._skeleton(box); return
        last = getattr(self, "backup_result", None)
        if last: self._note(box, last, C["ok"], bold=True)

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
        self.btn(footer, f"Fechar e limpar {'tudo' if len(chosen) > 1 else ''}".strip(), "apply", lambda: go(chosen, opened), big=True).pack(side="right", padx=(0, 16), pady=12)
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
            self._scan_caches()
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

    # ================================================================ Limpeza: espaço e duplicados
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
    def _build_self_section(self, parent):
        box, actions = self._section(parent, "logo", "#4A1A22", C["ember"], "PC Turbo neste PC",
                                     f"Versão {VERSION}. Instalado, ele fica no Menu Iniciar e em Configurações > Aplicativos, e pode se atualizar sozinho.", pady=(16, 8))
        frozen = bool(running_exe())
        if frozen and not running_installed():
            self.btn(actions, "Instalar neste PC", "apply", self.install_self, big=True).pack(side="left", padx=(0, 12))
        busy = self._flag("upd_check") or self._flag("upd_apply"); st = getattr(self, "update_state", None)
        if update_url():
            if st and st.get("state") == "available":
                self.btn(actions, "Atualizando…" if self._flag("upd_apply") else f"Atualizar para {st['version']}", "go", self.apply_update, big=True, disabled=busy).pack(side="left", padx=(0, 12))
            self.btn(actions, "Procurando…" if self._flag("upd_check") else "Procurar versão nova", "info", self.check_self_update, big=True, disabled=busy).pack(side="left")
        if not frozen: self._note(box, "Instalar e atualizar sozinho funcionam no PC_Turbo_6.exe. Aqui o programa está rodando pelo Python.")
        elif not update_url(): self._note(box, "A atualização automática ainda não está ligada: falta o endereço onde as versões novas ficam publicadas.")
        if st:
            msg = {"none": (f"Você está na versão mais nova ({VERSION}).", C["ok"]), "error": (f"Não deu para procurar: {st.get('error')}", C["warn"]),
                   "available": (f"Versão {st.get('version')} disponível. {st.get('notes', '')}", C["text"])}.get(st.get("state"))
            if msg: self._note(box, msg[0], msg[1], bold=True)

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
        old = getattr(self, "_upd_card", None)
        if old is not None:
            try: old.destroy()
            except tk.TclError: pass
        bg = C["surface"]
        card = Card(self.page.master, bg=bg, border=C["ok"], radius=18, pad=24, outer_bg=C["bg"]); self._upd_card = card
        box = card.content
        gift = asset_img("presente_64.png")
        if gift: tk.Label(box, image=gift, bg=bg).pack(pady=(0, 10))
        head = tk.Frame(box, bg=bg); head.pack(fill="x")
        if not gift: self.icon_chip(head, "atualizar", "#123528", C["ok"], size=44).pack(side="left", padx=(0, 14))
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
            new = download_verified(st, os.path.dirname(exe))
            swap_exe(new, exe)
            for key in (UNINSTALL_KEY, UNINSTALL_KEY + "_is1"):   # Configurações > Aplicativos mostra a versão nova
                if run(["reg", "query", key], timeout=15)[0] == 0: reg_set(key, "DisplayVersion", "sz", st["version"])
            return True
        def done(ok, err):
            if not ok:
                self.update_state = {"state": "error", "error": str(err)}; self.toast(f"A atualização não foi feita: {err}", "err"); return
            write_log(f"atualizado para {st['version']}")
            try: relaunch(exe)
            finally: self.root.after(300, self.root.destroy)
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
        try:
            with open(resource_path("CHANGELOG.md"), encoding="utf-8") as fh: text = fh.read()
        except OSError: return
        sections = changelog_since(text, last, VERSION)
        if last == "0": sections = sections[:1]
        if sections: self._whats_new_dialog(sections)

    def _whats_new_dialog(self, sections):
        w = tk.Toplevel(self.root); w.title("Novidades do PC Turbo"); w.configure(bg=C["bg"]); w.transient(self.root)
        self._fit_dialog(w, 640, 560, 520, 400); self._title_bar_theme(w)
        tk.Label(w, text=f"O que há de novo na versão {VERSION}", bg=C["bg"], fg=C["text"], font=(self.font, 16, "bold")).pack(anchor="w", padx=26, pady=(22, 4))
        tk.Label(w, text="O PC Turbo foi atualizado. Veja o que mudou:", bg=C["bg"], fg=C["dim"], font=(self.font, 10)).pack(anchor="w", padx=26, pady=(0, 10))
        scroll = Scrollable(w, C["bg"]); scroll.pack(fill="both", expand=True, padx=(16, 0)); body = scroll.body
        clean = lambda s: s.replace("**", "").replace("`", "")
        for ver, lines in sections:
            keep, out = True, []
            for ln in lines:   # "Projeto" é assunto de quem desenvolve (GitHub, testes): não aparece para quem usa
                st = ln.strip()
                if st.startswith("**") and st.endswith("**"): keep = clean(st).lower() != "projeto"
                if keep: out.append(ln)
            lines = out
            if len(sections) > 1: tk.Label(body, text=f"Versão {ver}", bg=C["bg"], fg=C["ember"], font=(self.font, 12, "bold")).pack(anchor="w", padx=10, pady=(10, 2))
            for line in lines:
                s = line.strip()
                if s.startswith("**") and s.endswith("**"):
                    tk.Label(body, text=clean(s), bg=C["bg"], fg=C["text"], font=(self.font, 10, "bold")).pack(anchor="w", padx=10, pady=(10, 2))
                else:
                    row = tk.Frame(body, bg=C["bg"]); row.pack(fill="x", padx=10, pady=2)
                    tk.Label(row, text="•", bg=C["bg"], fg=C["ember"], font=(self.font, 10, "bold")).pack(side="left", anchor="n", padx=(4, 8))
                    tk.Label(row, text=clean(s.lstrip("-* ").strip()), bg=C["bg"], fg=C["dim"], font=(self.font, 10), wraplength=540, justify="left").pack(side="left", anchor="w")
        footer = tk.Frame(w, bg=C["sidebar"], height=64); self._dock_footer(footer); footer.pack_propagate(False)
        self.btn(footer, "Entendi", "apply", w.destroy, big=True).pack(side="right", padx=20, pady=12)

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
            if defender is not None and getattr(self, "defender_result", None) is None: self.defender_result = defender
            alerts = health_alerts(disks, space, defender)
            for page, text in alerts:
                self.console(f"aviso na abertura: {text}")
                if page in self.nav and self.current_page != page: self.nav[page].set_badge(True)
            if alerts: self.toast("Seu PC precisa de atenção: " + "; ".join(t for _, t in alerts) + ". Veja as bolinhas verdes no menu.", "warn")
        threading.Thread(target=lambda: self.ui(done, work()), daemon=True).start()

    # ---------------------------------------------------------------- Limpeza automática (semanal)
    def _build_auto_clean_section(self, parent):
        box, actions = self._section(parent, "limpeza", "#4B2B1B", C["risk"], "Limpeza automática",
                                     "Toda segunda ao meio-dia o Windows abre o PC Turbo escondido e apaga os temporários, o mesmo de \"Limpar arquivos temporários\". "
                                     "Se o PC estiver desligado nessa hora, a limpeza roda na próxima vez que você abrir o PC Turbo.")
        exe = running_exe()
        var = tk.BooleanVar(value=bool(SETTINGS.get("auto_clean")))
        def toggle(*_):
            on = bool(var.get())
            if on == bool(SETTINGS.get("auto_clean")): return
            if not auto_clean_set(exe, on):
                self.toast("O Windows não aceitou a tarefa agendada. Veja o Registro.", "warn"); var.set(not on); return
            save_settings(auto_clean=on); self.toast("Limpeza semanal ligada." if on else "Limpeza semanal desligada.", "ok", icon="limpeza")
        opt = tk.Frame(actions, bg=C["surface"]); opt.pack(side="left")
        CheckBadge(opt, var, bg=C["surface"], size=26).pack(side="left", padx=(0, 10))
        tk.Label(opt, text="Limpar os temporários sozinho toda semana", bg=C["surface"], fg=C["text"], font=(self.font, 10, "bold")).pack(side="left")
        if exe: var.trace_add("write", toggle)
        else: self._note(box, "Só funciona no PC Turbo instalado (o .exe).", C["warn"])
        last = SETTINGS.get("last_auto_clean")
        if last:
            when = str(last.get("at", ""))[:16].replace("T", " às ")
            self._note(box, f"Última limpeza automática: {when}, {human(last.get('bytes', 0))} liberados.", C["ok"])

    def _auto_clean_on_open(self):
        """Ao abrir: mostra o que a limpeza semanal fez; se ela atrasou (PC desligado), roda agora em segundo plano."""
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
        def states():   # lê o que já está aplicado e redesenha a tela aberta (cartões e contagens dos perfis)
            self._refresh_state(); self.ui(lambda: self._rerender(getattr(self, "current_page", "painel")))
        threading.Thread(target=states, daemon=True).start()
        self._check_health_alerts()
        cleanup_old_exe()
        if running_exe() and not running_installed() and not is_installed() and not SETTINGS.get("install_declined"): self.install_self()
        if update_url() and running_exe(): self.check_self_update(quiet=True)


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
