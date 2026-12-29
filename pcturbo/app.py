# -*- coding: utf-8 -*-
"""A janela do PC Turbo (classe App): telas, ações e diálogos."""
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
from .pages_extra import *  # noqa: F401,F403

def score_history_add(hist, day, score, keep=30):
    """Guarda uma nota por dia: a de hoje substitui a anterior do mesmo dia; ficam só os últimos `keep` dias."""
    out = [h for h in hist if isinstance(h, (list, tuple)) and len(h) == 2 and h[0] != day] + [[day, int(score)]]
    return sorted(out)[-keep:]


class App(MaintenancePages):
    BTN_STYLES = {
        # Laranja é a cor principal da marca na prévia HTML; verde fica reservado
        # para estados positivos, como Seguro, Aplicado e concluído.
        "apply": (C["ember"], "#FFFFFF", C["ember_hi"]),
        "details": ("#4A1A2B", "#FFFFFF", C["ember"], C["ember"]),   # Detalhes, Procurar driver: mesmo visual do secundário
        "danger": (C["risk"], "#FFFFFF", "#FF8078"),
        "danger_ghost": ("#4A1A22", "#FFB4AE", C["risk"], C["risk"]),   # Remover, Fechar programa: vermelho escuro com borda
        # Desligar serviço/inicialização: fundo vermelho escuro e texto claro, para achar o botão de bater o olho.
        "disable": ("#4A1A22", "#FFB4AE", C["risk"]),
        # Ação secundária com cor (ex.: "Mostrar os outros 20"): tom suave do destaque, sem competir com o botão principal.
        "soft": ("#3D1825", "#FFFFFF", C["ember"]),
        # Pronto para executar (ex.: "Atualizar selecionados" com algo marcado). Verde escuro: texto branco legível.
        "go": ("#15803D", "#FFFFFF", C["ok"], C["ok"]),
        # Psicologia das cores: vermelho = ação principal ou o que apaga/desliga; verde = devolve ou conclui;
        # azul = só lê, não muda nada. O 4º valor é a cor da borda.
        # Azul (Verificar, Procurar, Testar, Analisar, Mostrar...): calma e confiança, convida a clicar sem medo.
        "info": ("#173A5E", "#FFFFFF", C["blue"], C["blue"]),
        # Vermelho escuro com borda: desfaz tudo de uma vez, diferente de um botão comum.
        "danger_strong": ("#4A1A22", "#FFFFFF", C["risk"], C["risk"]),
        # Terceira ação da mesma linha (ex.: "Gerenciador de Dispositivos" ao lado de "Verificar de novo"): neutra com borda
        # clara. btn() troca sozinho o 2º secundário de uma linha para este, para dois botões iguais não ficarem lado a lado.
        "tertiary": ("#2E2E46", "#FFFFFF", C["ember"], "#6B6B8A"),
        # Cancelar/Fechar: neutro, mas com borda clara para não sumir no fundo.
        "ghost": (C["raised"], C["text"], C["border"], C["faint"]),
        # Botões de ação do painel principal: muito mais visíveis que o ghost comum.
        "hero_scan": ("#173A5E", "#FFFFFF", C["blue"], C["blue"]),
        "hero_verify": ("#173A5E", "#FFFFFF", C["blue"], C["blue"]),
        "hero_review": (C["ember"], "#FFFFFF", C["ember_hi"]),
        "hero_ram": ("#4A1A2B", "#FFFFFF", C["ember"], C["ember"]),
    }

    def __init__(self, root):
        self.root = root
        self.font = pick_font()
        # Bahnschrift (DIN, vem no Windows 10/11): cara de painel de carro para números e títulos.
        self.display_font = "Bahnschrift" if "Bahnschrift" in set(tkfont.families()) else self.font
        self.tasks = [t for t in build_tasks() if t.id not in set(CUSTOM.get("hidden_tasks", []))]
        self.by_id = {t.id: t for t in self.tasks}
        self.status_labels = {}
        self.task_buttons = {}
        self.task_tags = {}   # etiqueta do rodapé dos cartões compactos: vira "Aplicado" quando o ajuste é lido como feito
        self.busy = False
        self.info = {}
        self.has_cs2 = None
        self.drivers = []
        self.metrics = {}
        self.startup_count = 0
        self._startup_icon_refs = []
        self.last_result = None
        self.last_integrity = None
        self.toasts = ToastManager(root)
        self._probe_running = False
        self._scan_user_requested = False
        self._verify_after_probe = False
        self.diagnosis_ready = False
        self._prog = 0.0
        self.cpu_chip = None; self.ram_chip = None; self.baseline_lbl = None
        self._usage_history = {"cpu": [], "ram": []}
        self._usage_graphs = {}
        self._overview_live_labels = {}
        self.simple_mode = False
        root.title(f"{APP} {VERSION}")
        root.after(10, self._title_bar_theme)
        root.configure(bg=C["bg"])
        root.minsize(1040, 680)
        # Entrada consistente: janela maximizada em todas as inicializações.
        if IS_WIN:
            try: root.state("zoomed")
            except tk.TclError: pass
        else:
            try: root.attributes("-zoomed", True)
            except tk.TclError: root.geometry("1400x900")
        root.protocol("WM_DELETE_WINDOW", self._on_close)
        root.bind("<Configure>", self._on_root_configure)
        self._cols_current = self._cols()
        self._resize_job = None
        self._build_shell()
        self._home_checked = False; self._home_startups = None; self._home_excluded = set(); self._home_free = free_disk_gb()
        # Abre direto no Painel, com o menu lateral visível.
        self.current_page = "painel"
        self.show("painel")
        self.root.after(40, self._ensure_maximized)
        self.root.after(2500, self._startup_self_checks)
        # O diagnóstico não roda sozinho na abertura. O usuário decide quando
        # quer verificar, evitando o aviso de análise em andamento.
        self.monitor = SysMonitor()
        self.monitor.start(lambda c, r: self.ui(self._monitor_tick, c, r))
        # Fluxo inicial novo: separado da flag antiga para atualizar instalações
        # que já passaram pela tela de boas-vindas das versões anteriores.
        # 6.0: sem tela de boas-vindas. A tela Início já verifica o PC sozinha e tem um único botão.
        if not SETTINGS.get("first_scan_done"): save_settings(onboarding_done=True, first_scan_done=True)

    def _title_bar_theme(self, win=None):
        """Barra de título do Windows no mesmo tema da janela (Windows 10 20H1+ e 11)."""
        if not IS_WIN or THEME == "contrast": return
        try:
            win = win or self.root; win.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
            val = ctypes.c_int(1 if THEME == "dark" else 0)
            for attr in (20, 19):   # DWMWA_USE_IMMERSIVE_DARK_MODE (19 nas builds antigas)
                if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(val), ctypes.sizeof(val)) == 0: break
            # A janela já está na tela: o Windows só repinta a barra na próxima troca de foco (ficava branca até
            # clicar em outro lugar). WM_NCACTIVATE desliga e religa o estado atual para repintar agora.
            u32 = ctypes.windll.user32; active = int(u32.GetForegroundWindow() == hwnd)
            u32.SendMessageW(hwnd, 0x0086, 1 - active, 0); u32.SendMessageW(hwnd, 0x0086, active, 0)
        except Exception: pass

    def _ensure_maximized(self):
        """Força maximização no Windows mesmo quando o gerenciador de janelas ignora state('zoomed')."""
        try:
            if IS_WIN:
                self.root.state("zoomed")
                hwnd = int(self.root.winfo_id())
                if hwnd:
                    ctypes.windll.user32.ShowWindow(hwnd, 3)  # SW_MAXIMIZE
            else:
                try: self.root.attributes("-zoomed", True)
                except tk.TclError: pass
        except Exception:
            pass

    def _begin_first_scan(self, create_restore):
        self.show("painel")
        self._first_run_active = True
        self._verify_after_probe = True
        if create_restore and not SIM:
            def make_restore_then_scan():
                ok, msg = create_restore_point(self.console)
                self.ui(lambda: self.toast(msg, "ok" if ok else "warn"))
                self.ui(lambda: self._start_probe(user_requested=True))
            threading.Thread(target=make_restore_then_scan, daemon=True).start()
        else:
            self._start_probe(user_requested=True)

    def _finish_first_run(self):
        if getattr(self, "_first_run_active", False):
            self._first_run_active = False
            save_settings(onboarding_done=True, first_scan_done=True, simple_mode=False)

    def _on_close(self):
        if getattr(self, "busy", False) and not messagebox.askyesno(
                APP, "Há uma operação em andamento. Fechar agora pode deixá-la incompleta "
                     "(o histórico em Restauração permite desfazer o que já foi feito).\n\nSair mesmo assim?", parent=self.root):
            return
        try:
            if hasattr(self,"monitor"): self.monitor.stop()
            save_settings(geometry=self.root.geometry(), last_page="painel")
        except Exception: pass
        self.root.destroy()

    # -- monitor ao vivo -------------------------------------------------
    def _monitor_tick(self, cpu, ram):
        if cpu is not None and self.cpu_chip and self.cpu_chip["val"].winfo_exists():
            self._set_usage(self.cpu_chip, cpu)
        if ram is not None and self.ram_chip and self.ram_chip["val"].winfo_exists():
            self._set_usage(self.ram_chip, ram)
        if cpu is not None: self._usage_history["cpu"].append(float(cpu))
        if ram is not None: self._usage_history["ram"].append(float(ram))
        labels = getattr(self, "_overview_live_labels", {})
        if cpu is not None and labels.get("cpu") and labels["cpu"].winfo_exists(): labels["cpu"].configure(text=f"{cpu:.0f}%")
        if ram is not None and labels.get("ram") and labels["ram"].winfo_exists(): labels["ram"].configure(text=f"{ram:.0f}%")
        for values in self._usage_history.values(): del values[:-60]
        self._draw_usage_graphs()
        if cpu is not None and "baseline_cpu" not in SETTINGS:
            SETTINGS["baseline_cpu"] = int(cpu)
            SETTINGS["baseline_ram"] = int(ram or 0)
            save_settings(baseline_cpu=int(cpu), baseline_ram=int(ram or 0))
        self._update_baseline_lbl()

    def _build_usage_graphs(self, parent):
        row = tk.Frame(parent, bg=C["bg"]); row.pack(fill="x", padx=34, pady=(8, 4)); row.columnconfigure((0, 1), weight=1, uniform="uso")
        for key, title, color in (("cpu", "Uso da CPU", C["blue"]), ("ram", "Uso da memória", C["ok"])):
            card = Card(row, bg=C["surface"], hover_border=color, pad=14, outer_bg=C["bg"])
            card.grid(row=0, column=0 if key == "cpu" else 1, sticky="nsew", padx=(0, 10 if key == "cpu" else 0))
            inner = card.content
            head = tk.Frame(inner, bg=C["surface"]); head.pack(fill="x")
            tk.Label(head, text=title, bg=C["surface"], fg=C["text"], font=(self.font, 10, "bold")).pack(side="left")
            value = tk.Label(head, text="—", bg=C["surface"], fg=color, font=(self.font, 11, "bold")); value.pack(side="right")
            canvas = tk.Canvas(inner, height=112, bg=C["surface"], highlightthickness=0, bd=0)
            canvas.pack(fill="x", pady=(10, 0)); canvas.bind("<Configure>", lambda _e: self._draw_usage_graphs())
            self._usage_graphs[key] = {"canvas": canvas, "value": value, "color": color}
        self._draw_usage_graphs()

    def _draw_usage_graphs(self):
        for key, graph in list(getattr(self, "_usage_graphs", {}).items()):
            try:
                canvas = graph["canvas"]
                if not canvas.winfo_exists(): continue
                w = max(180, canvas.winfo_width()); h = max(80, canvas.winfo_height())
                canvas.delete("chart")
                left, top, right, bottom = 8, 10, w - 48, h - 10
                values = self._usage_history.get(key, [])
                col, bg = graph["color"], C["surface"]
                if values:
                    step = (right - left) / max(1, len(values) - 1)
                    raw = [(left + i * step, bottom - (bottom - top) * max(0, min(100, v)) / 100) for i, v in enumerate(values)]
                    P = smooth_points(raw)
                    ymin = min(y for _, y in P); bands = 14
                    for j in range(bands):   # área em degradê: faixas horizontais recortadas pela curva (o Tk não tem transparência)
                        y0 = ymin + (bottom - ymin) * j / bands; y1 = ymin + (bottom - ymin) * (j + 1) / bands
                        if y1 - y0 < 0.5: continue
                        pts = [v for x, y in P for v in (x, min(max(y, y0), y1))] + [right if len(P) > 1 else P[0][0], y1, P[0][0], y1]
                        canvas.create_polygon(*pts, fill=_lerp_color(bg, col, 0.42 * (1 - j / bands) + 0.02), outline="", tags="chart")
                    self._usage_grid(canvas, left, top, right, bottom)
                    if len(P) >= 2:
                        flat = [v for p in P for v in p]
                        canvas.create_line(*[v + (4 if i % 2 else 0) for i, v in enumerate(flat)], fill=_lerp_color(bg, "#000000", 0.35), width=4, tags="chart")
                        for wd, t in ((10, 0.10), (7, 0.18)): canvas.create_line(*flat, fill=_lerp_color(bg, col, t), width=wd, capstyle="round", joinstyle="round", tags="chart")
                        canvas.create_line(*flat, fill=col, width=3, capstyle="round", joinstyle="round", tags="chart")
                        canvas.create_line(*[v - (1 if i % 2 else 0) for i, v in enumerate(flat)], fill=_lerp_color(col, "#FFFFFF", 0.45), width=1, tags="chart")
                    ex, ey = P[-1]
                    for r, t in ((10, 0.18), (7, 0.35)): canvas.create_oval(ex - r, ey - r, ex + r, ey + r, fill=_lerp_color(bg, col, t), outline="", tags="chart")
                    canvas.create_oval(ex - 4.5, ey - 4.5, ex + 4.5, ey + 4.5, fill="#FFFFFF", outline="", tags="chart")
                    graph["value"].configure(text=f"{values[-1]:.0f}%")
                else:
                    self._usage_grid(canvas, left, top, right, bottom); graph["value"].configure(text="Aguardando…")
            except tk.TclError: pass

    def empty_state(self, parent, icon, title, desc, button=None, icon_cmd=None, icon_tip=None):
        """Tela vazia: ícone 3D grande, título, uma frase e (opcional) o botão do próximo passo.
        Com icon_cmd o ícone vira botão: mãozinha, dica ao passar o mouse, clique e Enter/Espaço."""
        bg = _bg_of(parent)
        box = tk.Frame(parent, bg=bg); box.pack(fill="x", pady=(6, 6))
        chip = self.icon_chip(box, icon, C["raised"], C["blue"], size=46); chip.pack(side="left", padx=(0, 16), anchor="n")
        if icon_cmd:
            chip.configure(cursor="hand2"); chip.bind("<Button-1>", lambda _e: icon_cmd())
            keyboard_focusable(chip, icon_cmd, bg)
            if icon_tip: Tooltip(chip, icon_tip)
        txt = tk.Frame(box, bg=bg); txt.pack(side="left", fill="x", expand=True)
        tk.Label(txt, text=title, bg=bg, fg=C["text"], font=(self.font, 12, "bold")).pack(anchor="w")
        tk.Label(txt, text=desc, bg=bg, fg=C["dim"], font=(self.font, 9), wraplength=560, justify="left").pack(anchor="w", pady=(3, 0))
        if button: self.btn(txt, button[0], "apply", button[1]).pack(anchor="w", pady=(10, 0))
        return box

    def _greeting(self, now=None):
        """"Bom dia, Erick" + data, pela hora do PC."""
        now = now or datetime.now(); h = now.hour
        hi = "Bom dia" if 5 <= h < 12 else "Boa tarde" if 12 <= h < 18 else "Boa noite"
        dias = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")
        meses = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
        return f"{hi}, {self._user_name()}", f"{dias[now.weekday()]}, {now.day} de {meses[now.month - 1]}"

    def _render_summary_pills(self):
        """Resumo em etiquetas embaixo da saudação: saúde, melhorias seguras que faltam e o Defender (se já foi lido)."""
        host = getattr(self, "summary_pills", None)
        if not host or not host.winfo_exists(): return
        for w in host.winfo_children(): w.destroy()
        score = self._health_snapshot()[0]
        pills = [("PC saudável", C["ok"], "#123528", "check") if score >= 80 else ("Precisa de atenção", C["warn"], "#402A16", "dot")]
        pend = sum(1 for t in self.tasks if t.level == "Seguro" and t.state is not True)
        pills.append((f"{pend} melhoria{'s' if pend != 1 else ''} segura{'s' if pend != 1 else ''}", C["warn"], "#402A16", "dot") if pend else ("Tudo otimizado", C["ok"], "#123528", "check"))
        d = getattr(self, "defender_result", None)
        if d:
            kind, label, _ = defender_verdict(d)
            pills.append(("Defender em dia", C["blue"], "#173A5E", "check") if kind == "ok" else (label[:32], C["risk"], "#4A1A22", "dot"))
        for text, fg, fill, mark in pills:
            pill_tag(host, text, fg, C["bg"], fill=fill, font=(self.font, 9, "bold"), mark=mark).pack(side="left", padx=(0, 8))

    def _usage_grid(self, canvas, left, top, right, bottom):
        for pct in (0, 25, 50, 75, 100):
            y = bottom - (bottom - top) * pct / 100
            canvas.create_line(left, y, right, y, fill=C["border"], dash=(2, 4) if pct not in (0, 100) else None, tags="chart")
            if pct in (0, 50, 100): canvas.create_text(right + 16, y, text=f"{pct}%", anchor="w", fill=C["faint"], font=(self.font, 7), tags="chart")

    def _usage_chip(self, parent, icon, name, action=None):
        box = tk.Frame(parent, bg=C["raised"]); box.pack(side="left", padx=(0, 18))
        row = tk.Frame(box, bg=C["raised"]); row.pack(anchor="w")
        badge = tk.Canvas(row, width=30, height=30, bg=C["raised"], highlightthickness=0)
        key = {"CPU": "cpu", "RAM": "ram"}.get(icon, icon); tile = asset_img(f"{key}_30.png")
        if tile: badge.create_image(15, 15, image=tile)
        else:
            badge.create_polygon(_round_pts(0, 0, 30, 30, 9), smooth=True, fill=C["border"], outline="")
            draw_line_icon(badge, key, 15, 15, C["dim"])
        badge.pack(side="left", padx=(0, 8))
        tk.Label(row, text=name, bg=C["raised"], fg=C["dim"], font=(self.font, 9, "bold")).pack(side="left", padx=(0, 6))
        val = tk.Label(row, text="—", bg=C["raised"], fg=C["text"], font=(self.font, 11, "bold"))
        val.pack(side="left")
        if action is not None:
            self.ram_release_btn = self.btn(row, "Liberar memória do app", "hero_ram", action, height=30, padx=12, width=None, pulse=True)
            self.ram_release_btn.pack(side="left", padx=(10, 0))
        bw = 165 if action is not None else 120
        bar = tk.Canvas(box, width=bw, height=12, bg=C["raised"], highlightthickness=0)
        bar.pack(anchor="w", pady=(4, 0))
        # tubo: trilho afundado, cor com ponta redonda e um reflexo em cima
        bar.create_line(6, 6, bw - 6, 6, width=11, capstyle="round", fill=_lerp_color(C["raised"], "#000000", 0.45))
        fill = bar.create_line(6, 6, 6, 6, width=9, capstyle="round", fill=C["ok"])
        shine = bar.create_line(7, 4, 7, 4, width=2, capstyle="round", fill=_lerp_color(C["ok"], "#FFFFFF", 0.5))
        return {"val": val, "bar": bar, "fill": fill, "shine": shine, "w": bw}

    def _set_usage(self, chip, pct):
        color = C["ok"] if pct < 50 else (C["warn"] if pct < 80 else C["risk"])
        chip["val"].configure(text=f"{int(pct)}%", fg=color)
        x = 6 + (chip["w"] - 12) * max(0, min(100, float(pct))) / 100
        chip["bar"].itemconfig(chip["fill"], fill=color); chip["bar"].coords(chip["fill"], 6, 6, x, 6)
        chip["bar"].itemconfig(chip["shine"], fill=_lerp_color(color, "#FFFFFF", 0.5)); chip["bar"].coords(chip["shine"], 7, 4, max(7, x - 2), 4)

    def release_ram(self):
        """Solicita ao Windows a liberação segura da memória de trabalho do próprio PC Turbo."""
        if self.busy:
            return
        if not IS_WIN:
            self.toast("A liberação de RAM só está disponível no Windows.", "info")
            return
        if hasattr(self, "ram_release_btn"):
            self.ram_release_btn.set_enabled(False)
        self.busy = True
        self.set_status("Liberando memória temporária…", 30)

        def work():
            try:
                self.console("iniciando limpeza segura de memória")
                result = release_ram_memory()
                before = result.get("before") or {}
                after = result.get("after") or {}
                freed = int(result.get("freed_mb") or 0)
                if result.get("trimmed"):
                    if freed > 0:
                        msg = f"Memória do PC Turbo reduzida. A RAM livre do Windows subiu {freed} MB (a variação pode incluir outros programas)."
                    else:
                        msg = "Memória do PC Turbo reduzida. O Windows já gerencia a RAM do sistema sozinho, então não há ganho extra a obter."
                    kind = "ok"
                else:
                    msg = "O Windows não permitiu liberar a memória de trabalho do PC Turbo nesta execução."
                    kind = "warn"
                self.console(f"RAM disponível: {before.get('available_mb','—')} MB → {after.get('available_mb','—')} MB")
                self.toast(msg, kind)
            except Exception as ex:
                self.console(f"falhou      limpeza de RAM: {ex}")
                self.toast("Não foi possível executar a limpeza de RAM.", "warn")
            finally:
                self.busy = False
                if hasattr(self, "ram_release_btn"):
                    self.ui(lambda: self.ram_release_btn.set_enabled(True))
                self.set_status("Pronto.", 0)
                if hasattr(self, "monitor"):
                    self.ui(lambda: self._monitor_tick(self.monitor.cpu, self.monitor.ram))

        threading.Thread(target=work, daemon=True).start()

    def _update_baseline_lbl(self):
        if self.baseline_lbl and self.baseline_lbl.winfo_exists():
            bc = SETTINGS.get("baseline_cpu"); br = SETTINGS.get("baseline_ram")
            if bc is not None:
                self.baseline_lbl.configure(text=f"Quando você abriu o PC Turbo pela primeira vez: CPU {bc}% · RAM {br}%")

    def tween(self, duration, step, done=None, delay=0, ease=ease_out_cubic):
        def start():
            t0 = time.perf_counter()
            def frame():
                try:
                    k = (time.perf_counter() - t0) / (duration / 1000.0)
                    if k >= 1:
                        step(1.0)
                        if done: done()
                        return
                    step(ease(k))
                    self.root.after(16, frame)
                except tk.TclError: pass
            frame()
        if delay: self.root.after(delay, start)
        else: start()

    def fade_widget(self, w, delay=0, duration=300, page_bg=None):
        page_bg = page_bg or C["bg"]
        targets = []
        def cap(val):
            try:
                if isinstance(val, str) and val.startswith("#") and len(val) in (4, 7, 9): return val
            except Exception: pass
            return None
        def walk(wd, is_root=False):
            # NÃO desce em subárvores que já têm fade próprio (evita fade duplo)
            if not is_root and getattr(wd, "_skip_fade", False):
                return
            if isinstance(wd, Card):
                targets.append(("card", wd, wd.bg_color))
                cls = ""
            else:
                try: cls = wd.winfo_class()
                except Exception: cls = ""
            if cls == "Frame":
                c = cap(wd.cget("bg"))
                if c: targets.append(("bg", wd, c))
            elif cls == "Label":
                b = cap(wd.cget("bg")); f = cap(wd.cget("fg"))
                if b: targets.append(("bg", wd, b))
                if f: targets.append(("fg", wd, f))
            elif cls in ("Canvas", "Text"):
                b = cap(wd.cget("bg"))
                if b: targets.append(("bg", wd, b))
                if cls == "Canvas":
                    for iid in wd.find("all"):
                        try: cur = wd.itemcget(iid, "fill")
                        except tk.TclError: continue
                        c = cap(cur)
                        if c: targets.append(("item", wd, (iid, c)))
                else:
                    f = cap(wd.cget("fg"))
                    if f: targets.append(("fg", wd, f))
            for ch in wd.winfo_children(): walk(ch, False)
        try:
            walk(w, True)
        except tk.TclError:
            return
        for kind, wd, val in targets:
            try:
                if kind == "bg": wd.configure(bg=page_bg)
                elif kind == "fg": wd.configure(fg=page_bg)
                elif kind == "item": wd.itemconfig(val[0], fill=page_bg)
                elif kind == "card": wd.bg_color = page_bg; wd._redraw()
            except tk.TclError: pass
        def step(t):
            for kind, wd, val in targets:
                try:
                    if kind == "bg": wd.configure(bg=_lerp_color(page_bg, val, t))
                    elif kind == "fg": wd.configure(fg=_lerp_color(page_bg, val, t))
                    elif kind == "item": wd.itemconfig(val[0], fill=_lerp_color(page_bg, val[1], t))
                    elif kind == "card":
                        wd.bg_color = _lerp_color(page_bg, val, t); wd._redraw()
                except tk.TclError: pass
        self.tween(duration, step, delay=delay)

    def fade_children(self, frame, stagger=55):
        if THEME == "contrast": return
        for i, k in enumerate(frame.winfo_children()):
            if getattr(k, "_skip_fade", False): continue
            self.fade_widget(k, delay=i * stagger)

    def reveal_grid(self, grid, stagger=38):
        grid.frame._skip_fade = True
        return   # cartões entram junto com a tela (deslize); o fade um a um parecia piscar
        for i, cell in enumerate(grid.frame.winfo_children()):
            self.fade_widget(cell, delay=i * stagger, duration=260)

    def toast(self, text, kind="ok", icon=None, action=None):
        self.ui(lambda: self.toasts.show(text, kind, icon=icon, action=action))

    def _cols(self):
        try: w = self.root.winfo_width()
        except Exception: w = 1180
        avail = (w - SIDEBAR_W - 54) / TEXT_SCALE   # texto aumentado no Windows: menos cartões por linha
        return 3 if avail >= 880 else (2 if avail >= 560 else 1)

    def _section_cols(self):
        """Seções por linha: cada uma precisa caber dois botões grandes lado a lado, na fonte e na escala de texto em uso."""
        f = tkfont.Font(family=self.font, size=round(10 * TEXT_SCALE), weight="bold")
        need = f.measure("Gerenciador de Dispositivos" + "Verificar de novo") + 4 * 22 + 12 + 52   # respiro dos botões, vão e borda do cartão
        return max(1, min(3, (self.root.winfo_width() - SIDEBAR_W - 54) // need))

    def section_grid(self, items):
        """Seções lado a lado. `items`: [(função que recebe o lugar, linha inteira?)]. Lista grande pede a linha inteira."""
        host = tk.Frame(self.page.body, bg=C["bg"]); host.pack(fill="x", padx=28, pady=(10, 0))
        cols = self._section_cols_current = self._section_cols()
        for wide, group in itertools.groupby(items, key=lambda it: bool(it[1])):
            builders = [build for build, _ in group]
            for run in ([b] for b in builders) if wide else (builders,): self._section_run(host, run, cols)

    def _section_run(self, host, builders, cols):
        box = tk.Frame(host, bg=C["bg"]); box.pack(fill="x"); cells = []
        for build in builders:
            cell = tk.Frame(box, bg=C["bg"]); cells.append(cell)
            cell._section_cell = True; cell._narrow = cols > 1 and len(builders) > 1
            build(cell)
        lines = []
        def place(bands):
            for line in lines: line.destroy()
            lines.clear()
            for columns in bands:
                line = tk.Frame(box, bg=C["bg"]); line.pack(fill="x"); lines.append(line)
                for x, column in enumerate(columns):
                    line.columnconfigure(x, weight=1, uniform="s")
                    stack = tk.Frame(line, bg=C["bg"]); stack.grid(row=0, column=x, sticky="nsew"); stack.columnconfigure(0, weight=1)
                    for y, i in enumerate(column):
                        stack.rowconfigure(y, weight=1)   # a sobra que restar se divide por igual entre os cartões da coluna
                        cells[i].grid(in_=stack, row=y, column=0, padx=6, pady=6, sticky="nsew"); cells[i].lift()
        n = min(cols, len(cells))
        place([[list(range(x, len(cells), n)) for x in range(n)]])
        if n > 1:
            box.update_idletasks()   # só depois de quebrar os textos na largura da coluna dá para saber a altura de cada cartão
            place(pack_cards([c.winfo_reqheight() + 12 for c in cells], cols))

    def _indent(self, w):
        """Recuo do conteúdo sob o título: na linha inteira alinha com o texto; no cartão estreito usa a largura toda."""
        while w is not None:
            if getattr(w, "_section_cell", False): return 0 if w._narrow else 46
            w = getattr(w, "master", None)
        return 0

    def flow_row(self, frame, box, gap=12):
        """Botões e etiquetas em linha que descem para a linha de baixo quando não cabem, em vez de sair cortados."""
        # Só ocupa a largura (fill), sem pedir: pedindo a largura do cartão, duas seções trocavam 1 px sem parar e a tela travava.
        items = []; frame.pack_propagate(False); frame.configure(width=1); frame.pack_configure(fill="x")
        def fit(_e=None):
            try:
                for w in frame.pack_slaves(): items.append((w, 2 * int(str(w.pack_info().get("ipady", 0))))); w.pack_forget()
                avail = max(120, box.winfo_width() - self._indent(box)); rows, x = [[]], 0
                for w, extra in items:
                    ww, wh = w.winfo_reqwidth(), w.winfo_reqheight() + extra
                    if x and x + ww > avail: rows.append([]); x = 0
                    rows[-1].append((w, x, min(ww, avail), wh)); x += ww + gap
                y = 0
                for r in rows:
                    tall = max((h for *_, h in r), default=0)
                    for w, x, ww, wh in r: w.place(x=x, y=y + (tall - wh) // 2, width=ww, height=wh)
                    y += tall + 8
                frame.configure(height=max(1, y - 8))
            except tk.TclError: pass
        box.bind("<Configure>", fit, add="+")

    def _on_root_configure(self, ev):
        if ev.widget is not self.root: return
        cols = self._cols(); sections = self._section_cols()
        if cols != self._cols_current or sections != getattr(self, "_section_cols_current", sections):
            self._cols_current = cols; self._section_cols_current = sections
            if self._resize_job:
                try: self.root.after_cancel(self._resize_job)
                except Exception: pass
            self._resize_job = self.root.after(250, self._rerender_page)

    def _rerender_page(self):
        self._resize_job = None
        if self.busy: return
        self.show(getattr(self, "current_page", "painel"))

    def btn(self, parent, text, kind, command, disabled=False, big=False, pulse=False,
            width=None, height=None, padx=None, icon_data=None, icon_size=18):
        if kind in ("info", "details") and any(getattr(w, "_kind", None) in ("info", "details") for w in parent.winfo_children()):
            kind = "tertiary"
        fill, fg, hover, *edge = self.BTN_STYLES[kind]
        cls = PulseButton if pulse else PillButton
        if big:
            b = cls(parent, text, command, fill, fg, hover, _bg_of(parent), outline=edge[0] if edge else None,
                    font=(self.font, 10, "bold"), padx=22 if padx is None else padx,
                    height=BTN_BIG_H if height is None else height, width=width, icon_data=icon_data, icon_size=icon_size)
        else:
            b = cls(parent, text, command, fill, fg, hover, _bg_of(parent), outline=edge[0] if edge else None,
                    font=(self.font, 9, "bold"), padx=20 if padx is None else padx,
                    width=width, height=BTN_H if height is None else height, icon_data=icon_data, icon_size=icon_size)
        b._kind = kind
        if disabled: b.set_enabled(False)
        return b

    def _fit_dialog(self, w, width, height, minw=None, minh=None):
        """Abre a janela centrada no PC Turbo, mas nunca maior que a tela nem para fora dela.
        Em telas baixas (768 px) a janela de 760 px saía da tela e os botões do rodapé sumiam."""
        try:
            sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
            width, height = min(width, sw - 40), min(height, sh - 90)   # 90 px: barra de tarefas e título
            x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - width) // 2)
            y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - height) // 2)
            x, y = max(0, min(x, sw - width - 10)), max(0, min(y, sh - height - 60))
            w.geometry(f"{width}x{height}+{x}+{y}")
            if minw and minh: w.minsize(min(minw, width), min(minh, height))
        except tk.TclError: pass

    def _dock_footer(self, footer):
        """Rodapé com os botões preso embaixo ANTES do resto: o pack reserva o espaço dele primeiro,
        então a lista encolhe e rola, e Cancelar/Continuar continuam visíveis em qualquer tela."""
        slaves = footer.master.pack_slaves()
        footer.pack(fill="x", side="bottom", **({"before": slaves[0]} if slaves else {}))

    def ui(self, fn, *a):
        def _wrap():
            try: fn(*a)
            except (tk.TclError, RuntimeError):
                # Widget destruído no meio do caminho é normal; o resto vai para o log para não sumir em silêncio.
                tb = traceback.format_exc()
                if "invalid command name" not in tb and "bad window path" not in tb: write_log("erro na interface (ignorado):\n" + tb)
        try: self.root.after(0, _wrap)
        except (tk.TclError, RuntimeError): pass

    def console(self, line):
        def _add():
            self.log_text.configure(state="normal")
            self.log_text.insert("end", f"{datetime.now():%H:%M:%S}  {line}\n")
            # Evita crescimento indefinido do widget em sessões longas.
            excess = int(self.log_text.index("end-1c").split(".")[0]) - 600
            if excess > 0: self.log_text.delete("1.0", f"{excess}.0")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")
        self.ui(_add)
        write_log(line)

    def _build_shell(self):
        side = tk.Frame(self.root, bg=C["sidebar"], width=SIDEBAR_W)
        side.pack(side="left", fill="y"); side.pack_propagate(False); self.sidebar = side
        brand = tk.Frame(side, bg=C["sidebar"]); brand.pack(fill="x", padx=(20, 4), pady=(26, 18))
        logo3d = asset_img("logo3d_40.png")
        mark = tk.Canvas(brand, width=40 if logo3d else 34, height=40 if logo3d else 34, bg=C["sidebar"], highlightthickness=0)
        self._brand_photo = None
        if logo3d: mark.create_image(20, 20, image=logo3d)
        else:
          try:
            small = resource_path(os.path.join("assets", "pc_turbo_icon_34.png"))
            brand_icon = small if os.path.exists(small) else resource_path(os.path.join("assets", "pc_turbo_icon.png"))
            if os.path.exists(brand_icon):
                source = tk.PhotoImage(file=brand_icon)
                step = max(1, -(-source.width() // 34))   # arredonda para cima: a imagem nunca passa de 34 px e não é cortada
                self._brand_photo = source.subsample(step, step) if step > 1 else source
                mark.create_image(17, 17, image=self._brand_photo)
          except Exception:
            self._brand_photo = None
        if self._brand_photo is None and not logo3d:
            mark.create_oval(1, 1, 33, 33, outline=C["ember"], width=2)
            mark.create_text(17, 17, text="⚡", fill=C["ember"], font=(self.font, 15))
        mark.pack(side="left")
        brand_info = tk.Frame(brand, bg=C["sidebar"]); brand_info.pack(side="left", padx=(10, 0))
        tk.Label(brand_info, text="PC Turbo", bg=C["sidebar"], fg=C["text"], font=(self.font, 15, "bold")).pack(anchor="w")
        tk.Label(brand_info, text="Acelerador para Windows", bg=C["sidebar"], fg=C["faint"], font=(self.font, 9)).pack(anchor="w", pady=(1, 0))
        sbw = SIDEBAR_W - 32
        sb = tk.Canvas(side, width=sbw, height=36, bg=C["sidebar"], highlightthickness=0, cursor="hand2")
        def sb_draw(hover):
            sb.delete("shape")
            round_rect(sb, 1, 1, sbw - 2, 34, 10, fill=_lerp_color(C["sidebar"], C["raised"], 0.9 if hover else 0.55),
                       outline=_lerp_color(C["border"], C["primary"], 0.75) if hover else C["border"], tags="shape")
            sb.tag_lower("shape")
        try:   # lupa 3D; sem o arquivo, a lupa de traço
            self._buscar_img = tk.PhotoImage(file=resource_path(os.path.join("assets", "icons3d", "buscar_26.png")))
            sb.create_image(21, 18, image=self._buscar_img)
        except tk.TclError:
            draw_line_icon(sb, "busca", 20, 18, C["faint"])
        sb.create_text(42, 18, text="Buscar", anchor="w", fill=C["faint"], font=(self.font, 10))
        sb.create_text(sbw - 14, 18, text="Ctrl K", anchor="e", fill=C["faint"], font=(self.font, 9))
        sb.bind("<Button-1>", self.open_search); keyboard_focusable(sb, self.open_search, C["sidebar"])
        sb_draw(False)
        self.search_box = sb
        sb.bind("<Enter>", lambda _e: sb_draw(True))
        sb.bind("<Leave>", lambda _e: sb_draw(False))
        sb.pack(anchor="w", padx=16, pady=(0, 14))
        self.root.bind_all("<Control-k>", self.open_search); self.root.bind_all("<Control-K>", self.open_search)
        self.nav = {}
        for key, icon, label in GROUPS:
            item = NavItem(side, key, icon, label, self.show, self.font)
            item.pack(fill="x"); self.nav[key] = item
        foot = tk.Frame(side, bg=C["sidebar"]); foot.pack(side="bottom", fill="x", padx=20, pady=18)
        # O botão "Modo simples" foi removido do menu lateral para deixar a navegação limpa.
        self.admin_dot = tk.Label(foot, text="", bg=C["sidebar"], font=(self.font, 9), anchor="w", justify="left")
        self.admin_dot.pack(anchor="w")
        tk.Label(foot, text=f"Versão {VERSION} · Windows 10 e 11", bg=C["sidebar"], fg=C["faint"], font=(self.font, 9)).pack(anchor="w", pady=(6, 0))
        self._refresh_admin_badge()
        # Janela baixa: os itens do menu encolhem (até 28 px) para todos caberem; antes os últimos sumiam.
        full_h = round(42 * TEXT_SCALE)
        def fit_nav(_e=None):
            try:
                items = list(self.nav.values())
                avail = side.winfo_height() - items[0].winfo_y() - foot.winfo_reqheight() - 40
                per = max(28, min(full_h, avail // len(items)))
                if per != int(items[0].cget("height")):
                    for it in items: it.configure(height=per)
            except (tk.TclError, IndexError, ZeroDivisionError): pass
        side.bind("<Configure>", lambda _e: side.after_idle(fit_nav), add="+")   # depois do desenho: antes disso os itens ainda não têm posição
        right = tk.Frame(self.root, bg=C["bg"]); right.pack(side="left", fill="both", expand=True); self.right = right
        accent_line = tk.Frame(right, bg=C["primary"], height=3); accent_line.pack(fill="x", side="top"); accent_line.pack_propagate(False)
        self.page = Scrollable(right, C["bg"]); self.page.pack(fill="both", expand=True)
        self._build_console(right)
        self._build_statusbar(right)

    def _build_console(self, parent):
        self.console_frame = tk.Frame(parent, bg=C["surface"], height=150)
        self.log_text = tk.Text(self.console_frame, bg=C["surface"], fg=C["dim"], bd=0, highlightthickness=0, font=("Consolas", 9), height=9, padx=18, pady=10, wrap="none", state="disabled", insertbackground=C["text"], selectbackground=C["raised"])
        self.log_text.pack(fill="both", expand=True)
        self.console_visible = False

    def _build_statusbar(self, parent):
        bar = tk.Frame(parent, bg=C["sidebar"], height=42)
        bar.pack(fill="x", side="bottom"); bar.pack_propagate(False)
        self.status = tk.Label(bar, text="Pronto.", bg=C["sidebar"], fg=C["dim"], font=(self.font, 9), anchor="w", padx=18)
        self.status.pack(side="left", fill="both", expand=True)
        self.progress = tk.Canvas(bar, width=150, height=4, bg=C["border"], highlightthickness=0)
        self.progress_fill = self.progress.create_rectangle(0, 0, 0, 4, fill=C["ember"], width=0)
        self._progress_pack = {"side": "left", "padx": 12}   # a barrinha só aparece durante uma tarefa (set_status)
        registro_btn = self.btn(bar, "Registro", "ghost", self.toggle_console)
        registro_btn.pack(side="right", padx=14, pady=8)
        Tooltip(registro_btn, "Mostra o passo a passo técnico de tudo o que o programa fez — só para quem quiser conferir.")

    def toggle_console(self):
        if self.console_visible: self.console_frame.pack_forget()
        else: self.console_frame.pack(fill="x", side="bottom", before=self.log_anchor())
        self.console_visible = not self.console_visible

    def log_anchor(self): return self.console_frame.master.pack_slaves()[-1]

    def work_popup(self, title, hint=""):
        """Cartão no meio da tela enquanto o PC Turbo muda algo. set_status mostra cada passo nele e o fecha no "Pronto."."""
        self.ui(self._work_popup_open, title, hint)

    def _work_popup_open(self, title, hint=""):
        self._work_popup_close()
        bg = C["surface"]
        card = tk.Frame(self.page.master, bg=bg, highlightthickness=1, highlightbackground=C["ember"])
        top = tk.Frame(card, bg=bg); top.pack(fill="x", padx=22, pady=(18, 4))
        disco, relogio = asset_img("giro_disco_56.png"), asset_img("relogio_24.png")
        if disco:   # disco em relevo com o arco girando e o relógio 3D no meio
            spin = tk.Canvas(top, width=56, height=56, bg=bg, highlightthickness=0); spin.pack(side="left", padx=(0, 14))
            spin.create_image(28, 28, image=disco)
            arc = spin.create_arc(6.5, 6.5, 49.5, 49.5, start=90, extent=110, style="arc", outline=C["ember"], width=5)
            if relogio: spin.create_image(28, 28, image=relogio)
        else:
            spin = tk.Canvas(top, width=34, height=34, bg=bg, highlightthickness=0); spin.pack(side="left", padx=(0, 14))
            spin.create_oval(4, 4, 30, 30, outline=C["border"], width=3)
            arc = spin.create_arc(4, 4, 30, 30, start=90, extent=110, style="arc", outline=C["ember"], width=3)
        txt = tk.Frame(top, bg=bg); txt.pack(side="left", fill="x")
        tk.Label(txt, text=title, bg=bg, fg=C["text"], font=(self.font, 12, "bold")).pack(anchor="w")
        step = tk.Label(txt, text="Começando…", bg=bg, fg=C["dim"], font=(self.font, 9), wraplength=320, justify="left")
        step.pack(anchor="w", pady=(2, 0))
        detail = tk.Label(txt, text="", bg=bg, fg=C["ok"], font=(self.font, 9, "bold")); detail.pack(anchor="w", pady=(2, 0))
        bar = tk.Canvas(card, width=380, height=6, bg=C["border"], highlightthickness=0); bar.pack(padx=22, pady=(10, 8))
        fill = bar.create_rectangle(0, 0, 0, 6, fill=C["ember"], width=0)
        clock = tk.Label(card, text="", bg=bg, fg=C["dim"], font=(self.font, 9)); clock.pack(anchor="w", padx=22)
        tk.Label(card, text=(hint + " " if hint else "") + "Não feche o PC Turbo até terminar.", bg=bg, fg=C["faint"], font=(self.font, 9),
                 wraplength=380, justify="left").pack(anchor="w", padx=22, pady=(2, 16))
        card.place(relx=0.5, rely=0.42, anchor="center"); card.lift()
        self._wp = wp = {"card": card, "step": step, "detail": detail, "bar": bar, "fill": fill, "angle": 90, "t0": time.monotonic(), "shown": -1}
        def turn():
            if getattr(self, "_wp", None) is not wp: return
            secs = int(time.monotonic() - wp["t0"])
            if secs != wp["shown"]:   # relógio: mostra que não travou quando um passo demora
                wp["shown"] = secs
                try: clock.configure(text=f"Rodando há {secs // 60} min {secs % 60:02d} s" if secs >= 60 else f"Rodando há {secs} s")
                except tk.TclError: return
            wp["angle"] = (wp["angle"] - 14) % 360
            try: spin.itemconfig(arc, start=wp["angle"]); card.after(30, turn)
            except tk.TclError: pass
        turn()

    def work_detail(self, text):
        """Segunda linha do cartão de progresso (ex.: tamanho do download)."""
        def _do():
            wp = getattr(self, "_wp", None)
            if wp: wp["detail"].configure(text=text)
        self.ui(_do)

    def _work_popup_close(self):
        wp = getattr(self, "_wp", None); self._wp = None
        if wp:
            try: wp["card"].destroy()
            except tk.TclError: pass

    def set_status(self, text, percent=None):
        def _do():
            self.status.configure(text=text)
            if text == "Pronto." or percent == 0: self.progress.pack_forget()
            elif percent is not None and not self.progress.winfo_ismapped(): self.progress.pack(after=self.status, **self._progress_pack)
            wp = getattr(self, "_wp", None)
            if wp and text == "Pronto.": self._work_popup_close()
            elif wp:
                wp["step"].configure(text=text)
                if percent is not None: wp["bar"].coords(wp["fill"], 0, 0, 380 * max(0, min(100, percent)) / 100, 6)
            if percent is not None:
                target = percent
                start = self._prog
                def step(t):
                    self._prog = start + (target - start) * t
                    self.progress.coords(self.progress_fill, 0, 0, 150 * self._prog / 100, 4)
                self.tween(350, step)
        self.ui(_do)

    def _refresh_admin_badge(self):
        if is_admin(): self.admin_dot.configure(text="● Executando como administrador", fg=C["ok"])
        elif SIM: self.admin_dot.configure(text="● Modo de simulação", fg=C["blue"])
        else: self.admin_dot.configure(text="● Sem privilégios de administrador", fg=C["warn"])

    def _start_probe(self, user_requested=False):
        if getattr(self, "_probe_running", False): return False
        self._probe_running = True
        self._scan_user_requested = bool(user_requested)
        self._set_analysis_running(True)
        threading.Thread(target=self._probe, daemon=True).start()
        return True

    def _analysis_step(self, index, text):
        self.ui(self._set_analysis_step, index, text)

    def _set_analysis_running(self, running, done=False):
        def _do():
            panel = getattr(self, "analysis_panel", None)
            if not panel or not panel.winfo_exists(): return
            if running:
                if not panel.winfo_ismapped(): panel.pack(fill="x", pady=(10,0))
                self.analysis_spinner.start()
                self.analysis_title.configure(text="Analisando o computador…", fg=C["blue"])
            else:
                self.analysis_spinner.stop()
                self.analysis_title.configure(text="Análise concluída", fg=C["ok"] if done else C["warn"])
                if done:
                    self.root.after(900, lambda: self._set_analysis_running(False, done=False))
                else:
                    panel.pack_forget()
        self.ui(_do)

    def _set_analysis_step(self, index, text=None, complete=False):
        try:
            labels=getattr(self,"analysis_steps",[])
            if text is not None and 0 <= index < len(labels):
                labels[index].configure(text=f"{['○','◌','✓'][2 if complete else 1] if complete else '•'}  {text}")
            for i,lbl in enumerate(labels):
                if i < index:
                    base=getattr(lbl,"_base_text",lbl.cget("text"))
                    lbl.configure(text=f"✓  {base.split('  ',1)[-1]}",fg=C["ok"])
                elif i == index:
                    base=text or getattr(lbl,"_base_text",lbl.cget("text"))
                    lbl.configure(text=f"•  {base.split('  ',1)[-1]}",fg=C["text"])
                else:
                    base=getattr(lbl,"_base_text",lbl.cget("text"))
                    lbl.configure(text=f"○  {base.split('  ',1)[-1]}",fg=C["faint"])
        except tk.TclError:
            pass

    def _probe(self):
        try:
            self._analysis_step(0,"Detectando hardware")
            self.set_status("Detectando hardware…",12)
            info={}
            if SIM:
                info={"cpu":"Modo de simulação","gpu":"Modo de simulação","ram":"—","os":platform.platform(),"disk":"","power":"—","cores":"","ram_type":"","os_ver":"—","disk_model":"—","user":""}
            else:
                info["cpu"]=ps_first_line("(Get-CimInstance Win32_Processor | Select-Object -First 1 -ExpandProperty Name)")
                info["cores"]=ps_first_line("(Get-CimInstance Win32_Processor | Select-Object -First 1 -ExpandProperty NumberOfCores)","—")
                code,out=ps("(Get-CimInstance Win32_VideoController | Where-Object { $_.Name } | Select-Object -ExpandProperty Name)")
                gpus=[l.strip() for l in(out or "").splitlines() if l.strip()]; info["gpu"]=" · ".join(gpus) if gpus else "Não identificada"
                info["ram"]=ps_first_line("[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB,0)","—")+" GB"
                rc=ps_first_line("(Get-CimInstance Win32_PhysicalMemory | Select-Object -First 1 -ExpandProperty SMBIOSMemoryType)","")
                info["ram_type"]={20:"DDR",21:"DDR2",24:"DDR3",26:"DDR4",34:"DDR5"}.get(int(rc) if rc.isdigit() else -1,"")
                info["os"]=ps_first_line("(Get-CimInstance Win32_OperatingSystem).Caption",platform.platform()); info["os_ver"]=ps_first_line("[System.Environment]::OSVersion.Version.Build","—")
                info["disk"]=ps_first_line("(Get-PhysicalDisk | Select-Object -First 1 -ExpandProperty MediaType)","—"); info["disk_model"]=ps_first_line("(Get-PhysicalDisk | Select-Object -First 1 -ExpandProperty FriendlyName)","—"); _,info["power"]=active_scheme()
                info["user"]=ps_first_line("$u=$env:USERNAME; $f=(Get-CimInstance Win32_UserAccount -Filter ('Name=\"' + $u + '\" AND LocalAccount=True') | Select-Object -First 1).FullName; if($f){$f}else{$u}",os.getenv("USERNAME",""))
            self.info=info

            self._analysis_step(1,"Medindo CPU, RAM, processos e armazenamento")
            self.set_status("Medindo recursos do sistema…",30)
            self.metrics=collect_system_metrics()

            self._analysis_step(2,"Analisando inicialização e aplicativos")
            self.set_status("Analisando inicialização…",46)
            items=self._startup_items() if not SIM else []
            self.startup_count=sum(1 for x in items if not x.get("disabled"))

            self._analysis_step(3,"Verificando otimizações já aplicadas")
            self.set_status("Verificando otimizações…",64)
            self._refresh_state()

            self._analysis_step(4,"Verificando jogos e finalizando diagnóstico")
            self.set_status("Finalizando diagnóstico…",84)
            self.has_cs2=bool(cs2_dir()) if not SIM else False
            self.diagnosis_ready = True
            self._set_analysis_step(4, "Diagnóstico finalizado", complete=True)
            self.set_status("Análise concluída.",100)
            self.ui(self._render_overview_data)
            self._set_analysis_running(False, done=True)
            self.ui(lambda:self.set_status("Pronto.",0))
        except Exception as ex:
            self.console(f"falha na análise: {ex}")
            self.toast("A análise terminou com alguns dados indisponíveis.","warn")
            self._set_analysis_running(False, done=False)
        finally:
            self._probe_running=False
            if getattr(self,"_scan_user_requested",False):
                self._scan_user_requested=False
                self.busy=False
                if hasattr(self,"scan_btn"):
                    self.ui(lambda:self.scan_btn.set_enabled(True))
            if getattr(self,"_verify_after_probe",False):
                self._verify_after_probe=False
                self.ui(self.verify_recommendations)

    def _user_name(self):
        raw=(self.info.get('user') or '').strip() or os.getenv('USERNAME') or os.getenv('USER') or ''
        raw=raw.split('\\')[-1].strip()
        if not raw: return 'jogador'
        return raw.split()[0].capitalize()

    def _health_snapshot(self):
        m=getattr(self,'metrics',{}) or {}; score=100; findings=[]
        free=m.get('free_gb')
        if isinstance(free,(int,float)):
            if free<10: score-=25; findings.append(('warn','Pouco espaço livre em C:'))
            elif free<20: score-=15; findings.append(('warn','Espaço livre em C: está baixo'))
            elif free<40: score-=5; findings.append(('info','Vale acompanhar o espaço livre em C:'))
        starts=getattr(self,'startup_count',0)
        if starts>12: score-=12; findings.append(('warn',f'{starts} itens de inicialização foram encontrados'))
        elif starts>8: score-=6; findings.append(('info',f'{starts} itens de inicialização estão ativos'))
        if not is_admin() and not SIM: findings.append(('info','Alguns ajustes só ficam disponíveis como administrador'))
        if not findings: findings.append(('ok','Nenhum sinal básico de manutenção foi detectado'))
        return max(0,min(100,int(score))),findings

    def _recommendations(self):
        recs=[]
        for t in self.tasks:
            if t.id in AUTO_SAFE_IDS and t.state is False: recs.append(('Otimização',t.title,t.summary,t))
        starts=getattr(self,'startup_count',0)
        if starts>8: recs.append(('Inicialização',f'Revisar {starts} itens de inicialização','Confira quais programas realmente precisam iniciar com o Windows.',None))
        free=(getattr(self,'metrics',{}) or {}).get('free_gb')
        if isinstance(free,(int,float)) and free<20: recs.append(('Armazenamento','Liberar espaço em C:',f'Há cerca de {free:.1f} GB livres. Uma limpeza pode recuperar espaço.',self.by_id.get('cleantemp')))
        return recs

    # ------------------------------------------------------------------ Otimizar agora (1 clique)
    def _one_click_note_text(self, text, active=True):
        lbl = getattr(self, "one_click_note", None)
        try:
            if lbl is not None and lbl.winfo_exists(): lbl.configure(text=text, fg=(C["blue"] if active else C["faint"]))
        except tk.TclError: pass

    def _set_one_click_ui(self, running):
        btn = getattr(self, "one_click_btn", None)
        try:
            if btn is not None and btn.winfo_exists():
                btn.set_enabled(not running)
                btn.itemconfig(btn.label, text=("Acelerando…" if running else ONE_CLICK_BUTTON_TEXT))
        except tk.TclError: pass
        self._one_click_note_text("Trabalhando… pode deixar o programa aberto." if running else ONE_CLICK_UNDO_NOTE, active=running)

    def _one_click_finish(self):
        self._one_click_active = False
        self._set_one_click_ui(False)

    def optimize_now(self):
        """Botão único: analisa, cria ponto de restauração (se o Windows permitir), aplica só o seguro e reversível,
        limpa temporários e mostra o resultado com a opção de desfazer."""
        if self.busy or getattr(self, "_one_click_active", False):
            self.toast("Já existe uma tarefa em andamento. Aguarde terminar.", "info"); return
        if not SIM and not is_admin():
            if messagebox.askyesno(APP, "Para otimizar, o PC Turbo precisa de permissão de administrador.\n\nReabrir agora com essa permissão?", parent=self.root): self.elevate()
            return
        self._one_click_active = True
        self._score_before = self._current_score()
        self._set_one_click_ui(True)
        def work():
            try:
                self.set_status("Analisando o que pode ser otimizado…", 8)
                self._refresh_state()
                selected, skipped = one_click_plan(self.tasks, has_battery())
                for t, why in skipped: self.console(f"ignorado    {t.title}: {why}")
                self.ui(self._one_click_go, selected, skipped)
            except Exception as ex:
                self.console(f"falhou      análise do Otimizar agora: {ex}")
                self.toast("Não consegui analisar o PC agora. Tente de novo em instantes.", "warn")
                self.ui(self._one_click_finish)
        threading.Thread(target=work, daemon=True).start()

    def _one_click_go(self, selected, skipped):
        self._one_click_skipped = skipped
        excluded = [t for t in selected if t.id in self._home_excluded]
        selected = [t for t in selected if t.id not in self._home_excluded]
        if not selected and excluded:
            self.toast("Você tirou todos os itens. Clique em algum para incluir de novo.", "info"); self._one_click_finish(); return
        if not selected:
            self.toast("Seu PC já está otimizado. Não há nada para fazer agora.", "ok"); self._one_click_finish(); return
        self._show_one_click_review(selected)

    def _show_one_click_review(self, candidates):
        """Mostra o plano do botão principal e só aplica após escolha explícita."""
        w = tk.Toplevel(self.root); w.title("Revisar otimização"); w.configure(bg=C["bg"]); w.transient(self.root)
        width, height = 720, 700
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - width) // 2)
        y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - height) // 2)
        self._fit_dialog(w, width, height, 620, 500)
        body = tk.Frame(w, bg=C["bg"]); body.pack(fill="both", expand=True, padx=26, pady=22)
        tk.Label(body, text="Pronto para acelerar", bg=C["bg"], fg=C["text"], font=(self.font, 18, "bold")).pack(anchor="w")
        tk.Label(body, text="Os ajustes abaixo podem ser desfeitos depois em Restauração. A limpeza de temporários apaga arquivos de vez (não vão para a Lixeira). Desmarque o que não quiser.",
                 bg=C["bg"], fg=C["dim"], font=(self.font, 10), wraplength=650, justify="left").pack(anchor="w", pady=(6, 14))
        vars_ = []
        for task in candidates:
            var = tk.BooleanVar(value=True); vars_.append((task, var))
            row = tk.Frame(body, bg=C["surface"]); row.pack(fill="x", pady=4)
            CheckBadge(row, var, bg=C["surface"], size=24).pack(side="left", padx=(12, 12))
            info = tk.Frame(row, bg=C["surface"]); info.pack(side="left", fill="x", expand=True, pady=9)
            tk.Label(info, text=task.title, bg=C["surface"], fg=C["text"], font=(self.font, 10, "bold")).pack(anchor="w")
            tk.Label(info, text=task.summary, bg=C["surface"], fg=C["dim"], font=(self.font, 9), wraplength=560, justify="left").pack(anchor="w", pady=(2, 0))
        restore = tk.BooleanVar(value=(is_admin() and not SIM))
        labeled_check(body, "Criar ponto de restauração antes", restore, C["bg"], C["text"], (self.font, 9)).pack(anchor="w", pady=(12, 0))
        footer = tk.Frame(w, bg=C["sidebar"], height=70); footer.pack(fill="x", side="bottom", before=body); footer.pack_propagate(False)
        def cancel():
            if w.winfo_exists(): w.destroy()
            self._one_click_finish()
        def confirm():
            chosen = [task for task, var in vars_ if var.get()]
            if not chosen:
                messagebox.showinfo(APP, "Selecione pelo menos uma melhoria.", parent=w); return
            w.destroy()
            needs_restore = any(task.id not in ONE_CLICK_CLEANUP for task in chosen)
            self.run_tasks(chosen, restore_first=bool(restore.get()) and needs_restore, label=ONE_CLICK_LABEL, quiet=True, restore_required=False, prechecked=True)
            if not self.busy: self._one_click_finish()
        w.protocol("WM_DELETE_WINDOW", cancel)
        self.btn(footer, "Acelerar agora", "apply", confirm, big=True, pulse=True).pack(side="right", padx=14, pady=14)
        self.btn(footer, "Cancelar", "ghost", cancel, big=True).pack(side="right", padx=8, pady=14)

    def verify_recommendations(self):
        """Verifica os estados e pede escolha explícita antes de qualquer alteração."""
        if self.busy:
            messagebox.showinfo(APP,'Aguarde a tarefa atual terminar.',parent=self.root); return
        if getattr(self,"_probe_running",False):
            self._verify_after_probe=True
            return
        # Sem a análise do hardware ainda: roda ela antes. Antes checava "not self.metrics", mas a tela Início já
        # preenche metrics (espaço livre) e aí a análise nunca rodava: Processador, Placa de vídeo e Sistema ficavam vazios.
        if not getattr(self,'diagnosis_ready',False) or not self.info:
            self._verify_after_probe=True
            self._start_probe(user_requested=True)
            return
        self.busy=True
        self.set_status('Verificando ajustes recomendados…',15)
        def work():
            try:
                self._refresh_state()
                candidates=reviewable_tasks(self.tasks,self.has_cs2)
                if getattr(self,'current_page','painel')=='painel': self.ui(self._render_overview_data)
                self.ui(self._show_recommendation_review,candidates)
            except Exception as ex:
                self.console(f'falha ao verificar recomendações: {ex}')
                self.toast('Não foi possível concluir a verificação dos ajustes.','warn')
            finally:
                self.busy=False
                self.set_status('Pronto.',0)
        threading.Thread(target=work,daemon=True).start()

    def _show_recommendation_review(self,candidates):
        if not candidates:
            self.toast('A verificação não encontrou ajustes seguros pendentes.','ok')
            self._finish_first_run()
            return
        w=tk.Toplevel(self.root); w.title('Verificar ajustes'); w.configure(bg=C['bg']); w.transient(self.root)
        width,height=860,760
        x=self.root.winfo_rootx()+max(0,(self.root.winfo_width()-width)//2)
        y=self.root.winfo_rooty()+max(0,(self.root.winfo_height()-height)//2)
        self._fit_dialog(w, width, height, 720, 580)
        head=tk.Frame(w,bg=C['bg']); head.pack(fill='x',padx=26,pady=(22,10))
        tk.Label(head,text='Verificação concluída',bg=C['bg'],fg=C['text'],font=(self.font,18,'bold')).pack(anchor='w')
        applied=sum(1 for task in self.tasks if task.state is True)
        desc=(f'{applied} ajuste(s) já aplicado(s) foram reconhecidos. Marque o que deseja aplicar agora. '
              'As sugestões seguras vêm marcadas; as opções adicionais ficam desmarcadas. Nada muda até você clicar em Continuar.')
        tk.Label(head,text=desc,bg=C['bg'],fg=C['dim'],font=(self.font,10),wraplength=790,justify='left').pack(anchor='w',pady=(6,0))
        scroll=Scrollable(w,C['bg']); scroll.pack(fill='both',expand=True,padx=16,pady=(0,8))
        choices=[]
        for task in candidates:
            recommended=task.id in AUTO_SAFE_IDS
            var=tk.BooleanVar(value=recommended); choices.append((task,var))
            card=Card(scroll.body,bg=C['surface'],hover_border=C['blue'],radius=18,pad=6,outer_bg=C['bg'])
            card.pack(fill='x',padx=6,pady=6); row=card.content
            CheckBadge(row,var,bg=C['surface']).pack(side='left',padx=(10,14),pady=10)
            info=tk.Frame(row,bg=C['surface']); info.pack(side='left',fill='x',expand=True,pady=7,padx=(0,10))
            top=tk.Frame(info,bg=C['surface']); top.pack(fill='x')
            tk.Label(top,text=task.title,bg=C['surface'],fg=C['text'],font=(self.font,11,'bold'),wraplength=590,justify='left').pack(side='left',anchor='w')
            tag='SUGERIDO' if recommended else 'OPCIONAL'
            color=C['ok'] if recommended else C['faint']
            pill_tag(top,tag,color,bg=C['surface']).pack(side='right',padx=(8,0))
            tk.Label(info,text=task.summary,bg=C['surface'],fg=C['dim'],font=(self.font,10),wraplength=720,justify='left').pack(anchor='w',pady=(4,0))
            tk.Label(info,text=' · '.join(task.details[:2]),bg=C['surface'],fg=C['faint'],font=(self.font,9),wraplength=720,justify='left').pack(anchor='w',pady=(5,0))
        footer=tk.Frame(w,bg=C['sidebar'],height=66); self._dock_footer(footer); footer.pack_propagate(False)
        selected_label=tk.Label(footer,text='',bg=C['sidebar'],fg=C['dim'],font=(self.font,9,'bold'))
        selected_label.pack(side='left',padx=18)
        def refresh_count(*_):
            count=sum(1 for _,var in choices if var.get())
            selected_label.configure(text=f'{count} ajuste(s) selecionado(s)')
        for _,var in choices: var.trace_add('write',refresh_count)
        refresh_count()
        restore=tk.BooleanVar(value=False)
        if is_admin() and not SIM:
            labeled_check(footer,'Criar ponto de restauração',restore,C['sidebar'],C['dim'],(self.font, 9)).pack(side='left',padx=(8,0))
        def continue_review():
            selected=[task for task,var in choices if var.get()]
            w.destroy()
            self._finish_first_run()
            if not selected:
                self.toast('Nenhum ajuste foi selecionado; nada foi alterado.','info')
                return
            self.run_tasks(selected,restore_first=bool(restore.get()),label='Ajustes escolhidos após verificação')
        self.btn(footer,'Continuar','apply',continue_review,big=True,pulse=True).pack(side='right',padx=(8,14),pady=12)
        self.btn(footer,'Cancelar','ghost',lambda:(w.destroy(),self._finish_first_run()),big=True).pack(side='right',padx=8,pady=12)
        w.grab_set()
        self.fade_children(scroll.body,35)

    def apply_cs2_profile(self):
        """Aplica de uma vez o conjunto de ajustes recomendados para o CS2 (CS2_PROFILE)."""
        if self.busy:
            messagebox.showinfo(APP,'Aguarde a tarefa atual terminar.',parent=self.root); return
        if not self.has_cs2:
            self.toast('Counter-Strike 2 não foi encontrado nesta máquina.','warn'); return
        self._profile_dialog('Perfil CS2', 'Aplica de uma vez os ajustes recomendados para o Counter-Strike 2: energia, prioridade de processo, perfil multimídia, rede e limpeza de shaders. Revise o que será alterado antes de aplicar.',
                             active_cs2_profile())

    def apply_ready_profile(self, key):
        """Perfis prontos da tela Otimizações (READY_PROFILES): mesma janela de revisão do perfil CS2."""
        if self.busy:
            messagebox.showinfo(APP,'Aguarde a tarefa atual terminar.',parent=self.root); return
        _, _, name, desc, ids = next(p for p in READY_PROFILES if p[0] == key)
        self._profile_dialog(f'Perfil {name}', desc + ' Revise o que será alterado antes de aplicar.', ids)

    def _profile_dialog(self, label, desc, ids):
        candidates=[self.by_id[i] for i in ids if i in self.by_id and self.by_id[i].state is not True]
        if not candidates:
            self.toast(f'O {label.lower()} já está totalmente aplicado.','ok'); return
        w=tk.Toplevel(self.root); w.title(label); w.configure(bg=C['bg']); w.transient(self.root)
        width,height=620,520
        x=self.root.winfo_rootx()+max(0,(self.root.winfo_width()-width)//2)
        y=self.root.winfo_rooty()+max(0,(self.root.winfo_height()-height)//2)
        self._fit_dialog(w, width, height, 560, 440); w.grab_set()
        scroll=Scrollable(w,C['bg']); scroll.pack(fill='both',expand=True); body=scroll.body
        tk.Label(body,text=label,bg=C['bg'],fg=C['text'],font=(self.font,18,'bold')).pack(anchor='w',padx=24,pady=(22,4))
        tk.Label(body,text=desc,bg=C['bg'],fg=C['dim'],font=(self.font,10),wraplength=560,justify='left').pack(anchor='w',padx=24,pady=(0,14))
        vars_=[]
        for t in candidates:
            var=tk.BooleanVar(value=True); vars_.append((t,var))
            row=tk.Frame(body,bg=C['surface']); row.pack(fill='x',padx=24,pady=4)
            CheckBadge(row,var,bg=C['surface'],size=24).pack(side='left',padx=(12,12))
            info=tk.Frame(row,bg=C['surface']); info.pack(side='left',fill='x',expand=True,pady=8)
            tk.Label(info,text=t.title,bg=C['surface'],fg=C['text'],font=(self.font,10,'bold')).pack(anchor='w')
            tk.Label(info,text=t.summary,bg=C['surface'],fg=C['dim'],font=(self.font,9),wraplength=430,justify='left').pack(anchor='w',pady=(2,0))
        restore=tk.BooleanVar(value=(is_admin() and not SIM))
        labeled_check(body,'Criar ponto de restauração antes',restore,C['bg'],C['text'],(self.font,9)).pack(anchor='w',padx=24,pady=(12,16))
        footer=tk.Frame(w,bg=C['sidebar'],height=64); self._dock_footer(footer); footer.pack_propagate(False)
        def confirm():
            selected=[t for t,v in vars_ if v.get()]
            if not selected: messagebox.showinfo(APP,'Selecione pelo menos um ajuste.',parent=w); return
            w.destroy(); self.run_tasks(selected,restore_first=bool(restore.get()),label=label)
        self.btn(footer,'Aplicar perfil','apply',confirm,big=True,pulse=True).pack(side='right',padx=14,pady=12)
        self.btn(footer,'Cancelar','ghost',w.destroy,big=True).pack(side='right',padx=8,pady=12)

    def _search_go(self, it):
        """Leva ao resultado: a tela; num ajuste, também abre os detalhes dele."""
        page = it["key"] if it["kind"] == "page" else ("servicos" if it["kind"] == "service" else self.by_id[it["key"]].group)
        if page != "inicio" and not SETTINGS.get("advanced_mode"): self.set_advanced(True)
        self.show(page)
        if it["kind"] == "task" and it["key"] in self.by_id: self.root.after(60, lambda: self.show_details(self.by_id[it["key"]]))

    def open_search(self, _e=None):
        old = getattr(self, "_search_win", None)
        if old is not None and old.winfo_exists():
            self._search_entry.focus_set(); return "break"
        items = build_search_items(self.tasks, SERVICE_CATALOG)
        # Painel dentro da própria janela (e não uma janela sem borda): no Windows, janela sem borda não recebe o teclado.
        # Cartão arredondado com borda clara, por cima da página
        w = Card(self.root, bg=C["surface"], border=_lerp_color(C["border"], C["primary"], 0.55), radius=18, pad=6, outer_bg=C["bg"]); self._search_win = w
        W, H = 620, 500
        w.place(relx=0.5, y=96, anchor="n", width=W, height=H); w.lift()
        inner = w.content
        top = tk.Frame(inner, bg=C["surface"]); top.pack(fill="x", padx=14, pady=(10, 12))
        ic = tk.Canvas(top, width=26, height=26, bg=C["surface"], highlightthickness=0)
        lupa = asset_img("buscar_26.png")
        if lupa: ic.create_image(13, 13, image=lupa)
        else: draw_line_icon(ic, "busca", 13, 13, C["dim"])
        ic.pack(side="left")
        var = tk.StringVar()
        entry = tk.Entry(top, textvariable=var, bg=C["surface"], fg=C["text"], insertbackground=C["text"], relief="flat", bd=0,
                         highlightthickness=0, font=(self.font, 14))
        entry.pack(side="left", fill="x", expand=True, padx=(10, 10)); self._search_entry = entry
        pill_tag(top, "Esc", C["faint"], C["surface"], fill=C["raised"], font=(self.font, 9, "bold")).pack(side="right")
        tk.Frame(inner, bg=C["border"], height=1).pack(fill="x", padx=10)
        tk.Label(inner, text="↑ ↓ escolhe   Enter abre   Esc fecha", bg=C["surface"], fg=C["faint"], font=(self.font, 9)).pack(side="bottom", anchor="w", padx=20, pady=(0, 10))
        lst = tk.Frame(inner, bg=C["surface"]); lst.pack(fill="both", expand=True, padx=8, pady=8)
        st = {"res": [], "sel": 0, "rows": []}

        def close(_e=None):
            try: self.root.unbind("<Button-1>", st.get("click_id"))
            except tk.TclError: pass
            if w.winfo_exists(): w.destroy()
            return "break"
        def highlight(i):
            if not st["rows"]: return
            st["sel"] = i % len(st["rows"])
            for j, (cv, *widgets) in enumerate(st["rows"]):
                bg = C["raised"] if j == st["sel"] else C["surface"]
                cv.itemconfig("hl", fill=bg)   # fundo arredondado da linha
                for wd in widgets: wd.configure(bg=bg)
        def choose(i=None):
            if not st["res"]: return "break"
            it = st["res"][st["sel"] if i is None else i]
            close(); self._search_go(it); return "break"
        def render(*_):
            for c in lst.winfo_children(): c.destroy()
            q = var.get().strip()
            st["res"] = search_items(q, items) if q else [it for it in items if it["kind"] == "page"][:8]
            st["rows"] = []
            if not st["res"]:
                tk.Label(lst, text=f'Nada encontrado para "{q}". Tente outra palavra, como "limpeza", "jogos" ou "internet".',
                         bg=C["surface"], fg=C["dim"], font=(self.font, 10), wraplength=540, justify="left").pack(anchor="w", padx=12, pady=14)
                return
            for i, it in enumerate(st["res"]):
                cv = tk.Canvas(lst, height=44, bg=C["surface"], highlightthickness=0, cursor="hand2"); cv.pack(fill="x", pady=1)
                row = tk.Frame(cv, bg=C["surface"], cursor="hand2")
                def fit(e, cv=cv, row=row):
                    cv.delete("hl"); cv.create_polygon(_round_pts(0, 0, e.width, 44, 12), smooth=True, fill=row.cget("bg"), outline="", tags="hl")
                    cv.tag_lower("hl"); cv.coords("body", 10, 2); cv.itemconfig("body", width=e.width - 20, height=40)
                cv.create_window(10, 2, window=row, anchor="nw", tags="body"); cv.bind("<Configure>", fit)
                chip = tk.Canvas(row, width=34, height=34, bg=C["surface"], highlightthickness=0)
                menu = asset_img(f"{it['icon']}_32.png", "menu") if it["kind"] == "page" and it["where"] == "Tela" else None
                if menu: chip.create_image(17, 17, image=menu)   # telas: o mesmo ícone do menu lateral
                elif not put_tile3d(chip, TASK_ICON.get(it["key"], it["icon"]) if it["kind"] == "task" else it["icon"], 34):   # ajuste: o ícone do que ele mexe
                    chip.create_polygon(_round_pts(2, 2, 32, 32, 9), smooth=True, fill=C["border"], outline="")
                    draw_line_icon(chip, it["icon"], 17, 17, C["dim"])
                chip.pack(side="left", padx=(0, 12), pady=3)
                title = tk.Label(row, text=it["title"], bg=C["surface"], fg=C["text"], font=(self.font, 10, "bold"), anchor="w")
                title.pack(side="left")
                where = tk.Label(row, text=it["where"], bg=C["surface"], fg=C["faint"], font=(self.font, 9)); where.pack(side="right", padx=(12, 2))
                st["rows"].append((cv, row, chip, title, where))
                for wd in (cv, row, chip, title, where):
                    wd.bind("<Button-1>", lambda _e, i=i: choose(i)); wd.bind("<Enter>", lambda _e, i=i: highlight(i))
            highlight(0)
        def outside(ev):
            if not w.winfo_exists() or ev.widget.winfo_toplevel() is not self.root: return
            if not (w.winfo_rootx() <= ev.x_root <= w.winfo_rootx() + W and w.winfo_rooty() <= ev.y_root <= w.winfo_rooty() + H): close()
        var.trace_add("write", render)
        entry.bind("<Down>", lambda _e: (highlight(st["sel"] + 1), "break")[1])
        entry.bind("<Up>", lambda _e: (highlight(st["sel"] - 1), "break")[1])
        entry.bind("<Return>", lambda _e: choose())
        entry.bind("<Escape>", close)
        render()
        # Liga o "clique fora fecha" depois deste clique, senão o próprio clique que abriu a busca já a fecharia.
        self.root.after(50, lambda: w.winfo_exists() and st.__setitem__("click_id", self.root.bind("<Button-1>", outside, add="+")))
        self.root.focus_force(); entry.focus_set()
        return "break"

    def run_windows_repair(self):
        if self.busy:
            self.toast('Aguarde a tarefa atual terminar.','info'); return
        if not is_admin() and not SIM: self.elevate(); return
        if not messagebox.askyesno(APP,'Reparar o Windows?\n\nO PC Turbo roda o DISM e o SFC, as ferramentas do próprio Windows. '
                                   'Leva de 15 a 60 minutos e precisa de internet. Dá para usar o PC enquanto isso, mas não desligue.\n\n'
                                   'Antes, o PC Turbo tenta criar um ponto de restauração.',parent=self.root): return
        self.busy=True; self.work_popup('Reparando o Windows')
        if not self.console_visible: self.toggle_console()
        self.set_status('Reparando o Windows… pode levar até 1 hora',30)
        def work():
            try:
                create_restore_point(self.console)
                result=run_windows_repair(self.console)
                save_settings(last_repair={'at':datetime.now().isoformat(timespec='minutes'),'kind':result['kind'],'title':result['title']})
                self.toast(f"{result['title']}. {result['detail']}",{'ok':'ok','warn':'warn','err':'err'}.get(result['kind'],'info'))
            except Exception as ex:
                self.console(f'erro no reparo do Windows: {ex}'); self.toast('O reparo não terminou. Veja o Registro.','err')
            finally:
                self.busy=False; self.set_status('Pronto.',0)
                self.ui(lambda: self.current_page=='restauracao' and self.show('restauracao'))
        threading.Thread(target=work,daemon=True).start()

    def _refresh_state(self):
        applied = total = 0
        for t in self.tasks:
            state = None
            if t.check:
                try: state = t.check()
                except Exception: state = None
            t.state = state; t.checked = True
            if state is not None:
                total += 1; applied += 1 if state else 0
            self.ui(self._paint_task_state, t.id)
        self.score = int(100 * applied / total) if total else 0
        self.applied_count = applied
        self.pending_count = max(0, total - applied)

    def _paint_task_state(self, tid):
        lbl = self.status_labels.get(tid)
        t = self.by_id.get(tid)
        if not lbl or not t: return
        state = getattr(t, "state", None)
        if state is True:
            lbl.set("✓ Aplicado", fill="#164B35", fg=C["ok_hi"], outline=C["ok"])
        elif state is False:
            lbl.set("Disponível", fill=C["raised"], fg=C["dim"], outline=C["border"])
        else:
            lbl.set("", fill=C["surface"], fg=C["dim"], outline=C["surface"])

        btn = self.task_buttons.get(tid)
        if btn and btn.winfo_exists():
            disabled_by_context = bool(getattr(t, "_context_disabled", False))
            if state is True:
                btn.itemconfig(btn.label, text="✓ Aplicado")
                btn.set_enabled(False)
            elif disabled_by_context:
                btn.itemconfig(btn.label, text="Aplicar")
                btn.set_enabled(False)
            else:
                btn.itemconfig(btn.label, text="Aplicar")
                btn.set_enabled(True)
        foot, tag = self.task_tags.get(tid, (None, None))
        if state is True and tag is not None and tag.winfo_exists() and not tag._applied:
            # cartão compacto: etiqueta verde "Aplicado" e sem o botão Aplicar
            tag.destroy(); new = pill_tag(foot, "Aplicado", C["ok_hi"], C["surface"], fill="#123B2B", font=(self.font, 9, "bold"), mark="check")
            new.pack(side="left"); new._applied = True; self.task_tags[tid] = (foot, new)
            if btn and btn.winfo_exists(): btn.pack_forget()
            if t.reversible and not getattr(t, "_context_disabled", False) and self._revert_entries(t):
                self.btn(foot, "Reverter", "danger_ghost", lambda t=t: self.revert_task(t)).pack(side="right", padx=(0, 6))

    # Pedaços da chave no histórico que só estes ajustes (sem lista de registro) gravam: acha o que foi feito em "Acelerar meu PC" antes da 6.2.9.
    TASK_KEY_HINTS = {"unpark": ("0cc5b647",), "turboboost": ("be337238",), "power": ("scheme",), "gpumax": ("PerfLevelSrc", "PowerMizer"),
                      "privacy": ("AllowTelemetry", "diagtrack", "dmwappushservice", "diagnosticshub", "retaildemo", "mapsbroker"),
                      "xbox": ("xblauthmanager", "xblgamesave", "xboxgipsvc", "xboxnetapisvc"), "printer": ("spooler",)}

    def _revert_entries(self, t):
        return JOURNAL.task_entries(t.id, t.title, {f"{p}|{n}" for p, n, _, _ in t.ops}, self.TASK_KEY_HINTS.get(t.id, ()))

    def revert_task(self, t):
        """Volta um ajuste ao que era antes do PC Turbo, usando o histórico de desfazer (só as alterações dele)."""
        if self.busy: return
        entries = self._revert_entries(t)
        if not entries:
            messagebox.showinfo(APP, f"Não achei no histórico do PC Turbo o valor de antes de \"{t.title}\".\n\n"
                                     "Ele pode ter sido feito por outro programa, direto no Windows ou antes de o PC Turbo guardar histórico. Nada foi mudado.", parent=self.root); return
        self._revert_go([(t, entries)])

    def revert_tasks(self, tasks):
        """Reverte vários ajustes de uma vez, com uma pergunta só."""
        if self.busy: return
        items = [(t, e) for t in tasks for e in [self._revert_entries(t)] if e]
        if items: self._revert_go(items)

    def _revert_go(self, items):
        tasks = [t for t, _ in items]; n = sum(len(e) for _, e in items)
        what = f"\"{tasks[0].title}\"" if len(tasks) == 1 else f"{len(tasks)} ajustes"
        if not messagebox.askyesno(APP, f"Reverter {what}?\n\n" + ("" if len(tasks) == 1 else "\n".join("• " + t.title for t in tasks) + "\n\n")
                                        + f"Volta {n} configuraç{'ão' if n == 1 else 'ões'} ao que eram antes do PC Turbo."
                                        + ("\nPode ser preciso reiniciar o PC." if any(t.reboot for t in tasks) else ""), parent=self.root): return
        if any(t.admin for t in tasks) and not is_admin() and not SIM: self.elevate(); return
        self.busy = True
        def work():
            try:
                restored = failed = 0
                for t, entries in items:
                    ok, bad = JOURNAL.undo_entries(entries, self.console); restored += ok; failed += bad
                    try: t.state = t.check() if t.check else None
                    except Exception: t.state = None
                name = tasks[0].title if len(tasks) == 1 else f"{len(tasks)} ajustes"
                if failed: self.toast(f"{name}: {restored} configurações revertidas, {failed} falharam. Veja o Registro.", "warn", icon=task_icon(tasks[0]))
                else: self.toast(f"{name} revertido{'' if len(tasks) == 1 else 's'}.", "ok", icon=task_icon(tasks[0]))
            finally:
                self.busy = False; self.ui(lambda: self._rerender(getattr(self, "current_page", "painel")))
        threading.Thread(target=work, daemon=True).start()

    def show(self, key):
        # A página é refeita com a pintura congelada (freeze_page): a tela troca de uma vez, sem piscar.
        self.current_page = key
        for k, item in self.nav.items(): item.set_active(k == key)
        if key in self.nav: self.nav[key].set_badge(False)   # abriu a tela: a novidade foi vista
        quiet = getattr(self, "_quiet_render", False)
        snap = None if quiet else self._snap_cover()   # foto da tela antiga, antes de mexer
        self.freeze_page(True)
        try: self._build_page(key, quiet)
        finally:
            self.freeze_page(False)
            if snap: self._snap_fade(snap)

    def _build_page(self, key, quiet):
        for w in self.page.body.winfo_children(): w.destroy()
        self.status_labels.clear()
        self.task_buttons.clear()
        self.cpu_chip = None; self.ram_chip = None; self.baseline_lbl = None
        if not quiet: self.page.canvas.yview_moveto(0)
        {
            "inicio": self.page_inicio,
            "painel": self.page_painel,
            "diagnostico": self.page_diagnostico,
            "programas": self.page_programas,
            "desempenho": self.page_optimizations,
            "jogos": self.page_games,
            "gpu": self.page_gpu,
            "rede": lambda: self.page_group("rede", "Rede", "Tudo aqui mira em latência, não em velocidade de download."),
            "servicos": self.page_services,
            "inicializacao": self.page_inicializacao,
            "drivers": self.page_drivers,
            "sistema": lambda: self.page_group("sistema", "Sistema", "Saúde dos discos, serviços e coleta de dados que rodam mesmo com o computador ocioso."),
            "limpeza": lambda: self.page_group("limpeza", "Limpeza", "Espaço em disco e caches."),
            "restauracao": self.page_restauracao,
        }.get(key, self.page_inicio)()

    def _snap_cover(self):
        """Animação de troca de tela sem piscar: fotografa a página atual (BitBlt da tela) numa janela
        do Windows por cima dela, monta a página nova congelada por baixo e some com a foto aos poucos
        (transparência feita pelo Windows). Resultado: a tela antiga se dissolve na nova. Nada da página
        é redesenhado durante a animação, por isso não pisca. A janela não pega foco nem clique."""
        if not IS_WIN or THEME == "contrast": return None
        try:
            if not self.root.winfo_viewable(): return None
            from ctypes import wintypes as W
            u32, g32 = ctypes.windll.user32, ctypes.windll.gdi32
            H = ctypes.c_void_p
            for fn, args, res in ((u32.CreateWindowExW, [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, H, H, H, H], H),
                                  (u32.GetDC, [H], H), (u32.ReleaseDC, [H, H], ctypes.c_int), (g32.CreateCompatibleDC, [H], H),
                                  (g32.CreateCompatibleBitmap, [H, ctypes.c_int, ctypes.c_int], H), (g32.SelectObject, [H, H], H),
                                  (g32.BitBlt, [H, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, H, ctypes.c_int, ctypes.c_int, W.DWORD], W.BOOL),
                                  (g32.DeleteDC, [H], W.BOOL), (g32.DeleteObject, [H], W.BOOL), (u32.SendMessageW, [H, W.UINT, H, H], H),
                                  (u32.SetLayeredWindowAttributes, [H, W.DWORD, ctypes.c_ubyte, W.DWORD], W.BOOL),
                                  (u32.SetWindowPos, [H, H, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT], W.BOOL),
                                  (u32.ShowWindow, [H, ctypes.c_int], W.BOOL), (u32.UpdateWindow, [H], W.BOOL)):
                fn.argtypes, fn.restype = args, res
            c = self.page.canvas; x, y, w, h = c.winfo_rootx(), c.winfo_rooty(), c.winfo_width(), c.winfo_height()
            if w < 50 or h < 50: return None
            hwnd = getattr(self, "_snap_hwnd", None)
            if not hwnd:
                owner = int(self.root.wm_frame(), 16)
                # WS_EX_LAYERED | TRANSPARENT | NOACTIVATE | TOOLWINDOW ; WS_POPUP | SS_BITMAP
                hwnd = self._snap_hwnd = u32.CreateWindowExW(0x80000 | 0x20 | 0x08000000 | 0x80, "STATIC", None, 0x80000000 | 0x0E,
                                                             x, y, w, h, owner, None, None, None)
                if not hwnd: return None
            sdc = u32.GetDC(None); mdc = g32.CreateCompatibleDC(sdc); bmp = g32.CreateCompatibleBitmap(sdc, w, h)
            old = g32.SelectObject(mdc, bmp); g32.BitBlt(mdc, 0, 0, w, h, sdc, x, y, 0x00CC0020)   # SRCCOPY
            g32.SelectObject(mdc, old); g32.DeleteDC(mdc); u32.ReleaseDC(None, sdc)
            prev = u32.SendMessageW(hwnd, 0x0172, None, bmp)   # STM_SETIMAGE, IMAGE_BITMAP
            if prev: g32.DeleteObject(prev)
            u32.SetLayeredWindowAttributes(hwnd, 0, 255, 2)   # LWA_ALPHA
            u32.SetWindowPos(hwnd, None, x, y, w, h, 0x0010 | 0x0040)   # SWP_NOACTIVATE | SWP_SHOWWINDOW
            u32.UpdateWindow(hwnd)
            return hwnd
        except Exception as ex:
            self._snap_err = repr(ex); self._snap_hwnd = None
            return None

    def _snap_fade(self, hwnd, duration=0.3):
        """Some com a foto numa thread própria: se a janela estiver ocupada montando a página ou lendo algo,
        a animação continua suave (no Diagnóstico ela travava no meio). As duas chamadas do Windows usadas
        aqui funcionam fora da thread da janela; ShowWindowAsync não espera a janela responder."""
        u32 = ctypes.windll.user32
        token = self._snap_token = object()
        def run():
            t0 = time.perf_counter()
            while self._snap_token is token:
                k = min(1.0, (time.perf_counter() - t0) / duration)
                u32.SetLayeredWindowAttributes(hwnd, 0, int(255 * (1 - k * k * (3 - 2 * k))), 2)
                if k >= 1: u32.ShowWindowAsync(ctypes.c_void_p(hwnd), 0); return   # SW_HIDE
                time.sleep(0.012)
        threading.Thread(target=run, daemon=True).start()

    def freeze_page(self, on):
        """Congela a pintura da área da página enquanto ela é refeita (WM_SETREDRAW do Windows).
        O Tk pinta cada pedaço assim que cria, e a tela piscava por 0,1 a 0,4 s a cada troca ou
        atualização. Congelado, o Windows mantém a imagem anterior; ao soltar, tudo é pintado de uma vez.
        Aceita chamadas aninhadas: só solta no último."""
        if not IS_WIN: return
        depth = getattr(self, "_freeze_depth", 0)
        try:
            hwnd = self.page.winfo_id(); u32 = ctypes.windll.user32
            if on:
                if depth == 0: u32.SendMessageW(hwnd, 0x000B, 0, 0)   # WM_SETREDRAW = FALSE
                self._freeze_depth = depth + 1
                return
            self._freeze_depth = depth = max(0, depth - 1)
            if depth: return
            self.page.update_idletasks()   # termina medidas e desenhos ainda escondido
            u32.SendMessageW(hwnd, 0x000B, 1, 0)
            # RDW_INVALIDATE | RDW_ERASE | RDW_ALLCHILDREN | RDW_UPDATENOW: repinta tudo agora
            u32.RedrawWindow(hwnd, None, None, 0x0001 | 0x0004 | 0x0080 | 0x0100)
            self.page.update_idletasks()
        except (tk.TclError, OSError, AttributeError):
            self._freeze_depth = 0

    def header(self, title, subtitle):
        box = tk.Frame(self.page.body, bg=C["bg"])
        box.pack(fill="x", padx=34, pady=(30, 4))
        tk.Label(box, text=title, bg=C["bg"], fg=C["text"], font=(self.font, 26, "bold")).pack(anchor="w")
        sub = tk.Label(box, text=subtitle, bg=C["bg"], fg=C["dim"], font=(self.font, 10), justify="left")
        sub.pack(anchor="w", pady=(6, 0)); self.fluid_wrap(sub, box, margin=4)
        return box

    def page_optimizations(self):
        """Tela de otimizações com o padrão visual dos cards da prévia HTML."""
        self.header("Otimizações", "Controles reversíveis para equilibrar desempenho e estabilidade.")
        intro = self.surface(pad=20, pady=(16, 8), bg=C["raised"], hover=C["blue"])
        top = tk.Frame(intro, bg=C["raised"]); top.pack(fill="x")
        StatusBadge(top, "● reversível", bg=C["raised"], fill="#123B2B", fg=C["ok_hi"], height=26).pack(side="right")
        info = tk.Frame(top, bg=C["raised"]); info.pack(side="left", fill="x", expand=True)
        tk.Label(info, text="Ajuste seu PC com segurança", bg=C["raised"], fg=C["text"], font=(self.font, 17, "bold")).pack(anchor="w")
        sub = tk.Label(info, text="Escolha uma melhoria, leia os detalhes e aplique somente o que fizer sentido para você.", bg=C["raised"], fg="#AEB8C7", font=(self.font, 10), justify="left")
        sub.pack(anchor="w", pady=(5, 0)); self.fluid_wrap(sub, info, margin=6)
        self._build_ready_profiles(self.page.body)
        tasks = [t for t in self.tasks if t.group == "desempenho"]
        self.render_applied_summary(self.page.body, tasks)
        visible, hidden = self._split_by_mode(tasks)
        grid = CardGrid(self.page.body, self._cols_current)
        for task in visible:
            grid.add(lambda cell, task=task: self.optimization_card(cell, task))
        grid.pack(fill="x", padx=28, pady=(16, 6))
        self.reveal_grid(grid)
        self._render_hidden_note(self.page.body, hidden)
        tk.Frame(self.page.body, bg=C["bg"], height=24).pack()

    def optimization_card(self, cell, task, disabled=False):
        """Card compacto com ícone, descrição, selo e ações no rodapé."""
        task._disabled = disabled
        applied = task.state is True
        icon_bg, icon_fg = {"desempenho": ("#173B5C", "#80C6FF"), "jogos": ("#123B2B", "#70E7AC"), "rede": ("#30204D", "#C8AAFF"), "limpeza": ("#4B2B1B", "#FFB184")}.get(task.group, ("#263140", C["blue"]))
        card = Card(cell, bg=C["surface"], hover_border=C["ok"] if applied else C["blue"], pad=17, outer_bg=C["bg"])
        card.pack(fill="both", expand=True)
        inner = card.content
        icon = tk.Canvas(inner, width=36, height=36, bg=C["surface"], highlightthickness=0)
        icon.create_polygon(_round_pts(0, 0, 36, 36, 11), smooth=True, fill=icon_bg, outline="")
        draw_line_icon(icon, task_icon(task), 18, 18, icon_fg); put_tile3d(icon, task_icon(task), 36); icon.pack(anchor="w", pady=(0, 10))
        tk.Label(inner, text=task.title, bg=C["surface"], fg=(C["faint"] if disabled else C["text"]), font=(self.font, 11, "bold"), wraplength=250, justify="left", anchor="w").pack(anchor="w")
        tk.Label(inner, text=task.summary, bg=C["surface"], fg=(C["faint"] if disabled else C["dim"]), font=(self.font, 9), wraplength=250, justify="left", anchor="w", height=3).pack(anchor="w", fill="x", pady=(6, 12))
        foot = tk.Frame(inner, bg=C["surface"]); foot.pack(fill="x", side="bottom")
        tag_text = "Aplicado" if applied else ("Reversível" if task.reversible else task.level)
        tag_fg = C["ok_hi"] if applied or task.reversible else C["warn"]; tag_bg = "#123B2B" if applied or task.reversible else "#4A3B16"
        tag = pill_tag(foot, tag_text, tag_fg, C["surface"], fill=tag_bg, font=(self.font, 9, "bold"), mark="check" if applied else None); tag.pack(side="left")
        tag._applied = applied; self.task_tags[task.id] = (foot, tag)
        self.btn(foot, "Detalhes", "ghost", lambda t=task: self.show_details(t)).pack(side="right")
        # verde = fazer (Aplicar); borda vermelha = desfazer (Reverter); cinza = só ler (Detalhes)
        apply_btn = self.btn(foot, "✓ Aplicado" if applied else "Aplicar", "go", (lambda: None) if (disabled or applied) else (lambda t=task: self.run_tasks([t])), disabled=(disabled or applied))
        if not applied: apply_btn.pack(side="right", padx=(0, 6))   # aplicado: a etiqueta já diz, sem botão apagado repetindo
        elif task.reversible and not disabled and self._revert_entries(task): self.btn(foot, "Reverter", "danger_ghost", lambda t=task: self.revert_task(t)).pack(side="right", padx=(0, 6))
        state_lbl = StatusBadge(inner, "", bg=C["surface"], fill=C["surface"], fg=C["dim"], outline=C["surface"], height=1)
        self.status_labels[task.id] = state_lbl; task._context_disabled = disabled; self.task_buttons[task.id] = apply_btn

    def surface(self, parent=None, pad=20, bg=C["surface"], hover=None, **pack):
        opts = {"fill": "x", "padx": 34, "pady": 7}
        opts.update(pack)
        host = parent or self.page.body
        if getattr(host, "_section_cell", False): opts.update(fill="both", expand=True, padx=0, pady=0)   # a grade já dá o espaço
        card = Card(host, bg=bg, hover_border=hover, pad=pad, outer_bg=_bg_of(host))
        card.pack(**opts)
        return card.content

    def _build_home_history(self, parent):
        h = history_numbers(JOURNAL.get_actions(), SETTINGS.get("freed_total"))
        D = self.display_font
        wrap = tk.Frame(parent, bg=C["bg"]); wrap.pack(fill="x", pady=(8, 0))
        tk.Label(wrap, text="Histórico neste PC", bg=C["bg"], fg=C["text"], font=(D, 14, "bold")).pack(anchor="w", padx=6, pady=(0, 8))
        grid = tk.Frame(wrap, bg=C["bg"]); grid.pack(fill="x")
        grid.grid_columnconfigure((0, 1, 2), weight=1, uniform="hist")
        cells = (
            (human(h["freed"]) if h["freed"] else "0 GB", "Liberado nas limpezas", "", "limpeza", "Abrir Limpeza"),
            (str(h["changes"]), "Mudanças anotadas", f"{h['runs']} {'execução' if h['runs'] == 1 else 'execuções'}", "restauracao", "Ver o histórico em Restauração"),
            (str(h["undoable"]), "Dá para desfazer", "em Restauração", "restauracao", "Desfazer em Restauração"),
        )
        for col, (big, label, sub, page, hint) in enumerate(cells):
            card = Card(grid, bg=C["surface"], hover_border=C["ember"], pad=18, outer_bg=C["bg"])
            card.grid(row=0, column=col, sticky="nsew", padx=6)
            cap = tk.Label(card.content, text=label, bg=C["surface"], fg=C["dim"], font=(self.font, 10), justify="left"); cap.pack(anchor="w"); self.fluid_wrap(cap, card.content, margin=2, minimum=60)
            line = tk.Frame(card.content, bg=C["surface"]); line.pack(anchor="w", pady=(6, 0))
            tk.Label(line, text=big, bg=C["surface"], fg=C["text"], font=(D, 24, "bold")).pack(side="left")
            if sub: tk.Label(line, text=sub, bg=C["surface"], fg=C["faint"], font=(self.font, 9)).pack(side="left", padx=(10, 0), pady=(10, 0))
            self.make_clickable(card, lambda page=page: (self.set_advanced(True) if not SETTINGS.get("advanced_mode") else None, self.show(page)), hint)

    def make_clickable(self, card, command, hint=None):
        """Cartão inteiro clicável, com a seta no canto dizendo que ele leva a outra tela."""
        host = card.content if isinstance(card, Card) else card
        arrow = tk.Canvas(host, width=16, height=16, bg=_bg_of(host), highlightthickness=0)
        draw_line_icon(arrow, "seta", 8, 8, C["faint"]); arrow.place(relx=1.0, rely=1.0, anchor="se")   # canto de baixo: o de cima tem etiquetas
        self._bind_goal_tree(card, command)
        if isinstance(card, Card):
            card.configure(takefocus=1)
            card.bind("<FocusIn>", card._enter, add="+"); card.bind("<FocusOut>", lambda _e: (setattr(card, "_target", 0.0), card._kick()), add="+")
            for key in ("<Return>", "<KP_Enter>", "<space>"): card.bind(key, lambda _e: (command(), "break")[1], add="+")
        if hint: Tooltip(card, hint)
        return card

    def fluid_wrap(self, label, container, margin=80, minimum=220):
        """Quebra o texto pela largura real do cartão: com a janela estreita o texto desce de linha em vez de ser cortado."""
        last = [-9]
        def fit(ev):
            # Ignora até 2 px (cabem na margem): se a largura não divide por 3, o pixel que sobra troca de coluna a cada ajuste, sem parar, e a tela trava.
            if abs(ev.width - last[0]) <= 2: return
            last[0] = ev.width
            try: label.configure(wraplength=max(minimum, ev.width - margin))
            except tk.TclError: pass
        container.bind("<Configure>", fit, add="+")

    def icon_chip(self, parent, key, fill, color, size=34):
        cv = tk.Canvas(parent, width=size, height=size, bg=_bg_of(parent), highlightthickness=0)
        cv.create_polygon(_round_pts(0, 0, size, size, 10), smooth=True, fill=fill, outline="")
        draw_line_icon(cv, key, size / 2, size / 2, color); put_tile3d(cv, key, size)
        return cv

    def metric_card(self, parent, icon, icon_bg, icon_fg, badge, label, value):
        card = Card(parent, bg=C["surface"], hover_border=icon_fg, pad=16, outer_bg=_bg_of(parent))
        n = len(parent.grid_slaves()); per_row = 4 if self._cols() >= 3 else 2
        parent.columnconfigure(n % per_row, weight=1, uniform="metric"); card.grid(row=n // per_row, column=n % per_row, sticky="nsew", padx=5, pady=5)
        inner = card.content
        top = tk.Frame(inner, bg=C["surface"]); top.pack(fill="x")
        chip = tk.Canvas(top, width=34, height=34, bg=C["surface"], highlightthickness=0)
        chip.create_polygon(_round_pts(0, 0, 34, 34, 10), smooth=True, fill=icon_bg, outline="")
        ikey = {"🖥": "cpu", "🎮": "gpu", "💾": "ram", "🗄": "disco"}.get(icon, icon)
        draw_line_icon(chip, ikey, 17, 17, icon_fg); put_tile3d(chip, ikey, 34)
        chip.pack(side="left")
        if badge:
            tk.Label(top, text=badge, bg=icon_bg, fg=icon_fg, font=(self.font, 9, "bold"), padx=8, pady=2).pack(side="right", anchor="n")
        tk.Label(inner, text=label, bg=C["surface"], fg=C["faint"], font=(self.font, 9)).pack(anchor="w", pady=(12, 0))
        val = tk.Label(inner, text=value, bg=C["surface"], fg=C["text"], font=(self.font, 12, "bold"), justify="left", anchor="w"); val.pack(anchor="w", pady=(3, 0))
        self.fluid_wrap(val, inner, margin=20, minimum=60)   # 20: a seta no canto
        return card

    def _bind_goal_tree(self, widget, command):
        """Faz um cartão inteiro responder ao clique, não apenas ao texto do botão."""
        try:
            widget.configure(cursor="hand2")
            widget.bind("<Button-1>", lambda _e: command(), add="+")
        except tk.TclError:
            pass
        for child in widget.winfo_children():
            self._bind_goal_tree(child, command)

    def _goal_zoom(self, card, active):
        """Zoom discreto: o conteúdo ganha espaço e a borda fica mais luminosa."""
        target = 1.0 if active else 0.0
        card._goal_zoom_target = target
        if getattr(card, "_goal_zoom_running", False): return
        card._goal_zoom_running = True
        if not hasattr(card, "_goal_zoom_value"): card._goal_zoom_value = 0.0
        def step():
            try:
                value = card._goal_zoom_value
                value += (card._goal_zoom_target - value) * 0.28
                if abs(card._goal_zoom_target - value) < 0.04: value = card._goal_zoom_target
                card._goal_zoom_value = value
                pad = int(round(15 - 5 * value))
                card.content.pack_configure(padx=pad, pady=pad)
                card.canvas.itemconfig("shape", width=1.2 + 1.8 * value)
                if value == card._goal_zoom_target:
                    card._goal_zoom_running = False; return
                card.after(15, step)
            except tk.TclError:
                card._goal_zoom_running = False
        step()

    def _bind_goal_zoom_tree(self, widget, card):
        try:
            widget.bind("<Enter>", lambda _e: self._goal_zoom(card, True), add="+")
            widget.bind("<Leave>", lambda _e: self._goal_zoom(card, False), add="+")
        except tk.TclError:
            pass
        for child in widget.winfo_children():
            self._bind_goal_zoom_tree(child, card)

    def _dispatch_goal(self, goal):
        if goal == "pc":
            self.optimize_now()
        elif goal == "game":
            self.show("jogos")
            self.root.after(260, self._start_game_goal)
        elif goal == "space":
            self.show("limpeza")
            self.root.after(320, self._start_space_goal)
        elif goal == "startup":
            self.show("inicializacao")
        elif goal == "health":
            self.verify_recommendations()

    def _start_space_goal(self):
        """Inicia a limpeza guiada usando as categorias seguras já marcadas."""
        if not hasattr(self, "cleanup_choices"):
            self.toast("A tela de limpeza ainda está carregando. Tente novamente.", "warn")
            return
        self.toast("Categorias seguras selecionadas. Revise e confirme a limpeza.", "info")
        self._run_cleanup_section()

    def _start_game_goal(self):
        """Escolhe um jogo cadastrado ou encaminha para adicionar um executável."""
        games = load_games()
        if not games:
            if messagebox.askyesno(APP, "Você ainda não adicionou um jogo.\n\nDeseja escolher agora o executável (.exe) para aplicar otimizações seguras?", parent=self.root):
                self.add_custom_game()
            return
        self._choose_game_goal(games)

    def _choose_game_goal(self, games):
        w = tk.Toplevel(self.root); w.title("Preparar um jogo"); w.configure(bg=C["bg"]); w.transient(self.root); w.grab_set(); w.minsize(520, 360)
        width, height = 560, 420
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - width) // 2)
        y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - height) // 2)
        self._fit_dialog(w, width, height)
        body = tk.Frame(w, bg=C["bg"]); body.pack(fill="both", expand=True, padx=24, pady=22)
        tk.Label(body, text="Qual jogo você quer preparar?", bg=C["bg"], fg=C["text"], font=(self.font, 17, "bold")).pack(anchor="w")
        tk.Label(body, text="O PC Turbo reaplica o perfil seguro de prioridade e desempenho do executável escolhido. Nada é alterado sem sua confirmação.", bg=C["bg"], fg=C["dim"], font=(self.font, 9), wraplength=500, justify="left").pack(anchor="w", pady=(6, 14))
        selected = tk.StringVar(value=games[0].get("path", ""))
        for game in games:
            row = tk.Frame(body, bg=C["surface"]); row.pack(fill="x", pady=3)
            tk.Radiobutton(row, text=f"{game.get('name', 'Jogo')}  ·  {game.get('exe', '')}", variable=selected, value=game.get("path", ""), bg=C["surface"], fg=C["text"], activebackground=C["surface"], activeforeground=C["text"], selectcolor=C["raised"], anchor="w", font=(self.font, 10)).pack(fill="x", padx=10, pady=9)
        footer = tk.Frame(w, bg=C["sidebar"], height=64); self._dock_footer(footer); footer.pack_propagate(False)
        def confirm():
            game = next((g for g in games if g.get("path", "") == selected.get()), None)
            if not game: return
            if not messagebox.askyesno(APP, f"Aplicar otimizações seguras para {game.get('name', game.get('exe', 'este jogo'))}?\n\nO PC Turbo registrará a alteração para permitir reversão posterior.", parent=w): return
            w.destroy(); self._apply_game_goal(game)
        self.btn(footer, "Cancelar", "ghost", w.destroy, big=True).pack(side="right", padx=8, pady=12)
        self.btn(footer, "Preparar jogo", "apply", confirm, big=True, pulse=True).pack(side="right", padx=14, pady=12)

    def _apply_game_goal(self, game):
        if self.busy: return
        if not is_admin() and not SIM: self.elevate(); return
        self.busy = True; self.work_popup("Preparando o jogo")
        if not self.console_visible: self.toggle_console()
        self.set_status(f"Preparando {game.get('name', 'jogo')}…", 20)
        def work():
            action_id = JOURNAL.begin_action(f"Jogo · {game.get('exe', 'executável')}")
            try:
                ok_exe, why = validate_game_exe(game.get("path", "") or game.get("exe", ""))
                if not ok_exe: ok, msg = False, why
                else: ok, msg = apply_game_optimizations(game.get("exe", ""), self.console)
                JOURNAL.end_action(action_id, "completed" if ok else "failed", msg)
                if ok:
                    current = load_games()
                    for item in current:
                        if os.path.normcase(os.path.abspath(item.get("path", ""))) == os.path.normcase(os.path.abspath(game.get("path", ""))): item["action_id"] = action_id
                    save_games(current); self.ui(self.toast, f"{game.get('name', 'Jogo')} preparado. {msg}", "ok")
                else: self.ui(self.toast, msg, "warn")
            except Exception as ex:
                JOURNAL.end_action(action_id, "failed", str(ex)); self.console(f"falha no perfil guiado: {ex}"); self.ui(self.toast, "Não foi possível preparar o jogo.", "warn")
            finally:
                self.busy = False; self.ui(self.set_status, "Pronto.", 0)
        threading.Thread(target=work, daemon=True).start()

    def page_painel(self):
        head=tk.Frame(self.page.body,bg=C['bg']); head.pack(fill='x',padx=34,pady=(30,4))
        top=tk.Frame(head,bg=C['bg']); top.pack(fill='x')
        hello,date=self._greeting()
        self.hello_label=tk.Label(top,text=hello,bg=C['bg'],fg=C['text'],font=(self.font,26,'bold')); self.hello_label.pack(side='left')
        wide=self._cols()>=3   # janela estreita: data, Verificar e cartões descem de linha em vez de sair cortados
        when=tk.Label(top if wide else head,text=date,bg=C['bg'],fg=C['faint'],font=(self.font,11)); when.pack(**({'side':'left','padx':(14,0),'pady':(12,0)} if wide else {'anchor':'w'}))
        self.active_badge=tk.Label(top,text='Pronto para verificar',bg=C['raised'],fg=C['blue'],font=(self.font,9,'bold'),padx=10,pady=4); self.active_badge.pack(side='right')
        self.summary_pills=tk.Frame(head,bg=C['bg']); self.summary_pills.pack(anchor='w',pady=(10,0)); self._render_summary_pills()
        hero=self.surface(pad=20,pady=(16,7),bg=C['raised'],hover=C['ember'])
        row=tk.Frame(hero,bg=C['raised']); row.pack(fill='x')
        self.gauge=Gauge(row,size=122,bg=C['raised'],font=self.font); self.gauge.pack(side='right',padx=(22,6))   # antes do texto: quem é posto por último é que some quando falta largura
        left=tk.Frame(row,bg=C['raised']); left.pack(side='left',fill='both',expand=True)
        badge=tk.Frame(left,bg=C['raised']); badge.pack(fill='x')
        icon=tk.Canvas(badge,width=46,height=46,bg=C['raised'],highlightthickness=0)
        icon.create_polygon(_round_pts(0,0,46,46,13),smooth=True,fill=C['ember'],outline='')
        draw_line_icon(icon,'analise',23,23,'#FFFFFF'); put_tile3d(icon,'analise',46); icon.pack(side='left')
        mid=tk.Frame(badge,bg=C['raised']); mid.pack(side='left',fill='x',expand=True,padx=16)
        tk.Label(mid,text='Análise detalhada do PC',bg=C['raised'],fg=C['text'],font=(self.font,15,'bold')).pack(anchor='w')
        self.hero_sub=tk.Label(mid,text='Clique em Verificar para analisar o Windows e revisar as melhorias sugeridas.',bg=C['raised'],fg=C['dim'],font=(self.font,10),justify='left'); self.hero_sub.pack(anchor='w',pady=(3,0)); self.fluid_wrap(self.hero_sub,mid,margin=4)
        mon=tk.Frame(mid,bg=C['raised']); mon.pack(anchor='w',pady=(10,0))
        self.cpu_chip=self._usage_chip(mon,'CPU','CPU')
        ram_row=mon
        if not wide: ram_row=tk.Frame(mid,bg=C['raised']); ram_row.pack(anchor='w',pady=(10,0))
        self.ram_chip=self._usage_chip(ram_row,'RAM','RAM',self.release_ram)
        # Verificar: botão verde largo e arredondado, no padrão visual de
        # ferramentas de manutenção/driver scanners. Fica alinhado ao Liberar RAM.
        self.verify_btn = self.btn(
            mon, "Verificar", "info", self.verify_recommendations,
            height=38, padx=18, width=132, pulse=True, icon_data=LUPA_ICON_DATA, icon_size=18
        )
        self.verify_btn.pack(side="left", padx=(14, 0))
        Tooltip(self.verify_btn, "Analisa o Windows e mostra o que pode ser otimizado")
        self.baseline_lbl=tk.Label(mid,text='',bg=C['raised'],fg=C['faint'],font=(self.font, 9),justify='left'); self.baseline_lbl.pack(anchor='w',pady=(6,0)); self.fluid_wrap(self.baseline_lbl,mid,margin=4); self._update_baseline_lbl()
        self.analysis_panel=tk.Frame(left,bg=C['surface'],highlightbackground=C['border'],highlightthickness=1)
        ap_head=tk.Frame(self.analysis_panel,bg=C['surface']); ap_head.pack(fill='x',padx=12,pady=(10,4))
        self.analysis_spinner=Spinner(ap_head,C['surface'],size=16,color=C['blue']); self.analysis_spinner.pack(side='left',padx=(0,8))
        self.analysis_title=tk.Label(ap_head,text='Analisando o computador…',bg=C['surface'],fg=C['blue'],font=(self.font,9,'bold')); self.analysis_title.pack(side='left')
        self.analysis_steps=[]
        for _text in ('Detectando hardware','Medindo recursos do sistema','Analisando inicialização e aplicativos','Verificando otimizações já aplicadas','Verificando jogos e finalizando diagnóstico'):
            lbl=tk.Label(self.analysis_panel,text=f'○  {_text}',bg=C['surface'],fg=C['faint'],font=(self.font, 9),anchor='w')
            lbl._base_text=_text; lbl.pack(fill='x',padx=14,pady=2); self.analysis_steps.append(lbl)
        self.analysis_panel.pack_forget()
        self._build_usage_graphs(self.page.body)
        self._build_top_processes(self.page.body)
        self.recommend_host=tk.Frame(self.page.body,bg=C['bg']); self.recommend_host.pack(fill='x')
        self.spec_row1=tk.Frame(self.page.body,bg=C['bg']); self.spec_row1.pack(fill='x',padx=29,pady=(1,0))
        cols=tk.Frame(self.page.body,bg=C['bg']); cols.pack(fill='x',padx=34,pady=(4,4))
        self.os_card_host=tk.Frame(cols,bg=C['bg']); self.os_card_host.pack(side='left',fill='both',expand=True,padx=(0,10))
        self.status_card_host=tk.Frame(cols,bg=C['bg']); self.status_card_host.pack(side='left',fill='both',expand=True)
        self.gain_host=tk.Frame(self.page.body,bg=C['bg']); self.gain_host.pack(fill='x')
        if not is_admin() and not SIM:
            warn=self.surface(pad=18,pady=(7,7),hover=C['warn'])
            tk.Label(warn,text='Alguns ajustes precisam de administrador',bg=C['surface'],fg=C['warn'],font=(self.font,11,'bold')).pack(anchor='w')
            tk.Label(warn,text='O PC Turbo continua funcionando para diagnóstico e tarefas por usuário.',bg=C['surface'],fg=C['dim'],font=(self.font,9)).pack(anchor='w',pady=(4,0))
            self.btn(warn,'Executar como administrador','info',self.elevate,big=True).pack(anchor='w',pady=(10,0))
        tk.Frame(self.page.body,bg=C['bg'],height=24).pack(); self._render_overview_data()

    # ------------------------------------------------------------------ Início (6.0)
    def set_advanced(self, on):
        save_settings(advanced_mode=bool(on))
        if on:
            self.sidebar.pack(side="left", fill="y", before=self.right); self.show("painel")
        else:
            self.sidebar.pack_forget(); self.show("inicio")

    def _current_score(self):
        return speed_score(self.tasks, self._home_free, self._home_startups)

    def _home_check(self):
        """Verificação leve ao abrir: só leituras (estado dos ajustes, inicialização, disco). Não altera nada."""
        if getattr(self, "_home_checking", False): return
        self._home_checking = True
        def work():
            try:
                self._refresh_state()
                if not SIM:
                    try: self._home_startups = sum(1 for x in self._startup_items() if not x.get("disabled"))
                    except Exception: self._home_startups = None
                    self.startup_count = self._home_startups or 0
                self._home_free = free_disk_gb()
                self.metrics = dict(getattr(self, "metrics", {}) or {}, free_gb=self._home_free)
                self._home_checked = True
            finally:
                self._home_checking = False
                self.ui(lambda: self.current_page == "inicio" and self.show("inicio"))
        threading.Thread(target=work, daemon=True).start()

    def _score_history_card(self, parent):
        """Gráfico pequeno com a nota de cada dia (últimos 30 dias em que o Início foi aberto)."""
        hist = (SETTINGS.get("score_history") or [])[-30:]
        card = Card(parent, bg=C["surface"], pad=18, outer_bg=C["bg"]); box = card.content
        tk.Label(box, text="Nota nos últimos dias", bg=C["surface"], fg=C["text"], font=(self.display_font, 13, "bold")).pack(anchor="w")
        W, H = 250, 110
        cv = tk.Canvas(box, width=W, height=H, bg=C["surface"], highlightthickness=0); cv.pack(pady=(10, 0))
        if len(hist) < 2:
            tk.Label(box, text="A linha aparece a partir do segundo dia\nque você abrir o PC Turbo.", bg=C["surface"], fg=C["dim"],
                     font=(self.font, 9), justify="left").pack(anchor="w", pady=(4, 0))
            cv.configure(height=1); return card
        lo, hi = max(0, min(v for _, v in hist) - 10), min(100, max(v for _, v in hist) + 10)
        x = lambda i: 8 + (W - 16) * i / (len(hist) - 1)
        y = lambda v: 12 + (H - 34) * (1 - (v - lo) / max(1, hi - lo))
        P = smooth_points([(x(i), y(v)) for i, (_, v) in enumerate(hist)])
        bottom = H - 22; ymin = min(py for _, py in P)
        for j in range(8):   # área em degradê, como os gráficos do Painel
            y0 = ymin + (bottom - ymin) * j / 8; y1 = ymin + (bottom - ymin) * (j + 1) / 8
            pts = [v for px, py in P for v in (px, min(max(py, y0), y1))] + [P[-1][0], y1, P[0][0], y1]
            cv.create_polygon(*pts, fill=_lerp_color(C["surface"], C["ember"], 0.35 * (1 - j / 8) + 0.03), outline="")
        flat = [v for p in P for v in p]
        cv.create_line(*flat, fill=_lerp_color(C["surface"], C["ember"], 0.25), width=7, capstyle="round", joinstyle="round")
        cv.create_line(*flat, fill=C["ember_hi"], width=2.5, capstyle="round", joinstyle="round")
        ex, ey = P[-1]; cv.create_oval(ex - 4, ey - 4, ex + 4, ey + 4, fill="#FFFFFF", outline="")
        d0, d1 = hist[0][0], hist[-1][0]
        cv.create_text(8, H - 6, text=f"{d0[8:10]}/{d0[5:7]}", anchor="w", fill=C["faint"], font=(self.font, 8))
        cv.create_text(W - 8, H - 6, text="hoje" if d1 == datetime.now().strftime("%Y-%m-%d") else f"{d1[8:10]}/{d1[5:7]}", anchor="e", fill=C["faint"], font=(self.font, 8))
        delta = hist[-1][1] - hist[0][1]
        tk.Label(box, text=(f"Subiu {delta} pontos" if delta > 0 else f"Caiu {-delta} pontos" if delta < 0 else "Estável") + f" em {len(hist)} dias",
                 bg=C["surface"], fg=C["ok"] if delta > 0 else C["warn"] if delta < 0 else C["dim"], font=(self.font, 9, "bold")).pack(anchor="w", pady=(4, 0))
        return card

    def _speedometer(self, parent, score, size=400):
        """Velocímetro minimalista: disco em relevo (assets/velocimetro_disco.png) com o arco da nota em volta.
        O arco sobe uma vez ao abrir."""
        D = self.display_font
        cx, cy, R = size / 2, size / 2, size * 0.38
        cv = tk.Canvas(parent, width=size, height=size + 20, bg=C["bg"], highlightthickness=0)
        path = resource_path(os.path.join("assets", "velocimetro_disco.png"))
        try:
            cv._disco = tk.PhotoImage(file=path); cv.create_image(0, 0, image=cv._disco, anchor="nw")
        except tk.TclError:   # sem a imagem: disco liso
            cv.create_oval(cx - R - 24, cy - R - 24, cx + R + 24, cy + R + 24, fill=C["surface"], outline="")
            cv.create_oval(cx - R + 16, cy - R + 16, cx + R - 16, cy + R - 16, fill=C["raised"], outline="")
        r = R + 4; box = (cx - r, cy - r, cx + r, cy + r); w = 10
        pt = lambda v: (cx + r * math.cos(math.radians(225 - 270 * v / 100)), cy - r * math.sin(math.radians(225 - 270 * v / 100)))
        halo = cv.create_arc(cx - r, cy - r, cx + r, cy + r, start=225, extent=0, style="arc", width=w + 8,
                             outline=_lerp_color(C["bg"], C["ember"], 0.28), state="hidden")
        segs = [cv.create_arc(*box, start=225 - 2.7 * k, extent=-3.2, style="arc", width=w, state="hidden",
                              outline=_lerp_color(C["ember"], C["secondary"], k / 99)) for k in range(100)]
        cap = lambda col: cv.create_oval(0, 0, 0, 0, fill=col, outline="", state="hidden")
        cap0, cap1 = cap(C["ember"]), cap(C["secondary"])
        num = cv.create_text(cx, cy - 2, text=("…" if score is None else "0"), fill=C["text"], font=(D, 54, "bold"))
        cv.create_text(cx, cy + 50, text=("verificando" if score is None else "de 100"), fill=C["dim"], font=(self.font, 10))
        if score is None: return cv
        def step(t):
            v = score * t; n = int(round(v))
            try:
                for k, it in enumerate(segs): cv.itemconfig(it, state=("normal" if k < n else "hidden"))
                cv.itemconfig(halo, extent=-270 * v / 100, state=("normal" if n else "hidden")); cv.itemconfig(num, text=str(n))
                for c, val in ((cap0, 0), (cap1, max(v - 0.5, 0))):   # pontas redondas (arco do Tk não tem)
                    x, y = pt(val); cv.coords(c, x - w / 2, y - w / 2, x + w / 2, y + w / 2); cv.itemconfig(c, state=("normal" if n else "hidden"))
                cv.itemconfig(cap1, fill=_lerp_color(C["ember"], C["secondary"], v / 100))
            except tk.TclError: pass
        self.tween(900, step)
        return cv

    def _paint_chip(self, row, mark, name, state, t):
        if t.state is True: m, fg, st, sfg = "✓", C["ok_hi"], "já feito", C["ok_hi"]
        elif t.id in self._home_excluded: m, fg, st, sfg = "○", C["faint"], "fora desta vez", C["faint"]
        else: m, fg, st, sfg = "●", C["secondary"], "", C["dim"]
        try:
            mark.configure(text=m, fg=fg); state.configure(text=st, fg=sfg)
            name.configure(fg=(C["faint"] if t.id in self._home_excluded and t.state is not True else C["text"]))
        except tk.TclError: pass

    def _toggle_chip(self, row, mark, name, state, t):
        if t.state is True:
            self.toast(f"{ONE_CLICK_SHORT.get(t.id, t.title)} já está feito.", "ok"); return
        self._home_excluded ^= {t.id}
        self._paint_chip(row, mark, name, state, t)

    def _checklist_row(self, parent, t):
        bg, hover = C["bg"], C["surface"]
        row = tk.Frame(parent, bg=bg, cursor="hand2", takefocus=1, highlightthickness=1,
                       highlightbackground=bg, highlightcolor=C["secondary"])
        row.pack(fill="x")
        mark = tk.Label(row, bg=bg, font=(self.font, 11), width=2, cursor="hand2"); mark.pack(side="left", padx=(8, 6), pady=7)
        name = tk.Label(row, text=ONE_CLICK_SHORT.get(t.id, t.title), bg=bg, font=(self.font, 11), anchor="w", cursor="hand2")
        name.pack(side="left")
        state = tk.Label(row, bg=bg, font=(self.font, 9), cursor="hand2"); state.pack(side="right", padx=10)
        parts = (row, mark, name, state)
        self._paint_chip(*parts, t)
        toggle = lambda _e=None: self._toggle_chip(*parts, t)
        for w in parts:
            w.bind("<Button-1>", toggle)
            w.bind("<Enter>", lambda _e: [x.configure(bg=hover) for x in parts])
            w.bind("<Leave>", lambda _e: [x.configure(bg=bg) for x in parts])
        row.bind("<space>", toggle); row.bind("<Return>", toggle)   # teclado: Tab chega aqui, Espaço marca
        Tooltip(row, t.summary)

    def page_inicio(self):
        D = self.display_font
        body = tk.Frame(self.page.body, bg=C["bg"]); body.pack(fill="both", expand=True, padx=34)
        top = tk.Frame(body, bg=C["bg"]); top.pack(fill="x", pady=(30, 0))
        titles = tk.Frame(top, bg=C["bg"])
        tk.Label(titles, text="Início", bg=C["bg"], fg=C["text"], font=(self.font, 26, "bold")).pack(anchor="w")
        intro = tk.Label(titles, text="A nota do seu PC e o que dá para melhorar com um clique.", bg=C["bg"], fg=C["dim"], font=(self.font, 10), justify="left")
        intro.pack(anchor="w", pady=(6, 0)); self.fluid_wrap(intro, titles, margin=10)
        advanced = bool(SETTINGS.get("advanced_mode"))
        adv = self.btn(top, "Voltar ao modo simples" if advanced else "Modo avançado", "info", lambda: self.set_advanced(not advanced))
        adv.pack(side="right", anchor="n", pady=(8, 0)); titles.pack(side="left", fill="x", expand=True)
        Tooltip(adv, "Todas as telas e ajustes, um por um. Para quem entende de Windows.")

        # Velocímetro no centro, com um cartão de cada lado; sem largura para isso, os cartões vão para o lado ou para baixo dele.
        hero = tk.Frame(body, bg=C["bg"]); hero.pack(fill="x", pady=(24, 8))
        score = self._current_score() if self._home_checked else None
        dial = self._speedometer(hero, score)
        if score is not None:
            hist = score_history_add(SETTINGS.get("score_history") or [], datetime.now().strftime("%Y-%m-%d"), score)
            if hist != SETTINGS.get("score_history"): save_settings(score_history=hist)
        past = self._score_history_card(hero)
        card = Card(hero, bg=C["surface"], pad=20, outer_bg=C["bg"])
        info = card.content
        self._overview_live_labels = {}
        free = self._home_free
        safe = [t for t in self.tasks if t.level == "Seguro" and t.check is not None and t.state is not None]
        n_start = self._home_startups
        last = SETTINGS.get("last_one_click") if isinstance(SETTINGS.get("last_one_click"), dict) else None
        try: last_when = datetime.fromisoformat(str(last.get("at"))).strftime("%d/%m às %H:%M") if last else "Nunca"
        except ValueError: last_when = "—"
        rows = (("cpu", "Processador", "—"), ("ram", "Memória", "—"),
                ("disk", "Livre no disco", f"{free:.0f} GB" if isinstance(free, (int, float)) else "—"),
                ("startup", "Abrem com o Windows", f"{n_start} programas" if isinstance(n_start, int) else "—"),
                ("tuned", "Ajustes seguros feitos", f"{sum(1 for t in safe if t.state)} de {len(safe)}" if safe else "—"),
                ("last", "Última aceleração", last_when))
        tk.Label(info, text="Resumo do PC", bg=C["surface"], fg=C["text"], font=(D, 13, "bold")).pack(anchor="w", pady=(0, 8))
        for key, label, value in rows:
            r = tk.Frame(info, bg=C["surface"]); r.pack(fill="x", pady=4)
            tk.Label(r, text=label, bg=C["surface"], fg=C["dim"], font=(self.font, 10)).pack(side="left", padx=(0, 24))
            lbl = tk.Label(r, text=value, bg=C["surface"], fg=C["text"], font=(D, 12, "bold")); lbl.pack(side="right")
            self._overview_live_labels[key] = lbl
        shape = [None]
        def arrange(ev):
            side = max(past.winfo_reqwidth(), card.winfo_reqwidth()) + 32 + 40   # vão + folga para os números crescerem
            need = dial.winfo_reqwidth()
            new = "lados" if ev.width >= need + 2 * side else ("direita" if ev.width >= need + side else "abaixo" if ev.width >= past.winfo_reqwidth() + card.winfo_reqwidth() + 52 else "pilha")
            if new == shape[0]: return
            shape[0] = new; hero.grid_columnconfigure((0, 1, 2), weight=0, uniform="")
            for w in (dial, past, card): w.grid_forget()
            if new == "lados":
                hero.grid_columnconfigure((0, 2), weight=1, uniform="hero")
                dial.grid(row=0, column=1); past.grid(row=0, column=0, sticky="e", padx=(0, 32)); card.grid(row=0, column=2, sticky="w", padx=(32, 0))
            elif new == "direita":
                hero.grid_columnconfigure((0, 1), weight=1)
                dial.grid(row=0, column=0, rowspan=2, sticky="e"); past.grid(row=0, column=1, sticky="sew", padx=(32, 0), pady=(0, 6)); card.grid(row=1, column=1, sticky="new", padx=(32, 0), pady=(6, 0))
            else:
                pair = new == "abaixo"
                hero.grid_columnconfigure((0, 1) if pair else 0, weight=1)
                dial.grid(row=0, column=0, columnspan=2 if pair else 1); past.grid(row=1, column=0, sticky="nsew", padx=(0, 12 if pair else 0), pady=(0, 12))
                card.grid(row=1 if pair else 2, column=1 if pair else 0, sticky="nsew", pady=(0, 12))
        hero.bind("<Configure>", arrange)

        self._build_home_history(body)

        # Texto, botão e lista ficam abaixo, num bloco centralizado.
        right = tk.Frame(body, bg=C["bg"]); right.pack(pady=(16, 24))

        if score is None: headline, sub = "Verificando seu PC…", "Leva alguns segundos. Nada é alterado agora."
        elif score >= 90: headline, sub = "Seu PC está no máximo", "Tudo o que é seguro já está ajustado.\nVolte de vez em quando para limpar."
        else: headline, sub = "Seu PC pode ficar mais rápido", "Um clique aplica ajustes seguros\ne apaga arquivos temporários."
        big = tk.Label(right, text=headline, bg=C["bg"], fg=C["text"], font=(D, 28, "bold"), justify="left"); big.pack(anchor="w", pady=(18, 6)); self.fluid_wrap(big, body, margin=4)
        tk.Label(right, text=sub, bg=C["bg"], fg=C["dim"], font=(self.font, 12), justify="left").pack(anchor="w")
        self.one_click_btn = PulseButton(right, ONE_CLICK_BUTTON_TEXT, self.optimize_now, C["ember"], "#FFFFFF", C["ember_hi"], C["bg"],
                                         font=(D, 16, "bold"), padx=48, height=60)
        self.one_click_btn.pack(anchor="w", pady=(24, 8))
        if score is None: self.one_click_btn.set_enabled(False)
        self.one_click_note = tk.Label(right, text="Antes, tenta criar um ponto de restauração do Windows.\nOs ajustes podem ser desfeitos em Restauração; temporários apagados não voltam.",
                                       bg=C["bg"], fg=C["faint"], font=(self.font, 9), justify="left")
        self.one_click_note.pack(anchor="w")
        last = SETTINGS.get("last_one_click") if isinstance(SETTINGS.get("last_one_click"), dict) else None
        if last:
            try: when = datetime.fromisoformat(str(last.get("at"))).strftime("%d/%m/%Y às %H:%M")
            except ValueError: when = ""
            if when: tk.Label(right, text=f"Última aceleração em {when}", bg=C["bg"], fg=C["faint"], font=(self.font, 9)).pack(anchor="w", pady=(2, 0))

        tk.Label(right, text="O que vai ser feito", bg=C["bg"], fg=C["text"], font=(D, 14, "bold")).pack(anchor="w", pady=(28, 0))
        tk.Label(right, text="Clique num item para tirar ou incluir.", bg=C["bg"], fg=C["dim"], font=(self.font, 9)).pack(anchor="w", pady=(2, 8))
        lst = tk.Frame(right, bg=C["bg"]); lst.pack(fill="x")
        battery = has_battery()
        for tid in ONE_CLICK_IDS:
            if tid in self.by_id and (tid not in ONE_CLICK_DESKTOP_ONLY or battery is False):
                self._checklist_row(lst, self.by_id[tid])

        # Inicialização: o botão não mexe sozinho (pode ser antivírus); só avisa e leva até lá.
        n = self._home_startups
        if isinstance(n, int) and n > 5:
            tip = tk.Frame(right, bg=C["surface"]); tip.pack(fill="x", pady=(18, 0))
            tk.Label(tip, text=f"{n} programas abrem junto com o Windows.\nDesligar os que você não usa faz o PC ligar mais rápido.",
                     bg=C["surface"], fg=C["text"], font=(self.font, 10), justify="left").pack(side="left", padx=14, pady=12)
            self.btn(tip, "Revisar", "info", lambda: (self.set_advanced(True), self.show("inicializacao"))).pack(side="right", padx=12)
        if not self._home_checked: self._home_check()

    def _render_metric_cards(self):
        if not hasattr(self,'spec_row1') or not self.spec_row1.winfo_exists(): return
        for w in self.spec_row1.winfo_children(): w.destroy()
        i=self.info; m=getattr(self,'metrics',{}) or {}
        go=lambda page:(lambda:self.show(page))
        self.make_clickable(self.metric_card(self.spec_row1,'🖥','#1B3350',C['blue'],(f"{i.get('cores')} núcleos" if i.get('cores') not in (None,"","—") else None),'Processador',i.get('cpu','Clique em Verificar')),go('desempenho'),'Abrir Otimizações')
        self.make_clickable(self.metric_card(self.spec_row1,'🎮','#123528',C['ok'],None,'Placa de vídeo',i.get('gpu','Clique em Verificar')),go('drivers'),'Abrir Drivers')
        self.make_clickable(self.metric_card(self.spec_row1,'💾','#2E1F42','#B98CFF',i.get('ram_type') or None,'Memória',i.get('ram','Clique em Verificar')),go('inicializacao'),'Abrir Inicialização: menos programas abrindo com o Windows deixam mais memória livre')
        free=m.get('free_gb', self._home_free); badge=f'{free:.1f} GB livres' if isinstance(free,(int,float)) else i.get('disk')
        self.make_clickable(self.metric_card(self.spec_row1,'🗄','#402A16',C['warn'],badge,'Armazenamento',i.get('disk_model') or i.get('disk') or 'Clique em Verificar'),go('limpeza'),'Abrir Limpeza')

    def _render_os_status_cards(self):
        for host in (getattr(self,'os_card_host',None),getattr(self,'status_card_host',None)):
            if host and host.winfo_exists():
                for w in host.winfo_children(): w.destroy()
        if not getattr(self,'os_card_host',None) or not self.os_card_host.winfo_exists(): return
        i=self.info; m=getattr(self,'metrics',{}) or {}
        os_box=self.surface(parent=self.os_card_host,pad=18,fill='both',expand=True,padx=0,pady=0,hover=C['blue'])
        os_head=tk.Frame(os_box,bg=C['surface']); os_head.pack(anchor='w',pady=(0,4))
        self.icon_chip(os_head,'sistema','#1B3350',C['blue']).pack(side='left',padx=(0,10))
        tk.Label(os_head,text='Sistema',bg=C['surface'],fg=C['text'],font=(self.font,11,'bold')).pack(side='left')
        for label,value in [('SO',i.get('os','…')),('Build',str(i.get('os_ver','…'))),('Plano',i.get('power','Não identificado'))]:
            line=tk.Frame(os_box,bg=C['surface']); line.pack(fill='x',pady=4)
            tk.Label(line,text=label,bg=C['surface'],fg=C['dim'],font=(self.font,9)).pack(side='left')
            tk.Label(line,text=value,bg=C['surface'],fg=C['text'],font=(self.font,9,'bold'),wraplength=260,justify='right').pack(side='right')
        tk.Label(os_box,text=f"Tempo ligado: {m.get('uptime_h',0):.1f} h · {m.get('processes',0)} processos",bg=C['surface'],fg=C['faint'],font=(self.font, 9)).pack(anchor='w',pady=(7,0))
        st_box=self.surface(parent=self.status_card_host,pad=18,fill='both',expand=True,padx=0,pady=0,hover=C['ember'])
        
        self.icon_chip(st_box,'check','#123528',C['ok']).pack(anchor='w',pady=(0,7))
        tk.Label(st_box,text='Estado da manutenção',bg=C['surface'],fg=C['text'],font=(self.font,11,'bold')).pack(anchor='w')
        for label,value,color in [('Ajustes ativos',getattr(self,'applied_count',0),C['ok']),('Ajustes pendentes',getattr(self,'pending_count',0),C['blue']),('Inicialização',getattr(self,'startup_count',0),C['warn'])]:
            line=tk.Frame(st_box,bg=C['surface']); line.pack(fill='x',pady=4)
            tk.Label(line,text=str(value),bg=C['surface'],fg=color,font=(self.font,12,'bold')).pack(side='left',padx=(0,8))
            tk.Label(line,text=label,bg=C['surface'],fg=C['dim'],font=(self.font,9)).pack(side='left')
        tk.Label(st_box,text='O estado é uma heurística de manutenção, não uma medição de FPS ou benchmark.',bg=C['surface'],fg=C['faint'],font=(self.font, 9),wraplength=330,justify='left').pack(anchor='w',pady=(7,0))

    def _render_recommendations(self):
        if not hasattr(self,'recommend_host') or not self.recommend_host.winfo_exists(): return
        for w in self.recommend_host.winfo_children(): w.destroy()
        head=tk.Frame(self.recommend_host,bg=C['bg']); head.pack(fill='x',padx=34,pady=(22,0))
        tk.Label(head,text='Ações recomendadas',bg=C['bg'],fg=C['text'],font=(self.font,15,'bold')).pack(side='left')
        review=tk.Label(head,text='Revisar todas',bg=C['bg'],fg=C['secondary'],font=(self.font,9,'bold'),cursor='hand2'); review.pack(side='right')
        review.bind('<Button-1>',lambda _e:self.verify_recommendations())
        recs=self._recommendations()
        if not recs:
            tk.Label(self.recommend_host,text='Tudo que o diagnóstico básico consegue recomendar já está em ordem.',bg=C['bg'],fg=C['dim'],font=(self.font,9)).pack(anchor='w',padx=34,pady=(10,8)); return
        recs=recs[:3]
        # Poucas recomendações ocupam a linha inteira em vez de deixar colunas vazias.
        grid=CardGrid(self.recommend_host,min(self._cols_current,len(recs)))
        palette={'Otimização':('#173B5C','#80C6FF'),'Inicialização':('#30204D','#C8AAFF'),'Armazenamento':('#4B2B1B','#FFB184')}
        for cat,title,desc,task in recs:
            def build(cell,cat=cat,title=title,desc=desc,task=task):
                bg,fg=palette.get(cat,('#173B5C','#80C6FF'))
                card=Card(cell,bg=C['surface'],hover_border=C['blue'],pad=17,outer_bg=C['bg']); card.pack(fill='both',expand=True)
                inner=card.content; icon=tk.Canvas(inner,width=36,height=36,bg=C['surface'],highlightthickness=0)
                icon.create_polygon(_round_pts(0,0,36,36,11),smooth=True,fill=bg,outline=''); ikey=(task_icon(task) if task else {'Inicialização':'inicializacao','Armazenamento':'limpeza'}.get(cat,'desempenho')); draw_line_icon(icon,ikey,18,18,fg); put_tile3d(icon,ikey,36); icon.pack(anchor='w',pady=(0,14))
                name=tk.Label(inner,text=title,bg=C['surface'],fg=C['text'],font=(self.font,11,'bold'),justify='left'); name.pack(anchor='w'); self.fluid_wrap(name,inner,margin=4)
                text=tk.Label(inner,text=desc,bg=C['surface'],fg=C['dim'],font=(self.font,9),justify='left',anchor='nw'); text.pack(anchor='w',fill='x',pady=(6,12)); self.fluid_wrap(text,inner,margin=4)
                foot=tk.Frame(inner,bg=C['surface']); foot.pack(fill='x',side='bottom')
                tk.Label(foot,text=('Seguro' if task else 'Disponível'),bg='#123B2B',fg=C['ok_hi'],font=(self.font, 9,'bold'),padx=8,pady=4).pack(side='left')
                if task: self.btn(foot,'Detalhes','details',lambda tt=task:self.show_details(tt)).pack(side='right')
                else: self.btn(foot,'Abrir','info',lambda:self.show('inicializacao')).pack(side='right')
            grid.add(build)
        grid.pack(fill='x',padx=28,pady=(10,6)); self.reveal_grid(grid)

    def _gain_buckets(self):
        applied=[t for t in self.tasks if t.state is True]; pending=[t for t in self.tasks if t.state is False]; return applied,pending

    def _render_gains(self):
        if not hasattr(self,'gain_host') or not self.gain_host.winfo_exists(): return
        for w in self.gain_host.winfo_children(): w.destroy()
        applied,pending=self._gain_buckets(); groups={}
        for t in applied: groups[t.group]=groups.get(t.group,0)+1
        box=self.surface(parent=self.gain_host,pad=18,pady=(7,7),hover=C['ok'])
        g_head=tk.Frame(box,bg=C['surface']); g_head.pack(anchor='w')
        self.icon_chip(g_head,'desempenho','#123528',C['ok']).pack(side='left',padx=(0,10))
        tk.Label(g_head,text='O que o PC Turbo já fez',bg=C['surface'],fg=C['text'],font=(self.font,12,'bold')).pack(side='left')
        if not applied:
            tk.Label(box,text='Nenhuma otimização com estado verificável está aplicada ainda.',bg=C['surface'],fg=C['dim'],font=(self.font,9)).pack(anchor='w',pady=(8,0)); return
        chips=tk.Frame(box,bg=C['surface']); chips.pack(fill='x',pady=(9,0)); labels={k: label for k, _, label in GROUPS}
        for key,count in sorted(groups.items(),key=lambda x:(-x[1],x[0])):
            StatusBadge(chips,f'{labels.get(key,key)} · {count}',bg=C['surface'],fill=C['raised'],fg=C['dim'],height=24).pack(side='left',padx=(0,6),pady=2)
        tk.Label(box,text=f'{len(applied)} ajustes verificáveis ativos · {len(pending)} ainda disponíveis.',bg=C['surface'],fg=C['faint'],font=(self.font, 9)).pack(anchor='w',pady=(8,0))

    def _render_overview_data(self):
        self._render_metric_cards(); self._render_os_status_cards(); self._render_gains(); self._render_recommendations()
        labels = getattr(self, "_overview_live_labels", {})
        free = (getattr(self, "metrics", {}) or {}).get("free_gb")
        if labels.get("disk") and labels["disk"].winfo_exists() and isinstance(free, (int, float)): labels["disk"].configure(text=f"{free:.1f} GB")
        act=getattr(self,'applied_count',0); pend=getattr(self,'pending_count',0)
        if not getattr(self,'diagnosis_ready',False):
            if hasattr(self,'active_badge') and self.active_badge and self.active_badge.winfo_exists(): self.active_badge.configure(text='Pronto para verificar',fg=C['blue'])
            if hasattr(self,'hero_sub') and self.hero_sub and self.hero_sub.winfo_exists(): self.hero_sub.configure(text='Clique em Verificar para analisar o Windows e revisar as melhorias sugeridas.')
            return
        if hasattr(self,'active_badge') and self.active_badge and self.active_badge.winfo_exists(): self.active_badge.configure(text=f'{act} ativos · {pend} pendentes',fg=(C['ok'] if pend<3 else C['blue']))
        if hasattr(self,'hello_label') and self.hello_label and self.hello_label.winfo_exists(): self.hello_label.configure(text=self._greeting()[0]); self._render_summary_pills()
        if hasattr(self,'gauge') and self.gauge and self.gauge.winfo_exists(): self.gauge.set(self._health_snapshot()[0],label='estado')
        if hasattr(self,'hero_sub') and self.hero_sub and self.hero_sub.winfo_exists():
            recs=self._recommendations(); self.hero_sub.configure(text=('Diagnóstico básico concluído. Nenhuma recomendação pendente foi encontrada.' if not recs else f'Foram encontradas {len(recs)} recomendações. Revise cada uma antes de aplicar alterações.'))

    def _split_by_mode(self, tasks):
        """No Modo Simples, mostra só o nível 'Seguro'. Retorna (visíveis, ocultos)."""
        if not self.simple_mode: return tasks, 0
        visible = [t for t in tasks if t.level == "Seguro"]
        return visible, len(tasks) - len(visible)

    def _render_hidden_note(self, parent, hidden_count):
        if not hidden_count: return
        box = tk.Frame(parent, bg=C["bg"]); box.pack(fill="x", padx=28, pady=(2, 14))
        row = tk.Frame(box, bg=C["surface"]); row.pack(fill="x")
        plural = "s" if hidden_count != 1 else ""
        texto = f"🔒 {hidden_count} ajuste{plural} mais técnico{plural} oculto{plural} no Modo Simples."
        tk.Label(row, text=texto, bg=C["surface"], fg=C["dim"], font=(self.font, 9), padx=14, pady=10).pack(side="left")
        def enable_advanced():
            self.simple_mode = False; save_settings(simple_mode=False)
            if hasattr(self, "mode_switch"): self.mode_switch.set(False)
            self._rerender(self.current_page)
        self.btn(row, "Ver todos", "info", enable_advanced).pack(side="right", padx=10, pady=6)

    def task_card(self, cell, task, disabled=False, select=None):
        """`select`: conjunto de ids marcados. Com ele, a caixa de marcar entra no lugar da estrela."""
        task._disabled = disabled
        applied_card = task.state is True
        card = Card(cell, bg=C["surface"],
                    border=(C["ok"] if applied_card else C["border"]),
                    hover_border=None if disabled else (C["ok_hi"] if applied_card else C["ember"]),
                    pad=14, outer_bg=C["bg"])
        card.pack(fill="both", expand=True)
        inner = card.content
        top = tk.Frame(inner, bg=C["surface"]); top.pack(fill="x")
        star = tk.Canvas(top, width=28, height=28, bg=C["surface"], highlightthickness=0, cursor="hand2")
        def paint_star():
            star.delete("all"); on=task.id in FAVORITES
            fill=C["warn"] if on else C["raised"]; outline=C["warn"] if on else C["border"]
            star.create_polygon(_round_pts(1,1,27,27,9),smooth=True,fill=fill,outline=outline,width=1)
            pts=[]
            for k in range(10):   # estrela de 5 pontas desenhada (a do texto saía minúscula)
                ang=math.pi/2+k*math.pi/5; rr=8.5 if k%2==0 else 3.6
                pts += [14+rr*math.cos(ang), 14-rr*math.sin(ang)]
            star.create_polygon(pts, fill="#FFFFFF" if on else "", outline="#FFFFFF" if on else C["dim"], width=1.4, joinstyle="round")
        def toggle_star(_=None): FAVORITES.toggle(task.id); paint_star()
        paint_star(); star.bind("<Button-1>", toggle_star)
        if select is None: star.pack(side="left", padx=(0, 6))
        else:
            star.destroy(); var = tk.BooleanVar(value=task.id in select)
            var.trace_add("write", lambda *_: ((select.add if var.get() else select.discard)(task.id), self.root.after_idle(lambda: self._rerender(self.current_page))))
            CheckBadge(top, var, bg=C["surface"], size=28).pack(side="left", padx=(0, 8))
        icon_fill = {"desempenho":"#203B5B","jogos":"#174734","rede":"#203F63","servicos":"#4A3A18","inicializacao":"#3A274F","sistema":"#243D4B","limpeza":"#4B2B1B"}.get(task.group,"#263140")
        chip = tk.Canvas(top, width=34, height=34, bg=C["surface"], highlightthickness=0)
        chip.create_polygon(_round_pts(1,1,33,33,10),smooth=True,fill=icon_fill,outline="")
        draw_line_icon(chip, task_icon(task), 17, 17, "#FFFFFF"); put_tile3d(chip, task_icon(task), 34)
        chip.pack(side="left", padx=(0, 8))
        name = tk.Label(top, text=task.title, bg=C["surface"], fg=(C["faint"] if disabled else C["text"]), font=(self.font, 10, "bold"), wraplength=150, justify="left", anchor="w")
        state_lbl = StatusBadge(top, "", bg=C["surface"], fill=C["surface"], fg=C["dim"], outline=C["border"], height=24)
        state_lbl.pack(side="right")
        name.pack(side="left", fill="x", expand=True); self.fluid_wrap(name, name, margin=6, minimum=90)   # depois do selo, que reserva o lugar dele
        self.status_labels[task.id] = state_lbl
        chips = tk.Frame(inner, bg=C["surface"]); chips.pack(fill="x", pady=(8, 0))
        level_chip = pill_tag(chips, task.level, (C["faint"] if disabled else LEVEL_COLOR[task.level]), C["surface"], fill=C["raised"], font=(self.font, 9, "bold"))
        level_chip.pack(side="left", padx=(0, 5))
        Tooltip(level_chip, LEVEL_EXPLAIN.get(task.level, ""))
        if task.reboot:
            reboot_chip = pill_tag(chips, "reiniciar", C["faint"], C["surface"], fill=C["raised"], font=(self.font, 9))
            reboot_chip.pack(side="left", padx=(0, 5))
            Tooltip(reboot_chip, "Pode ser necessário reiniciar o computador para o efeito valer por completo.")
        if not task.reversible:
            noundo_chip = pill_tag(chips, "não reversível", C["faint"], C["surface"], fill=C["raised"], font=(self.font, 9))
            noundo_chip.pack(side="left")
            Tooltip(noundo_chip, "Esta ação não pode ser desfeita automaticamente pelo PC Turbo depois de aplicada.")
        summary = tk.Label(inner, text=task.summary, bg=C["surface"], fg=(C["faint"] if disabled else C["dim"]), font=(self.font, 9), wraplength=250, justify="left", anchor="w")
        summary.pack(anchor="w", pady=(8, 0)); self.fluid_wrap(summary, inner, margin=6, minimum=120)
        gain = tk.Label(inner, text=task.gain_label(), bg=C["surface"], fg=(C["faint"] if disabled else C["ok"]), font=(self.font, 9, "bold"), wraplength=250, justify="left")
        gain.pack(anchor="w", pady=(6, 10)); self.fluid_wrap(gain, inner, margin=6, minimum=120)
        brow = tk.Frame(inner, bg=C["surface"]); brow.pack(fill="x")
        self.btn(brow, "Detalhes", "ghost", lambda t=task: self.show_details(t)).pack(side="left")
        applied_now = task.state is True
        apply_btn = self.btn(
            brow,
            "✓ Aplicado" if applied_now else "Aplicar",
            "go",
            (lambda: None) if (disabled or applied_now) else (lambda t=task: self.run_tasks([t])),
            disabled=(disabled or applied_now),
        )
        if not applied_now: apply_btn.pack(side="right")   # aplicado: o selo no topo já diz
        elif task.reversible and not disabled and self._revert_entries(task): self.btn(brow, "Reverter", "danger_ghost", lambda t=task: self.revert_task(t)).pack(side="right")
        task._context_disabled = disabled
        self.task_buttons[task.id] = apply_btn
        self._paint_task_state(task.id)

    def _cleanup_progress_to(self, value, text):
        canvas = getattr(self, "cleanup_progress_canvas", None)
        label = getattr(self, "cleanup_progress_label", None)
        if canvas is None or not canvas.winfo_exists(): return
        value = max(0, min(100, int(value)))
        start = getattr(self, "_cleanup_progress", 0)
        self._cleanup_progress = value
        def step(t):
            current = start + (value - start) * t
            canvas.itemconfig(self.cleanup_progress_arc, extent=-3.6 * current)
            canvas.itemconfig(self.cleanup_progress_value, text=f"{int(current)}%")
            if label and label.winfo_exists(): label.configure(text=text)
        self.tween(260, step)

    def _build_cleanup_section(self, parent):
        box = self.surface(parent=parent, pad=20, pady=(16, 10), hover=C["blue"])
        head = tk.Frame(box, bg=C["surface"]); head.pack(fill="x")
        tk.Label(head, text="Limpeza rápida", bg=C["surface"], fg=C["text"], font=(self.font, 16, "bold")).pack(side="left")
        self.cleanup_total_label = tk.Label(head, text="calculando…", bg=C["raised"], fg=C["blue"], font=(self.font, 9, "bold"), padx=9, pady=4)
        self.cleanup_total_label.pack(side="right")
        sub = tk.Label(box, text="Remova temporários e caches recriáveis sem tocar em documentos, fotos, downloads ou jogos.",
                       bg=C["surface"], fg=C["dim"], font=(self.font, 9), justify="left")
        sub.pack(anchor="w", pady=(5, 14)); self.fluid_wrap(sub, box, margin=10)
        content = tk.Frame(box, bg=C["surface"]); content.pack(fill="x")
        progress = tk.Canvas(content, width=126, height=126, bg=C["surface"], highlightthickness=0)
        progress.pack(side="left", padx=(4, 24))
        progress.create_oval(9, 9, 117, 117, outline=C["border"], width=9)
        self.cleanup_progress_arc = progress.create_arc(9, 9, 117, 117, start=90, extent=0, style="arc", outline=C["blue"], width=9)
        self.cleanup_progress_value = progress.create_text(63, 58, text="0%", fill=C["text"], font=(self.font, 18, "bold"))
        self.cleanup_progress_canvas = progress; self._cleanup_progress = 0
        info = tk.Frame(content, bg=C["surface"]); info.pack(side="left", fill="both", expand=True)
        tk.Label(info, text="Escolha o que deseja limpar", bg=C["surface"], fg=C["text"], font=(self.font, 11, "bold")).pack(anchor="w")
        self.cleanup_progress_label = tk.Label(info, text="Pronto para analisar", bg=C["surface"], fg=C["dim"], font=(self.font, 9), wraplength=500, justify="left")
        self.cleanup_progress_label.pack(anchor="w", pady=(4, 10)); self.fluid_wrap(self.cleanup_progress_label, info, margin=10, minimum=120)
        list_host = tk.Frame(info, bg=C["surface"]); list_host.pack(fill="x")
        self.cleanup_choices = []
        self.cleanup_rows = []
        data = builtin_cleanup_catalog()
        for item in data:
            var = tk.BooleanVar(value=bool(item.get("safe")))
            self.cleanup_choices.append((item, var))
            row = tk.Frame(list_host, bg=C["raised"], cursor="hand2"); row.pack(fill="x", pady=2)
            CheckBadge(row, var, bg=C["raised"], size=22).pack(side="left", padx=(8, 4), pady=3)   # o mesmo marcador verde das outras telas
            def toggle_choice(_event=None, choice=var):
                choice.set(not choice.get())
            title = tk.Label(row, text=item["label"], bg=C["raised"], fg=C["text"], font=(self.font, 9, "bold"), anchor="w")
            stat = tk.Label(row, text=f"≈ {human(item['stats'].get('bytes', 0))}", bg=C["raised"], fg=C["faint"], font=(self.font, 9))
            stat.pack(side="right", padx=10); title.pack(side="left", fill="x", expand=True, padx=4, pady=6); title.configure(justify="left"); self.fluid_wrap(title, title, margin=4, minimum=60)
            for clickable in (row, title, stat):
                clickable.bind("<Button-1>", toggle_choice)
            self.cleanup_rows.append((item, stat))
        footer = tk.Frame(box, bg=C["surface"]); footer.pack(fill="x", pady=(14, 0))
        self.btn(footer, "Atualizar tamanhos", "info", self._refresh_cleanup_section).pack(side="left")
        self.cleanup_run_button = self.btn(footer, "Limpar selecionados", "apply", self._run_cleanup_section, big=True, pulse=True)
        self.cleanup_run_button.pack(side="right")
        self._refresh_cleanup_section()

    def _refresh_cleanup_section(self):
        if getattr(self, "busy", False): return
        def work():
            data = builtin_cleanup_catalog()
            def paint():
                total = 0
                for item, stat in self.cleanup_rows:
                    fresh = next((x for x in data if x["path"] == item["path"]), item)
                    total += int(fresh["stats"].get("bytes", 0))
                    stat.configure(text=f"≈ {human(fresh['stats'].get('bytes', 0))}")
                self.cleanup_total_label.configure(text=f"até {human(total)} disponíveis")
            self.ui(paint)
        threading.Thread(target=work, daemon=True).start()

    def _run_cleanup_section(self):
        if getattr(self, "busy", False): return
        selected = [item for item, var in getattr(self, "cleanup_choices", []) if var.get() and item.get("safe")]
        if not selected:
            self.toast("Selecione pelo menos uma categoria segura.", "info"); return
        if not messagebox.askyesno(APP, "Apagar os arquivos temporários e caches selecionados?\n\nEles serão recriados pelo Windows quando necessário.", parent=self.root): return
        self.busy = True; self.work_popup("Limpando o PC"); self.cleanup_run_button.set_enabled(False); self._cleanup_progress_to(0, "Preparando a limpeza…")
        def work():
            removed = failed = freed = 0
            try:
                for index, item in enumerate(selected, 1):
                    self.ui(self.set_status, f"Limpando {item['label']}…", index * 100 / len(selected))
                    self.ui(self._cleanup_progress_to, int((index - 1) * 100 / len(selected)), f"Limpando {item['label']}…")
                    count, bytes_freed = purge_dir(item["path"], self.console, item["label"])
                    removed += count; freed += bytes_freed
                    failed += max(0, int(item.get("stats", {}).get("files", 0)) - count)
                self.ui(self._cleanup_progress_to, 100, "Limpeza concluída")
                self.ui(self.toast, f"Limpeza concluída: {removed} itens removidos e {human(freed)} liberados.", "ok" if not failed else "warn")
                self.ui(self._refresh_cleanup_section)
            except Exception as ex:
                self.console(f"falha na limpeza rápida: {ex}"); self.ui(self.toast, "Não foi possível concluir a limpeza.", "warn")
            finally:
                self.busy = False; self.ui(self.set_status, "Pronto.", 0); self.ui(lambda: self.cleanup_run_button.set_enabled(True))
        threading.Thread(target=work, daemon=True).start()

    def page_group(self, group, title, subtitle):
        self.header(title, subtitle)
        dups = getattr(self, "dups_result", None)
        tasks = [t for t in self.tasks if t.group == group]
        visible, hidden = self._split_by_mode(tasks)
        # Seções e ajustes na mesma grade: em grades separadas, a dos ajustes deixava um lugar vazio.
        self.section_grid({
            "sistema": [(self._build_disk_section, False), (self._build_chkdsk_section, False), (self._build_battery_section, False)],
            "rede": [(self._build_net_test_section, False), (self._build_net_repair_section, False)],
            "limpeza": [(self._build_cleanup_section, False), (self._build_cache_section, bool(getattr(self, "caches_result", None))),
                        (self._build_space_section, bool(getattr(self, "space_result", None))), (self._build_duplicates_section, bool(dups and dups["groups"])),
                        (self._build_auto_clean_section, False)],
        }.get(group, []) + [(lambda cell, t=t: self.task_card(cell, t), False) for t in visible])
        self.render_applied_summary(self.page.body, tasks)
        self._render_hidden_note(self.page.body, hidden)
        tk.Frame(self.page.body, bg=C["bg"], height=24).pack()

    def _build_disk_section(self, parent):
        box = self.surface(parent=parent, pad=20, pady=(16, 8), hover=C["blue"])
        head = tk.Frame(box, bg=C["surface"]); head.pack(fill="x")
        self.icon_chip(head, "disco", "#1B3350", C["blue"]).pack(side="left", padx=(0, 12), anchor="n")
        ht = tk.Frame(head, bg=C["surface"]); ht.pack(side="left", fill="x", expand=True)
        tk.Label(ht, text="Saúde dos discos", bg=C["surface"], fg=C["text"], font=(self.font, 13, "bold")).pack(anchor="w")
        desc = tk.Label(ht, text="Mostra se o SSD ou HD está bem, a temperatura e quanto da vida útil já foi usada (só lê). "
                        "A velocidade grava um arquivo temporário de 512 MB, lê de volta e apaga, sem o cache do Windows.",
                        bg=C["surface"], fg=C["dim"], font=(self.font, 9), wraplength=620, justify="left")
        desc.pack(anchor="w", pady=(3, 0)); self.fluid_wrap(desc, ht, margin=10)
        busy = getattr(self, "_disk_reading", False)
        actions = tk.Frame(box, bg=C["surface"]); actions.pack(anchor="w", padx=(self._indent(box), 0), pady=(12, 0))
        self.btn(actions, "Lendo…" if busy else ("Verificar de novo" if getattr(self, "disk_health", None) is not None else "Verificar discos"),
                 "info", self.check_disks, big=True, disabled=busy).pack(side="left")
        self._disk_speed_buttons(actions); self.flow_row(actions, box)
        disks = getattr(self, "disk_health", None)
        if disks is not None and not disks:
            self._note(box, "O Windows não devolveu nenhum disco. Tente de novo; se repetir, veja o Registro.", C["warn"])
        colors = {"ok": (C["ok"], "#123528"), "warn": (C["warn"], "#402A16"), "err": (C["risk"], "#4A1A22"), "unknown": (C["dim"], C["raised"])}
        admin = is_admin()
        for d in disks or []:
            kind, label, note = disk_verdict(d)
            fg, _fill = colors[kind]
            self._row(box, d["name"], [(f"{disk_kind_label(d)}   {disk_details(d, admin)}", None)] + ([(note, fg)] if note else []), label, "info" if kind == "unknown" else kind)
        if busy: self._skeleton(box, max(1, len(disks or [])))
        self._disk_speed_rows(box)

    def _build_programs_section(self, parent):
        box = self.surface(parent=parent, pad=20, pady=(0, 8), hover=C["blue"])
        head = tk.Frame(box, bg=C["surface"]); head.pack(fill="x")
        self.icon_chip(head, "atualizar", "#2E1F42", "#B98CFF").pack(side="left", padx=(0, 12), anchor="n")
        ht = tk.Frame(head, bg=C["surface"]); ht.pack(side="left", fill="x", expand=True)
        tk.Label(ht, text="Programas desatualizados", bg=C["surface"], fg=C["text"], font=(self.font, 13, "bold")).pack(anchor="w")
        desc = tk.Label(ht, text="Lista os programas instalados que têm versão nova e atualiza os que você escolher, pelo winget do próprio Windows.",
                        bg=C["surface"], fg=C["dim"], font=(self.font, 9), wraplength=620, justify="left")
        desc.pack(anchor="w", pady=(3, 0)); self.fluid_wrap(desc, ht, margin=10)
        busy = getattr(self, "_programs_reading", False); res = getattr(self, "program_updates", None)
        updating = getattr(self, "_programs_updating", False)
        actions = tk.Frame(box, bg=C["surface"]); actions.pack(anchor="w", padx=(self._indent(box), 0), pady=(12, 0))
        items = res["items"] if res and res.get("ok") and not busy else []
        sel = getattr(self, "_program_sel", None)
        if sel is None: sel = self._program_sel = set()
        sel &= {it["id"] for it in items}   # o que sumiu da lista sai da seleção
        if items:
            self._prog_sel_btn = self.btn(actions, "Atualizar selecionados (0)", "ghost",
                                          lambda: self.update_programs([it for it in items if it["id"] in self._program_sel]),
                                          big=True, width=230, disabled=True)
            self._prog_sel_btn.pack(side="left", padx=(0, 12))
            self.btn(actions, "Atualizando…" if updating else "Atualizar todos", "apply", lambda: self.update_programs(list(items)),
                     big=True, disabled=updating).pack(side="left", padx=(0, 12))
            self._refresh_prog_sel_btn()
        self.btn(actions, "Procurando…" if busy else ("Procurar de novo" if res is not None else "Procurar atualizações"),
                 "info", self.check_programs, big=True, disabled=busy or updating).pack(side="left")
        self.flow_row(actions, box)
        if busy: self._note(box, "Consultando o winget. Leva de 10 segundos a 1 minuto.")
        if res is None or busy: return
        if not res["ok"]:
            self._note(box, res["error"], C["warn"]); return
        if not items:
            self._note(box, "Todos os programas que o winget conhece estão na versão mais nova.", C["ok"], bold=True); return
        tk.Label(box, text=f"{len(items)} {'programa tem' if len(items) == 1 else 'programas têm'} versão nova", bg=C["surface"], fg=C["text"],
                 font=(self.font, 11, "bold")).pack(anchor="w", pady=(14, 6), padx=(self._indent(box), 0))
        show_all = getattr(self, "_programs_show_all", False)
        lst = tk.Frame(box, bg=C["raised"]); lst.pack(fill="x", padx=(self._indent(box), 0))
        for it in (items if show_all else items[:8]):
            row = tk.Frame(lst, bg=C["raised"]); row.pack(fill="x", padx=(10, 14), pady=3)
            var = tk.BooleanVar(value=it["id"] in self._program_sel)
            def toggle(*_, pid=it["id"], var=var):
                (self._program_sel.add if var.get() else self._program_sel.discard)(pid); self._refresh_prog_sel_btn()
            var.trace_add("write", toggle)
            box_ = CheckBadge(row, var, bg=C["raised"], size=22); box_.pack(side="left", padx=(0, 10))
            if updating: box_.unbind("<Button-1>")
            self._program_icon(row, it).pack(side="left", padx=(0, 10))
            label = it["name"] if len(it["name"]) <= 58 else it["name"][:56].rstrip() + "…"
            name = tk.Label(row, text=label, bg=C["raised"], fg=C["text"], font=(self.font, 9, "bold"), anchor="w", cursor="hand2")
            name.pack(side="left")
            if not updating: name.bind("<Button-1>", lambda _e, var=var: var.set(not var.get()))
            tk.Label(row, text=it["available"], bg=C["raised"], fg=C["ok"], font=("Consolas", 9, "bold"), width=16, anchor="e").pack(side="right")
            tk.Label(row, text=f"{it['current']}  →", bg=C["raised"], fg=C["faint"], font=("Consolas", 9), anchor="e").pack(side="right")
        if len(items) > 8:
            self.btn(box, "Mostrar menos" if show_all else f"Mostrar os outros {len(items) - 8}", "soft",
                     lambda: (setattr(self, "_programs_show_all", not show_all), self._rerender("programas"))).pack(anchor="w", pady=(10, 0), padx=(self._indent(box), 0))
        tip = tk.Label(box, text="Marque os programas e clique em Atualizar selecionados, ou atualize todos de uma vez. Os programas podem fechar durante a atualização.",
                       bg=C["surface"], fg=C["faint"], font=(self.font, 9), justify="left")
        tip.pack(anchor="w", pady=(8, 0), padx=(self._indent(box), 0)); self.fluid_wrap(tip, box, margin=60)

    def _refresh_prog_sel_btn(self):
        b = getattr(self, "_prog_sel_btn", None)
        try:
            if b is None or not b.winfo_exists(): return
            n = len(getattr(self, "_program_sel", ()))
            b.itemconfig(b.label, text=f"Atualizar selecionados ({n})")
            b.set_colors(*self.BTN_STYLES["go" if n else "ghost"])
            b.set_enabled(n > 0 and not getattr(self, "_programs_updating", False))
        except tk.TclError: pass

    def update_programs(self, items):
        if not items or getattr(self, "_programs_updating", False): return
        if self.busy:
            self.toast("Aguarde a tarefa atual terminar.", "info"); return
        if not is_admin() and not SIM: self.elevate(); return
        names = "\n".join(f"• {it['name']}" for it in items[:10]) + (f"\n… e mais {len(items) - 10}" if len(items) > 10 else "")
        if not messagebox.askyesno(APP, f"Atualizar {len(items)} {'programa' if len(items) == 1 else 'programas'}?\n\n{names}\n\n"
                                   "Os programas podem fechar durante a atualização. Salve o que estiver aberto neles antes.", parent=self.root): return
        self.busy = True; self._programs_updating = True
        self.work_popup("Atualizando programas", "Cada programa é baixado e instalado escondido pelo winget; os grandes podem levar vários minutos.")
        if not self.console_visible: self.toggle_console()
        if self.current_page == "programas": self._rerender("programas")
        def work():
            try:
                current = {}
                def progress(i, n, it):
                    current["id"] = it.get("id"); self.work_detail("Vendo o tamanho do download…")
                    self.set_status(f"Atualizando {i} de {n}: {it['name']}", int(100 * (i - 1) / n))
                def on_size(it, size):
                    if current.get("id") != it.get("id"): return   # chegou atrasado: já está em outro programa
                    self.work_detail(f"Tamanho do download: {human(size)}" if size else "Tamanho do download: o site não informou")
                    if size: self.console(f"tamanho      {it['name']}: {human(size)}")
                done, failed = run_winget_updates(items, self.console, progress, on_size=on_size)
                reboot = any(d.get("reboot") for d in done)
                if failed and done: msg, kind = f"{len(done)} atualizados; {len(failed)} não atualizaram.", "warn"
                elif failed: msg, kind = f"Nenhum programa foi atualizado ({len(failed)} não atualizaram).", "err"
                else: msg, kind = f"{len(done)} {'programa atualizado' if len(done) == 1 else 'programas atualizados'}.", "ok"
                self.console(msg)
                self.ui(self._updates_result_card, done, failed, reboot)   # cartão com ícone e versão de cada um
            except Exception as ex:
                self.console(f"erro ao atualizar programas: {ex}"); self.toast("A atualização parou no meio. Veja o Registro.", "err")
            finally:
                self.busy = False; self.set_status("Pronto.", 0)
                def after():
                    self._programs_updating = False; self._program_sel = set(); self.check_programs()
                self.ui(after)
        threading.Thread(target=work, daemon=True).start()

    def _updates_result_card(self, done, failed, reboot=False):
        """Cartão no meio da tela, no estilo do "Atualizando", com cada programa: ícone, nome e a versão nova (ou o motivo da falha)."""
        old = getattr(self, "_result_card", None)
        if old is not None:
            try: old.destroy()
            except tk.TclError: pass
        bg = C["surface"]; ok = bool(done) and not failed
        card = tk.Frame(self.page.master, bg=bg, highlightthickness=1, highlightbackground=C["ok"] if ok else (C["warn"] if done else C["risk"]))
        self._result_card = card
        head = tk.Frame(card, bg=bg); head.pack(fill="x", padx=22, pady=(18, 6))
        mark = tk.Canvas(head, width=34, height=34, bg=bg, highlightthickness=0); mark.pack(side="left", padx=(0, 14))
        mark.create_oval(3, 3, 31, 31, fill=C["ok"] if done else C["risk"], outline="")
        if done: mark.create_line(10, 17, 15, 22, 24, 12, fill="#FFFFFF", width=3, capstyle="round", joinstyle="round")
        else: mark.create_text(17, 17, text="!", fill="#FFFFFF", font=(self.font, 14, "bold"))
        n = len(done)
        title = (f"{n} {'programa atualizado' if n == 1 else 'programas atualizados'}" if done else "Nenhum programa foi atualizado")
        tt = tk.Frame(head, bg=bg); tt.pack(side="left", fill="x")
        tk.Label(tt, text=title, bg=bg, fg=C["text"], font=(self.font, 12, "bold")).pack(anchor="w")
        sub = (f"{len(failed)} não {'atualizou' if len(failed) == 1 else 'atualizaram'}; o motivo está embaixo do nome." if failed else "Tudo certo.")
        if reboot: sub += " Reinicie o PC para terminar."
        tk.Label(tt, text=sub, bg=bg, fg=C["dim"], font=(self.font, 9)).pack(anchor="w")
        rows = [(it, True, it.get("available") or "") for it in done] + [(it, False, why) for it, why in failed]
        lst = tk.Frame(card, bg=bg); lst.pack(fill="x", padx=22, pady=(6, 4))
        for it, good, info in rows[:8]:
            row = tk.Frame(lst, bg=C["raised"]); row.pack(fill="x", pady=2)
            self._program_icon(row, it, 26).pack(side="left", padx=(10, 10), pady=6)
            col = tk.Frame(row, bg=C["raised"]); col.pack(side="left", fill="x", expand=True, pady=4)
            tk.Label(col, text=it.get("name", "")[:48], bg=C["raised"], fg=C["text"], font=(self.font, 10, "bold"), anchor="w").pack(anchor="w")
            text = (f"Atualizado para a versão {info}" + (f"  (era {it['current']})" if it.get("current") else "")) if good else info
            tk.Label(col, text=text, bg=C["raised"], fg=C["ok"] if good else C["warn"], font=(self.font, 9), anchor="w",
                     wraplength=330, justify="left").pack(anchor="w")
        if len(rows) > 8: tk.Label(lst, text=f"… e mais {len(rows) - 8}. A lista completa está no Registro.", bg=bg, fg=C["faint"], font=(self.font, 9)).pack(anchor="w", pady=(4, 0))
        foot = tk.Frame(card, bg=bg); foot.pack(fill="x", padx=22, pady=(10, 16))
        self.btn(foot, "Fechar", "apply" if done else "info", card.destroy, big=True).pack(side="right")
        card.place(relx=0.5, rely=0.42, anchor="center", width=460); card.lift()

    def check_programs(self):
        if getattr(self, "_programs_reading", False): return
        self._programs_reading = True
        if self.current_page == "programas": self._rerender("programas")
        def work():
            try: result = read_winget_upgrades()
            except Exception as ex:
                self.console(f"erro ao consultar o winget: {ex}"); result = {"ok": False, "items": [], "error": "Não foi possível consultar as atualizações. Veja o Registro."}
            def done():
                self.program_updates = result; self._programs_reading = False
                if result.get("ok") and result["items"]: self._load_program_icons(result["items"])
                if self.current_page == "programas": self._rerender("programas")
            self.ui(done)
        threading.Thread(target=work, daemon=True).start()

    def check_disks(self):
        if getattr(self, "_disk_reading", False): return
        self._disk_reading = True
        self._rerender("sistema")
        def work():
            try: result = read_disk_health()
            except Exception as ex: self.console(f"erro ao ler os discos: {ex}"); result = []
            def done():
                self.disk_health = result; self._disk_reading = False
                self._rerender("sistema")
            self.ui(done)
        threading.Thread(target=work, daemon=True).start()

    def render_applied_summary(self, parent, tasks):
        applied = [t for t in tasks if t.state is True]
        if not applied: return
        box = self.surface(parent=parent, pad=14, hover=C["ok"], pady=(6, 8))
        head = tk.Frame(box, bg=C["surface"]); head.pack(fill="x")
        icon = tk.Canvas(head, width=26, height=26, bg=C["surface"], highlightthickness=0)
        icon.create_polygon(_round_pts(0, 0, 26, 26, 8), smooth=True, fill=C["ok"], outline="")
        icon.create_text(13, 13, text="✓", font=(self.font, 11, "bold"), fill="#FFFFFF")
        icon.pack(side="left", padx=(0, 10))
        StatusBadge(head,"✓ Aplicado",bg=C["surface"],fill="#164B35",fg=C["ok_hi"],outline=C["ok"],height=26).pack(side="left",padx=(0,8)); tk.Label(head, text=f"Nesta seção · {len(applied)}", bg=C["surface"], fg=C["text"], font=(self.font, 11, "bold")).pack(side="left")
        chips = tk.Frame(box, bg=C["surface"]); chips.pack(fill="x", pady=(8, 0))
        for t in applied:
            tk.Label(chips, text=f"✓ {t.title}", bg=C["raised"], fg=C["dim"], font=(self.font, 9, "bold"), padx=8, pady=3).pack(side="left", padx=(0, 6), pady=2)
        self.flow_row(chips, box, gap=6)

    def page_games(self):
        self.header("Jogos", "Adicione qualquer jogo para otimizar e veja os ajustes gerais de jogos e periféricos.")
        if self.has_cs2:
            cs2box = self.surface(pad=18, pady=(16, 10), hover=C["ember"])
            crow = tk.Frame(cs2box, bg=C["surface"]); crow.pack(fill="x")
            cinfo = tk.Frame(crow, bg=C["surface"]); cinfo.pack(side="left", fill="x", expand=True)
            tk.Label(cinfo, text="Counter-Strike 2 detectado", bg=C["surface"], fg=C["text"], font=(self.font, 12, "bold")).pack(anchor="w")
            prof_ids = [i for i in active_cs2_profile() if i in self.by_id]
            pend_cs2 = sum(1 for i in prof_ids if self.by_id[i].state is not True)
            cs2_sub = ("O perfil CS2 está vazio. Monte o seu em Personalizar." if not prof_ids else
                       f"{pend_cs2} de {len(prof_ids)} ajustes do perfil CS2 ainda não aplicados." if pend_cs2 else "O perfil CS2 completo já está aplicado.")
            tk.Label(cinfo, text=cs2_sub, bg=C["surface"], fg=C["dim"], font=(self.font, 9)).pack(anchor="w", pady=(2, 0))
            self.btn(crow, "Aplicar perfil CS2", "apply", self.apply_cs2_profile, big=True,
                     pulse=bool(pend_cs2), disabled=not pend_cs2).pack(side="right")
        box = self.surface(pad=20, pady=(16, 10))
        head = tk.Frame(box, bg=C["surface"]); head.pack(fill="x")
        self.icon_chip(head, "jogos", "#123528", C["ok"]).pack(side="left", padx=(0, 12))
        tk.Label(head, text="Meus jogos otimizados", bg=C["surface"], fg=C["text"], font=(self.font, 14, "bold")).pack(side="left")
        self.games_grid_host = tk.Frame(box, bg=C["surface"]); self.games_grid_host.pack(fill="x", pady=(12, 0))
        self._render_custom_games()
        tk.Frame(self.page.body, bg=C["bg"], height=14).pack()
        tk.Label(self.page.body, text="Ajustes de jogos e periféricos", bg=C["bg"], fg=C["text"], font=(self.font, 14, "bold")).pack(anchor="w", padx=34, pady=(6, 2))
        games_tasks = [x for x in self.tasks if x.group == "jogos"]
        self.render_applied_summary(self.page.body, games_tasks)
        visible, hidden = self._split_by_mode(games_tasks)
        grid = CardGrid(self.page.body, self._cols_current)
        for t in visible:
            grid.add(lambda cell, t=t: self.task_card(cell, t, disabled=(t.id in CS2_ONLY_TASKS and not self.has_cs2)))
        grid.pack(fill="x", padx=28, pady=(6, 6))
        self.reveal_grid(grid)
        self._render_hidden_note(self.page.body, hidden)
        tk.Frame(self.page.body, bg=C["bg"], height=24).pack()

    def add_custom_game(self):
        if not is_admin() and not SIM: self.elevate(); return
        file_path=filedialog.askopenfilename(title="Selecione o executável do jogo (.exe)",filetypes=[("Executáveis","*.exe")],initialdir="C:\\Program Files")
        if not file_path: return
        ok_exe, why = validate_game_exe(file_path)
        if not ok_exe: messagebox.showwarning(APP, why, parent=self.root); return
        exe_name=os.path.basename(file_path); games=load_games()
        if not messagebox.askyesno(APP, f"Dar prioridade alta de processador e disco ao {exe_name}?\n\n"
                                   f"Vale para todo programa chamado {exe_name}. Dá para desfazer em Restauração.", parent=self.root): return
        norm=os.path.normcase(os.path.abspath(file_path))
        if any(os.path.normcase(os.path.abspath(g.get("path","")))==norm for g in games):
            messagebox.showinfo("Info","Este executável já está na lista.",parent=self.root); return
        action_id=None
        if SIM:
            ok,msg=True,"Modo de simulação: perfil não aplicado."
        else:
            if not self.console_visible: self.toggle_console()
            action_id=JOURNAL.begin_action(f"Jogo · {exe_name}")
            try: ok,msg=apply_game_optimizations(exe_name,self.console)
            except Exception as ex: ok,msg=False,f"Erro: {ex}"
            JOURNAL.end_action(action_id,"completed" if ok else "failed",msg)
            if not ok:
                try: JOURNAL.undo_action(action_id,self.console)   # não deixa chaves pela metade
                except Exception as ex: self.console(f"falhou      desfazer alteração parcial: {ex}")
                messagebox.showwarning(APP,msg,parent=self.root); return
        game={"name":exe_name.replace(".exe","").title(),"exe":exe_name,"path":file_path,"action_id":action_id}
        if not save_games(games+[game]):
            if action_id: JOURNAL.undo_action(action_id,self.console)
            messagebox.showerror(APP,"Não foi possível salvar o jogo na lista.",parent=self.root); return
        self._render_custom_games(); self.toast(f"{exe_name} adicionado. {msg}","ok",icon="jogos")

    def _render_custom_games(self):
        if not hasattr(self, "games_grid_host") or not self.games_grid_host.winfo_exists(): return
        for w in self.games_grid_host.winfo_children(): w.destroy()
        games = load_games()
        if not games:
            self.empty_state(self.games_grid_host, "mais", "Nenhum jogo ainda", "Clique no + e escolha o .exe do jogo: ele ganha prioridade e o foco fica na partida.",
                             icon_cmd=self.add_custom_game, icon_tip="Adicionar jogo")
            return
        grid = CardGrid(self.games_grid_host, self._cols_current, bg=C["surface"])
        for g in games:
            def build(cell, g=g):
                # Cartão arredondado por jogo: com vários jogos, cada um fica separado do outro.
                card = Card(cell, bg=C["raised"], hover_border=C["ok"], pad=14, outer_bg=C["surface"]); card.pack(fill="both", expand=True)
                inner = card.content
                top = tk.Frame(inner, bg=C["raised"]); top.pack(fill="x")
                self._exe_icon(top, g.get("path", ""), g["name"], 32, page="jogos").pack(side="left", padx=(0, 12))
                names = tk.Frame(top, bg=C["raised"]); names.pack(side="left", fill="x", expand=True)
                tk.Label(names, text=g["name"], bg=C["raised"], fg=C["text"], font=(self.font, 11, "bold"), anchor="w").pack(fill="x")
                tk.Label(names, text=g["exe"], bg=C["raised"], fg=C["faint"], font=("Consolas", 8), anchor="w").pack(fill="x")
                foot = tk.Frame(inner, bg=C["raised"]); foot.pack(fill="x", pady=(12, 0))
                pill_tag(foot, "Prioridade alta", C["ok"], bg=C["raised"], fill="#123528", font=(self.font, 9, "bold")).pack(side="left")
                cell = foot   # o botão Remover vai no rodapé do cartão, à direita
                def remove():
                    if not messagebox.askyesno(APP,f"Remover {g['name']} da lista e restaurar as alterações feitas pelo PC Turbo?",parent=self.root): return
                    action_id=g.get("action_id"); current=load_games()
                    target_path=os.path.normcase(os.path.abspath(g.get("path","")))
                    gs=[x for x in current if os.path.normcase(os.path.abspath(x.get("path","")))!=target_path]
                    if not save_games(gs):
                        messagebox.showerror(APP,"Não foi possível atualizar a lista de jogos. A lista original foi preservada.",parent=self.root); return
                    if action_id and not SIM:
                        if not is_admin():
                            save_games(current); self.elevate(); return
                        ok,msg=JOURNAL.undo_action(action_id,self.console)
                        if not ok:
                            save_games(current); messagebox.showwarning(APP,msg,parent=self.root); return
                    self._render_custom_games(); self.toast("Jogo removido e alterações revertidas.","ok")
                self.btn(cell, "Remover", "danger_ghost", remove).pack(side="right")
            grid.add(build)
        def build_add(cell):   # último cartão: o + para adicionar mais um (o botão do canto saiu)
            card = Card(cell, bg=C["raised"], hover_border=C["ok"], pad=14, outer_bg=C["surface"]); card.pack(fill="both", expand=True)
            self.empty_state(card.content, "mais", "Adicionar outro jogo", "Clique no + e escolha o .exe.", icon_cmd=self.add_custom_game, icon_tip="Adicionar jogo")
        grid.add(build_add)
        grid.pack(fill="x")
        self.reveal_grid(grid)

    def page_services(self):
        self.header("Serviços do Windows", "Estado real de cada serviço nesta máquina, com explicação antes de sugerir desativar.")
        summary = self.surface(pad=18, pady=(16, 8))
        head = tk.Frame(summary, bg=C["surface"]); head.pack(fill="x")
        self.btn(head, "Verificar serviços", "info", self.verify_services, big=True, pulse=True, icon_data=LUPA_ICON_DATA, icon_size=18).pack(**({"side": "right", "padx": (16, 0)} if self._cols() >= 3 else {"side": "bottom", "anchor": "w", "pady": (14, 0)}))
        # Três blocos lado a lado: ativos agora, antes de otimizar (ou catálogo) e quanto diminuiu (ou já desligados).
        tiles = tk.Frame(head, bg=C["surface"]); tiles.pack(side="left", fill="x", expand=True)
        tiles.grid_columnconfigure((0, 1, 2), weight=1, uniform="svc")
        self._svc_tiles = []
        for col in range(3):
            card = Card(tiles, bg=C["raised"], border="#3A3860", pad=12, outer_bg=C["surface"]); card.grid(row=0, column=col, sticky="nsew", padx=(0, 10))
            stripe = tk.Frame(card.content, bg=C["border"], width=4); stripe.pack(side="left", fill="y", padx=(0, 12))
            num = tk.Label(card.content, text="…", bg=C["raised"], fg=C["text"], font=(self.display_font, 24, "bold")); num.pack(anchor="w")
            cap = tk.Label(card.content, text="", bg=C["raised"], fg=C["dim"], font=(self.font, 9), justify="left"); cap.pack(anchor="w"); self.fluid_wrap(cap, card.content, margin=24, minimum=60)
            self._svc_tiles.append((num, cap, stripe))
        self.services_host = tk.Frame(self.page.body, bg=C["bg"]); self.services_host.pack(fill="x")
        self._render_service_list()
        tk.Frame(self.page.body, bg=C["bg"], height=24).pack()

    def _render_service_list(self):
        if not hasattr(self, "services_host") or not self.services_host.winfo_exists(): return
        for w in self.services_host.winfo_children(): w.destroy()
        grid = CardGrid(self.services_host, self._cols_current)
        snap = svc_running_all()
        disabled = sum(1 for e in SERVICE_CATALOG if svc_start_type(e[0]) == 4)
        colors = {"blue": C["blue"], "dim": C["text"], "ok": C["ok"]}
        for (num, cap, stripe), (big, text, color) in zip(getattr(self, "_svc_tiles", []),
                                                  services_summary(running_count(snap) if snap else None, SETTINGS.get("services_opt"), disabled, len(SERVICE_CATALOG))):
            try: num.configure(text=big, fg=colors[color]); cap.configure(text=text); stripe.configure(bg=colors[color] if color != "dim" else C["dim"])
            except tk.TclError: pass
        for e in SERVICE_CATALOG: grid.add(lambda cell, e=e: self.service_card(cell, e, snap))
        grid.pack(fill="x", padx=28, pady=(6, 6))
        self.reveal_grid(grid)

    def service_card(self, cell, entry, snap=None):
        name, label, cat, level, why = entry
        start = svc_start_type(name); installed = start is not None
        running = (snap or {}).get(name.lower())
        if running is None and installed: running = svc_running(name)
        card = Card(cell, bg=C["surface"], hover_border=None if not installed else LEVEL_COLOR[level], pad=14, outer_bg=C["bg"])
        card.pack(fill="both", expand=True)
        inner = card.content
        top = tk.Frame(inner, bg=C["surface"]); top.pack(fill="x")
        title = tk.Label(top, text=label, bg=C["surface"], fg=(C["faint"] if not installed else C["text"]), font=(self.font, 10, "bold"), wraplength=170, justify="left", anchor="w")
        if not installed:
            StatusBadge(top,"Ausente",bg=C["surface"],fill=C["raised"],fg=C["faint"]).pack(side="right")
        elif start == 4:
            StatusBadge(top,"Desativado",bg=C["surface"],fill="#164B35",fg=C["ok_hi"]).pack(side="right")
        elif start == 3:
            StatusBadge(top,"Manual",bg=C["surface"],fill="#55201F",fg="#FF8A83").pack(side="right")
        else:
            StatusBadge(top,("Rodando" if running == "Running" else SERVICE_START.get(start, "—")),bg=C["surface"],fill="#55201F" if running=="Running" else C["raised"],fg="#FF8A83" if running=="Running" else C["dim"]).pack(side="right")
        title.pack(side="left", fill="x", expand=True); self.fluid_wrap(title, title, margin=6, minimum=90)   # depois da etiqueta, que reserva o lugar dela
        chips = tk.Frame(inner, bg=C["surface"]); chips.pack(fill="x", pady=(6, 0)); self.flow_row(chips, inner, gap=6)
        pill_tag(chips, SERVICE_LEVEL_LABEL[level], (C["faint"] if not installed else LEVEL_COLOR[level]), C["surface"], fill=C["raised"], font=(self.font, 9, "bold")).pack(side="left", padx=(0, 5))
        tk.Label(chips, text=name, bg=C["surface"], fg=C["faint"], font=("Consolas", 8)).pack(side="left")
        reason = tk.Label(inner, text=why, bg=C["surface"], fg=C["dim"], font=(self.font, 9), wraplength=250, justify="left", anchor="w")
        reason.pack(anchor="w", pady=(8, 10)); self.fluid_wrap(reason, inner, margin=6, minimum=120)
        brow = tk.Frame(inner, bg=C["surface"]); brow.pack(fill="x")
        self.btn(brow, "Detalhes", "ghost", lambda e=entry: self.show_service_details(e)).pack(side="left")
        if installed:
            if start == 4: self.btn(brow, "Reativar", "danger_ghost", lambda n=name, l=label: self.toggle_service(n, l)).pack(side="right")
            else: self.btn(brow, "Desativar", "go", lambda n=name, l=label: self.toggle_service(n, l)).pack(side="right")

    def toggle_service(self, name, label):
        if self.busy: return
        cur = svc_start_type(name)
        if cur is None: messagebox.showinfo(APP, f"O serviço {name} não existe.", parent=self.root); return
        if not is_admin() and not SIM: self.elevate(); return
        self.busy = True
        if not self.console_visible: self.toggle_console()
        def work():
            action_id=JOURNAL.begin_action(f"Serviço · {label}"); ok=True
            before = running_count(svc_running_all()) if cur != 4 else None
            try:
                JOURNAL.record_service(name,cur)
                if cur != 4:
                    if not svc_set_start(name,4): raise RuntimeError('não foi possível gravar o tipo Desativado')
                    code,_=run(["sc","stop",name],timeout=25)
                    if code!=0: self.console(f"atenção     {name}: sc stop retornou {code}")
                    if svc_start_type(name)!=4: raise RuntimeError('validação do serviço falhou')
                    self.console(f"desativado  {name}"); msg=f"{label} foi desativado."
                    self._save_services_opt(before)
                else:
                    # Descobre a configuração anterior em ações anteriores; o registro
                    # recém-criado nesta ação representa o estado atual (4).
                    old_start=next((e.get('old') for e in reversed(JOURNAL.entries)
                                    if e.get('kind')=='service' and e.get('key')==name.lower()
                                    and e.get('action_id')!=action_id and not e.get('restored_at')), 2)
                    if not svc_set_start(name,old_start): raise RuntimeError('não foi possível restaurar o tipo de inicialização')
                    code,_=run(["sc","start",name],timeout=25)
                    if code!=0: self.console(f"atenção     {name}: sc start retornou {code}")
                    if svc_start_type(name)!=old_start: raise RuntimeError('validação da reativação falhou')
                    self.console(f"reativado   {name}"); msg=f"{label} foi reativado como {SERVICE_START.get(old_start,'configuração anterior')}."
                JOURNAL.end_action(action_id,"completed",msg)
            except Exception as ex:
                ok=False; msg=f"Falha: {ex}"; JOURNAL.end_action(action_id,"failed",msg); self.console(f"falhou      {name}: {ex}")
            self.busy=False; self.ui(lambda:self._rerender("servicos"))
            self.toast(msg,"ok" if ok else "warn",icon="servicos",action=(("Desfazer",lambda a=action_id:self.undo_action(a)) if ok and cur!=4 else None))
        threading.Thread(target=work,daemon=True).start()

    def _save_services_opt(self, before):
        """Guarda quantos serviços rodavam antes de otimizar e quantos depois, para o resumo da tela."""
        if not before: return
        time.sleep(1)   # dá tempo do serviço parado sair da lista de ativos
        after = running_count(svc_running_all())
        if after: save_settings(services_opt={"before": int(before), "after": int(after), "at": datetime.now().strftime("%d/%m às %H:%M")})

    def verify_services(self):
        """Abre uma janela dedicada para verificar e selecionar serviços."""
        if self.busy:
            return
        existing = getattr(self, "service_review_window", None)
        try:
            if existing and existing.winfo_exists():
                existing.lift()
                existing.focus_force()
                return
        except tk.TclError:
            pass

        w = tk.Toplevel(self.root)
        self.service_review_window = w
        w.title("Verificar serviços")
        w.configure(bg=C["bg"])
        w.transient(self.root)
        width, height = 820, 680
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - width) // 2)
        y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - height) // 2)
        self._fit_dialog(w, width, height)
        w.minsize(700, 560)
        w.grab_set()

        def close_window():
            try:
                w.grab_release()
            except tk.TclError:
                pass
            try:
                w.destroy()
            except tk.TclError:
                pass
            self.service_review_window = None

        w.protocol("WM_DELETE_WINDOW", close_window)

        header = tk.Frame(w, bg=C["bg"])
        header.pack(fill="x", padx=28, pady=(24, 12))
        tk.Label(header, text="Verificar serviços",
                 bg=C["bg"], fg=C["text"], font=(self.font, 19, "bold")).pack(anchor="w")
        tk.Label(header,
                 text="Vamos analisar os serviços instalados e mostrar somente os que podem ser avaliados.",
                 bg=C["bg"], fg=C["dim"], font=(self.font, 10),
                 wraplength=750, justify="left").pack(anchor="w", pady=(5, 0))

        body_host = tk.Frame(w, bg=C["bg"])
        body_host.pack(fill="both", expand=True, padx=22, pady=(0, 10))

        box = self.surface(parent=body_host, pad=20, fill="both", expand=True, padx=0, pady=0, hover=C["ok"])
        row = tk.Frame(box, bg=C["surface"])
        row.pack(fill="x", pady=(18, 12))
        Spinner(row, C["surface"], size=30, color=C["ok"]).pack(side="left", padx=(4, 12))
        tk.Label(row, text="Verificando serviços do Windows…",
                 bg=C["surface"], fg=C["ok"], font=(self.font, 11, "bold")).pack(side="left")
        tk.Label(box, text="Aguarde um momento. Nenhuma alteração será feita durante esta verificação.",
                 bg=C["surface"], fg=C["dim"], font=(self.font, 9),
                 wraplength=700, justify="left").pack(anchor="w", pady=(0, 12))

        def work():
            time.sleep(.35)
            pending = [
                e for e in SERVICE_CATALOG
                if svc_start_type(e[0]) not in (None, 4) and e[3] in ("Seguro", "Avançado")
            ]
            self.ui(lambda: self._render_service_review(pending, w, body_host))

        threading.Thread(target=work, daemon=True).start()

    def _render_service_review(self, pending, window=None, host=None):
        """Mostra as recomendações dentro da janela dedicada de verificação."""
        window = window or getattr(self, "service_review_window", None)
        host = host
        if not host or not host.winfo_exists():
            return

        for child in host.winfo_children():
            child.destroy()

        outer = tk.Frame(host, bg=C["bg"])
        outer.pack(fill="both", expand=True)

        header = self.surface(parent=outer, pad=18, fill="x", padx=0, pady=(0, 10), hover=C["ok"])
        top = tk.Frame(header, bg=C["surface"])
        top.pack(fill="x")
        tk.Label(top, text="✓  Recomendações encontradas",
                 bg=C["surface"], fg=C["text"],
                 font=(self.font, 13, "bold")).pack(side="left")
        if pending:
            StatusBadge(top, f"{len(pending)} encontradas",
                        bg=C["surface"], fill="#164B35", fg=C["ok_hi"], height=24).pack(side="right")

        if not pending:
            StatusBadge(header, "✓ Nenhuma recomendação pendente",
                        bg=C["surface"], fill="#164B35", fg=C["ok_hi"], height=28).pack(anchor="w", pady=(10, 0))
            return

        tk.Label(header,
                 text="Marque somente os serviços que deseja desativar. Nada será alterado até você confirmar.",
                 bg=C["surface"], fg=C["dim"], font=(self.font, 9),
                 wraplength=720, justify="left").pack(anchor="w", pady=(5, 0))

        scroll = Scrollable(outer, C["bg"])
        scroll.pack(fill="both", expand=True)
        choices = []

        for entry in pending:
            name, label, cat, level, why = entry
            var = tk.BooleanVar(value=(level == "Seguro"))
            choices.append((entry, var))

            row = tk.Frame(scroll.body, bg=C["detail"],
                           highlightbackground=C["border"], highlightthickness=1)
            row.pack(fill="x", padx=2, pady=4)

            CheckBadge(row, var, bg=C["detail"]).pack(side="left", padx=(12, 10), pady=10)
            info = tk.Frame(row, bg=C["detail"])
            info.pack(side="left", fill="x", expand=True, pady=9, padx=(0, 10))

            top = tk.Frame(info, bg=C["detail"])
            top.pack(fill="x")
            tk.Label(top, text=label, bg=C["detail"], fg=C["text"],
                     font=(self.font, 10, "bold"), wraplength=560,
                     justify="left").pack(side="left", anchor="w", fill="x", expand=True)

            badge_fill = "#164B35" if level == "Seguro" else "#4A3B16"
            badge_fg = C["ok_hi"] if level == "Seguro" else C["warn"]
            StatusBadge(top, level, bg=C["detail"], fill=badge_fill,
                        fg=badge_fg, height=22).pack(side="right", padx=(8, 0))

            tk.Label(info, text=f"{cat} · {why}", bg=C["detail"], fg=C["dim"],
                     font=(self.font, 9), wraplength=680,
                     justify="left").pack(anchor="w", pady=(3, 0))

        footer = tk.Frame(outer, bg=C["sidebar"], height=64)
        self._dock_footer(footer)
        footer.pack_propagate(False)

        count = tk.Label(footer, text="", bg=C["sidebar"], fg=C["dim"],
                         font=(self.font, 9, "bold"))
        count.pack(side="left", padx=16)

        def refresh(*_):
            count.configure(text=f"{sum(1 for _, v in choices if v.get())} selecionado(s)")

        for _, v in choices:
            v.trace_add("write", refresh)
        refresh()

        def confirm():
            selected = [e for e, v in choices if v.get()]
            if not selected:
                self.toast("Marque pelo menos um serviço.", "info")
                return
            self._confirm_service_selection(selected)

        self.btn(footer, "✓ Confirmar seleção", "apply", confirm,
                 big=True, pulse=True).pack(side="right", padx=(8, 16), pady=10)
        self.btn(footer, "Limpar", "ghost",
                 lambda: [v.set(False) for _, v in choices]).pack(side="right", padx=8, pady=10)

        self.fade_children(scroll.body, 25)

    def _confirm_service_selection(self,selected):
        if not is_admin() and not SIM: self.elevate(); return
        if self.busy:return
        pending=[(e[0],e[1]) for e in selected]
        self.busy=True
        def work():
            action_id=JOURNAL.begin_action("Serviços selecionados"); changed=failures=0
            before = running_count(svc_running_all())
            try:
                for n,l in pending:
                    cur=svc_start_type(n)
                    if cur in (None,4): continue
                    JOURNAL.record_service(n,cur)
                    if not svc_set_start(n,4): failures+=1; continue
                    run(["sc","stop",n],timeout=25); changed+=1
                JOURNAL.end_action(action_id,"completed" if not failures else "partial",f"{changed} alterados; {failures} falhas")
                if changed: self._save_services_opt(before)
                def finish_services():
                    w = getattr(self, "service_review_window", None)
                    if w:
                        try: w.grab_release()
                        except tk.TclError: pass
                        try: w.destroy()
                        except tk.TclError: pass
                        self.service_review_window = None
                    self._rerender("servicos")
                    self.toast(
                        f"{changed} serviços desativados." +
                        (f" {failures} falharam." if failures else ""),
                        "ok" if not failures else "warn", icon="servicos",
                        action=("Desfazer", lambda a=action_id: self.undo_action(a)) if changed else None
                    )
                self.ui(finish_services)
            except Exception as ex:
                JOURNAL.end_action(action_id,"failed",str(ex)); self.toast("Não foi possível concluir a seleção.","warn")
            finally:self.busy=False
        threading.Thread(target=work,daemon=True).start()

    def show_service_details(self, entry):
        name, label, cat, level, why = entry
        w, body, footer = self._detail_shell(label)
        tk.Label(body, text=label, bg=C["detail"], fg=C["text"], font=(self.font, 16, "bold")).pack(anchor="w", padx=30, pady=(24, 4))
        tk.Label(body, text=name, bg=C["detail"], fg=C["faint"], font=("Consolas", 9)).pack(anchor="w", padx=30)
        self._sec(body, "Categoria e recomendação")
        self._bullets(body, [f"Categoria: {cat}", f"Recomendação: {SERVICE_LEVEL_LABEL[level]}"])
        self._sec(body, "O que este serviço faz")
        self._paragraph(body, why)
        cur = svc_start_type(name)
        self._sec(body, "Estado atual nesta máquina")
        self._paragraph(body, SERVICE_START.get(cur, "Não instalado nesta versão do Windows") if cur is not None else "Não instalado nesta versão do Windows")
        tk.Frame(body, bg=C["detail"], height=20).pack()
        self.btn(footer, "Fechar", "ghost", w.destroy, big=True).pack(side="right", padx=24, pady=12)
        self.fade_children(body, 40)

    def page_inicializacao(self):
        self.header("Inicialização do Windows", "O que inicia junto com o Windows, com indicador de segurança e detalhes de cada item.")
        box = self.surface(pad=20, pady=(16, 8))
        head = tk.Frame(box, bg=C["surface"]); head.pack(fill="x")
        tk.Label(head, text="Itens de Inicialização", bg=C["surface"], fg=C["text"], font=(self.font, 13, "bold")).pack(side="left")
        self.btn(head, "↻ Atualizar", "info", self._load_startup_items, big=True).pack(side="right")
        self.startup_grid_host = tk.Frame(box, bg=C["surface"]); self.startup_grid_host.pack(fill="x", pady=(12, 0))
        self._load_startup_items()

    def _startup_items(self):
        return startup_items()

    def _migrate_legacy_startup(self):
        """Itens "Disabled_X" criados por versões anteriores continuavam iniciando com o Windows.
        Restaura o nome original e os desativa de verdade (StartupApproved). Reversível pelo histórico."""
        if SIM or self.busy: return 0   # nunca abre uma ação do histórico no meio de outra tarefa
        admin = is_admin()
        todo = [it for it in self._startup_items()
                if it["legacy"] and (it["location"].startswith("HKCU") or admin)
                and not reg_get(it["location"], it["original"])[0]]
        if not todo: return 0
        action_id = JOURNAL.begin_action("Corrigir itens de inicialização desativados por versão anterior"); fixed = failed = 0
        try:
            for it in todo:
                loc, orig, legacy_name = it["location"], it["original"], it["name"]
                kind = KINDS_INV.get(it.get("kind", 1), "sz")
                JOURNAL.record_reg(loc, orig, kind, it["value"]); JOURNAL.record_reg(loc, legacy_name, kind, it["value"])
                JOURNAL.record_reg(STARTUP_APPROVED[loc], orig, "binary", startup_flag_bytes(False))
                if reg_set_raw(loc, orig, it.get("kind", 1), it["value"]) and startup_set_enabled(loc, orig, False):
                    reg_del_value(loc, legacy_name); fixed += 1
                else: failed += 1
            JOURNAL.end_action(action_id, "completed" if not failed else "partial", f"{fixed} corrigidos; {failed} falhas")
            self.console(f"inicialização: {fixed} item(ns) da versão anterior agora estão realmente desativados")
        except Exception as ex:
            JOURNAL.end_action(action_id, "failed", str(ex))
        return fixed

    def _load_startup_items(self):
        if not hasattr(self, "startup_grid_host") or not self.startup_grid_host.winfo_exists(): return
        for w in self.startup_grid_host.winfo_children(): w.destroy()
        self._startup_icon_refs = []
        try: self._migrate_legacy_startup()
        except Exception as ex: self.console(f"falha ao migrar itens de inicialização: {ex}")
        items = self._startup_items()
        if not items:
            self.empty_state(self.startup_grid_host, "inicializacao", "Nada abre junto com o Windows", "Nenhum item de inicialização foi encontrado no registro.")
            return
        grid = CardGrid(self.startup_grid_host, self._cols_current, bg=C["surface"])
        for it in items: grid.add(lambda cell, it=it: self.startup_card(cell, it))
        grid.pack(fill="x")
        self.reveal_grid(grid)

    def startup_card(self, cell, item):
        is_safe = any(s in item["name"].lower() for s in ["microsoft", "nvidia", "amd", "intel", "steam", "epic", "discord", "logitech", "razer"])
        card = Card(cell, bg=C["raised"], hover_border=(C["ok"] if is_safe else C["warn"]), pad=14, outer_bg=C["surface"])
        card.pack(fill="both", expand=True)
        inner = card.content
        top = tk.Frame(inner, bg=C["raised"]); top.pack(fill="x")
        icon_path = startup_icon_file(item.get("value", ""))
        if icon_path:
            try:
                icon = tk.PhotoImage(file=icon_path)
                self._startup_icon_refs.append(icon)
                tk.Label(top, image=icon, bg=C["raised"], width=32, height=32).pack(side="left", padx=(0, 9), anchor="n")
            except tk.TclError:
                icon_path = ""
        if not icon_path:
            fallback = tk.Canvas(top, width=32, height=32, bg=C["surface"], highlightthickness=0)
            fallback.create_oval(3, 3, 29, 29, fill=(C["ok"] if is_safe else C["warn"]), outline="")
            fallback.create_text(16, 16, text="⌁", fill="#FFFFFF", font=(self.font, 14, "bold"))
            fallback.pack(side="left", padx=(0, 9), anchor="n")
        nm = str(item.get("original", item["name"]))
        nm = nm if len(nm) <= 34 else nm[:32] + "…"   # nomes como MicrosoftEdgeAutoLaunch_<hash> quebravam em 3 linhas
        tk.Label(top, text=nm, bg=C["raised"], fg=C["text"], font=(self.font, 10, "bold"), wraplength=145, justify="left", anchor="w").pack(side="left", fill="x", expand=True)
        if item["disabled"]:
            StatusBadge(top,"Desativado",bg=C["raised"],fill="#164B35",fg=C["ok_hi"]).pack(side="right")
        else:
            StatusBadge(top,"Ativado",bg=C["raised"],fill="#55201F",fg="#FF8A83").pack(side="right")
        chips = tk.Frame(inner, bg=C["raised"]); chips.pack(fill="x", pady=(6, 0))
        tk.Label(chips, text=("Programa conhecido" if is_safe else "Avalie"), bg=C["surface"], fg=(C["ok"] if is_safe else C["warn"]), font=(self.font, 9, "bold"), padx=7, pady=2).pack(side="left", padx=(0, 5))
        tk.Label(chips, text=("HKCU" if item["location"].startswith("HKCU") else "HKLM" + (" · 32 bits" if "WOW6432Node" in item["location"] else "")), bg=C["surface"], fg=C["faint"], font=(self.font, 9), padx=7, pady=2).pack(side="left")
        cmd = str(item["value"])
        tk.Label(inner, text=(cmd[:60] + "…") if len(cmd) > 60 else cmd, bg=C["raised"], fg=C["dim"], font=("Consolas", 8), wraplength=250, justify="left", anchor="w").pack(anchor="w", pady=(8, 10))
        brow = tk.Frame(inner, bg=C["raised"]); brow.pack(fill="x")
        self.btn(brow, "Detalhes", "ghost", lambda it=item: self.show_startup_details(it)).pack(side="left")
        if item["disabled"]: self.btn(brow, "Ativar", "danger_ghost", lambda it=item: self._toggle_startup(it)).pack(side="right")
        else: self.btn(brow, "Desativar", "go", lambda it=item: self._toggle_startup(it)).pack(side="right")

    def _toggle_startup(self,item):
        if self.busy: return
        if SIM:
            self.toast("Modo de simulação: nenhuma entrada de inicialização foi alterada.","info"); return
        if item["location"].startswith("HKLM\\") and not is_admin(): self.elevate(); return
        loc=item["location"]; original=item.get("original",item["name"]); want_enabled=bool(item["disabled"])
        reg_kind=KINDS_INV.get(item.get("kind",1),"sz")
        action_id=JOURNAL.begin_action(f"Inicialização · {original}"); self.busy=True
        try:
            # Registra o estado anterior (o rollback restaura valor e flag de ativação).
            JOURNAL.record_reg(STARTUP_APPROVED[loc],original,"binary",startup_flag_bytes(want_enabled))
            if item.get("legacy"):
                # Item "Disabled_X" da versão anterior: devolve o nome original e usa o flag oficial.
                JOURNAL.record_reg(loc,original,reg_kind,item["value"]); JOURNAL.record_reg(loc,item["name"],reg_kind,item["value"])
                if not reg_get(loc,original)[0] and not reg_set_raw(loc,original,item.get("kind",1),item["value"]):
                    raise RuntimeError("não foi possível restaurar o nome original do item")
                reg_del_value(loc,item["name"])
            if not startup_set_enabled(loc,original,want_enabled):
                raise RuntimeError("não foi possível gravar o estado de inicialização")
            now=next((x for x in self._startup_items() if x["name"]==original and x["location"]==loc),None)
            if now is None or now["disabled"]==want_enabled:
                raise RuntimeError("validação pós-alteração falhou")
            JOURNAL.end_action(action_id,"completed","Item de inicialização alterado")
            self.startup_count=sum(1 for x in self._startup_items() if not x.get("disabled"))
            self._load_startup_items(); self._refresh_state()
            self.toast(("Item ativado." if item["disabled"] else "Item desativado."),"ok",icon="inicializacao",action=("Desfazer",lambda a=action_id:self.undo_action(a)))
        except Exception as ex:
            JOURNAL.end_action(action_id,"failed",str(ex)); self.console(f"falhou      inicialização: {ex}"); self.toast("Não foi possível alterar o item de inicialização.","warn")
        finally:
            self.busy=False

    def show_startup_details(self, item):
        clean = item.get("original", item["name"])
        w, body, footer = self._detail_shell(clean)
        tk.Label(body, text=clean, bg=C["detail"], fg=C["text"], font=(self.font, 16, "bold")).pack(anchor="w", padx=30, pady=(24, 8))
        is_safe = any(s in clean.lower() for s in ["microsoft", "nvidia", "amd", "intel", "steam", "epic", "discord", "logitech", "razer"])
        tk.Label(body, text=("Programa conhecido" if is_safe else "Avalie antes de desativar"), bg=C["detail"], fg=(C["ok"] if is_safe else C["warn"]), font=(self.font, 11, "bold")).pack(anchor="w", padx=30)
        self._sec(body, "Informações do item")
        self._mono(body, ["Local:  " + item["location"], "Comando:", "    " + str(item["value"]), "Status: " + ("Desativado" if item["disabled"] else "Ativado")])
        self._sec(body, "Assinatura digital do arquivo")
        sig_lbl = tk.Label(body, text="verificando…", bg=C["detail"], fg=C["dim"], font=(self.font, 10), wraplength=680, justify="left")
        sig_lbl.pack(anchor="w", padx=30)
        self._sec(body, "Como decidir")
        self._bullets(body, [
            "Se o caminho aponta para um programa que você usa todo dia (Discord, Steam, antivírus), manter ativado é conveniente.",
            "Se você não reconhece o nome ou o caminho, pesquise o executável na internet antes de desativar.",
            "Itens de fabricante (NVIDIA, Intel, Realtek) geralmente só colocam um painel de controle na bandeja — desativar é seguro.",
        ])
        tk.Frame(body, bg=C["detail"], height=20).pack()
        self.btn(footer, "Fechar", "ghost", w.destroy, big=True).pack(side="right", padx=24, pady=12)
        self.fade_children(body, 40)
        def work():
            path = item["value"]
            m = re.search(r'"([^"]+\.exe)"', path) or re.search(r'(\S+\.exe)', path, re.I)
            exe = os.path.expandvars(m.group(1)) if m else ""
            if exe and os.path.exists(exe):
                code, out = ps("(Get-AuthenticodeSignature -LiteralPath $env:PCT_FILE).SignerCertificate.Subject", 30, env={"PCT_FILE": exe})
                txt = out.strip() if code == 0 and out.strip() else "Arquivo sem assinatura digital reconhecida"
            else:
                txt = "Arquivo não localizado no disco (pode ser comando do sistema)"
            self.ui(lambda: sig_lbl.configure(text=txt, fg=C["text"]))
        threading.Thread(target=work, daemon=True).start()

    def page_drivers(self):
        self.header("Drivers e Atualizações", "Mostra somente os drivers com atualização disponível no Windows Update, com versão atual, versão nova e datas.")
        box = self.surface(pad=20, pady=(16, 8))
        tk.Label(box, text="Gerenciador de Drivers", bg=C["surface"], fg=C["text"], font=(self.font, 14, "bold")).pack(anchor="w")
        intro = tk.Label(box, text="Pesquise para listar apenas os dispositivos que têm atualização pendente, com a data de publicação de cada pacote.", bg=C["surface"], fg=C["dim"], font=(self.font, 10), justify="left")
        intro.pack(anchor="w", pady=(6, 12)); self.fluid_wrap(intro, box, margin=4)
        actions = tk.Frame(box, bg=C["surface"]); actions.pack(fill="x")
        self.btn(actions, "Pesquisar drivers", "info", self.scan_drivers, big=True, pulse=True, width=190).pack(side="left", padx=(0, 10))
        self.update_all_btn = self.btn(actions, "Atualizar todos", "apply", self.update_all_drivers, big=True, width=190, disabled=True)
        self.update_all_btn.pack(side="left")
        self.driver_grid_host = tk.Frame(box, bg=C["surface"]); self.driver_grid_host.pack(fill="x", pady=(12, 0))
        empty = tk.Frame(self.driver_grid_host, bg=C["raised"]); empty.pack(fill="x", pady=(6, 4))
        self.icon_chip(empty, "drivers", "#1B3350", "#4EA8FF", size=46).pack(pady=(22, 8))
        tk.Label(empty, text="Nenhuma pesquisa ainda", bg=C["raised"], fg=C["text"], font=(self.font, 12, "bold")).pack()
        hint = tk.Label(empty, text="Clique em Pesquisar drivers. O PC Turbo pergunta ao Windows Update quais peças têm driver mais novo.", bg=C["raised"], fg=C["dim"], font=(self.font, 10))
        hint.pack(pady=(4, 22)); self.fluid_wrap(hint, empty, margin=24)

    def scan_drivers(self):
        if self.busy: return
        if not hasattr(self,"driver_grid_host") or not self.driver_grid_host.winfo_exists(): return
        self.busy=True
        try: self.update_all_btn.set_enabled(False)
        except tk.TclError: pass
        for w in self.driver_grid_host.winfo_children(): w.destroy()
        row=tk.Frame(self.driver_grid_host,bg=C["surface"]); row.pack(anchor="w",pady=14)
        Spinner(row,C["surface"],size=30,color=C["blue"]).pack(side="left",padx=(0,10))
        tk.Label(row,text="Escaneando hardware e consultando o Windows Update…",bg=C["surface"],fg=C["blue"],font=(self.font,10,"bold")).pack(side="left")
        self.set_status("Pesquisando drivers…",30)
        def work():
            try:
                code,out=ps(DRIVER_SCAN_PS,timeout=300)
                if code!=0 and not out: raise RuntimeError("o Windows não retornou dados de drivers")
                if "@@DEV@@" not in (out or ""): raise RuntimeError("resposta de diagnóstico de drivers inválida")
                devs,ups=parse_driver_scan(out or "")
                self.drivers,self.drivers_hidden=build_driver_list(devs,ups); self.set_status("Pronto.",0); self.ui(self._render_driver_grid)
            except Exception as ex:
                self.console(f"falha ao pesquisar drivers: {ex}"); self.toast("Não foi possível concluir a pesquisa de drivers.","warn")
            finally:
                self.busy=False
        threading.Thread(target=work,daemon=True).start()

    def _render_driver_grid(self):
        if not hasattr(self, "driver_grid_host") or not self.driver_grid_host.winfo_exists(): return
        for w in self.driver_grid_host.winfo_children(): w.destroy()
        pend = group_driver_updates(self.drivers)
        head = tk.Frame(self.driver_grid_host, bg=C["surface"]); head.pack(fill="x", pady=(0, 8))
        if pend:
            tk.Label(head, text=f"{len(pend)} {'atualização de driver disponível' if len(pend) == 1 else 'atualizações de driver disponíveis'}", bg=C["surface"], fg=C["ok"], font=(self.font, 11, "bold")).pack(side="left")
        else:
            tk.Label(head, text="Nenhum driver para atualizar: tudo em dia", bg=C["surface"], fg=C["ok"], font=(self.font, 11, "bold")).pack(side="left")
        try: self.update_all_btn.set_enabled(bool(pend))
        except tk.TclError: pass
        hidden = getattr(self, "drivers_hidden", 0)
        if hidden:
            tk.Label(self.driver_grid_host, text=f"{hidden} {'pacote do Windows Update ficou' if hidden == 1 else 'pacotes do Windows Update ficaram'} de fora: "
                     "são mais antigos que o driver já instalado, ou uma versão repetida do mesmo aparelho.",
                     bg=C["surface"], fg=C["faint"], font=(self.font, 9), anchor="w", justify="left").pack(anchor="w", pady=(0, 8))
        if not pend:
            okbox = tk.Frame(self.driver_grid_host, bg=C["surface"]); okbox.pack(fill="x", pady=10)
            self.icon_chip(okbox, "check", "#123528", C["ok"]).pack(side="left", padx=(0, 12))
            tk.Label(okbox, text="Todos os drivers reconhecidos pelo Windows Update já estão na versão mais recente disponível para esta máquina.", bg=C["surface"], fg=C["dim"], font=(self.font, 10), wraplength=600, justify="left").pack(side="left")
            return
        grid = CardGrid(self.driver_grid_host, self._cols_current, bg=C["surface"])
        for d in pend: grid.add(lambda cell, d=d: self.driver_card(cell, d))
        grid.pack(fill="x")
        self.reveal_grid(grid)

    def driver_card(self, cell, d):
        icon, ibg, ifg = driver_kind(d)
        card = Card(cell, bg=C["raised"], hover_border=ifg, pad=14, outer_bg=C["surface"])
        card.pack(fill="both", expand=True)
        inner = card.content
        top = tk.Frame(inner, bg=C["raised"]); top.pack(fill="x")
        chip = tk.Canvas(top, width=34, height=34, bg=C["raised"], highlightthickness=0)
        chip.create_polygon(_round_pts(0, 0, 34, 34, 10), smooth=True, fill=ibg, outline="")
        draw_line_icon(chip, icon, 17, 17, ifg); put_tile3d(chip, icon, 34)
        chip.pack(side="left", padx=(0, 10))
        nm = d["name"] if len(d["name"]) <= 48 else d["name"][:46] + "…"   # nomes de chipset Intel passam de 80 letras
        tk.Label(top, text=nm, bg=C["raised"], fg=C["text"], font=(self.font, 10, "bold"), wraplength=160, justify="left", anchor="w").pack(side="left", fill="x", expand=True)
        tk.Label(top, text="Atualizável", bg=C["raised"], fg=C["ok"], font=(self.font, 9, "bold")).pack(side="right")
        info = tk.Frame(inner, bg=C["raised"]); info.pack(fill="x", pady=(8, 0))
        if d.get("count", 1) > 1:
            tk.Label(info, text=f"{d['count']} dispositivos iguais, uma atualização só", bg=C["raised"], fg=C["dim"], font=(self.font, 9, "bold"), anchor="w").pack(anchor="w", pady=(0, 4))
        tk.Label(info, text=f"Atual:  {d['cur_ver']}", bg=C["raised"], fg=C["dim"], font=("Consolas", 8), anchor="w").pack(anchor="w")
        tk.Label(info, text=f"Instalado em:  {d['cur_date']}", bg=C["raised"], fg=C["faint"], font=(self.font, 9), anchor="w").pack(anchor="w")
        tk.Label(info, text=f"Disponível:  {d['av_ver']}", bg=C["raised"], fg=C["ok"], font=("Consolas", 8, "bold"), anchor="w").pack(anchor="w", pady=(4, 0))
        tk.Label(info, text=f"Publicado em:  {d['av_date']}", bg=C["raised"], fg=C["ok"], font=(self.font, 9), anchor="w").pack(anchor="w")
        brow = tk.Frame(inner, bg=C["raised"]); brow.pack(fill="x", pady=(10, 0))
        self.btn(brow, "Detalhes", "details", lambda d=d: self.show_driver_details(d)).pack(side="left")
        self.btn(brow, "Atualizar", "apply", lambda d=d: self.install_driver(d)).pack(side="right")

    def show_driver_details(self, d):
        icon, ibg, ifg = driver_kind(d)
        w, body, footer = self._detail_shell(d["name"])
        title = tk.Frame(body, bg=C["detail"]); title.pack(anchor="w", padx=30, pady=(24, 8))
        chip = tk.Canvas(title, width=40, height=40, bg=C["detail"], highlightthickness=0)
        chip.create_polygon(_round_pts(0, 0, 40, 40, 12), smooth=True, fill=ibg, outline=""); draw_line_icon(chip, icon, 20, 20, ifg); put_tile3d(chip, icon, 40)
        chip.pack(side="left", padx=(0, 12))
        tk.Label(title, text=d["name"], bg=C["detail"], fg=C["text"], font=(self.font, 16, "bold")).pack(side="left")
        self._sec(body, "Dispositivo")
        self._mono(body, ["Classe:        " + d["cls"], "Fabricante:    " + d["manuf"], "Versão atual:  " + d["cur_ver"], "Data do driver instalado:  " + d["cur_date"]])
        self._sec(body, "Atualização disponível")
        self._mono(body, ["Versão disponível:  " + (d["av_ver"] or "—"), "Data de publicação:  " + (d["av_date"] or "—"), "Pacote no Windows Update:", "    " + (d["title"] or "—")])
        self._paragraph(body, "A instalação é feita pelo próprio Windows Update (origem oficial Microsoft/fabricante). Pode ser pedido reiniciar depois.")
        tk.Frame(body, bg=C["detail"], height=20).pack()
        self.btn(footer, "Atualizar agora", "apply", lambda: (w.destroy(), self.install_driver(d)), big=True, pulse=True).pack(side="right", padx=(0, 12), pady=12)
        self.btn(footer, "Fechar", "ghost", w.destroy, big=True).pack(side="right", padx=12, pady=12)
        self.fade_children(body, 40)

    def install_driver(self, d):
        if self.busy: return
        if not is_admin() and not SIM: self.elevate(); return
        if not d.get("title"): messagebox.showinfo(APP, "Nenhuma atualização disponível para este driver.", parent=self.root); return
        if not messagebox.askyesno(APP, f"Instalar pelo Windows Update?\n\n{d['title']}\n\nDriver instalado não é desfeito pela Restauração do PC Turbo. "
                                   "Se der problema, use \"Reverter driver\" no Gerenciador de Dispositivos.", parent=self.root): return
        self.busy = True; self.work_popup("Instalando driver")
        if not self.console_visible: self.toggle_console()
        self.set_status(f"Instalando driver: {d['name']}…", 40)
        def work():
            try:
                st, reboot, msg = install_driver_update(d["title"], self.console)
                self.set_status("Pronto.", 0)
                if st == "ok": self.toast(f"Driver {d['name']} atualizado." + (" Reinicie o PC para terminar." if reboot else ""), "ok")
                else: self.ui(lambda: messagebox.showwarning(APP, f"Não foi possível instalar o driver agora.\n\n{msg}", parent=self.root))
                self.ui(self.scan_drivers)
            except Exception as ex:
                self.console(f"falha ao instalar driver: {ex}"); self.toast("Falha durante a instalação do driver.", "warn")
            finally:
                self.busy = False; self.set_status("Pronto.", 0)
        threading.Thread(target=work, daemon=True).start()

    def update_all_drivers(self):
        if self.busy: return
        pend=[]; seen_titles=set()
        for d in self.drivers:
            t=d.get("title")
            # Vários dispositivos podem casar com o mesmo pacote do Windows Update: instala uma vez só.
            if d.get("av_ver") and t and t not in seen_titles: seen_titles.add(t); pend.append(d)
        if not pend: messagebox.showinfo(APP,"Nenhuma atualização pendente.",parent=self.root); return
        if not messagebox.askyesno(APP,f"Instalar {len(pend)} atualizações de driver via Windows Update?\n"+"\n".join("• "+d["name"] for d in pend),parent=self.root): return
        if not is_admin() and not SIM: self.elevate(); return
        self.busy=True; self.work_popup("Instalando drivers")
        if not self.console_visible: self.toggle_console()
        def work():
            okc=failc=0; need_reboot=False
            try:
                for idx,d in enumerate(pend,1):
                    self.set_status(f"Instalando {idx}/{len(pend)}: {d['name']}…",20+70*(idx-1)/max(1,len(pend)))
                    st, reboot, msg = install_driver_update(d.get("title") or "", self.console)
                    if st == "ok": okc += 1; need_reboot = need_reboot or reboot
                    else: failc += 1
                self.set_status("Pronto.",0)
                self.toast(f"{okc} de {len(pend)} drivers instalados."+(f" {failc} falharam (veja o Registro)." if failc else "")+(" Reinicie o PC para terminar." if need_reboot else ""),"ok" if failc==0 and okc else "warn")
                self.ui(self.scan_drivers)
            except Exception as ex:
                self.console(f"falha na atualização em lote: {ex}"); self.toast("A atualização de drivers foi interrompida por um erro.","warn")
            finally:
                self.busy=False; self.set_status("Pronto.",0)
        threading.Thread(target=work,daemon=True).start()

    def page_restauracao(self):
        self.header('Restauração','Ponto de restauração do Windows e histórico transacional do PC Turbo.')
        self.section_grid([(self._build_self_section, False), (self._build_repair_section, False), (self._build_restore_point_section, False)])
        box=self.surface(pad=20,pady=(7,8),hover=C['warn']); head=tk.Frame(box,bg=C['surface']); head.pack(fill='x')
        actions=JOURNAL.get_actions(); tk.Label(head,text=f'Histórico · {len(actions)} execuções',bg=C['surface'],fg=C['text'],font=(self.font,13,'bold')).pack(side='left')
        self.btn(head,'Desfazer tudo','danger_strong',self.undo_all,big=True).pack(side='right')
        if not actions:
            tk.Label(box,text='Nada foi alterado ainda.',bg=C['surface'],fg=C['dim'],font=(self.font,10)).pack(anchor='w',pady=(10,0))
        else:
            for action in actions[:12]:
                row=tk.Frame(box,bg=C['raised']); row.pack(fill='x',pady=4)
                status=action.get('status','active'); status_text={'running':'Em execução','completed':'Concluída','restored':'Restaurada','partially_restored':'Parcial','interrupted':'Interrompida','failed':'Falhou'}.get(status,status)
                status_color=C['ok'] if status in ('completed','restored') else (C['warn'] if status in ('running','partially_restored') else C['risk'])
                info=tk.Frame(row,bg=C['raised']); info.pack(side='left',fill='x',expand=True,padx=12,pady=10)
                when=(action.get('at') or '')[:19].replace('T',' ')
                tk.Label(info,text=action.get('label','Execução'),bg=C['raised'],fg=C['text'],font=(self.font,10,'bold')).pack(anchor='w')
                tk.Label(info,text=f"{when} · {action.get('entries',0)} alterações registradas",bg=C['raised'],fg=C['faint'],font=(self.font, 9)).pack(anchor='w',pady=(2,0))
                tk.Label(row,text=status_text,bg=C['raised'],fg=status_color,font=(self.font, 9,'bold')).pack(side='left',padx=8)
                if status!='restored' and action.get('entries',0): self.btn(row,'Restaurar','go',lambda aid=action.get('id'):self.undo_action(aid)).pack(side='right',padx=10)
        old=tk.Label(box,text='O histórico da versão 3.x é importado automaticamente como uma única execução.',bg=C['surface'],fg=C['faint'],font=(self.font, 9),justify='left')
        old.pack(anchor='w',pady=(10,0)); self.fluid_wrap(old,box,margin=6)
        tk.Frame(self.page.body,bg=C['bg'],height=30).pack()

    def _build_repair_section(self, parent):
        box, actions = self._section(parent, "ferramentas", "#123528", C["ok"], "Reparar o Windows",
                                     "Procura arquivos do sistema corrompidos e troca por cópias boas. Use quando o Windows trava, fecha programas sozinho ou mostra erros estranhos.")
        self.btn(actions, "Reparar", "apply", self.run_windows_repair, big=True).pack(side="left")
        last = SETTINGS.get("last_repair") if isinstance(SETTINGS.get("last_repair"), dict) else None
        if not last: self._note(box, "Leva de 15 a 60 minutos. Usa o DISM e o SFC, as ferramentas do próprio Windows."); return
        try: when = datetime.fromisoformat(str(last.get("at"))).strftime("%d/%m/%Y às %H:%M")
        except ValueError: when = ""
        color = {"ok": C["ok"], "warn": C["warn"], "err": C["risk"]}.get(last.get("kind"), C["dim"])
        self._note(box, f"Último reparo{(' em ' + when) if when else ''}: {last.get('title', '')}", color, bold=True)

    def _build_restore_point_section(self, parent):
        _box, actions = self._section(parent, "restauracao", "#1B3350", C["blue"], "Ponto de restauração do Windows",
                                      "Use isso antes de mudanças importantes. O ponto é criado pelo próprio Windows.")
        self.btn(actions, "Criar agora", "go", self.run_restore_point, big=True).pack(side="left")

    def undo_action(self,action_id):
        if self.busy: return
        if not messagebox.askyesno(APP,'Restaurar esta execução e desfazer apenas as alterações registradas nela?',parent=self.root): return
        if not is_admin() and not SIM: self.elevate(); return
        self.busy=True
        if not self.console_visible: self.toggle_console()
        def work():
            try:
                ok,msg=JOURNAL.undo_action(action_id,self.console); self._refresh_state(); self.toast(msg,'ok' if ok else 'warn'); self.ui(lambda:self.show('restauracao'))
            except Exception as ex:
                self.console(f'falha ao restaurar execução: {ex}'); self.toast('Falha ao restaurar a execução.','warn')
            finally:
                self.busy=False
        threading.Thread(target=work,daemon=True).start()

    def _detail_shell(self, title):
        w = tk.Toplevel(self.root)
        w.title(title); w.configure(bg=C["detail"]); w.transient(self.root)
        width, height = 760, 640
        x = self.root.winfo_rootx() + (self.root.winfo_width() - width) // 2
        y = self.root.winfo_rooty() + max(10, (self.root.winfo_height() - height) // 2)
        self._fit_dialog(w, width, height)
        w.minsize(620, 480); w.grab_set()
        scroll = Scrollable(w, C["detail"]); scroll.pack(fill="both", expand=True)
        footer = tk.Frame(w, bg=C["sidebar"], height=66)
        self._dock_footer(footer); footer.pack_propagate(False)
        return w, scroll.body, footer

    def _sec(self, parent, title, accent=None):
        tk.Label(parent, text=title, bg=C["detail"], fg=accent or C["ember"], font=(self.font, 11, "bold")).pack(anchor="w", padx=30, pady=(18, 6))

    def _bullets(self, parent, items, mark="—", color=None):
        box=Card(parent,bg=C["detail"],border=C["border"],hover_border=None,pad=12,outer_bg=C["detail"])
        box.pack(fill="x",padx=30,pady=(2,5))
        for item in items:
            line=tk.Frame(box.content,bg=C["detail"]); line.pack(anchor="w",fill="x",pady=2)
            tk.Label(line,text=mark,bg=C["detail"],fg=color or C["faint"],font=(self.font,10,"bold")).pack(side="left",anchor="n")
            tk.Label(line,text=item,bg=C["detail"],fg=C["text"],font=(self.font,10),wraplength=640,justify="left").pack(side="left",padx=8)

    def _paragraph(self,parent,text,color=None):
        box=Card(parent,bg=C["detail"],border=C["border"],hover_border=None,pad=13,outer_bg=C["detail"])
        box.pack(fill="x",padx=30,pady=(2,5))
        tk.Label(box.content,text=text,bg=C["detail"],fg=color or C["dim"],font=(self.font,10),wraplength=680,justify="left").pack(anchor="w")

    def _mono(self,parent,lines):
        box=Card(parent,bg="#252E38",border=C["border"],hover_border=None,pad=0,outer_bg=C["detail"])
        box.pack(fill="x",padx=30,pady=(4,5))
        text="\n".join(lines)
        widget=tk.Text(box.content,bg="#252E38",fg=C["text"],bd=0,highlightthickness=0,font=("Consolas",9),height=min(20,max(2,text.count("\n")+1)),wrap="none",padx=14,pady=12)
        widget.insert("1.0",text); widget.configure(state="disabled"); widget.pack(fill="both",expand=True)

    def show_details(self, task):
        w, body, footer = self._detail_shell(task.title)
        tk.Label(body, text=f"{task.icon}  {task.title}", bg=C["detail"], fg=C["text"], font=(self.font, 16, "bold")).pack(anchor="w", padx=30, pady=(24, 4))
        tk.Label(body, text=task.gain_label(), bg=C["detail"], fg=C["ok"], font=(self.font, 10, "bold")).pack(anchor="w", padx=30)
        self._paragraph(body, task.summary)
        if task.why:
            self._sec(body, "Por que isso melhora"); self._paragraph(body, task.why)
        self._sec(body, "O que será feito"); self._bullets(body, task.details)
        if task.ops:
            self._sec(body, "Chaves de registro alteradas", C["blue"])
            self._mono(body, [f"{p}\\{n} = {fmt_value(k, v)}" for p, n, k, v in task.ops])
        if task.wont:
            self._sec(body, "O que este ajuste não faz", C["ok"]); self._bullets(body, task.wont, mark="✕", color=C["ok"])
        tk.Frame(body, bg=C["detail"], height=20).pack()
        self.btn(footer, "Aplicar agora", "apply", lambda: (w.destroy(), self.run_tasks([task])), big=True, pulse=True).pack(side="right", padx=(0, 12), pady=12)
        self.btn(footer, "Fechar", "ghost", w.destroy, big=True).pack(side="right", padx=12, pady=12)
        self.fade_children(body, 40)

    def elevate(self):
        if relaunch_as_admin(): self.root.destroy()
        else: messagebox.showwarning(APP, "O Windows recusou a elevação.", parent=self.root)

    def run_tasks(self,tasks,restore_first=False,label=None,quiet=False,restore_required=True,prechecked=False):
        if self.busy: messagebox.showinfo(APP,'Aguarde a tarefa atual terminar.',parent=self.root); return
        if SIM: messagebox.showinfo(APP,'Modo de simulação: nada será alterado.',parent=self.root); return
        usable=[]
        for t in tasks:
            try:
                if not prechecked and t.check and t.check() is True: continue
            except Exception: pass
            usable.append(t)
        if not usable:
            for t in tasks: t.state = True
            self._rerender(getattr(self, "current_page", "painel"))   # a tela estava atrasada: mostra "Aplicado" e "Reverter" já
            messagebox.showinfo(APP,'Todos os ajustes selecionados já estão aplicados.',parent=self.root); return
        blocked=[t for t in usable if t.admin and not is_admin()]
        if blocked:
            names='\n'.join('• '+t.title for t in blocked)
            if messagebox.askyesno(APP,f'Estes ajustes precisam de administrador:\n{names}\nReabrir elevado?',parent=self.root): self.elevate()
            return
        risky=[t for t in usable if t.level=='Risco']; irreversible=[t for t in usable if not t.reversible]
        warning=[]
        if risky: warning.append('Ajustes de risco:\n'+'\n'.join('• '+t.title for t in risky))
        if irreversible: warning.append('Ajustes sem rollback direto:\n'+'\n'.join('• '+t.title for t in irreversible))
        if warning and not quiet and not messagebox.askyesno(APP,'\n\n'.join(warning)+'\n\nContinuar?',parent=self.root): return
        if restore_first and not is_admin():
            if messagebox.askyesno(APP,'Criar ponto de restauração exige administrador. Reabrir elevado?',parent=self.root): self.elevate()
            return
        self.busy=True; self.work_popup('Aplicando alterações')
        title=label or (usable[0].title if len(usable)==1 else f'{len(usable)} ajustes')
        action_id=JOURNAL.begin_action(title)
        threading.Thread(target=self._worker,args=(usable,restore_first,label,action_id,restore_required),daemon=True).start()

    def _worker(self,tasks,restore_first,label,action_id,restore_required=True):
        title=label or (tasks[0].title if len(tasks)==1 else f'{len(tasks)} ajustes'); before={}; after={}; results=[]
        try:
            self.console(f'── iniciando: {title}'); before=collect_system_metrics()
            if restore_first:
                self.set_status('Criando ponto de restauração… pode levar alguns minutos',10)
                ok,msg=create_restore_point(self.console); self.console(('ok          ' if ok else 'atenção     ')+msg)
                if not ok and not restore_required:
                    # O Windows recusa um 2º ponto em 24 h e não cria nenhum com a Proteção do Sistema desligada: o usuário decide.
                    if not self.ask_main_yes_no('O Windows não criou o ponto de restauração.\n\n'+msg+'\n\nOs ajustes continuam podendo ser desfeitos em Restauração, '
                                                'mas arquivos temporários apagados não voltam.\n\nContinuar sem ponto de restauração?'):
                        JOURNAL.end_action(action_id,'cancelled','Cancelado: sem ponto de restauração.'); self.toast('Nada foi alterado.','info'); return
                    self.console('atenção     seguindo sem ponto de restauração, por escolha do usuário.')
                elif not ok:
                    JOURNAL.end_action(action_id,'failed','Ponto de restauração não criado; nenhuma alteração aplicada.'); self.toast('A operação foi cancelada porque o ponto de restauração não pôde ser criado.','warn'); return
            for i,t in enumerate(tasks):
                self.set_status(f'Aplicando: {t.title}',20+65*i/max(1,len(tasks))); self.console(f'── {t.title}')
                n0=len(JOURNAL.entries)
                try: ok,msg=t.apply(self.console)
                except Exception as e: ok,msg=False,f'Erro: {e}'
                for e in JOURNAL.entries[n0:]: e['task']=t.id   # deixa "Reverter" desfazer só este ajuste depois
                if len(JOURNAL.entries)>n0: JOURNAL.save()
                verified=None
                if ok and t.check:
                    try:
                        verified=t.check()
                        if verified is False: ok=False; msg=f'Aplicação executada, mas a validação não confirmou o novo estado. {msg}'
                    except Exception as ex: self.console(f'validação não disponível para {t.id}: {ex}')
                self.console(('concluído   ' if ok else 'falhou      ')+t.title); results.append((t,ok,msg,verified))
            after=collect_system_metrics(); failures=[r for r in results if not r[1]]; status='completed' if not failures else ('partial' if len(failures)<len(results) else 'failed')
            body=results[0][2] if len(results)==1 else f'{len(results)-len(failures)} de {len(results)} ajustes concluídos.'
            if failures: body+='\nNão concluídos:\n'+'\n'.join('• '+t.title for t,_,_,_ in failures)
            if label==ONE_CLICK_LABEL: save_settings(last_one_click={'at':datetime.now().isoformat(timespec='seconds'),'ok':len(results)-len(failures),'total':len(results)})
            JOURNAL.end_action(action_id,status,body); JOURNAL.update_action(action_id,before=before,after=after); self.last_result={'title':title,'results':results,'before':before,'after':after,'action_id':action_id}
            self._refresh_state()
            # Re-renderiza a página atual: a otimização recém-aplicada sai de "Disponível"
            # imediatamente e passa a mostrar "✓ Aplicado", sem exigir novo diagnóstico.
            current_page = getattr(self, "current_page", "painel")
            self.ui(lambda page=current_page: self.show(page))
            self.ui(self._render_overview_data)
            self.ui(lambda:self.show_operation_result(title,results,before,after,action_id))
        except Exception as ex:
            self.console(f'erro inesperado na operação: {ex}'); JOURNAL.end_action(action_id,'failed',str(ex)); self.toast('A operação terminou com um erro inesperado. Consulte o Registro.','warn')
        finally:
            self.set_status('Pronto.',0); self.busy=False
            if label==ONE_CLICK_LABEL: self.ui(self._one_click_finish)

    def show_operation_result(self,title,results,before,after,action_id=None):
        w=tk.Toplevel(self.root); w.title('Resultado da operação'); w.configure(bg=C['bg']); w.transient(self.root)
        width,height=820,650; x=self.root.winfo_rootx()+max(0,(self.root.winfo_width()-width)//2); y=self.root.winfo_rooty()+max(0,(self.root.winfo_height()-height)//2)
        self._fit_dialog(w, width, height, 700, 540)
        try:
            w.attributes('-alpha', 0.0)
            def reveal(alpha=0.0):
                if not w.winfo_exists(): return
                alpha=min(1.0, alpha+0.08); w.attributes('-alpha', alpha)
                if alpha < 1.0: w.after(16, reveal, alpha)
            w.after(10, reveal)
        except tk.TclError:
            pass
        okc=sum(1 for _,ok,_,_ in results if ok)
        success=okc==len(results)
        # Cabeçalho fixo e elevado: melhora a leitura e dá à janela uma hierarquia
        # visual de aplicativo profissional, sem parecer uma sequência de cards soltos.
        header=tk.Frame(w,bg=C['raised'],highlightbackground=C['border'],highlightthickness=1)
        header.pack(fill='x',side='top')
        accent=tk.Frame(header,bg=(C['ok'] if success else C['warn']),width=5); accent.pack(side='left',fill='y')
        head_body=tk.Frame(header,bg=C['raised']); head_body.pack(fill='x',padx=22,pady=16)
        tk.Label(head_body,text=('OPERAÇÃO CONCLUÍDA' if success else 'OPERAÇÃO COM APONTAMENTOS'),bg=C['raised'],fg=(C['ok'] if success else C['warn']),font=(self.font,10,'bold')).pack(anchor='w')
        tk.Label(head_body,text=title,bg=C['raised'],fg=C['text'],font=(self.font,16,'bold')).pack(anchor='w',pady=(5,0))
        tk.Label(head_body,text=f'{okc} de {len(results)} ajustes confirmados',bg=C['raised'],fg=C['dim'],font=(self.font,9)).pack(anchor='w',pady=(4,0))
        if title==ONE_CLICK_LABEL and getattr(self,'_score_before',None) is not None:
            tk.Label(head_body,text=f'Nota de otimização:  {self._score_before}  →  {self._current_score()}  de 100',bg=C['raised'],fg=C['ok'],font=(self.font,14,'bold')).pack(anchor='w',pady=(8,0))
        body=Scrollable(w,C['bg']); body.pack(fill='both',expand=True); area=body.body
        metrics_card=Card(area,bg=C['raised'],border=C['border'],hover_border=C['blue'],pad=18,outer_bg=C['bg'])
        metrics_card.pack(fill='x',padx=24,pady=(22,8))
        metrics_area=metrics_card.content
        tk.Label(metrics_area,text='RESUMO DA MELHORIA',bg=C['raised'],fg=C['blue'],font=(self.font,10,'bold')).pack(anchor='w',pady=(0,8))
        def val(m,key,suffix=''):
            v=(m or {}).get(key); return '—' if v is None else f'{v}{suffix}'
        metrics=tk.Frame(metrics_area,bg=C['raised']); metrics.pack(fill='x')
        metric_values=[('CPU',val(before,'cpu','%'),val(after,'cpu','%')),('RAM',val(before,'ram','%'),val(after,'ram','%')),('PROCESSOS',val(before,'processes'),val(after,'processes')),('ESPAÇO LIVRE',val(before,'free_gb',' GB'),val(after,'free_gb',' GB'))]
        for index,(label,before_value,after_value) in enumerate(metric_values):
            item=tk.Frame(metrics,bg=C['raised']); item.grid(row=0,column=index,sticky='ew',padx=(0 if index==0 else 12,0))
            metrics.columnconfigure(index,weight=1)
            tk.Label(item,text=label,bg=C['raised'],fg=C['faint'],font=(self.font, 9,'bold')).pack(anchor='w')
            tk.Label(item,text=f'{before_value}  →  {after_value}',bg=C['raised'],fg=C['text'],font=('Consolas',9,'bold')).pack(anchor='w',pady=(4,0))
            if index < 3:
                tk.Label(item,text='comparação instantânea',bg=C['raised'],fg=C['faint'],font=(self.font,7)).pack(anchor='w',pady=(3,0))
            else:
                tk.Label(item,text='quanto mais, melhor',bg=C['raised'],fg=C['ok'],font=(self.font,7)).pack(anchor='w',pady=(3,0))
        tk.Label(area,text='MELHORIAS REALIZADAS',bg=C['bg'],fg=C['ember'],font=(self.font,10,'bold')).pack(anchor='w',padx=28,pady=(18,7))
        for t,ok,msg,verified in results:
            color=C['ok'] if ok else C['warn']
            result_card=Card(area,bg=C['surface'],border=color,hover_border=(C['ok_hi'] if ok else C['warn']),pad=18,outer_bg=C['bg'])
            result_card.pack(fill='x',padx=24,pady=5)
            result_area=result_card.content
            top=tk.Frame(result_area,bg=C['surface']); top.pack(fill='x')
            icon=tk.Canvas(top,width=34,height=34,bg=C['surface'],highlightthickness=0); icon.pack(side='left',padx=(0,12))
            icon.create_oval(2,2,32,32,fill=color,outline='')
            icon.create_text(17,17,text='✓' if ok else '!',fill='#FFFFFF',font=(self.font,13,'bold'))
            title_area=tk.Frame(top,bg=C['surface']); title_area.pack(side='left',fill='x',expand=True)
            tk.Label(title_area,text=t.title,bg=C['surface'],fg=C['text'],font=(self.font,12,'bold'),anchor='w').pack(anchor='w')
            tk.Label(title_area,text=('MELHORIA APLICADA' if ok else 'VERIFICAÇÃO PENDENTE'),bg=C['surface'],fg=color,font=(self.font, 9,'bold')).pack(anchor='w',pady=(3,0))
            StatusBadge(top,('✓ Aplicado' if ok else 'Atenção'),bg=C['surface'],fill=('#164B35' if ok else '#4A3B16'),fg=(C['ok_hi'] if ok else C['warn']),outline=(C['ok'] if ok else C['warn']),height=24).pack(side='right',anchor='n')
            if msg:
                tk.Label(result_area,text=msg,bg=C['surface'],fg=(C['dim'] if ok else C['warn']),font=(self.font,9),wraplength=700,justify='left').pack(anchor='w',pady=(12,0))
        note=Card(area,bg=C['surface'],border=C['border'],hover_border=C['blue'],pad=14,outer_bg=C['bg'])
        note.pack(fill='x',padx=24,pady=(13,22))
        note_area=note.content
        tk.Label(note_area,text='LEITURA DO RESULTADO',bg=C['surface'],fg=C['text'],font=(self.font,9,'bold')).pack(anchor='w')
        tk.Label(note_area,text='CPU e RAM são leituras instantâneas e variam conforme os programas em execução. Use este painel como comparação, não como benchmark.',bg=C['surface'],fg=C['dim'],font=(self.font,9),wraplength=720,justify='left').pack(anchor='w',pady=(5,0))
        skipped=getattr(self,'_one_click_skipped',None) if title==ONE_CLICK_LABEL else None
        if skipped:
            sk=Card(area,bg=C['surface'],border=C['border'],hover_border=C['blue'],pad=14,outer_bg=C['bg'])
            sk.pack(fill='x',padx=24,pady=(13,0))
            tk.Label(sk.content,text='DEIXEI DE FORA, DE PROPÓSITO',bg=C['surface'],fg=C['text'],font=(self.font,9,'bold')).pack(anchor='w')
            for t_,why_ in skipped:
                tk.Label(sk.content,text=f'• {t_.title}: {why_}',bg=C['surface'],fg=C['dim'],font=(self.font,9),wraplength=720,justify='left').pack(anchor='w',pady=(4,0))
        footer=tk.Frame(w,bg=C['raised'],highlightbackground=C['border'],highlightthickness=1,height=70); self._dock_footer(footer); footer.pack_propagate(False)
        if action_id: self.btn(footer,'Ver histórico','info',lambda:(w.destroy(),self.show('restauracao')),big=True).pack(side='right',padx=12,pady=12)
        self.btn(footer,'Fechar','apply',w.destroy,big=True).pack(side='right',padx=6,pady=12)
        if action_id and okc: self.btn(footer,'Desfazer tudo' if title==ONE_CLICK_LABEL or okc>1 else 'Desfazer','danger_strong',lambda aid=action_id:(w.destroy(),self.undo_action(aid)),big=True).pack(side='left',padx=12,pady=12)

    def ask_main_yes_no(self, text):
        """Pergunta sim/não na thread da interface e espera a resposta (para usar dentro de threads de trabalho)."""
        done = threading.Event(); box = {"ok": False}
        def ask():
            try: box["ok"] = messagebox.askyesno(APP, text, parent=self.root)
            finally: done.set()
        self.ui(ask); done.wait()
        return box["ok"]

    def run_restore_point(self):
        if self.busy: return
        if not is_admin() and not SIM: self.elevate(); return
        self.busy = True
        def work():
            try:
                ok,msg=create_restore_point(self.console); self.toast(msg,"ok" if ok else "warn")
            except Exception as ex:
                self.console(f"falha no ponto de restauração: {ex}"); self.toast("Falha ao criar o ponto de restauração.","warn")
            finally:
                self.busy=False
        threading.Thread(target=work,daemon=True).start()

    def undo_all(self):
        if self.busy: return
        if not messagebox.askyesno(APP, 'Restaurar todas as execuções reversíveis do PC Turbo?', parent=self.root): return
        if not is_admin() and not SIM:
            self.elevate(); return
        self.busy = True
        if not self.console_visible: self.toggle_console()
        def work():
            try:
                ok,msg=JOURNAL.undo_all(self.console); self._refresh_state(); self.toast(msg,'ok' if ok else 'warn'); self.ui(lambda:self.show('restauracao'))
            except Exception as ex:
                self.console(f'falha ao restaurar histórico: {ex}'); self.toast('Falha ao restaurar o histórico.','warn')
            finally:
                self.busy=False
        threading.Thread(target=work,daemon=True).start()


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
