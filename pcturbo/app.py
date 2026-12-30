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
    # A cor do botão diz o que ele faz: verde melhora, azul só olha, amarelo pede para pensar antes, vermelho não tem volta ou resolve um problema.
    # Desfazer é neutro: voltar atrás é seguro. O 4º valor é a cor da borda.
    BTN_STYLES = {
        "go": ("#15803D", "#FFFFFF", "#1B9A4B", C["ok"]),
        "apply": ("#15803D", "#FFFFFF", "#1B9A4B", C["ok"]),
        "info": ("#173A5E", "#FFFFFF", C["blue"], C["blue"]),
        "details": ("#173A5E", "#FFFFFF", C["blue"], C["blue"]),
        "caution": ("#3D2F10", "#FFD98A", "#5C4614", C["warn"]),
        "danger": ("#B42332", "#FFFFFF", "#CF3344", C["risk"]),
        "danger_ghost": ("#4A1A22", "#FFB4AE", C["risk"], C["risk"]),   # Remover, Fechar programa: vermelho escuro com borda
        "drivers": ("#0F4A48", "#FFFFFF", "#157570", "#2DD4BF"),   # leva para Drivers: a cor do ícone dessa tela no menu
        # Terceira ação da mesma linha (ex.: "Gerenciador de Dispositivos" ao lado de "Verificar de novo"): neutra com borda
        # clara. btn() troca sozinho o 2º secundário de uma linha para este, para dois botões iguais não ficarem lado a lado.
        "tertiary": ("#2E2E46", "#FFFFFF", "#6B6B8A", "#6B6B8A"),
        # Cancelar, Fechar, Desfazer: neutro, mas com borda clara para não sumir no fundo.
        "ghost": (C["raised"], C["text"], C["border"], C["faint"]),
    }
    # fundo e borda da faixa e cor da coluna de cada significado
    SAFETY = {"g": ("#12291F", "#1F6B47", C["ok"]), "b": ("#14243A", "#2A5580", C["blue"]), "y": ("#2C2410", "#7A5E1E", C["warn"]), "r": ("#321619", "#8A3036", C["risk"])}
    SAFETY_BTN = {"g": "go", "y": "caution", "r": "danger"}

    def __init__(self, root):
        self.root = root
        self.font = pick_font()
        # Bahnschrift (DIN, vem no Windows 10/11): cara de painel de carro para números e títulos.
        self.display_font = "Bahnschrift" if "Bahnschrift" in set(tkfont.families()) else self.font
        self.tasks = [t for t in build_tasks() if t.id not in set(CUSTOM.get("hidden_tasks", []))]
        self.by_id = {t.id: t for t in self.tasks}
        self.busy = False
        self.info = {}
        self.has_cs2 = None
        self.drivers = []
        self.metrics = {}
        self.startup_count = 0
        self.last_result = None
        self.last_integrity = None
        self.toasts = ToastManager(root)
        self._probe_running = False
        self._scan_user_requested = False
        self._verify_after_probe = False
        self.diagnosis_ready = False
        self._prog = 0.0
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
        # Abre no Início, com o menu lateral visível.
        self.current_page = "inicio"
        self.show("inicio")
        self.root.after(40, self._ensure_maximized)
        self.root.after(2500, self._startup_self_checks)
        # A análise roda sozinha ao abrir (só lê). O andamento aparece na barra de baixo, sem abrir o painel de etapas.
        self.root.after(400, self._start_probe)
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
        if cpu is not None: self._usage_history["cpu"].append(float(cpu))
        if ram is not None: self._usage_history["ram"].append(float(ram))
        labels = getattr(self, "_overview_live_labels", {})
        if cpu is not None and labels.get("cpu") and labels["cpu"].winfo_exists(): labels["cpu"].configure(text=f"{cpu:.0f}%")
        if ram is not None and labels.get("ram") and labels["ram"].winfo_exists(): labels["ram"].configure(text=f"{ram:.0f}%")
        for values in self._usage_history.values(): del values[:-60]
        self._draw_usage_graphs()

    def _build_painel_tiles(self, parent):
        """Topo do Painel: nota, processador, memória e disco, cada número uma vez só."""
        D, bg = self.display_font, C["surface"]
        board = tk.Frame(parent, bg=C["bg"]); board.pack(fill="x")
        cards = [Card(board, bg=bg, pad=18, outer_bg=C["bg"]) for _ in range(4)]
        self._score_tile = tk.Frame(cards[0].content, bg=bg); self._score_tile.pack(fill="both", expand=True)
        self._usage_graphs = {}
        for card, key, icon, title in zip(cards[1:], ("cpu", "ram", "disk"), ("cpu", "ram", "disco"), ("Processador", "Memória", "Disco do Windows")):
            box = card.content; head = tk.Frame(box, bg=bg); head.pack(fill="x")
            self.icon_chip(head, icon, C["raised"], C["blue"]).pack(side="left", padx=(0, 10))
            tk.Label(head, text=title, bg=bg, fg=C["text"], font=(self.font, 11, "bold")).pack(side="left")
            value = tk.Label(box, text="—", bg=bg, fg=C["text"], font=(D, 26, "bold")); value.pack(anchor="w", pady=(8, 0))
            sub = tk.Label(box, text="", bg=bg, fg=C["dim"], font=(self.font, 10), justify="left"); sub.pack(anchor="w"); self.fluid_wrap(sub, box, margin=4, minimum=100)
            canvas = tk.Canvas(box, width=120, height=48, bg=bg, highlightthickness=0, bd=0); canvas.pack(side="bottom", fill="x", pady=(10, 0))
            self._usage_graphs[key] = {"canvas": canvas, "value": value, "sub": sub}
            canvas.bind("<Configure>", lambda _e: (self._draw_usage_graphs(), self._draw_disk_tile()))
        shape = [None]
        def arrange(ev):
            cols = 4 if ev.width >= 1240 * TEXT_SCALE else 2
            if cols == shape[0]: return
            shape[0] = cols
            for c in range(4): board.grid_columnconfigure(c, weight=1 if c < cols else 0, uniform="painel" if c < cols else "")
            for i, card in enumerate(cards): card.grid(row=i // cols, column=i % cols, sticky="nsew", padx=6, pady=6)
        board.bind("<Configure>", arrange)
        self._painel_score = None; self._render_score_tile(); self._draw_usage_graphs(); self._draw_disk_tile()

    def _safe_pending(self):
        """(ajustes seguros que faltam, total). Só conta o que deu para verificar neste PC."""
        safe = [t for t in self.tasks if t.level == "Seguro" and t.check is not None and t.state is not None and (self.has_cs2 or t.id not in CS2_ONLY_TASKS)]
        return [t for t in safe if not t.state], len(safe)

    def _render_score_tile(self):
        host = getattr(self, "_score_tile", None)
        if not host or not host.winfo_exists(): return
        for w in host.winfo_children(): w.destroy()
        bg = C["surface"]; score = self._current_score() if self._home_checked else None; todo, total = self._safe_pending()
        self._score_ring(host, score, size=122, animate=score != self._painel_score).pack(side="left", padx=(0, 18)); self._painel_score = score
        side = tk.Frame(host, bg=bg); side.pack(side="left", fill="x", expand=True)
        if score is None: text = "Verificando seu PC…"
        elif not todo: text = "Ajustes seguros em dia"
        else: text = f"Falta{'m' if len(todo) > 1 else ''} {len(todo)} ajuste{'s' if len(todo) > 1 else ''} seguro{'s' if len(todo) > 1 else ''} de {total}"
        lbl = tk.Label(side, text=text, bg=bg, fg=C["text"], font=(self.font, 13, "bold"), justify="left"); lbl.pack(anchor="w"); self.fluid_wrap(lbl, side, margin=4, minimum=90)
        if score is None or not todo: return
        one = len(todo) == 1
        self.btn(side, "Ver ajuste" if one else "Ver ajustes", "info",
                 (lambda: self._search_go({"kind": "task", "key": todo[0].id})) if one else self.verify_recommendations).pack(anchor="w", pady=(12, 0))

    def _draw_disk_tile(self):
        g = getattr(self, "_usage_graphs", {}).get("disk")
        try:
            if not g or not g["canvas"].winfo_exists(): return
            try: u = shutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\" if IS_WIN else "/")
            except OSError: g["value"].configure(text="—"); return
            free, total = u.free / 1024**3, u.total / 1024**3; cv = g["canvas"]; w = cv.winfo_width(); cv.delete("all")
            color = C["ok"] if free >= 40 else C["warn"] if free >= 10 else C["risk"]   # os mesmos degraus da nota
            g["value"].configure(text=f"{free:.0f} GB", fg=color); g["sub"].configure(text=f"livres de {total:.0f} GB")
            cv.create_line(6, 40, w - 6, 40, width=9, capstyle="round", fill=_lerp_color(C["surface"], "#000000", 0.45))
            cv.create_line(6, 40, 6 + (w - 12) * (1 - free / max(total, 1)), 40, width=9, capstyle="round", fill=color)
        except tk.TclError: pass

    def _usage_text(self, key, v):
        """Cor e frase de cada leitura."""
        if key == "cpu": return (C["blue"], "Folgado agora") if v < 50 else (C["blue"], "Uso moderado") if v < 80 else (C["warn"], "Muito ocupado agora")
        m = memory_status() or {}; total = m.get("total_mb") or 0
        used = f"{(total - m['available_mb']) / 1024:.1f} de {total / 1024:.0f} GB em uso".replace(".", ",") if total else "em uso"
        return (C["ok"] if v < 70 else C["warn"] if v < 90 else C["risk"]), used

    def _draw_usage_graphs(self):
        for key in ("cpu", "ram"):
            graph = getattr(self, "_usage_graphs", {}).get(key); values = self._usage_history.get(key, [])
            try:
                if not graph or not graph["canvas"].winfo_exists() or not values: continue
                canvas = graph["canvas"]; w, h = canvas.winfo_width(), canvas.winfo_height(); canvas.delete("chart")
                col, text = self._usage_text(key, values[-1]); bg = C["surface"]
                graph["value"].configure(text=f"{values[-1]:.0f}%", fg=col); graph["sub"].configure(text=text)
                left, top, right, bottom = 2, 6, w - 8, h - 4
                step = (right - left) / max(1, len(values) - 1)
                P = smooth_points([(left + i * step, bottom - (bottom - top) * max(0, min(100, v)) / 100) for i, v in enumerate(values)])
                ymin = min(y for _, y in P); bands = 8
                for j in range(bands):   # área em degradê: faixas horizontais recortadas pela curva (o Tk não tem transparência)
                    y0 = ymin + (bottom - ymin) * j / bands; y1 = ymin + (bottom - ymin) * (j + 1) / bands
                    if y1 - y0 < 0.5: continue
                    pts = [v for x, y in P for v in (x, min(max(y, y0), y1))] + [P[-1][0], y1, P[0][0], y1]
                    canvas.create_polygon(*pts, fill=_lerp_color(bg, col, 0.42 * (1 - j / bands) + 0.02), outline="", tags="chart")
                if len(P) >= 2: canvas.create_line(*[v for p in P for v in p], fill=col, width=2.5, capstyle="round", joinstyle="round", tags="chart")
                ex, ey = P[-1]; canvas.create_oval(ex - 4, ey - 4, ex + 4, ey + 4, fill="#FFFFFF", outline="", tags="chart")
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

    def _render_defender_pill(self):
        """Etiqueta do Defender ao lado da saudação, se ele já foi lido."""
        host = getattr(self, "defender_host", None); d = getattr(self, "defender_result", None)
        if not host or not host.winfo_exists(): return
        for w in host.winfo_children(): w.destroy()
        if not d: return
        kind, label, _ = defender_verdict(d)
        text, fg, fill, mark = ("Defender em dia", C["blue"], "#173A5E", "check") if kind == "ok" else (label[:32], C["risk"], "#4A1A22", "dot")
        pill_tag(host, text, fg, C["bg"], fill=fill, font=(self.font, 9, "bold"), mark=mark).pack()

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
        # Janela baixa: os itens do menu encolhem para todos caberem, e o rodapé também; antes os últimos sumiam.
        full_h = round(42 * TEXT_SCALE)
        def fit_nav(_e=None):
            try:
                items = list(self.nav.values())
                avail = side.winfo_height() - items[0].winfo_y() - foot.winfo_reqheight() - 40
                border = items[0].winfo_reqheight() - int(items[0].cget("height"))   # a borda de foco conta na altura de cada item
                per = max(24, min(full_h, avail // len(items) - border))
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
        registro_btn.pack(side="right", padx=14)
        bar.configure(height=max(42, registro_btn.winfo_reqheight() + 6))   # texto grande do Windows: a barra cresce com o botão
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
        old = getattr(self, "_result_card", None)   # o resultado da vez anterior ficaria aparecendo atrás
        if old is not None and old.winfo_exists(): old.destroy()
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
        detail = tk.Label(txt, text="", bg=bg, fg=C["ok"], font=(self.font, 9, "bold"), justify="left"); detail.pack(anchor="w", pady=(2, 0))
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
        if user_requested: self._set_analysis_running(True)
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
                ok,rows=_ps_json_list(HARDWARE_PS,timeout=60); info=hardware_info(rows[0] if ok and rows else {}); _,info["power"]=active_scheme()
            self.info=info
            self.ui(self._render_overview_data)   # os modelos aparecem já, sem esperar o resto da análise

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
            self.ui(lambda: self.current_page != "painel" and self._rerender(self.current_page))   # cartões e contagens da tela aberta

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
            self.diagnosis_ready=True; self.ui(self._render_overview_data)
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

    def _recommendations(self):
        recs=[]
        for t in self._safe_pending()[0]: recs.append(('Otimização',t.title,t.summary,t))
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
        self._one_click_note_text("Trabalhando… pode deixar o programa aberto." if running else "", active=running)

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
        w = self._dialog("Revisar otimização", bg=C["bg"], border=C["ok"])
        width, height = 720, 700
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - width) // 2)
        y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - height) // 2)
        self._fit_dialog(w, width, height, 620, 500)
        body = tk.Frame(w, bg=C["bg"]); body.pack(fill="both", expand=True, padx=26, pady=22)
        tk.Label(body, text="Pronto para acelerar", bg=C["bg"], fg=C["text"], font=(self.font, 18, "bold")).pack(anchor="w")
        tk.Label(body, text="Os ajustes abaixo podem ser desfeitos depois em Restauração. A limpeza de temporários apaga arquivos de vez (não vão para a Lixeira). Desmarque o que não quiser.",
                 bg=C["bg"], fg=C["dim"], font=(self.font, 10), wraplength=600, justify="left").pack(anchor="w", pady=(6, 14))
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
            self._verify_after_probe=True; self.toast('A análise está terminando. A lista abre em seguida.','info')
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
        w=self._dialog('Verificar ajustes', bg=C['bg'], border=C['ok'])
        width,height=860,760
        x=self.root.winfo_rootx()+max(0,(self.root.winfo_width()-width)//2)
        y=self.root.winfo_rooty()+max(0,(self.root.winfo_height()-height)//2)
        self._fit_dialog(w, width, height, 720, 580)
        head=tk.Frame(w,bg=C['bg']); head.pack(fill='x',padx=26,pady=(22,10))
        tk.Label(head,text='Verificação concluída',bg=C['bg'],fg=C['text'],font=(self.font,18,'bold')).pack(anchor='w')
        applied=sum(1 for task in self.tasks if task.state is True)
        desc=(f'{applied} ajuste(s) já aplicado(s) foram reconhecidos. Marque o que deseja aplicar agora. '
              'As sugestões seguras vêm marcadas; as opções adicionais ficam desmarcadas. Nada muda até você clicar em Continuar.')
        tk.Label(head,text=desc,bg=C['bg'],fg=C['dim'],font=(self.font,10),wraplength=720,justify='left').pack(anchor='w',pady=(6,0))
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
        w=self._dialog(label, bg=C['bg'], border=C['ok'])
        width,height=620,520
        x=self.root.winfo_rootx()+max(0,(self.root.winfo_width()-width)//2)
        y=self.root.winfo_rooty()+max(0,(self.root.winfo_height()-height)//2)
        self._fit_dialog(w, width, height, 560, 440); w.grab_set()
        scroll=Scrollable(w,C['bg']); scroll.pack(fill='both',expand=True); body=scroll.body
        tk.Label(body,text=label,bg=C['bg'],fg=C['text'],font=(self.font,18,'bold')).pack(anchor='w',padx=24,pady=(22,4))
        tk.Label(body,text=desc,bg=C['bg'],fg=C['dim'],font=(self.font,10),wraplength=500,justify='left').pack(anchor='w',padx=24,pady=(0,14))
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
        if self._card_open(): return "break"   # não abre por cima de quem está escrevendo um relato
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
                self.ui(lambda: self._rerender('diagnostico'))
        threading.Thread(target=work,daemon=True).start()

    def _refresh_space(self):
        self._home_free = free_disk_gb(); self.metrics = dict(getattr(self, "metrics", {}) or {}, free_gb=self._home_free)

    def _refresh_state(self):
        """Lê de novo o que o Início e o Painel mostram. Chamar depois de qualquer mudança (fora da thread da tela)."""
        self._refresh_space()
        if not SIM:
            try: self._home_startups = sum(1 for x in self._startup_items() if not x.get("disabled"))
            except Exception: self._home_startups = None
            self.startup_count = self._home_startups or 0
        self.print_result = None   # a fila de impressão pode ter sido ligada ou desligada: o Diagnóstico lê de novo
        applied = total = 0
        for t in self.tasks:
            state = None
            if t.check:
                try: state = t.check()
                except Exception: state = None
            t.state = state; t.checked = True
            if state is not None:
                total += 1; applied += 1 if state else 0
        self.score = int(100 * applied / total) if total else 0
        self.applied_count = applied
        self.pending_count = max(0, total - applied)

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
                self._refresh_state()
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
        if not quiet: self.page.canvas.yview_moveto(0)
        {
            "inicio": self.page_inicio,
            "painel": self.page_painel,
            "diagnostico": self.page_diagnostico,
            "programas": self.page_programas,
            "desempenho": self.page_optimizations,
            "jogos": self.page_games,
            "gpu": self.page_gpu,
            "rede": self.page_rede,
            "servicos": self.page_services,
            "inicializacao": self.page_inicializacao,
            "drivers": self.page_drivers,
            "sistema": self.page_sistema,
            "limpeza": self.page_limpeza,
            "restauracao": self.page_restauracao,
            "sobre": self.page_sobre,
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

    def _sign(self, parent, kind, size=20):
        """Símbolo que acompanha a cor, para quem não distingue verde de vermelho."""
        return tk.Label(parent, image=asset_img(f"sinal_{kind}_{size}.png") or "", bg=_bg_of(parent), bd=0)

    def _band(self, kind, title, desc, button=None):
        """Faixa do topo: como está e qual é o próximo passo. button = (texto, estilo, ação)."""
        fill, edge, _ = self.SAFETY[kind]
        card = Card(self.page.body, bg=fill, border=edge, pad=18, outer_bg=C["bg"]); card.pack(fill="x", padx=34, pady=(16, 6)); box = card.content
        self._sign(box, kind, 48).pack(side="left", padx=(4, 18))
        if button: self.btn(box, *button, big=True).pack(side="right", padx=(16, 0))
        side = tk.Frame(box, bg=fill); side.pack(side="left", fill="x", expand=True)
        for text, color, font in ((title, C["text"], (self.font, 16, "bold")), (desc, "#B6BFD0", (self.font, 10))):
            lbl = tk.Label(side, text=text, bg=fill, fg=color, font=font, justify="left"); lbl.pack(anchor="w"); self.fluid_wrap(lbl, side, margin=4)

    def _lanes(self, columns):
        """Colunas por cor. columns = [(peso, [(cor, título, descrição, [(nome, texto, [função(linha) -> widget])])])]; coluna sem itens some."""
        columns = [(w, [ln for ln in lanes if ln[3]]) for w, lanes in columns]; columns = [c for c in columns if c[1]]
        host = tk.Frame(self.page.body, bg=C["bg"]); host.pack(fill="x", padx=28); bg = C["surface"]; cols = []; shape = [None]
        def arrange(ev):   # lado a lado quando cada coluna cabe; senão, uma embaixo da outra
            side = ev.width >= len(columns) * (340 if len(columns) > 2 else 470) * TEXT_SCALE   # duas colunas têm linhas com mais botões
            if side == shape[0]: return
            shape[0] = side
            for n, (weight, _lanes) in enumerate(columns):
                host.grid_columnconfigure(n, weight=weight if side else int(n == 0), uniform="cor" if side else ""); cols[n].grid(row=0 if side else n, column=n if side else 0, sticky="nsew")
        host.bind("<Configure>", arrange)
        for _weight, lanes in columns:
            col = tk.Frame(host, bg=C["bg"]); cols.append(col)
            for kind, title, desc, rows in lanes:
                card = Card(col, bg=bg, pad=16, outer_bg=C["bg"]); card.pack(fill="both", expand=True, padx=6, pady=6); box = card.content
                tk.Frame(card, bg=self.SAFETY[kind][2], height=3).place(x=8, y=1, relwidth=1, width=-16)
                head = tk.Frame(box, bg=bg); head.pack(fill="x"); self._sign(head, kind).pack(side="left", padx=(0, 9), anchor="n", pady=2)
                txt = tk.Frame(head, bg=bg); txt.pack(side="left", fill="x", expand=True)
                tk.Label(txt, text=title, bg=bg, fg=C["text"], font=(self.font, 12, "bold")).pack(anchor="w")
                d = tk.Label(txt, text=desc, bg=bg, fg=C["dim"], font=(self.font, 9), justify="left"); d.pack(anchor="w", pady=(0, 8)); self.fluid_wrap(d, txt, margin=4, minimum=100)
                for name, text, controls, *icon in rows:   # o 4º item, opcional, é o ícone do programa
                    tk.Frame(box, bg=C["border"], height=1).pack(fill="x")
                    row = tk.Frame(box, bg=bg); row.pack(fill="x", pady=8)
                    for make in reversed(controls): make(row).pack(side="right", padx=(8, 0))   # antes do texto: quem é posto por último é que some
                    if icon: icon[0](row).pack(side="left", padx=(0, 10))
                    info = tk.Frame(row, bg=bg); info.pack(side="left", fill="x", expand=True)
                    for value, color, font in ((name, C["text"], (self.font, 10, "bold")), (text, C["dim"], (self.font, 9))):
                        lbl = tk.Label(info, text=value, bg=bg, fg=color, font=font, justify="left"); lbl.pack(anchor="w"); self.fluid_wrap(lbl, info, margin=4, minimum=100)

    def _done_label(self, text="✓ Feito", color=C["ok"]):
        return lambda row: tk.Label(row, text=text, bg=_bg_of(row), fg=color, font=(self.font, 9, "bold"))

    def _act(self, text, kind, command, disabled=False):
        """Botão de uma linha das colunas."""
        return lambda row: self.btn(row, text, kind, command, disabled=disabled)

    def _stat_tiles(self, items):
        """Resultados em número grande: [(cor, nome, número, legenda)]."""
        host = tk.Frame(self.page.body, bg=C["bg"]); host.pack(fill="x", padx=28); bg = C["surface"]; cards = []; shape = [None]
        for kind, title, big, sub in items:
            card = Card(host, bg=bg, pad=16, outer_bg=C["bg"]); cards.append(card); box = card.content
            tk.Frame(card, bg=self.SAFETY[kind][2], height=3).place(x=8, y=1, relwidth=1, width=-16)
            head = tk.Frame(box, bg=bg); head.pack(fill="x"); self._sign(head, kind).pack(side="left", padx=(0, 9))
            tk.Label(head, text=title, bg=bg, fg=C["text"], font=(self.font, 11, "bold")).pack(side="left")
            tk.Label(box, text=big, bg=bg, fg=self.SAFETY[kind][2], font=(self.display_font, 24, "bold")).pack(anchor="w", pady=(6, 0))
            l = tk.Label(box, text=sub, bg=bg, fg=C["dim"], font=(self.font, 9), justify="left"); l.pack(anchor="w"); self.fluid_wrap(l, box, margin=4, minimum=100)
        def arrange(ev):
            cols = len(cards) if ev.width >= len(cards) * 220 * TEXT_SCALE else 2
            if cols == shape[0]: return
            shape[0] = cols
            for c in range(len(cards)): host.grid_columnconfigure(c, weight=int(c < cols), uniform="num" if c < cols else "")
            for i, card in enumerate(cards): card.grid(row=i // cols, column=i % cols, sticky="nsew", padx=6, pady=6)
        host.bind("<Configure>", arrange)

    def _task_row(self, t, kind):
        """Linha de um ajuste numa coluna: verde aplica direto; amarelo e vermelho abrem a explicação antes."""
        if t.state is True:
            undo = [lambda row: self.btn(row, "Reverter", "ghost", lambda: self.revert_task(t))] if t.reversible and self._revert_entries(t) else []
            return t.title, t.summary, [self._done_label()] + undo
        note = " Não deu para verificar se já está aplicado." if t.check and t.checked and t.state is None else " Pede reinício." if t.reboot else " Gasta mais bateria e esquenta mais." if kind == "y" and t.id in ONE_CLICK_DESKTOP_ONLY else ""
        see = lambda row: self.btn(row, "Detalhes", "ghost", lambda: self.show_details(t))
        if kind == "g": controls = [see, lambda row: self.btn(row, "Aplicar", "go", lambda: self.run_tasks([t]))]
        else: controls = [lambda row: self.btn(row, "Ver antes", "caution" if kind == "y" else "danger_ghost", lambda: self.show_details(t))]
        return t.title, t.summary + note, controls

    def _task_lanes(self, tasks, goal=None, extra=None):
        """Ajustes separados pelo cuidado que cada um pede. goal ("melhorar seu PC") põe a faixa do topo; extra = {cor: linhas a mais}."""
        battery = has_battery(); lanes = {k: [t for t in tasks if task_safety(t, battery) == k] for k in "gyr"}
        todo = [t for t in lanes["g"] if t.state is False]; n = len(todo)
        if not goal: pass
        elif any(t.state is None and not t.checked for t in lanes["g"]): self._band("b", "Verificando seus ajustes…", "Leva alguns segundos. Nada é alterado agora.")
        elif n: self._band("g", f"{_count(n, 'ajuste pode', 'ajustes podem')} {goal}", "Dá para desfazer depois, em Restauração.",
                           ("Aplicar" if n == 1 else f"Aplicar os {n}", "go", lambda: self._apply_safe(todo)))
        else: self._band("g", "Os ajustes seguros estão em dia", "Nada para fazer aqui. Os que pedem mais cuidado são opcionais.")
        rows = {k: [self._task_row(t, k) for t in sorted(ts, key=lambda t: (False, None, True).index(t.state))] + (extra or {}).get(k, []) for k, ts in lanes.items()}
        self._lanes([(17, [("g", "Melhora e é seguro", "Pode aplicar sem medo.", rows["g"])]),
                     (12, [("y", "Pense antes", "Funciona, mas depende do seu PC.", rows["y"]), ("r", "Atenção", "O PC Turbo não desfaz sozinho.", rows["r"])])])

    def page_optimizations(self):
        self.header("Otimizações", "Ajustes de desempenho do Windows, separados pelo cuidado que cada um pede.")
        visible, hidden = self._split_by_mode([t for t in self.tasks if t.group == "desempenho"])
        self._task_lanes(visible, "melhorar seu PC")
        self._build_ready_profiles(self.page.body)
        self._render_hidden_note(self.page.body, hidden)
        tk.Frame(self.page.body, bg=C["bg"], height=24).pack()

    def _apply_safe(self, tasks):
        names = "\n".join("• " + t.title for t in tasks)
        if len(tasks) == 1 or messagebox.askyesno(APP, f"Aplicar estes ajustes?\n\n{names}\n\nDá para desfazer depois, em Restauração.", parent=self.root): self.run_tasks(tasks)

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
        elif goal == "startup":
            self.show("inicializacao")
        elif goal == "health":
            self.verify_recommendations()

    def _start_game_goal(self):
        """Escolhe um jogo cadastrado ou encaminha para adicionar um executável."""
        games = load_games()
        if not games:
            if messagebox.askyesno(APP, "Você ainda não adicionou um jogo.\n\nDeseja escolher agora o executável (.exe) para aplicar otimizações seguras?", parent=self.root):
                self.add_custom_game()
            return
        self._choose_game_goal(games)

    def _choose_game_goal(self, games):
        w = self._dialog("Preparar um jogo", bg=C["bg"], border=C["ok"])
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
                self.busy = False; self.ui(self.set_status, "Pronto.", 0); self.ui(self._render_custom_games)
        threading.Thread(target=work, daemon=True).start()

    def page_painel(self):
        head=tk.Frame(self.page.body,bg=C['bg']); head.pack(fill='x',padx=34,pady=(30,4))
        top=tk.Frame(head,bg=C['bg']); top.pack(fill='x')
        hello,date=self._greeting()
        self.defender_host=tk.Frame(top,bg=C['bg']); self.defender_host.pack(side='right')   # antes do nome: quem é posto por último é que some quando falta largura
        self.hello_label=tk.Label(top,text=hello,bg=C['bg'],fg=C['text'],font=(self.font,26,'bold')); self.hello_label.pack(side='left')
        wide=self._cols()>=3   # janela estreita: a data desce de linha em vez de sair cortada
        when=tk.Label(top if wide else head,text=date,bg=C['bg'],fg=C['faint'],font=(self.font,11)); when.pack(**({'side':'left','padx':(14,0),'pady':(12,0)} if wide else {'anchor':'w'}))
        hero=tk.Frame(self.page.body,bg=C['bg']); hero.pack(fill='x',padx=28,pady=(10,2)); self._build_painel_tiles(hero)
        self.analysis_panel=tk.Frame(hero,bg=C['surface'],highlightbackground=C['border'],highlightthickness=1)
        ap_head=tk.Frame(self.analysis_panel,bg=C['surface']); ap_head.pack(fill='x',padx=12,pady=(10,4))
        self.analysis_spinner=Spinner(ap_head,C['surface'],size=16,color=C['blue']); self.analysis_spinner.pack(side='left',padx=(0,8))
        self.analysis_title=tk.Label(ap_head,text='Analisando o computador…',bg=C['surface'],fg=C['blue'],font=(self.font,9,'bold')); self.analysis_title.pack(side='left')
        self.analysis_steps=[]
        for _text in ('Detectando hardware','Medindo recursos do sistema','Analisando inicialização e aplicativos','Verificando otimizações já aplicadas','Verificando jogos e finalizando diagnóstico'):
            lbl=tk.Label(self.analysis_panel,text=f'○  {_text}',bg=C['surface'],fg=C['faint'],font=(self.font, 9),anchor='w')
            lbl._base_text=_text; lbl.pack(fill='x',padx=14,pady=2); self.analysis_steps.append(lbl)
        self.analysis_panel.pack_forget()
        self._build_top_processes(self.page.body)
        self.recommend_host=tk.Frame(self.page.body,bg=C['bg']); self.recommend_host.pack(fill='x')
        self.spec_row1=tk.Frame(self.page.body,bg=C['bg']); self.spec_row1.pack(fill='x',padx=29,pady=(1,0))
        cols=tk.Frame(self.page.body,bg=C['bg']); cols.pack(fill='x',padx=34,pady=(4,4))
        self.os_card_host=tk.Frame(cols,bg=C['bg']); self.os_card_host.pack(side='left',fill='both',expand=True)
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
                self._home_checked = True
            finally:
                self._home_checking = False
                self.ui(lambda: self.show("inicio") if self.current_page == "inicio" else self._render_overview_data())
        threading.Thread(target=work, daemon=True).start()

    def _score_history_card(self, parent):
        """Gráfico pequeno com a nota de cada dia (últimos 30 dias em que o Início foi aberto)."""
        hist = (SETTINGS.get("score_history") or [])[-30:]
        card = Card(parent, bg=C["surface"], pad=24, outer_bg=C["bg"]); box = card.content
        tk.Label(box, text="Nota nos últimos dias", bg=C["surface"], fg=C["text"], font=(self.display_font, 14, "bold")).pack(anchor="w")
        if len(hist) < 2:
            hint = tk.Label(box, text="A linha aparece a partir do segundo dia que você abrir o PC Turbo.", bg=C["surface"], fg=C["dim"],
                            font=(self.font, 10), justify="left"); hint.pack(anchor="w", pady=(8, 0)); self.fluid_wrap(hint, box, margin=4)
            return card
        color = score_level(hist[-1][1])[1]   # a mesma cor do anel
        lo, hi = max(0, min(v for _, v in hist) - 10), min(100, max(v for _, v in hist) + 10)
        d0, d1 = hist[0][0], hist[-1][0]
        cv = tk.Canvas(box, width=250, height=130, bg=C["surface"], highlightthickness=0)
        def draw(ev):   # acompanha o tamanho do cartão
            W, H = ev.width, ev.height; cv.delete("all")
            x = lambda i: 8 + (W - 16) * i / (len(hist) - 1)
            y = lambda v: 12 + (H - 34) * (1 - (v - lo) / max(1, hi - lo))
            P = smooth_points([(x(i), y(v)) for i, (_, v) in enumerate(hist)])
            bottom = H - 22; ymin = min(py for _, py in P)
            for j in range(8):   # área em degradê, como os gráficos do Painel
                y0 = ymin + (bottom - ymin) * j / 8; y1 = ymin + (bottom - ymin) * (j + 1) / 8
                pts = [v for px, py in P for v in (px, min(max(py, y0), y1))] + [P[-1][0], y1, P[0][0], y1]
                cv.create_polygon(*pts, fill=_lerp_color(C["surface"], color, 0.35 * (1 - j / 8) + 0.03), outline="")
            flat = [v for p in P for v in p]
            cv.create_line(*flat, fill=_lerp_color(C["surface"], color, 0.25), width=7, capstyle="round", joinstyle="round")
            cv.create_line(*flat, fill=color, width=2.5, capstyle="round", joinstyle="round")
            ex, ey = P[-1]; cv.create_oval(ex - 4, ey - 4, ex + 4, ey + 4, fill="#FFFFFF", outline="")
            cv.create_text(8, H - 6, text=f"{d0[8:10]}/{d0[5:7]}", anchor="w", fill=C["dim"], font=(self.font, 8))
            cv.create_text(W - 8, H - 6, text="hoje" if d1 == datetime.now().strftime("%Y-%m-%d") else f"{d1[8:10]}/{d1[5:7]}", anchor="e", fill=C["dim"], font=(self.font, 8))
        cv.bind("<Configure>", draw); cv.pack(fill="both", expand=True, pady=(10, 0))
        delta = hist[-1][1] - hist[0][1]
        tk.Label(box, text=(f"Subiu {delta} pontos" if delta > 0 else f"Caiu {-delta} pontos" if delta < 0 else "Estável") + f" em {len(hist)} dias",
                 bg=C["surface"], fg=C["ok"] if delta > 0 else C["warn"] if delta < 0 else C["dim"], font=(self.font, 9, "bold")).pack(anchor="w", pady=(4, 0))
        return card

    def _score_ring(self, parent, score, size=290, animate=True):
        """Anel da nota: a cor e a palavra dizem se ela é boa. Enche uma vez ao abrir."""
        D = self.display_font; cx = cy = size / 2
        cv = tk.Canvas(parent, width=size, height=size, bg=C["surface"], highlightthickness=0)
        ring = Ring(size, round(size * 0.45), round(size * 0.07), C["surface"], C["raised"])
        def show(v, color): cv._ring = tk.PhotoImage(data=ring.draw(v, color), format="ppm"); cv.itemconfig(img, image=cv._ring)
        img = cv.create_image(0, 0, anchor="nw"); show(0, C["ok"])
        num = cv.create_text(cx, cy - size * 0.04, text=("…" if score is None else "0"), fill=C["text"], font=(D, size // 5, "bold"))
        small = max(8, size // 22)
        word = cv.create_text(cx, cy + size * 0.13, anchor="n", text="verificando", fill=C["dim"], font=(self.font, small), width=size * 0.78, justify="center")
        if score is None: return cv
        label, color = score_level(score); cv.itemconfig(word, text=label, fill=color, font=(self.font, small, "bold"))
        def step(t):
            try: show(score * t, color); cv.itemconfig(num, text=str(int(round(score * t))))
            except tk.TclError: pass
        if getattr(self, "_quiet_render", False) or not animate: step(1)   # a tela só se atualizou: não enche de novo
        else: self.tween(900, step)
        return cv

    def _paint_chip(self, row, mark, name, state, t):
        if t.state is True: m, fg, st, sfg = "✓", C["ok_hi"], "já feito", C["ok_hi"]
        elif t.id in self._home_excluded: m, fg, st, sfg = "○", C["faint"], "fora desta vez", C["faint"]
        else: m, fg, st, sfg = "●", C["text"], "", C["dim"]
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
        bg, hover = C["surface"], C["raised"]
        row = tk.Frame(parent, bg=bg, cursor="hand2", takefocus=1, highlightthickness=1,
                       highlightbackground=bg, highlightcolor=C["secondary"])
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
        Tooltip(row, t.summary); return row

    def _home_main_card(self, parent, score, done, total):
        """A nota e, ao lado dela, o que fazer com ela."""
        D, bg = self.display_font, C["surface"]
        card = Card(parent, bg=bg, pad=24, outer_bg=C["bg"]); box = card.content
        box.grid_columnconfigure(1, weight=1); box.grid_rowconfigure(0, weight=1)
        self._score_ring(box, score).grid(row=0, column=0, padx=(0, 32))
        side = tk.Frame(box, bg=bg); side.grid(row=0, column=1, sticky="ew")
        if score is None: headline, sub = "Verificando seu PC…", "Leva alguns segundos. Nada é alterado agora."
        elif score < 90: headline, sub = "Seu PC pode ficar mais rápido", "Um clique aplica ajustes seguros e apaga arquivos temporários."
        elif done < total: headline, sub = "Seu PC está quase no máximo", f"{done} de {total} ajustes seguros já estão feitos. Volte de vez em quando para limpar."
        else: headline, sub = "Seu PC está no máximo", "Tudo o que é seguro já está ajustado. Volte de vez em quando para limpar."
        def text(value, color, font, pady):
            lbl = tk.Label(side, text=value, bg=bg, fg=color, font=font, justify="left"); lbl.pack(anchor="w", pady=pady); self.fluid_wrap(lbl, side, margin=4)
            return lbl
        text(headline, C["text"], (D, 26, "bold"), (0, 6)); text(sub, C["dim"], (self.font, 12), 0)
        self.one_click_btn = PulseButton(side, ONE_CLICK_BUTTON_TEXT, self.optimize_now, "#15803D", "#FFFFFF", "#1B9A4B", bg,
                                         font=(D, 16, "bold"), padx=48, height=60)
        self.one_click_btn.pack(anchor="w", pady=(22, 12))
        if score is None: self.one_click_btn.set_enabled(False)
        promises = tk.Frame(side, bg=bg); promises.pack(anchor="w")
        for p in ONE_CLICK_PROMISES:
            item = tk.Frame(promises, bg=bg); item.pack(side="left"); self._sign(item, "g").pack(side="left", padx=(0, 6))
            tk.Label(item, text=p, bg=bg, fg=C["text"], font=(self.font, 9)).pack(side="left")
        self.flow_row(promises, side, gap=18)
        self.one_click_note = text("", C["faint"], (self.font, 9), (4, 0))
        return card

    def _home_summary_card(self, parent, done, total):
        D = self.display_font
        card = Card(parent, bg=C["surface"], pad=24, outer_bg=C["bg"]); info = card.content
        free, n_start = self._home_free, self._home_startups
        last = SETTINGS.get("last_one_click") if isinstance(SETTINGS.get("last_one_click"), dict) else None
        try: last_when = datetime.fromisoformat(str(last.get("at"))).strftime("%d/%m às %H:%M") if last else "Nunca"
        except ValueError: last_when = "—"
        usage = lambda k: f"{self._usage_history[k][-1]:.0f}%" if self._usage_history[k] else "—"   # última leitura, sem esperar a próxima
        rows = (("cpu", "Uso do processador", usage("cpu")), ("ram", "Uso da memória", usage("ram")),
                ("disk", "Livre no disco", f"{free:.0f} GB" if isinstance(free, (int, float)) else "—"),
                ("startup", "Abrem com o Windows", f"{n_start} programa{'' if n_start == 1 else 's'}" if isinstance(n_start, int) else "—"),
                ("tuned", "Ajustes seguros feitos", f"{done} de {total}" if total else "—"),
                ("last", "Última aceleração", last_when))
        self._overview_live_labels = {}
        tk.Label(info, text="Resumo do PC", bg=C["surface"], fg=C["text"], font=(D, 14, "bold")).pack(anchor="w", pady=(0, 6))
        for i, (key, label, value) in enumerate(rows):
            if i: tk.Frame(info, bg=C["border"], height=1).pack(fill="x")
            r = tk.Frame(info, bg=C["surface"]); r.pack(fill="both", expand=True)
            tk.Label(r, text=label, bg=C["surface"], fg=C["dim"], font=(self.font, 11)).pack(side="left", padx=(0, 16), pady=8)
            lbl = tk.Label(r, text=value, bg=C["surface"], fg=C["text"], font=(D, 13, "bold")); lbl.pack(side="right")
            self._overview_live_labels[key] = lbl
        return card

    def _home_checklist_card(self, parent):
        bg = C["surface"]; card = Card(parent, bg=bg, pad=24, outer_bg=C["bg"]); box = card.content
        tk.Label(box, text="O que o botão faz", bg=bg, fg=C["text"], font=(self.display_font, 14, "bold")).pack(anchor="w")
        tk.Label(box, text="Clique num item para tirar ou incluir.", bg=bg, fg=C["dim"], font=(self.font, 10)).pack(anchor="w", pady=(2, 10))
        lst = tk.Frame(box, bg=bg); lst.pack(fill="both", expand=True); lst.grid_columnconfigure((0, 1), weight=1, uniform="itens")
        battery = has_battery()
        items = [self.by_id[tid] for tid in ONE_CLICK_IDS if tid in self.by_id and (tid not in ONE_CLICK_DESKTOP_ONLY or battery is False)]
        half = (len(items) + 1) // 2
        for i, t in enumerate(items): self._checklist_row(lst, t).grid(row=i % half, column=i // half, sticky="ew", padx=(0, 8) if i < half else (8, 0))
        return card

    def page_inicio(self):
        D = self.display_font
        body = tk.Frame(self.page.body, bg=C["bg"]); body.pack(fill="both", expand=True, padx=28)
        top = tk.Frame(body, bg=C["bg"]); top.pack(fill="x", padx=6, pady=(30, 0))
        titles = tk.Frame(top, bg=C["bg"])
        tk.Label(titles, text="Início", bg=C["bg"], fg=C["text"], font=(self.font, 26, "bold")).pack(anchor="w")
        intro = tk.Label(titles, text="A nota do seu PC e o que dá para melhorar com um clique.", bg=C["bg"], fg=C["dim"], font=(self.font, 10), justify="left")
        intro.pack(anchor="w", pady=(6, 0)); self.fluid_wrap(intro, titles, margin=10)
        advanced = bool(self.sidebar.winfo_manager())   # o menu lateral aberto é o modo avançado
        adv = self.btn(top, "Voltar ao modo simples" if advanced else "Modo avançado", "info", lambda: self.set_advanced(not advanced))
        adv.pack(side="right", anchor="n", pady=(8, 0)); titles.pack(side="left", fill="x", expand=True)
        Tooltip(adv, "Todas as telas e ajustes, um por um. Para quem entende de Windows.")

        # Quadro de duas colunas que ocupa a largura toda: a nota junto do botão, e o resto em volta. Janela estreita: uma coluna.
        score = self._current_score() if self._home_checked else None
        if score is not None:
            hist = score_history_add(SETTINGS.get("score_history") or [], datetime.now().strftime("%Y-%m-%d"), score)
            if hist != SETTINGS.get("score_history"): save_settings(score_history=hist)
        todo, total = self._safe_pending(); done = total - len(todo)
        board = tk.Frame(body, bg=C["bg"]); board.pack(fill="x", pady=(20, 0))
        cards = [self._home_main_card(board, score, done, total), self._home_summary_card(board, done, total),
                 self._home_checklist_card(board), self._score_history_card(board)]
        shape = [None]
        def arrange(ev):
            two = ev.width >= 1080
            if two == shape[0]: return
            shape[0] = two
            board.grid_columnconfigure(0, weight=3 if two else 1, uniform="home" if two else ""); board.grid_columnconfigure(1, weight=2 if two else 0, uniform="home" if two else "")
            for i, card in enumerate(cards): card.grid(row=i // 2 if two else i, column=i % 2 if two else 0, sticky="nsew", padx=6, pady=6)
        board.bind("<Configure>", arrange)

        # Inicialização: o botão não mexe sozinho (pode ser antivírus); só avisa e leva até lá.
        n = self._home_startups
        if isinstance(n, int) and n > 5:
            tip = Card(body, bg=C["surface"], pad=14, outer_bg=C["bg"]); tip.pack(fill="x", padx=6, pady=6)
            self.btn(tip.content, "Revisar", "info", lambda: (self.set_advanced(True), self.show("inicializacao"))).pack(side="right", padx=(12, 0))
            msg = tk.Label(tip.content, text=f"{n} programas abrem junto com o Windows. Desligar os que você não usa faz o PC ligar mais rápido.",
                           bg=C["surface"], fg=C["text"], font=(self.font, 10), justify="left"); msg.pack(side="left"); self.fluid_wrap(msg, tip.content, margin=130)
        self._build_home_history(body)
        tk.Frame(body, bg=C["bg"], height=24).pack()
        if not self._home_checked: self._home_check()

    def _render_metric_cards(self):
        if not hasattr(self,'spec_row1') or not self.spec_row1.winfo_exists(): return
        for w in self.spec_row1.winfo_children(): w.destroy()
        i=self.info; m=getattr(self,'metrics',{}) or {}; wait='Não identificado' if self.diagnosis_ready else 'Identificando…'
        go=lambda page:(lambda:self.show(page))
        self.make_clickable(self.metric_card(self.spec_row1,'🖥','#1B3350',C['blue'],(f"{i.get('cores')} núcleos" if i.get('cores') not in (None,"","—") else None),'Processador',i.get('cpu') or wait),go('desempenho'),'Abrir Otimizações')
        self.make_clickable(self.metric_card(self.spec_row1,'🎮','#123528',C['ok'],None,'Placa de vídeo',i.get('gpu') or wait),go('drivers'),'Abrir Drivers')
        self.make_clickable(self.metric_card(self.spec_row1,'💾','#2E1F42','#B98CFF',i.get('ram_type') or None,'Memória',i.get('ram') or wait),go('inicializacao'),'Abrir Inicialização: menos programas abrindo com o Windows deixam mais memória livre')
        free=m.get('free_gb', self._home_free); badge=f'{free:.1f} GB livres' if isinstance(free,(int,float)) else i.get('disk')
        self.make_clickable(self.metric_card(self.spec_row1,'🗄','#402A16',C['warn'],badge,'Armazenamento',i.get('disk_model') or i.get('disk') or wait),go('limpeza'),'Abrir Limpeza')

    def _render_os_card(self):
        if not getattr(self,'os_card_host',None) or not self.os_card_host.winfo_exists(): return
        for w in self.os_card_host.winfo_children(): w.destroy()
        i=self.info; m=getattr(self,'metrics',{}) or {}
        os_box=self.surface(parent=self.os_card_host,pad=18,fill='both',expand=True,padx=0,pady=0,hover=C['blue'])
        os_head=tk.Frame(os_box,bg=C['surface']); os_head.pack(anchor='w',pady=(0,4))
        self.icon_chip(os_head,'sistema','#1B3350',C['blue']).pack(side='left',padx=(0,10))
        tk.Label(os_head,text='Sistema',bg=C['surface'],fg=C['text'],font=(self.font,11,'bold')).pack(side='left')
        grid=tk.Frame(os_box,bg=C['surface']); grid.pack(fill='x',pady=(8,0)); cols=4 if self._cols()>=3 else 2
        grid.grid_columnconfigure(tuple(range(cols)),weight=1,uniform='so')
        run=f"{m.get('uptime_h') or 0:.1f} h, {m['processes']} processos".replace('.',',') if m.get('processes') else 'Lendo…'
        for n,(label,value) in enumerate([('Windows',i.get('os','…')),('Build',str(i.get('os_ver','…'))),('Plano de energia',i.get('power','…')),('Ligado há',run)]):
            cell=tk.Frame(grid,bg=C['surface']); cell.grid(row=n//cols,column=n%cols,sticky='nsew',padx=(0,12),pady=4)
            tk.Label(cell,text=label,bg=C['surface'],fg=C['dim'],font=(self.font,9)).pack(anchor='w')
            val=tk.Label(cell,text=value,bg=C['surface'],fg=C['text'],font=(self.font,11,'bold'),justify='left'); val.pack(anchor='w'); self.fluid_wrap(val,cell,margin=4,minimum=100)

    def _render_recommendations(self):
        if not hasattr(self,'recommend_host') or not self.recommend_host.winfo_exists(): return
        for w in self.recommend_host.winfo_children(): w.destroy()
        head=tk.Frame(self.recommend_host,bg=C['bg']); head.pack(fill='x',padx=34,pady=(22,0))
        tk.Label(head,text='Ações recomendadas',bg=C['bg'],fg=C['text'],font=(self.font,15,'bold')).pack(side='left')
        review=tk.Label(head,text='Revisar todas',bg=C['bg'],fg=C['secondary'],font=(self.font,9,'bold'),cursor='hand2'); review.pack(side='right')
        review.bind('<Button-1>',lambda _e:self.verify_recommendations())
        recs=self._recommendations()
        if not recs:
            tk.Label(self.recommend_host,text='Nada a fazer agora: os ajustes seguros estão em dia.' if self.diagnosis_ready else 'Verificando o que dá para melhorar…',bg=C['bg'],fg=C['dim'],font=(self.font,9)).pack(anchor='w',padx=34,pady=(10,8)); return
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
        self._render_metric_cards(); self._render_os_card(); self._render_gains(); self._render_recommendations()
        labels = getattr(self, "_overview_live_labels", {})
        free = (getattr(self, "metrics", {}) or {}).get("free_gb")
        if labels.get("disk") and labels["disk"].winfo_exists() and isinstance(free, (int, float)): labels["disk"].configure(text=f"{free:.1f} GB")
        self._render_score_tile(); self._draw_disk_tile(); self._render_defender_pill()
        if getattr(self,'hello_label',None) and self.hello_label.winfo_exists(): self.hello_label.configure(text=self._greeting()[0])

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

    def _build_programs_section(self, parent):
        box = self.surface(parent=parent, pad=20, pady=(0, 8), hover=C["blue"])
        head = tk.Frame(box, bg=C["surface"]); head.pack(fill="x")
        self.icon_chip(head, "atualizar", "#2E1F42", "#B98CFF").pack(side="left", padx=(0, 12), anchor="n")
        ht = tk.Frame(head, bg=C["surface"]); ht.pack(side="left", fill="x", expand=True)
        tk.Label(ht, text="Ou escolha quais atualizar", bg=C["surface"], fg=C["text"], font=(self.font, 13, "bold")).pack(anchor="w")
        desc = tk.Label(ht, text="Marque os programas e clique em Atualizar selecionados.",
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
        show_all = getattr(self, "_programs_show_all", False)
        lst = tk.Frame(box, bg=C["raised"]); lst.pack(fill="x", padx=(self._indent(box), 0), pady=(14, 0))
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
            self.btn(box, "Mostrar menos" if show_all else f"Mostrar os outros {len(items) - 8}", "info",
                     lambda: (setattr(self, "_programs_show_all", not show_all), self._rerender("programas"))).pack(anchor="w", pady=(10, 0), padx=(self._indent(box), 0))

    def _refresh_prog_sel_btn(self):
        b = getattr(self, "_prog_sel_btn", None)
        try:
            if b is None or not b.winfo_exists(): return
            n = len(getattr(self, "_program_sel", ()))
            b.itemconfig(b.label, text=f"Atualizar selecionados ({n})")
            b.set_colors(*self.BTN_STYLES["go" if n else "ghost"])
            b.set_enabled(n > 0 and not getattr(self, "_programs_updating", False))
        except tk.TclError: pass

    def update_programs(self, items, ask=True):
        if not items or getattr(self, "_programs_updating", False): return
        if self.busy:
            self.toast("Aguarde a tarefa atual terminar.", "info"); return
        if not is_admin() and not SIM: self.elevate(); return
        names = "\n".join(f"• {it['name']}" for it in items[:10]) + (f"\n… e mais {len(items) - 10}" if len(items) > 10 else "")
        if ask and not messagebox.askyesno(APP, f"Atualizar {len(items)} {'programa' if len(items) == 1 else 'programas'}?\n\n{names}\n\n"
                                   "Os programas podem fechar durante a atualização. Salve o que estiver aberto neles antes.", parent=self.root): return
        self.busy = True; self._programs_updating = True
        self.work_popup("Atualizando programas", "Cada programa é baixado e instalado escondido pelo winget; os grandes podem levar vários minutos.")
        if not self.console_visible: self.toggle_console()
        if self.current_page == "programas": self._rerender("programas")
        def work():
            current = {}; stop = threading.Event()
            def tick():   # a cada segundo: quanto baixou e quanto falta
                while not stop.wait(1):
                    m = current.get("meter")
                    if not m: continue
                    text, part = m.step(time.monotonic(), network_bytes(), current.get("size"))
                    if text and not stop.is_set() and m is current.get("meter"): self.work_detail(text); self.set_status(current["step"], 100 * (current["i"] - 1 + part) / current["n"])
            ticker = threading.Thread(target=tick, daemon=True); ticker.start()
            try:
                def progress(i, n, it):
                    current.update(id=it.get("id"), i=i, n=n, step=f"Atualizando {i} de {n}: {it['name']}", size=None, meter=DownloadMeter()); self.work_detail("Vendo o tamanho do download…")
                    self.set_status(f"Atualizando {i} de {n}: {it['name']}", int(100 * (i - 1) / n))
                def on_size(it, size):
                    if current.get("id") != it.get("id"): return   # chegou atrasado: já está em outro programa
                    current["size"] = size
                    self.work_detail(f"Tamanho do download: {human(size)}" if size else "Tamanho do download: o site não informou")
                    if size: self.console(f"tamanho      {it['name']}: {human(size)}")
                stopped = []
                for it in items if not ask else ():   # "Já fechei, terminar": o serviço de fundo do próprio app também segura a versão antiga
                    for name in store_app_services(it):
                        self.console(f"parando     {name}, serviço de {it['name']}: {'ok' if svc_stop_wait(name) else 'não parou'}"); stopped.append(name)
                try: done, failed = run_winget_updates(items, self.console, progress, on_size=on_size)
                finally:
                    for name in stopped: svc_start(name)   # volta a ligar (na versão nova, ou na antiga se não deu certo)
                stop.set(); ticker.join(3)
                reboot = any(d.get("reboot") for d in done); waiting = []
                if done:   # o winget dizer "ok" não basta: confere na lista dele se a versão mudou mesmo
                    self.work_detail("Conferindo se a versão mudou…")
                    for pause in (0, 5):   # o Windows leva um instante para registrar a versão nova
                        time.sleep(pause); result = read_winget_upgrades()
                        if not result.get("ok"): self.console("atenção      não deu para conferir as versões agora"); break
                        _, waiting, _ = confirm_updates(done, result["items"])
                        if not waiting: break
                    late = {d["id"] for d in waiting}; done, all_done = [d for d in done if d["id"] not in late], done
                    self.ui(self._programs_changed, all_done, result)
                    for d in done:
                        if result.get("ok"): self.console(f"conferido    {d['name']}: a lista não mostra mais a versão antiga")
                    for d in waiting: self.console(f"atenção      {d['name']}: o winget terminou, mas o Windows ainda mostra a {d['current']}. {self._waiting_text(d)}")
                msg = f"{_count(len(done), 'programa atualizado', 'programas atualizados')}" if done else "Nenhum programa mudou de versão ainda"
                if waiting: msg += f"; {_count(len(waiting), 'espera', 'esperam')} ser fechado{'' if len(waiting) == 1 else 's'}"
                if failed: msg += f"; {_count(len(failed), 'não atualizou', 'não atualizaram')}"
                self.console(msg + ".")
                self.ui(self._updates_result_card, done, failed, reboot, waiting, not done or result.get("ok"))   # cartão com ícone e versão de cada um
            except Exception as ex:
                self.console(f"erro ao atualizar programas: {ex}"); self.toast("A atualização parou no meio. Veja o Registro.", "err")
            finally:
                stop.set(); self.busy = False; self.set_status("Pronto.", 0)
                def after():
                    self._programs_updating = False; self._program_sel = set(); self._rerender("programas")
                self.ui(after)
        threading.Thread(target=work, daemon=True).start()

    def _waiting_text(self, it):
        return "Reinicie o PC para terminar." if it.get("reboot") else "Feche o programa, inclusive no ícone perto do relógio, e clique em \"Já fechei, terminar\". Se continuar, reinicie o PC."

    def _programs_changed(self, done, result):
        """Guarda o que foi atualizado agora e mostra a lista já conferida."""
        self._prog_done = {**getattr(self, "_prog_done", {}), **{d["id"]: d for d in done}}
        old = getattr(self, "program_updates", None) or {}
        if result.get("ok"): self._set_program_updates(result)
        else: self.program_updates = {"ok": True, "error": "", "items": [it for it in old.get("items", []) if it["id"] not in self._prog_done]}; self.programs_waiting = getattr(self, "programs_waiting", [])   # sem internet para conferir
        for x in (getattr(self, "installed_result", None) or {}).get("items", []):   # a lista de desinstalar mostra a versão
            d = self._prog_done.get(x["id"])
            if d and d not in self.programs_waiting: x["version"] = d["available"]

    def _set_program_updates(self, result):
        """Toda leitura do winget passa por aqui: o que já foi atualizado nesta sessão não volta para a lista de pendentes."""
        if result.get("ok"):
            _, self.programs_waiting, left = confirm_updates(getattr(self, "_prog_done", {}).values(), result["items"]); result = dict(result, items=left)
        self.program_updates = result
        both = result["items"] + getattr(self, "programs_waiting", [])
        if both: self._load_program_icons(both)

    def _updates_result_card(self, done, failed, reboot=False, waiting=(), checked=True):
        """Cartão no meio da tela, no estilo do "Atualizando", com cada programa: ícone, nome e a versão nova (ou o motivo da falha)."""
        old = getattr(self, "_result_card", None)
        if old is not None:
            try: old.destroy()
            except tk.TclError: pass
        bg = C["surface"]; ok = bool(done) and not failed and not waiting
        card = tk.Frame(self.page.master, bg=bg, highlightthickness=1, highlightbackground=C["ok"] if ok else (C["warn"] if done or waiting else C["risk"]))
        self._result_card = card
        head = tk.Frame(card, bg=bg); head.pack(fill="x", padx=22, pady=(18, 6))
        mark = tk.Canvas(head, width=34, height=34, bg=bg, highlightthickness=0); mark.pack(side="left", padx=(0, 14))
        mark.create_oval(3, 3, 31, 31, fill=C["ok"] if done else C["warn"] if waiting else C["risk"], outline="")
        if done: mark.create_line(10, 17, 15, 22, 24, 12, fill="#FFFFFF", width=3, capstyle="round", joinstyle="round")
        else: mark.create_text(17, 17, text="!", fill="#FFFFFF", font=(self.font, 14, "bold"))
        n = len(done)
        title = (f"{n} {'programa atualizado' if n == 1 else 'programas atualizados'}" if done else "Falta fechar o programa" if waiting else "Nenhum programa foi atualizado")
        tt = tk.Frame(head, bg=bg); tt.pack(side="left", fill="x")
        tk.Label(tt, text=title, bg=bg, fg=C["text"], font=(self.font, 12, "bold")).pack(anchor="w")
        sub = (f"{len(failed)} não {'atualizou' if len(failed) == 1 else 'atualizaram'}; o motivo está embaixo do nome." if failed else "O Windows ainda mostra a versão antiga." if waiting else "Tudo certo." if checked else "O winget terminou, mas não deu para conferir a versão agora.")
        if reboot: sub += " Reinicie o PC para terminar."
        tk.Label(tt, text=sub, bg=bg, fg=C["dim"], font=(self.font, 9)).pack(anchor="w")
        rows = [(it, True, it.get("available") or "") for it in done] + [(it, False, self._waiting_text(it)) for it in waiting] + [(it, False, why) for it, why in failed]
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
                self._programs_reading = False; self._set_program_updates(result)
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

    def page_games(self):
        self.header("Jogos", "Ajustes para jogar melhor, e prioridade para os jogos que você escolher.")
        visible, hidden = self._split_by_mode([t for t in self.tasks if t.group == "jogos" and (self.has_cs2 or t.id not in CS2_ONLY_TASKS)]); extra = {}
        if self.has_cs2:
            prof_ids = [i for i in active_cs2_profile() if i in self.by_id]; pend = sum(1 for i in prof_ids if self.by_id[i].state is not True)
            text = f"{pend} de {len(prof_ids)} ajustes do perfil ainda não aplicados." if pend else "O perfil completo já está aplicado." if prof_ids else "O perfil está vazio."
            extra = {"g": [("Perfil do Counter-Strike 2", text, [self._act("Aplicar perfil", "go", self.apply_cs2_profile)] if pend else [self._done_label()] if prof_ids else [])]}
        self._task_lanes(visible, "ajudar nos seus jogos", extra)
        box = self.surface(pad=20, pady=(16, 10))
        head = tk.Frame(box, bg=C["surface"]); head.pack(fill="x")
        self.icon_chip(head, "jogos", "#123528", C["ok"]).pack(side="left", padx=(0, 12))
        tk.Label(head, text="Meus jogos otimizados", bg=C["surface"], fg=C["text"], font=(self.font, 14, "bold")).pack(side="left")
        self.games_grid_host = tk.Frame(box, bg=C["surface"]); self.games_grid_host.pack(fill="x", pady=(12, 0))
        self._render_custom_games()
        if self.has_cs2 is False:
            tk.Label(self.page.body, text="Os ajustes do Counter-Strike 2 aparecem quando o jogo está instalado.", bg=C["bg"], fg=C["faint"], font=(self.font, 9)).pack(anchor="w", padx=34, pady=(6, 0))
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
        undone = {a.get("id") for a in JOURNAL.get_actions() if a.get("status") == "restored"}   # desfeitos pela tela Restauração
        for g in games:
            def build(cell, g=g, off=g.get("action_id") in undone):
                # Cartão arredondado por jogo: com vários jogos, cada um fica separado do outro.
                card = Card(cell, bg=C["raised"], hover_border=C["ok"], pad=14, outer_bg=C["surface"]); card.pack(fill="both", expand=True)
                inner = card.content
                top = tk.Frame(inner, bg=C["raised"]); top.pack(fill="x")
                self._exe_icon(top, g.get("path", ""), g["name"], 32, page="jogos").pack(side="left", padx=(0, 12))
                names = tk.Frame(top, bg=C["raised"]); names.pack(side="left", fill="x", expand=True)
                tk.Label(names, text=g["name"], bg=C["raised"], fg=C["text"], font=(self.font, 11, "bold"), anchor="w").pack(fill="x")
                tk.Label(names, text=g["exe"], bg=C["raised"], fg=C["faint"], font=("Consolas", 8), anchor="w").pack(fill="x")
                foot = tk.Frame(inner, bg=C["raised"]); foot.pack(fill="x", pady=(12, 0))
                if off: self.btn(foot, "Aplicar de novo", "go", lambda: self._apply_game_goal(g)).pack(side="left")
                else: pill_tag(foot, "Prioridade alta", C["ok"], bg=C["raised"], fill="#123528", font=(self.font, 9, "bold")).pack(side="left")
                cell = foot   # o botão Remover vai no rodapé do cartão, à direita
                def remove():
                    if not messagebox.askyesno(APP,f"Remover {g['name']} da lista e restaurar as alterações feitas pelo PC Turbo?",parent=self.root): return
                    action_id=g.get("action_id"); current=load_games()
                    target_path=os.path.normcase(os.path.abspath(g.get("path","")))
                    gs=[x for x in current if os.path.normcase(os.path.abspath(x.get("path","")))!=target_path]
                    if not save_games(gs):
                        messagebox.showerror(APP,"Não foi possível atualizar a lista de jogos. A lista original foi preservada.",parent=self.root); return
                    if action_id and not SIM and not off:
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
        self.header("Serviços do Windows", "Programas do Windows que rodam por trás, separados pelo que acontece se você desligar.")
        snap = svc_running_all(); start = {e[0]: svc_start_type(e[0]) for e in SERVICE_CATALOG}
        here = [e for e in SERVICE_CATALOG if start[e[0]] is not None]; absent = len(SERVICE_CATALOG) - len(here)
        todo = [e for e in here if e[3] == "Seguro" and start[e[0]] != 4]; n = len(todo)
        blocks = services_summary(running_count(snap) if snap else None, SETTINGS.get("services_opt"), sum(1 for e in here if start[e[0]] == 4), len(here))
        now = " ".join(f"{big} {text}." for big, text, _ in (blocks[0], blocks[2]) if big != "—")
        if not here: self._band("b", "Nenhum serviço da lista existe neste PC", "Não há nada para desligar aqui.")
        elif n: self._band("g", f"{n} serviço{'s podem ser desligados' if n > 1 else ' pode ser desligado'} com segurança", f"{now} Dá para religar qualquer um depois.",
                           ("Revisar" if n == 1 else f"Revisar os {n}", "go", self.verify_services))
        else: self._band("g", "Os serviços dispensáveis já estão desligados", now)
        def row(e):
            name, label, _cat, level, why = e
            if start[name] == 4: return label, why, [self._done_label("✓ Desligado"), lambda r: self.btn(r, "Religar", "ghost", lambda: self.toggle_service(name, label))]
            see = lambda r: self.btn(r, "Por quê?" if level == "Risco" else "Ver antes", "ghost" if level == "Risco" else "caution", lambda: self.show_service_details(e))
            return label, why, [see if level != "Seguro" else lambda r: self.btn(r, "Desligar", "go", lambda: self.toggle_service(name, label))]
        rows = {lv: [row(e) for e in sorted(here, key=lambda e: start[e[0]] == 4) if e[3] == lv] for lv in ("Seguro", "Avançado", "Risco")}
        self._lanes([(1, [("g", "Pode desligar", "Quase ninguém usa.", rows["Seguro"])]), (1, [("y", "Depende de você", "Veja se você usa antes de desligar.", rows["Avançado"])]),
                     (1, [("r", "Melhor não mexer", "Algo pode parar de funcionar.", rows["Risco"])])])
        if absent and here: tk.Label(self.page.body, text=f"{absent} serviço{'s' if absent > 1 else ''} da lista não existe{'m' if absent > 1 else ''} neste PC.", bg=C["bg"], fg=C["faint"], font=(self.font, 9)).pack(anchor="w", padx=34, pady=(6, 0))
        tk.Frame(self.page.body, bg=C["bg"], height=24).pack()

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
                                    and e.get('action_id')!=action_id and e.get('old')!=4 and not e.get('restored_at')), 2)
                    if not svc_set_start(name,old_start): raise RuntimeError('não foi possível restaurar o tipo de inicialização')
                    started=svc_start(name)
                    if svc_start_type(name)!=old_start: raise RuntimeError('validação da reativação falhou')
                    self.console(f"reativado   {name}"+("" if started else " (ainda parado)")); msg=f"{label} foi reativado como {SERVICE_START.get(old_start,'configuração anterior')}."
                    if not started and old_start==2: msg+=" Ele começa a rodar quando o PC reiniciar."
                JOURNAL.end_action(action_id,"completed",msg)
            except Exception as ex:
                ok=False; msg=f"Falha: {ex}"; JOURNAL.end_action(action_id,"failed",msg); self.console(f"falhou      {name}: {ex}")
            self._refresh_state(); self.busy=False; self.ui(lambda:self._rerender("servicos"))
            self.toast(msg,"ok" if ok else "warn",icon="servicos",action=(("Desfazer",lambda a=action_id:self.undo_action(a)) if ok and cur!=4 else None))
        threading.Thread(target=work,daemon=True).start()

    def _save_services_opt(self, before):
        """Guarda quantos serviços rodavam antes de otimizar e quantos depois, para o resumo da tela."""
        if not before: return
        time.sleep(1)   # dá tempo do serviço parado sair da lista de ativos
        after = running_count(svc_running_all())
        if after: save_settings(services_opt={"before": int(before), "after": int(after), "at": datetime.now().strftime("%d/%m às %H:%M")})

    def _close_service_review(self):
        w = getattr(self, "service_review_window", None)
        if w:
            try: w.destroy()
            except tk.TclError: pass
        self.service_review_window = None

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

        w = self._dialog("Verificar serviços", bg=C["bg"], border=C["blue"], width=820, height=680)
        self.service_review_window = w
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
            foot0 = tk.Frame(outer, bg=C["sidebar"], height=64); self._dock_footer(foot0); foot0.pack_propagate(False)
            self.btn(foot0, "Fechar", "ghost", self._close_service_review, big=True).pack(side="right", padx=16, pady=10)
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
        self.btn(footer, "Cancelar", "ghost", self._close_service_review).pack(side="right", padx=8, pady=10)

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
                self._refresh_state()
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
        if cur not in (None, 4):
            text, style = {"Seguro": ("Desligar", "go"), "Avançado": ("Desligar", "caution"), "Risco": ("Desligar mesmo assim", "danger")}[level]
            self.btn(footer, text, style, lambda: (w.destroy(), self.toggle_service(name, label)), big=True).pack(side="right", padx=(0, 24), pady=12)
        self.btn(footer, "Fechar", "ghost", w.destroy, big=True).pack(side="right", padx=12, pady=12)
        self.fade_children(body, 40)

    def page_inicializacao(self):
        self.header("Inicialização do Windows", "Programas que abrem sozinhos quando você liga o PC.")
        try: self._migrate_legacy_startup()
        except Exception as ex: self.console(f"falha ao migrar itens de inicialização: {ex}")
        items = self._startup_items(); kinds = {"off": [], "ask": [], "keep": []}
        for it in sorted(items, key=lambda it: bool(it["disabled"])): kinds[startup_advice(it)].append(it)
        on = sum(not it["disabled"] for it in items); todo = [it for it in kinds["off"] if not it["disabled"]]; n = len(todo)
        if not items: self._band("g", "Nada abre junto com o Windows", "Seu PC liga sem programas extras.")
        elif n: self._band("g", f"{_count(n, 'programa pode', 'programas podem')} parar de abrir sozinho{'s' if n > 1 else ''}", f"O PC liga mais rápido. Ele{'s continuam instalados e abrem' if n > 1 else ' continua instalado e abre'} quando você quiser.",
                           ("Desligar" if n == 1 else f"Desligar os {n}", "go", lambda: self._startup_off(todo)))
        else: self._band("g", "Nenhum programa dispensável abrindo sozinho", f"{_count(on, 'item abre', 'itens abrem')} com o Windows." if on else "Tudo o que dava para desligar já está desligado.")
        def row(it, advice):
            name = str(it.get("original", it["name"])); name = name if len(name) <= 44 else name[:42] + "…"   # nomes como MicrosoftEdgeAutoLaunch_<hash>
            exe = startup_executable(it.get("value", "")); see = self._act("Detalhes" if advice == "off" or it["disabled"] else "Ver antes", "ghost" if advice == "off" or it["disabled"] else "caution", lambda: self.show_startup_details(it))
            if it["disabled"]: controls = [self._done_label("✓ Desligado"), see, self._act("Ligar", "ghost", lambda: self._toggle_startup(it))]
            elif advice == "off": controls = [see, self._act("Desligar", "go", lambda: self._toggle_startup(it))]
            else: controls = [see]
            return name, ntpath.basename(exe) if exe else str(it.get("value", ""))[:60], controls, lambda r: self._exe_icon(r, exe, name, 32, page="inicializacao")
        rows = {k: [row(it, k) for it in v] for k, v in kinds.items()}
        self._lanes([(1, [("g", "Pode desligar", "Só atrasa a abertura do Windows.", rows["off"])]),
                     (1, [("y", "Você conhece?", "Veja o que é antes de decidir.", rows["ask"]), ("y", "Deixe ligado", "Parece proteger o PC ou fazer uma peça funcionar.", rows["keep"])])])
        tk.Frame(self.page.body, bg=C["bg"], height=24).pack()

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

    def _switch_startup(self,item):
        """Liga ou desliga um item, anotando o estado anterior na ação aberta. Levanta erro se o Windows não confirmar."""
        loc=item["location"]; original=item.get("original",item["name"]); want_enabled=bool(item["disabled"])
        reg_kind=KINDS_INV.get(item.get("kind",1),"sz")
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

    def _toggle_startup(self,item): self._change_startup([item])

    def _startup_off(self,items):
        names="\n".join("• "+str(it.get("original",it["name"])) for it in items)
        if len(items)==1 or messagebox.askyesno(APP,f"Estes programas param de abrir junto com o Windows:\n\n{names}\n\nEles continuam instalados. Dá para desfazer em Restauração.",parent=self.root): self._change_startup(items)

    def _change_startup(self,items):
        if self.busy: return
        if SIM:
            self.toast("Modo de simulação: nenhuma entrada de inicialização foi alterada.","info"); return
        if any(it["location"].startswith("HKLM\\") for it in items) and not is_admin(): self.elevate(); return
        label=str(items[0].get("original",items[0]["name"])) if len(items)==1 else f"{len(items)} programas"
        action_id=JOURNAL.begin_action(f"Inicialização · {label}"); self.busy=True; failed=[]
        try:
            for it in items:
                try: self._switch_startup(it)
                except Exception as ex: failed.append(f"{it['name']}: {ex}"); self.console(f"falhou      inicialização: {failed[-1]}")
            done=len(items)-len(failed)
            JOURNAL.end_action(action_id,"completed" if not failed else "partial" if done else "failed","; ".join(failed) or "Item de inicialização alterado")
            self.startup_count=self._home_startups=sum(1 for x in self._startup_items() if not x.get("disabled"))
            if done: self.toast(f"{_count(done,'item alterado','itens alterados')}."+(f" {_count(len(failed),'não mudou','não mudaram')}; veja o Registro." if failed else ""),"ok" if not failed else "warn",icon="inicializacao",action=("Desfazer",lambda a=action_id:self.undo_action(a)))
            else: self.toast("Não foi possível alterar o item de inicialização.","warn")
        finally:
            self.busy=False; self._rerender("inicializacao")

    def show_startup_details(self, item):
        clean = item.get("original", item["name"])
        w, body, footer = self._detail_shell(clean)
        tk.Label(body, text=clean, bg=C["detail"], fg=C["text"], font=(self.font, 16, "bold")).pack(anchor="w", padx=30, pady=(24, 8))
        advice = startup_advice(item)
        tk.Label(body, text={"off": "Pode desligar", "ask": "Avalie antes de desligar", "keep": "Melhor deixar ligado"}[advice], bg=C["detail"], fg=(C["ok"] if advice == "off" else C["warn"]), font=(self.font, 11, "bold")).pack(anchor="w", padx=30)
        self._sec(body, "Informações do item")
        self._mono(body, ["Local:  " + item["location"], "Comando:", "    " + str(item["value"]), "Status: " + ("Desativado" if item["disabled"] else "Ativado")])
        self._sec(body, "Assinatura digital do arquivo")
        sig_lbl = tk.Label(body, text="verificando…", bg=C["detail"], fg=C["dim"], font=(self.font, 10), wraplength=680, justify="left")
        sig_lbl.pack(anchor="w", padx=30)
        self._sec(body, "Como decidir")
        self._bullets(body, [
            "Se o caminho aponta para um programa que você usa todo dia (Discord, Steam, antivírus), manter ativado é conveniente.",
            "Se você não reconhece o nome ou o caminho, pesquise o executável na internet antes de desativar.",
            "Itens da NVIDIA e da Intel geralmente só colocam um painel de controle na bandeja: desligar é seguro.",
        ])
        tk.Frame(body, bg=C["detail"], height=20).pack()
        self.btn(footer, "Ligar" if item["disabled"] else "Desligar", "go" if item["disabled"] or advice == "off" else "caution",
                 lambda: (w.destroy(), self._toggle_startup(item)), big=True).pack(side="right", padx=(0, 24), pady=12)
        self.btn(footer, "Fechar", "ghost", w.destroy, big=True).pack(side="right", padx=12, pady=12)
        self.fade_children(body, 40)
        def work():
            exe = startup_executable(item["value"])   # recusa caminho de rede
            if exe:
                code, out = ps("(Get-AuthenticodeSignature -LiteralPath $env:PCT_FILE).SignerCertificate.Subject", 30, env={"PCT_FILE": exe})
                txt = out.strip() if code == 0 and out.strip() else "Arquivo sem assinatura digital reconhecida"
            else:
                txt = "Arquivo não localizado no disco (pode ser comando do sistema)"
            self.ui(lambda: sig_lbl.configure(text=txt, fg=C["text"]))
        threading.Thread(target=work, daemon=True).start()

    def page_drivers(self):
        self.header("Drivers", "Mostra só as peças que têm driver mais novo no Windows Update.")
        state = getattr(self, "drivers_state", None); busy = self._flag("drvscan"); pend = group_driver_updates(self.drivers) if state == "ok" else []
        care = [d for d in pend if driver_needs_care(d)]; easy = [d for d in pend if d not in care]; n = len(easy)
        again = ("Pesquisar de novo", "info", self.scan_drivers)
        # Peças com erro que o Diagnóstico achou e o Windows Update não tem como resolver: sem isto a tela dizia "em dia" e a pessoa ficava sem saída.
        stuck = [x for x in ((getattr(self, "devices_result", None) or {}).get("items") or []) if x["kind"] in ("driver", "usb") and not self._is_ignored(x) and x["name"] not in {d["name"] for d in pend}] if state == "ok" and not busy else []
        if busy or state is None: self._band("b", "Procurando drivers novos…", "Pergunta ao Windows Update. Pode levar alguns minutos, e dá para usar as outras telas.")
        elif state == "error": self._band("b", "Não deu para concluir a pesquisa", "Confira a internet e tente de novo. O motivo está no Registro.", again)
        elif n: self._band("g", f"{_count(n, 'driver tem', 'drivers têm')} versão nova", "Vem do Windows Update, da Microsoft ou do fabricante da peça.",
                           ("Atualizar" if n == 1 else f"Atualizar os {n}", "go", lambda: self.install_driver(easy[0]) if n == 1 else self.update_all_drivers(easy)))
        elif not pend and getattr(self, "_drivers_done", None): self._band("y", "Falta reiniciar o PC", "O driver novo já foi instalado e entra em uso no próximo reinício.", again)
        elif not pend and stuck: self._band("y", f"O Windows não tem driver para {_count(len(stuck), 'peça', 'peças')}", "O resto está em dia. Veja abaixo onde procurar.", again)
        elif not pend: self._band("g", "Seus drivers estão em dia", "Nenhuma peça tem versão mais nova no Windows Update.", again)
        else: self._band("y", "Há uma atualização que pede cuidado", "Leia antes de instalar.", again)
        def row(d, careful):
            name = d["name"] if len(d["name"]) <= 60 else d["name"][:58] + "…"
            text = f"Versão {d['av_ver']}, de {d['av_date'] or '—'}. A sua é de {d['cur_date'] or '—'}." + (f" Vale para {d['count']} dispositivos iguais." if d.get("count", 1) > 1 else "")
            see = self._act("Ver antes" if careful else "Detalhes", "caution" if careful else "ghost", lambda: self.show_driver_details(d))
            return name, text, [see] if careful else [see, self._act("Atualizar", "go", lambda: self.install_driver(d))]
        self._lanes([(1, [("g", "Pode atualizar", "Se der problema, use \"Reverter driver\" no Gerenciador de Dispositivos.", [row(d, False) for d in easy]),
                          ("y", "Pense antes", "BIOS e firmware: o PC não pode desligar durante a troca.", [row(d, True) for d in care]),
                          ("y", "Procure no site do fabricante", "O Diagnóstico achou erro nestas peças, e o Windows Update não tem driver para elas.",
                           [(x["name"], f"{x['why']} Procure o driver no site da marca do PC (notebook) ou da própria peça, pelo modelo. (código {x['code']})", [self._act("Ignorar", "ghost", lambda x=x: self.ignore_device(x))]) for x in stuck if x["kind"] == "driver"]),
                          ("y", "Provavelmente não é driver", "O Windows Update não tem driver para estes aparelhos. O mais comum é cabo, porta ou hub.",
                           [(x["name"], f"{x['why']} Se já testou outro cabo e outra porta, procure o driver USB (chipset) no site da marca do PC ou da placa-mãe. (código {x['code']})",
                             [self._act("Ignorar", "ghost", lambda x=x: self.ignore_device(x)), self._act("Ver os passos", "info", lambda x=x: (self.show("diagnostico"), self.fix_usb(x)))]) for x in stuck if x["kind"] == "usb"])])])
        hidden = getattr(self, "drivers_hidden", 0) if state == "ok" else 0
        if hidden:
            l = tk.Label(self.page.body, text=f"{_count(hidden, 'pacote do Windows Update ficou', 'pacotes do Windows Update ficaram')} de fora: são mais antigos que o driver já instalado, ou uma versão repetida do mesmo aparelho.",
                         bg=C["bg"], fg=C["faint"], font=(self.font, 9), justify="left"); l.pack(anchor="w", padx=34, pady=(6, 0)); self.fluid_wrap(l, self.page.body, margin=76)
        if pend and getattr(self, "_drivers_done", None): tk.Label(self.page.body, text=f"{_count(len(self._drivers_done), 'driver já instalado espera', 'drivers já instalados esperam')} você reiniciar o PC.", bg=C["bg"], fg=C["warn"], font=(self.font, 10, "bold")).pack(anchor="w", padx=34, pady=(8, 0))
        if pend and not busy: self.btn(self.page.body, *again).pack(anchor="w", padx=34, pady=(10, 0))
        tk.Frame(self.page.body, bg=C["bg"], height=24).pack()
        if state is None and not busy: self.root.after(360, self.scan_drivers)   # só lê

    def scan_drivers(self):
        def work():
            code,out=ps(DRIVER_SCAN_PS,timeout=300)
            if code!=0 and not out: raise RuntimeError("o Windows não retornou dados de drivers")
            if "@@ERR@@" in (out or ""): raise RuntimeError("o Windows Update não respondeu: "+out.split("@@ERR@@",1)[1].strip()[:200])
            if "@@DEV@@" not in (out or ""): raise RuntimeError("resposta de diagnóstico de drivers inválida")
            return build_driver_list(*parse_driver_scan(out or ""))
        def done(r,_e):
            self.drivers_state="ok" if r else "error"
            if r:
                waiting=getattr(self,"_drivers_done",())   # instalados que esperam o reinício: o Windows Update ainda lista
                self.drivers,self.drivers_hidden=[d for d in r[0] if d.get("title") not in waiting],r[1]
        self._run_bg("drvscan","drivers",work,done)

    def _driver_changed(self, title, reboot):
        """Driver instalado: tira da lista e marca para reler o que mostrava a peça antiga (Diagnóstico e Placa de vídeo)."""
        if reboot: self._drivers_done=getattr(self,"_drivers_done",set())|{title}
        self.drivers=[d for d in self.drivers if d.get("title")!=title]; self.devices_result=self.gpu_result=None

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
        self.btn(footer, "Atualizar agora", "caution" if driver_needs_care(d) else "go", lambda: (w.destroy(), self.install_driver(d)), big=True, pulse=True).pack(side="right", padx=(0, 12), pady=12)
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
                if st == "ok": self._driver_changed(d["title"], reboot); self.toast(f"Driver {d['name']} atualizado." + (" Reinicie o PC para terminar." if reboot else ""), "ok")
                else: self.ui(lambda: messagebox.showwarning(APP, f"Não foi possível instalar o driver agora.\n\n{msg}", parent=self.root))
            except Exception as ex:
                self.console(f"falha ao instalar driver: {ex}"); self.toast("Falha durante a instalação do driver.", "warn")
            finally:
                self.busy = False; self.set_status("Pronto.", 0); self.ui(self._reread, "drvscan", self.scan_drivers)
        threading.Thread(target=work, daemon=True).start()

    def update_all_drivers(self, pend):
        """pend vem agrupado por pacote (group_driver_updates): vários dispositivos iguais instalam uma vez só."""
        if self.busy or not pend: return
        if not messagebox.askyesno(APP,f"Instalar {len(pend)} atualizações de driver via Windows Update?\n\n"+"\n".join("• "+d["name"] for d in pend)
                                   +"\n\nDriver instalado não é desfeito pela Restauração do PC Turbo. Se der problema, use \"Reverter driver\" no Gerenciador de Dispositivos.",parent=self.root): return
        if not is_admin() and not SIM: self.elevate(); return
        self.busy=True; self.work_popup("Instalando drivers")
        if not self.console_visible: self.toggle_console()
        def work():
            okc=failc=0; need_reboot=False
            try:
                for idx,d in enumerate(pend,1):
                    self.set_status(f"Instalando {idx}/{len(pend)}: {d['name']}…",20+70*(idx-1)/max(1,len(pend)))
                    st, reboot, msg = install_driver_update(d.get("title") or "", self.console)
                    if st == "ok": self._driver_changed(d["title"], reboot); okc += 1; need_reboot = need_reboot or reboot
                    else: failc += 1
                self.set_status("Pronto.",0)
                self.toast(f"{okc} de {len(pend)} drivers instalados."+(f" {failc} falharam (veja o Registro)." if failc else "")+(" Reinicie o PC para terminar." if need_reboot else ""),"ok" if failc==0 and okc else "warn")
            except Exception as ex:
                self.console(f"falha na atualização em lote: {ex}"); self.toast("A atualização de drivers foi interrompida por um erro.","warn")
            finally:
                self.busy=False; self.set_status("Pronto.",0); self.ui(self._reread, "drvscan", self.scan_drivers)
        threading.Thread(target=work,daemon=True).start()

    def page_restauracao(self):
        self.header("Restauração", "Desfaça o que o PC Turbo mudou, uma coisa por vez ou tudo.")
        actions = JOURNAL.get_actions(); n = history_numbers(actions, 0)["undoable"]
        if n: self._band("g", f"Você pode voltar atrás em {_count(n, 'mudança', 'mudanças')}", "Escolha uma no histórico abaixo, ou desfaça todas de uma vez.", ("Desfazer tudo", "ghost", self.undo_all))
        else: self._band("g", "Nada para desfazer", "Quando o PC Turbo mudar algo, o caminho de volta aparece aqui.")
        texts = {"running": ("Em execução", C["warn"]), "completed": ("✓ Concluída", C["ok"]), "restored": ("Desfeita", C["dim"]), "partially_restored": ("Desfeita em parte", C["warn"]),
                 "interrupted": ("Interrompida", C["risk"]), "failed": ("Falhou", C["risk"]), "partial": ("Parcial", C["warn"]), "cancelled": ("Cancelada", C["dim"])}
        rows = []
        for a in actions[:12]:
            status, entries = a.get("status", "active"), int(a.get("entries") or 0); label, color = texts.get(status, ("Ativa", C["dim"])); controls = [self._done_label(label, color)]
            if status in ("failed", "partial", "partially_restored", "interrupted"): controls.append(self._act("Por que falhou?" if status == "failed" else "Ver o motivo", "info", lambda a=a: self.show_failure(a)))
            if status != "restored" and entries: controls.append(self._act("Desfazer", "ghost", lambda i=a.get("id"): self.undo_action(i)))
            try: when = datetime.fromisoformat(str(a.get("at"))[:19]).strftime("%d/%m/%Y às %H:%M")
            except ValueError: when = "—"
            rows.append((a.get("label", "Execução"), f"{when}, {_count(entries, 'mudança anotada', 'mudanças anotadas')}", controls))
        point = [("Ponto de restauração do Windows", "Uma cópia do estado do Windows, para voltar se algo der errado. Bom antes de mudanças grandes.", [self._act("Criar agora", "go", self.run_restore_point)])]
        self._lanes([(17, [("b", "Histórico", "O que o PC Turbo fez neste PC." + (f" Mostrando as 12 mais novas de {len(actions)}." if len(actions) > 12 else ""), rows)]),
                     (12, [("g", "Proteção extra", "Criado pelo próprio Windows.", point), ("b", "PC Turbo neste PC", f"Versão {VERSION}.", self._self_rows())])])
        tk.Frame(self.page.body, bg=C["bg"], height=30).pack()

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
                self.console(f'falha ao restaurar execução: {ex}'); self.toast('Falha ao restaurar a execução.','warn'); self._refresh_state(); self.ui(lambda:self._rerender('restauracao'))
            finally:
                self.busy=False
        threading.Thread(target=work,daemon=True).start()

    def _dialog(self, title="", bg=None, border=None, width=720, height=560):
        """Janela do programa como cartão arredondado sobre a tela, no lugar da janela quadrada do sistema.
        Devolve o frame de conteúdo e aceita os mesmos comandos de janela que o código já usa (title, geometry, minsize, grab_set...)."""
        bg = bg or C["bg"]; host = self.page.master
        card = Card(host, bg=bg, border=border or C["blue"], radius=18, pad=20, outer_bg=C["bg"]); w = card.content
        want = {"w": width, "h": height}
        def place(_e=None):
            if not card.winfo_exists(): return
            ww = max(360, min(round(want["w"] * TEXT_SCALE), host.winfo_width() - 36))
            hh = max(220, min(round(want["h"] * TEXT_SCALE), host.winfo_height() - 36))
            card.place(relx=0.5, rely=0.5, anchor="center", width=ww, height=hh)
        def geometry(spec=None):
            m = re.match(r"(\d+)x(\d+)", str(spec or ""))
            if m: want["w"], want["h"] = int(m.group(1)), int(m.group(2)); place()
        gone = {"x": False}
        def destroy_(*a, **k):
            if gone["x"]: return
            gone["x"] = True
            try: card.destroy()
            except tk.TclError: pass
        noop = lambda *a, **k: None
        for name, fn in (("title", noop), ("transient", noop), ("protocol", noop), ("attributes", noop),
                         ("minsize", noop), ("maxsize", noop), ("resizable", noop), ("iconbitmap", noop),
                         ("geometry", geometry), ("destroy", destroy_)):
            setattr(w, name, fn)
        place(); self._keep_fit("dialog", place); card.lift()
        try: card.grab_set()
        except tk.TclError: pass
        w.bind("<Escape>", lambda _e: destroy_(), add="+")
        return w

    def _detail_shell(self, title, border=None):
        w = self._dialog(title, bg=C["detail"], border=border or C["blue"], width=760, height=640)
        footer = tk.Frame(w, bg=C["sidebar"], height=66)
        self._dock_footer(footer); footer.pack_propagate(False)
        scroll = Scrollable(w, C["detail"], slim=True); scroll.pack(fill="both", expand=True)
        return w, scroll.body, footer

    def _sec(self, parent, title, accent=None):
        tk.Label(parent, text=title, bg=C["detail"], fg=accent or C["ember"], font=(self.font, 11, "bold")).pack(anchor="w", padx=30, pady=(18, 6))

    def _bullets(self, parent, items, mark="—", color=None):
        box=Card(parent,bg=C["detail"],border=C["border"],hover_border=None,pad=12,outer_bg=C["detail"])
        box.pack(fill="x",padx=30,pady=(2,5))
        for item in items:
            line=tk.Frame(box.content,bg=C["detail"]); line.pack(anchor="w",fill="x",pady=2)
            tk.Label(line,text=mark,bg=C["detail"],fg=color or C["faint"],font=(self.font,10,"bold")).pack(side="left",anchor="n")
            text=tk.Label(line,text=item,bg=C["detail"],fg=C["text"],font=(self.font,10),wraplength=600,justify="left"); text.pack(side="left",padx=8)
            self.fluid_wrap(text,line,margin=44)

    def _paragraph(self,parent,text,color=None):
        box=Card(parent,bg=C["detail"],border=C["border"],hover_border=None,pad=13,outer_bg=C["detail"])
        box.pack(fill="x",padx=30,pady=(2,5))
        tk.Label(box.content,text=text,bg=C["detail"],fg=color or C["dim"],font=(self.font,10),wraplength=640,justify="left").pack(anchor="w")
        self.fluid_wrap(box.content.winfo_children()[0],box.content,margin=6)

    def _mono(self,parent,lines):
        box=Card(parent,bg="#252E38",border=C["border"],hover_border=None,pad=0,outer_bg=C["detail"])
        box.pack(fill="x",padx=30,pady=(4,5))
        text="\n".join(lines)
        widget=tk.Text(box.content,bg="#252E38",fg=C["text"],bd=0,highlightthickness=0,font=("Consolas",9),height=min(20,max(2,text.count("\n")+1)),wrap="none",padx=14,pady=12)
        widget.insert("1.0",text); widget.configure(state="disabled"); widget.pack(fill="both",expand=True)

    def show_failure(self, action):
        """Explica em português por que uma execução do histórico falhou e o que fazer."""
        w, body, footer = self._detail_shell("Por que falhou")
        tk.Label(body, text=action.get("label", "Execução"), bg=C["detail"], fg=C["text"], font=(self.font, 16, "bold"), wraplength=690, justify="left").pack(anchor="w", padx=30, pady=(24, 4))
        try: when = datetime.fromisoformat(str(action.get("at"))).strftime("%d/%m/%Y às %H:%M")
        except ValueError: when = ""
        if when: tk.Label(body, text=when, bg=C["detail"], fg=C["dim"], font=(self.font, 10)).pack(anchor="w", padx=30)
        failures = action_failures(action, JOURNAL.actions)
        for f in failures:
            if len(failures) > 1 or f["title"] != action.get("label"):
                tk.Label(body, text=f["title"], bg=C["detail"], fg=C["text"], font=(self.font, 12, "bold"), wraplength=690, justify="left").pack(anchor="w", padx=30, pady=(22, 0))
            self._sec(body, "O que aconteceu", C["risk"]); self._paragraph(body, f["why"], C["text"])
            self._sec(body, "O que fazer", C["ok"]); self._paragraph(body, f["fix"], C["text"])
            if f["details"]: self._sec(body, "Mensagem original do erro", C["dim"]); self._mono(body, f["details"])
        tk.Frame(body, bg=C["detail"], height=20).pack()
        self.btn(footer, "Fechar", "ghost", w.destroy, big=True).pack(side="right", padx=12, pady=12)
        w.bind("<Escape>", lambda _e: w.destroy())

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
        self.btn(footer, "Aplicar agora", self.SAFETY_BTN[task_safety(task, has_battery())], lambda: (w.destroy(), self.run_tasks([task])), big=True, pulse=True).pack(side="right", padx=(0, 12), pady=12)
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
        title=label or (tasks[0].title if len(tasks)==1 else f'{len(tasks)} ajustes'); before={}; after={}; results=[]; why_failed=[]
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
                n0=len(JOURNAL.entries); notes=[]
                def log(line,notes=notes): self.console(line); notes.append(line)
                try: ok,msg=t.apply(log)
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
                if not ok: why_failed.append({'title':t.title,'msg':msg,'log':[n for n in notes if n.startswith(('falhou','atenção'))][:40]})
            after=collect_system_metrics(); failures=[r for r in results if not r[1]]; status='completed' if not failures else ('partial' if len(failures)<len(results) else 'failed')
            body=results[0][2] if len(results)==1 else f'{len(results)-len(failures)} de {len(results)} ajustes concluídos.'
            if failures: body+='\nNão concluídos:\n'+'\n'.join('• '+t.title for t,_,_,_ in failures)
            if label==ONE_CLICK_LABEL: save_settings(last_one_click={'at':datetime.now().isoformat(timespec='seconds'),'ok':len(results)-len(failures),'total':len(results)})
            JOURNAL.end_action(action_id,status,body); JOURNAL.update_action(action_id,before=before,after=after,failures=why_failed); self.last_result={'title':title,'results':results,'before':before,'after':after,'action_id':action_id}
            self._refresh_state()
            # Re-renderiza a página atual: a otimização recém-aplicada sai de "Disponível"
            # imediatamente e passa a mostrar "✓ Aplicado", sem exigir novo diagnóstico.
            current_page = getattr(self, "current_page", "painel")
            self.ui(lambda page=current_page: self.show(page))
            self.ui(self._render_overview_data)
            self.ui(lambda:self.show_operation_result(title,results,before,after,action_id))
        except Exception as ex:
            self.console(f'erro inesperado na operação: {ex}'); JOURNAL.end_action(action_id,'failed',str(ex)); self.toast('A operação terminou com um erro inesperado. Consulte o Registro.','warn')
            self._refresh_state(); self.ui(lambda: self._rerender(self.current_page))   # parte pode ter sido aplicada
        finally:
            self.set_status('Pronto.',0); self.busy=False
            if label==ONE_CLICK_LABEL: self.ui(self._one_click_finish)

    def show_operation_result(self,title,results,before,after,action_id=None):
        w=self._dialog('Resultado da operação', bg=C['bg'], border=C['blue'], width=820, height=650)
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
        if action_id and okc: self.btn(footer,'Desfazer tudo' if title==ONE_CLICK_LABEL or okc>1 else 'Desfazer','ghost',lambda aid=action_id:(w.destroy(),self.undo_action(aid)),big=True).pack(side='left',padx=12,pady=12)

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
                self.console(f'falha ao restaurar histórico: {ex}'); self.toast('Falha ao restaurar o histórico.','warn'); self._refresh_state(); self.ui(lambda:self._rerender('restauracao'))
            finally:
                self.busy=False
        threading.Thread(target=work,daemon=True).start()


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
