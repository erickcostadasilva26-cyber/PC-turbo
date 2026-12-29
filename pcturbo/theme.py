# -*- coding: utf-8 -*-
"""Paleta, tema escuro (ou alto contraste do Windows), tamanho do texto e grupos do menu."""
from .core import *  # noqa: F401,F403
from .system import *  # noqa: F401,F403
from .tasks import *  # noqa: F401,F403
from .diagnostics import *  # noqa: F401,F403
from .inventory import *  # noqa: F401,F403

# --------------------------------------------------------------------------
# Interface
# --------------------------------------------------------------------------
C = {
    # Cor tem significado: verde melhora, azul só olha (e marca onde o usuário está), amarelo pede para pensar antes,
    # vermelho é problema ou o que não dá para desfazer. Contraste AA (≥4,5:1) checado.
    "bg": "#0F0F23", "sidebar": "#0A0A1A", "surface": "#1E1C35", "raised": "#27273B",
    "border": "#34305A", "text": "#E2E8F0", "dim": "#94A3B8", "faint": "#8391A7",
    "primary": "#4EA8FF", "secondary": "#8CC6FF",
    "ember": "#4EA8FF", "ember_hi": "#7CC0FF", "blue": "#4EA8FF", "ok": "#35C77F",
    "ok_hi": "#4ADE9F", "warn": "#FFC246", "risk": "#FF5F56", "detail": "#202832",
    "hero_blue": "#173B5C", "hero_blue_hi": "#2B8DCC",
    "hero_purple": "#30204D", "hero_purple_hi": "#8E67D6",
}
# --------------------------------------------------------------------------
# Tema (só escuro; alto contraste do Windows para acessibilidade) e tamanho do texto
# --------------------------------------------------------------------------
# O desenho é feito uma vez, no escuro (C acima). O PC Turbo não tem tema claro, por decisão de design.
# No alto contraste as cores são traduzidas na hora em que chegam ao Tk; o código continua lendo e escrevendo as cores originais.
import colorsys

def _reg_dword(path, name):
    if not IS_WIN: return None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k: return int(winreg.QueryValueEx(k, name)[0])
    except (OSError, ValueError): return None

def windows_high_contrast():
    """(ligado, cores do sistema) pelo SystemParametersInfo; as cores vêm do tema de contraste escolhido no Windows."""
    if not IS_WIN: return False, {}
    try:
        class HC(ctypes.Structure): _fields_ = [("cbSize", ctypes.c_uint), ("dwFlags", ctypes.c_uint), ("lpszDefaultScheme", ctypes.c_wchar_p)]
        hc = HC(); hc.cbSize = ctypes.sizeof(HC)
        if not ctypes.windll.user32.SystemParametersInfoW(0x0042, hc.cbSize, ctypes.byref(hc), 0) or not (hc.dwFlags & 1): return False, {}
        def sys_color(i):
            v = ctypes.windll.user32.GetSysColor(i); return f"#{v & 0xFF:02X}{(v >> 8) & 0xFF:02X}{(v >> 16) & 0xFF:02X}"
        return True, {"window": sys_color(5), "text": sys_color(8), "highlight": sys_color(13), "hightext": sys_color(14), "gray": sys_color(17)}
    except Exception: return False, {}

def detect_theme():
    """'dark' ou 'contrast' (alto contraste do Windows ligado). Sempre escuro, mesmo com o Windows no tema claro."""
    forced = (os.environ.get("PCTURBO_THEME") or SETTINGS.get("theme") or "auto").lower()
    hc_on, hc_colors = windows_high_contrast()
    if forced == "contrast" or (forced == "auto" and hc_on): return "contrast", hc_colors
    return "dark", {}

def detect_text_scale():
    """Tamanho do texto do Windows (Acessibilidade > Tamanho do texto), de 1,0 a 1,5. Acima disso as telas não cabem."""
    v = os.environ.get("PCTURBO_TEXT_SCALE") or _reg_dword(r"Software\Microsoft\Accessibility", "TextScaleFactor")
    try: return max(1.0, min(1.5, float(v) / 100))
    except (TypeError, ValueError): return 1.0

_BORDER_COLORS = {"#34305A"}   # C["border"]

def theme_color(c, theme, hc=None):
    """Traduz uma cor do desenho escuro para o tema pedido. Branco puro (texto sobre o vermelho) fica como está."""
    if theme != "contrast" or not isinstance(c, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", c): return c
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, sat = colorsys.rgb_to_hls(r, g, b)
    hc = {"window": "#000000", "text": "#FFFFFF", "highlight": "#1AEBFF", "hightext": "#000000", "gray": "#3FF23F", **(hc or {})}
    if c.upper() == "#FFFFFF": return hc["hightext"]             # branco só aparece sobre o destaque (botões)
    if c.upper() in _BORDER_COLORS: return hc["text"]            # bordas precisam aparecer no alto contraste
    if l < 0.4: return hc["window"]
    if l > 0.6 or sat < 0.35: return hc["text"]
    return hc["highlight"]

THEME, HC_COLORS = detect_theme()
TEXT_SCALE = detect_text_scale()
SIDEBAR_W = round(238 * TEXT_SCALE)   # o menu cresce junto com o texto, senão os nomes são cortados
_COLOR_OPTS = {"bg", "background", "fg", "foreground", "activebackground", "activeforeground", "highlightbackground", "highlightcolor",
               "insertbackground", "selectbackground", "selectforeground", "selectcolor", "troughcolor", "disabledforeground",
               "readonlybackground", "fill", "outline", "activefill", "activeoutline", "disabledfill"}
_TO_SCREEN, _FROM_SCREEN = {}, {}

def _screen_color(c):
    if not isinstance(c, str) or not c.startswith("#"): return c
    k = c.upper()
    if k not in _TO_SCREEN:
        out = theme_color(c, THEME, HC_COLORS); _TO_SCREEN[k] = out; _FROM_SCREEN.setdefault(out.upper(), c)
    return _TO_SCREEN[k]

def _scale_font(f):
    if TEXT_SCALE == 1.0 or not isinstance(f, tuple) or len(f) < 2 or not isinstance(f[1], (int, float)): return f
    size = f[1]; scaled = round(abs(size) * TEXT_SCALE) * (1 if size >= 0 else -1)
    return (f[0], scaled) + tuple(f[2:])

def _theme_kw(d):
    if not d: return d
    d = dict(d)
    for k, v in d.items():
        if k in _COLOR_OPTS: d[k] = _screen_color(v)
        elif k == "font": d[k] = _scale_font(v)
    return d

def install_theme_layer():
    """Liga a tradução de cores e o tamanho do texto no Tk. No tema escuro com texto 100% não faz nada."""
    if THEME == "dark" and TEXT_SCALE == 1.0: return
    base_init = tk.BaseWidget.__init__
    def init(self, master, widgetName, cnf={}, kw={}, extra=()):
        base_init(self, master, widgetName, _theme_kw(cnf), _theme_kw(kw), extra)
    tk.BaseWidget.__init__ = init
    base_conf = tk.Misc.configure
    def configure(self, cnf=None, **kw):
        if isinstance(cnf, str): return base_conf(self, cnf)
        return base_conf(self, _theme_kw(cnf), **_theme_kw(kw))
    tk.Misc.configure = tk.Misc.config = configure
    base_cget = tk.Misc.cget
    def cget(self, key):
        v = base_cget(self, key)
        return _FROM_SCREEN.get(v.upper(), v) if isinstance(v, str) and v.startswith("#") else v
    tk.Misc.cget = tk.Misc.__getitem__ = cget
    base_create = tk.Canvas._create
    tk.Canvas._create = lambda self, itemType, args, kw: base_create(self, itemType, args, _theme_kw(kw))
    base_item = tk.Canvas.itemconfigure
    def itemconfigure(self, tagOrId, cnf=None, **kw):
        if isinstance(cnf, str): return base_item(self, tagOrId, cnf)
        return base_item(self, tagOrId, _theme_kw(cnf), **_theme_kw(kw))
    tk.Canvas.itemconfigure = tk.Canvas.itemconfig = itemconfigure
    base_icget = tk.Canvas.itemcget
    def itemcget(self, tagOrId, option):
        v = base_icget(self, tagOrId, option)
        return _FROM_SCREEN.get(v.upper(), v) if isinstance(v, str) and v.startswith("#") else v
    tk.Canvas.itemcget = itemcget
    base_tag = tk.Text.tag_configure
    tk.Text.tag_configure = tk.Text.tag_config = lambda self, tagName, cnf=None, **kw: base_tag(self, tagName, _theme_kw(cnf), **_theme_kw(kw))
    base_font = tkfont.Font.__init__
    def font_init(self, root=None, font=None, name=None, exists=False, **options):
        if "size" in options and isinstance(options["size"], (int, float)) and TEXT_SCALE != 1.0:
            options["size"] = round(abs(options["size"]) * TEXT_SCALE) * (1 if options["size"] >= 0 else -1)
        base_font(self, root, _scale_font(font) if isinstance(font, tuple) else font, name, exists, **options)
    tkfont.Font.__init__ = font_init

install_theme_layer()

def _mix_hex(h, other="#FFFFFF", t=0.22):
    a = [int(h[i:i + 2], 16) for i in (1, 3, 5)]; b = [int(other[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))

def apply_custom_appearance():
    """Nome e cor escolhidos na tela Personalizar (valem ao iniciar). A pasta de dados NÃO muda com o nome."""
    global APP
    if CUSTOM.get("brand_name"): APP = CUSTOM["brand_name"]
    acc = CUSTOM.get("accent")
    # Laranja (até a 5.x) e vermelho (até a 6.6.1) eram o padrão, gravados sem o usuário escolher; não devem apagar o design novo.
    if acc and acc.upper() not in ("#FF7A2F", "#E11D48"):
        C["ember"] = C["primary"] = acc; C["ember_hi"] = _mix_hex(acc); C["secondary"] = _mix_hex(acc, t=0.38)

apply_custom_appearance()

LEVEL_COLOR = {"Seguro": C["ok"], "Avançado": C["warn"], "Risco": C["risk"]}
LEVEL_EXPLAIN = {
    "Seguro": "Ajuste seguro e reversível. Recomendado para qualquer pessoa usar.",
    "Avançado": "Ajuste mais técnico. Funciona bem, mas é mais indicado para quem já conhece o Windows.",
    "Risco": "Pode causar instabilidade em alguns computadores. Vale ler os detalhes antes de aplicar.",
}

# Ícones PNG fornecidos pelo usuário, embutidos no programa para distribuição em EXE.


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
