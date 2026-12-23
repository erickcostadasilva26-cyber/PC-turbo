# -*- coding: utf-8 -*-
"""Ícone do PC Turbo ao lado do relógio do Windows (Shell_NotifyIcon), sem biblioteca extra.
Roda numa thread com a própria fila de mensagens do Windows; as ações vão para a fila do Tk por `ui`."""
import ctypes, threading
from ctypes import wintypes

LRESULT = ctypes.c_ssize_t
WNDPROC = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
WM_DESTROY, WM_CLOSE, WM_NULL, WM_APP = 0x0002, 0x0010, 0x0000, 0x8000
WM_LBUTTONUP, WM_LBUTTONDBLCLK, WM_RBUTTONUP = 0x0202, 0x0203, 0x0205
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO = 0x1, 0x2, 0x4, 0x10
CALLBACK = WM_APP + 1


class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON), ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH),
                ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT), ("uFlags", wintypes.UINT),
                ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HICON), ("szTip", wintypes.WCHAR * 128),
                ("dwState", wintypes.DWORD), ("dwStateMask", wintypes.DWORD), ("szInfo", wintypes.WCHAR * 256),
                ("uVersion", wintypes.UINT), ("szInfoTitle", wintypes.WCHAR * 64), ("dwInfoFlags", wintypes.DWORD),
                ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", wintypes.HICON)]


class TrayIcon:
    # shortcut: se o Explorer reiniciar, o ícone some até o PC Turbo abrir de novo; tratar "TaskbarCreated" se alguém reclamar.
    """items: [(texto, função) ou None para separador]. Clique esquerdo chama on_open; direito abre o menu."""

    def __init__(self, tip, ico_path, on_open, items, ui):
        self.tip, self.ico_path, self.on_open, self.items, self.ui = tip, ico_path, on_open, items, ui
        self.hwnd = None; self._thread = None; self.error = ""; self._pending = None; self._on_fail = None

    @property
    def running(self):
        return bool(self._thread and self._thread.is_alive())

    def start(self, on_fail=None):
        """Não espera o ícone ficar pronto: criar a janela pode mandar mensagem para a janela do Tk,
        e se a thread do Tk estivesse parada esperando, as duas travariam. Se falhar, chama on_fail pela fila do Tk."""
        if self.running: return
        self._on_fail = on_fail
        self._thread = threading.Thread(target=self._loop, name="bandeja", daemon=True); self._thread.start()

    def stop(self):
        if self.hwnd: ctypes.windll.user32.PostMessageW(self.hwnd, WM_CLOSE, 0, 0)

    def balloon(self, title, text):
        """Aviso do Windows saindo do ícone (some sozinho). Antes do ícone existir, fica guardado e sai quando ele aparecer."""
        if not self.hwnd: self._pending = (title, text); return
        nid = self._nid(NIF_INFO); nid.szInfoTitle = title[:63]; nid.szInfo = text[:255]
        ctypes.windll.shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))

    def _nid(self, flags):
        nid = NOTIFYICONDATAW(); nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW); nid.hWnd = self.hwnd; nid.uID = 1; nid.uFlags = flags
        return nid

    def _menu(self):
        u = ctypes.windll.user32
        menu = u.CreatePopupMenu()
        for i, it in enumerate(self.items):
            if it is None: u.AppendMenuW(menu, 0x800, 0, None)
            else: u.AppendMenuW(menu, 0, 100 + i, it[0])
        pt = wintypes.POINT(); u.GetCursorPos(ctypes.byref(pt)); u.SetForegroundWindow(self.hwnd)
        cmd = u.TrackPopupMenu(menu, 0x0100 | 0x0002, pt.x, pt.y, 0, self.hwnd, None)   # TPM_RETURNCMD | TPM_RIGHTBUTTON
        u.PostMessageW(self.hwnd, WM_NULL, 0, 0); u.DestroyMenu(menu)
        if cmd >= 100 and self.items[cmd - 100]: self.ui(self.items[cmd - 100][1])

    def _loop(self):
        u, s, k = ctypes.windll.user32, ctypes.windll.shell32, ctypes.windll.kernel32
        u.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]; u.DefWindowProcW.restype = LRESULT
        u.CreateWindowExW.restype = wintypes.HWND
        u.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                      ctypes.c_int, wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p]
        u.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        u.DestroyWindow.argtypes = [wintypes.HWND]; u.SetForegroundWindow.argtypes = [wintypes.HWND]
        u.LoadImageW.restype = wintypes.HANDLE
        u.TrackPopupMenu.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND, ctypes.c_void_p]
        u.CreatePopupMenu.restype = wintypes.HMENU
        u.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
        u.DestroyMenu.argtypes = [wintypes.HMENU]
        u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]

        def proc(hwnd, msg, wp, lp):
            if msg == CALLBACK:
                ev = lp & 0xFFFF
                if ev in (WM_LBUTTONUP, WM_LBUTTONDBLCLK): self.ui(self.on_open)
                elif ev == WM_RBUTTONUP: self._menu()
                return 0
            if msg == WM_CLOSE: u.DestroyWindow(hwnd); return 0
            if msg == WM_DESTROY:
                s.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self._nid(0))); u.PostQuitMessage(0); return 0
            return u.DefWindowProcW(hwnd, msg, wp, lp)

        self._proc = WNDPROC(proc)   # guardado: se o Python soltar a função, o Windows chama memória inválida
        k.GetModuleHandleW.restype = wintypes.HMODULE; hinst = k.GetModuleHandleW(None)
        wc = WNDCLASSW(); wc.lpfnWndProc = self._proc; wc.hInstance = hinst; wc.lpszClassName = "PCTurboBandeja"
        u.RegisterClassW(ctypes.byref(wc))   # falha na segunda vez (classe já existe) e tudo bem
        self.hwnd = u.CreateWindowExW(0, "PCTurboBandeja", "PC Turbo", 0, 0, 0, 0, 0, None, None, hinst, None)
        if not self.hwnd:
            self.error = f"CreateWindowExW falhou (erro {k.GetLastError()})"
            if self._on_fail: self.ui(self._on_fail)
            return
        icon = u.LoadImageW(None, self.ico_path, 1, 16, 16, 0x10) if self.ico_path else None   # IMAGE_ICON, LR_LOADFROMFILE
        if not icon:
            u.LoadIconW.restype = wintypes.HICON; icon = u.LoadIconW(None, ctypes.c_void_p(32512))   # ícone padrão de programa
        nid = self._nid(NIF_MESSAGE | NIF_ICON | NIF_TIP); nid.uCallbackMessage = CALLBACK; nid.hIcon = icon; nid.szTip = self.tip[:127]
        s.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
        if self._pending: self.balloon(*self._pending); self._pending = None
        msg = wintypes.MSG()
        u.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
        while True:
            r = u.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if r <= 0: break
            u.TranslateMessage(ctypes.byref(msg)); u.DispatchMessageW(ctypes.byref(msg))
        if r < 0: self.error = f"fila de mensagens falhou (erro {k.GetLastError()})"
        self.hwnd = None
