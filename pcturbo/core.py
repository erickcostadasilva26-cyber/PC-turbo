# -*- coding: utf-8 -*-
"""Base: constantes, comandos do Windows (run/ps), registro, histórico (Journal), favoritos e preferências."""

import contextlib
import ctypes
import fnmatch
import hashlib
import hmac
import itertools
import locale
import json
import math
import ntpath
import os
import platform
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import uuid
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
import tkinter.font as tkfont
import difflib
import unicodedata
from datetime import datetime, timezone

try:
    import winsound
except ImportError:
    winsound = None

APP = "PC Turbo"
VERSION = "6.7.8"
IS_WIN = platform.system() == "Windows"
SIM = not IS_WIN

if IS_WIN:
    import winreg

def play_click_feedback():
    """Feedback curto do Windows, sem bloquear a interface nem baixar áudio."""
    if not IS_WIN or winsound is None:
        return
    def worker():
        try:
            winsound.PlaySound("SystemDefault", winsound.SND_ALIAS | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except Exception:
            pass
    threading.Thread(target=worker, daemon=True).start()

CREATE_NO_WINDOW = 0x08000000 if IS_WIN else 0

# O PC Turbo não precisa de uma janela de terminal visível.
if IS_WIN:
    try:
        ctypes.windll.kernel32.FreeConsole()
    except Exception:
        pass

if IS_WIN:
    from ctypes import wintypes

# --------------------------------------------------------------------------
# Programas do Windows pelo caminho completo. Só pelo nome, o Windows procura antes na pasta do PC Turbo e nas do usuário:
# um programa comum deixaria lá um "powershell.exe" falso, e ele rodaria como administrador.
# --------------------------------------------------------------------------
def _system_dir():
    """C:\\Windows\\System32, perguntado ao Windows (a variável SystemRoot pode ser trocada pelo usuário)."""
    if not IS_WIN: return ""
    buf = ctypes.create_unicode_buffer(260); ctypes.windll.kernel32.GetSystemDirectoryW(buf, 260)
    return buf.value

SYSTEM_DIR = _system_dir()
if IS_WIN:   # estas variáveis fazem o PowerShell carregar uma DLL escolhida por quem as criou
    for _k in list(os.environ):
        if _k.upper().startswith(("COR_", "CORECLR_", "COMPLUS_")): os.environ.pop(_k, None)

def tool_path(name):
    """Caminho completo de um programa que vem com o Windows. Não achou: FileNotFoundError (nunca cai na busca pelo nome)."""
    if not IS_WIN or os.path.isabs(name): return name
    exe = name if name.lower().endswith(".exe") else name + ".exe"
    for folder in (SYSTEM_DIR, os.path.join(SYSTEM_DIR, "WindowsPowerShell", "v1.0"), os.path.dirname(SYSTEM_DIR)):
        if os.path.isfile(os.path.join(folder, exe)): return os.path.join(folder, exe)
    raise FileNotFoundError(name)

def winget_link_target(raw):
    """O winget.exe do usuário é um atalho especial (APPEXECLINK) para o pacote da Microsoft. Lê os bytes dele e devolve o .exe
    de destino, ou "" se não for o winget verdadeiro. O destino fica em Program Files\\WindowsApps, onde nem administrador grava."""
    if len(raw) < 12 or struct.unpack_from("<I", raw)[0] != 0x8000001B: return ""
    parts = raw[12:8 + struct.unpack_from("<H", raw, 4)[0]].decode("utf-16-le", "replace").split("\0")
    if len(parts) < 3 or parts[0].lower() != "microsoft.desktopappinstaller_8wekyb3d8bbwe": return ""
    target = ntpath.normpath(parts[2]); drive = ntpath.splitdrive(SYSTEM_DIR)[0] or "C:"
    root = drive + r"\Program Files\WindowsApps\Microsoft.DesktopAppInstaller_"
    return target if target.lower().startswith(root.lower()) and target.lower().endswith(".exe") else ""

@contextlib.contextmanager
def _winget_path():
    """winget.exe conferido e preso (ninguém consegue trocar o arquivo) enquanto o comando roda."""
    k32 = ctypes.WinDLL("kernel32"); k32.CreateFileW.restype = ctypes.c_void_p
    k32.CreateFileW.argtypes = [ctypes.c_wchar_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
    k32.DeviceIoControl.argtypes = [ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p]
    k32.CloseHandle.argtypes = [ctypes.c_void_p]; invalid = ctypes.c_void_p(-1).value
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        path = os.path.join(folder.strip('"'), "winget.exe")
        if not os.path.isabs(path): continue
        for access in (0x80000000, 0):   # GENERIC_READ prende o arquivo; sem essa permissão, só lê o atalho e abre direto o destino protegido
            h = k32.CreateFileW(path, access, 1, None, 3, 0x02200000, None)   # FILE_SHARE_READ, OPEN_EXISTING, o próprio atalho (não o destino)
            if h in (None, invalid): continue
            try:
                buf = ctypes.create_string_buffer(16384); n = wintypes.DWORD()
                ok = k32.DeviceIoControl(h, 0x900A8, None, 0, buf, len(buf), ctypes.byref(n), None)   # FSCTL_GET_REPARSE_POINT
                target = winget_link_target(buf.raw[:n.value]) if ok else ""
                if target: yield path if access else target; return
            finally: k32.CloseHandle(h)
            break
    raise FileNotFoundError("winget")

def _is_link(path):
    """Link simbólico ou junção. O PC Turbo roda como administrador: seguir um deles mexeria em arquivos de outro lugar."""
    try: st = os.lstat(path)
    except OSError: return True
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & 0x400)   # FILE_ATTRIBUTE_REPARSE_POINT

# --------------------------------------------------------------------------
# Conta de origem. Quando um usuário padrão digita a senha de OUTRO administrador no UAC,
# o processo elevado enxerga o HKCU, o TEMP e o AppData desse administrador, não de quem está
# usando o PC. A instância não elevada passa os dados da conta de origem; a elevada redireciona
# HKCU para HKEY_USERS\<SID de origem> e usa as pastas da conta de origem.
# --------------------------------------------------------------------------
ORIGIN_KEYS = ("sid", "profile", "localappdata", "temp")
SID_RE = re.compile(r"S-1-5-21(-\d+){4}")

def current_user_sid():
    if not IS_WIN: return ""
    try:
        p = subprocess.run([tool_path("whoami"), "/user", "/fo", "csv", "/nh"], capture_output=True, stdin=subprocess.DEVNULL,
                           timeout=10, creationflags=CREATE_NO_WINDOW)
        m = re.search(r'"(S-1-5-[0-9-]+)"', p.stdout.decode("utf-8", "replace"))
        return m.group(1) if m else ""
    except Exception: return ""

def parse_origin(argv):
    out = {}
    for a in argv:
        for k in ORIGIN_KEYS:
            pre = f"--origin-{k}="
            if isinstance(a, str) and a.startswith(pre): out[k] = a[len(pre):]
    return out

def valid_origin(o):
    """Os argumentos vêm da nossa própria reabertura, mas são validados como entrada externa."""
    if not SID_RE.fullmatch(o.get("sid", "")): return False
    paths = [o.get(k, "") for k in ("profile", "localappdata", "temp")]
    if not all(p and os.path.isabs(p) and os.path.isdir(p) for p in paths): return False
    prof = os.path.normcase(os.path.normpath(paths[0])).rstrip("\\/") + os.sep
    return all(os.path.normcase(os.path.normpath(p)).startswith(prof) for p in paths[1:])

def origin_args():
    """Argumentos que a instância não elevada passa para a elevada."""
    sid = current_user_sid()
    if not sid: return []
    vals = {"sid": sid, "profile": os.getenv("USERPROFILE", ""), "localappdata": os.getenv("LOCALAPPDATA", ""),
            "temp": tempfile.gettempdir()}
    return [f"--origin-{k}={v}" for k, v in vals.items() if v]

REDIRECT_SID = ""
ORIGIN = parse_origin(sys.argv[1:])
if IS_WIN and ORIGIN and valid_origin(ORIGIN) and ORIGIN["sid"] != current_user_sid():
    REDIRECT_SID = ORIGIN["sid"]
    os.environ.update(USERPROFILE=ORIGIN["profile"], LOCALAPPDATA=ORIGIN["localappdata"], TEMP=ORIGIN["temp"], TMP=ORIGIN["temp"])
    tempfile.tempdir = None


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD if IS_WIN else ctypes.c_uint32),
        ("dwMemoryLoad", wintypes.DWORD if IS_WIN else ctypes.c_uint32),
        ("ullTotalPhys", wintypes.ULARGE_INTEGER if IS_WIN else ctypes.c_uint64),
        ("ullAvailPhys", wintypes.ULARGE_INTEGER if IS_WIN else ctypes.c_uint64),
        ("ullTotalPageFile", wintypes.ULARGE_INTEGER if IS_WIN else ctypes.c_uint64),
        ("ullAvailPageFile", wintypes.ULARGE_INTEGER if IS_WIN else ctypes.c_uint64),
        ("ullTotalVirtual", wintypes.ULARGE_INTEGER if IS_WIN else ctypes.c_uint64),
        ("ullAvailVirtual", wintypes.ULARGE_INTEGER if IS_WIN else ctypes.c_uint64),
        ("sullAvailExtendedVirtual", wintypes.ULARGE_INTEGER if IS_WIN else ctypes.c_uint64),
    ]

def memory_status():
    """Retorna uso e memória física disponível sem executar processos externos."""
    if not IS_WIN:
        return {"load": None, "total_mb": 0, "available_mb": 0}
    try:
        st = _MEMORYSTATUSEX()
        st.dwLength = ctypes.sizeof(st)
        ok = ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
        if not ok:
            return None
        return {
            "load": int(st.dwMemoryLoad),
            "total_mb": int(st.ullTotalPhys // (1024 * 1024)),
            "available_mb": int(st.ullAvailPhys // (1024 * 1024)),
        }
    except Exception:
        return None

DATA_DIR = os.path.join(
    os.getenv("LOCALAPPDATA") or os.getenv("PROGRAMDATA") or tempfile.gettempdir(),
    "PC Turbo",
)
LOG_FILE = os.path.join(DATA_DIR, "pc_turbo.log")
# O histórico de desfazer diz ao PC Turbo (que roda como administrador) o que gravar no registro e em arquivos.
# Por isso ele fica numa pasta que só administrador altera, e cada entrada é assinada (ver Journal.entry_ok).
SECURE_DIR = os.path.join(os.getenv("PROGRAMDATA"), "PC Turbo") if os.getenv("PROGRAMDATA") else os.path.join(DATA_DIR, "seguro")
JOURNAL_FILE = os.path.join(SECURE_DIR, "journal.json")
FAVORITES_FILE = os.path.join(DATA_DIR, "favorites.json")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")
GAMES_FILE = os.path.join(DATA_DIR, "games.json")
STARTUP_ICON_CACHE = os.path.join(DATA_DIR, "startup-icons")

BTN_W, BTN_H = 104, 32
BTN_BIG_H = 40
FILE_LOCK = threading.RLock()

def no_links(*paths):
    """False se algum deles já existe e é link ou junção: gravar ali iria parar em outro lugar, com poder de administrador."""
    return not any(os.path.lexists(p) and _is_link(p) for p in paths)

def ensure_dirs():
    try: os.makedirs(DATA_DIR, exist_ok=True)
    except Exception: pass

LOG_MAX_BYTES = 2 * 1024 * 1024  # 2 MB

def _rotate_log_if_needed():
    """Evita que pc_turbo.log cresça sem limite ao longo de meses de uso."""
    try:
        if os.path.getsize(LOG_FILE) <= LOG_MAX_BYTES: return
        keep = LOG_MAX_BYTES // 2
        with open(LOG_FILE, "rb") as f:
            f.seek(-keep, os.SEEK_END)
            tail = f.read()
        with open(LOG_FILE, "wb") as f:
            f.write(b"[log truncado - historico mais antigo removido]\n" + tail)
    except (OSError, ValueError):
        pass

def write_log(text):
    ensure_dirs()
    if not no_links(DATA_DIR, LOG_FILE): return
    if os.path.exists(LOG_FILE): _rotate_log_if_needed()
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now():%d/%m/%Y %H:%M:%S}] {text}\n")
    except Exception: pass

def ease_out_cubic(t): return 1 - (1 - t) ** 3
# --------------------------------------------------------------------------
# Sistema & Registro
# --------------------------------------------------------------------------
def is_admin():
    if not IS_WIN: return False
    try: return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception: return False

def self_command():
    """Como reabrir este programa: (executável, argumentos, pasta de trabalho)."""
    exe = sys.executable
    if getattr(sys, "frozen", False): return exe, list(sys.argv[1:]), os.path.dirname(exe)
    # (os argumentos --origin-* já presentes seguem junto num reinício)
    pyw = os.path.join(os.path.dirname(exe), "pythonw.exe")   # sem janela de console
    if os.path.basename(exe).lower() == "python.exe" and os.path.exists(pyw): exe = pyw
    script = os.path.abspath(sys.argv[0])
    return exe, [script] + sys.argv[1:], os.path.dirname(script)

def relaunch_as_admin():
    """Reabre o programa com elevação (UAC), com caminho absoluto, pasta de trabalho correta e sem console."""
    if not IS_WIN: return False
    try:
        exe, args, workdir = self_command()
        args = [a for a in args if not a.startswith("--origin-")] + origin_args()
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, subprocess.list2cmdline(args), workdir, 1)
        return int(rc) > 32
    except Exception: return False

def decode_output(raw, encoding=None):
    """Decodifica a saída de um comando. O sfc.exe escreve UTF-16LE mesmo com stdout redirecionado;
    lido como cp1252 vira "S F C ..." com NULs. Também remove BOM (quebraria json.loads)."""
    if not raw: return ""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"): enc = "utf-16"
    elif len(raw) >= 4 and raw[1::2].count(0) > 0.8 * len(raw[1::2]): enc, raw = "utf-16-le", raw[:len(raw) // 2 * 2]
    elif encoding: enc = encoding
    else:   # powercfg, sc e outros escrevem na página de código do Prompt (850 no Windows em português), não na do Windows
        try: raw.decode("utf-8"); enc = "utf-8"
        except UnicodeDecodeError: enc = f"cp{ctypes.windll.kernel32.GetOEMCP()}" if IS_WIN else "cp850"
    try: text = raw.decode(enc, errors="replace")
    except LookupError: text = raw.decode("utf-8", errors="replace")
    return text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")

def run(args, timeout=90, encoding=None, env=None):
    if SIM: return 0, "[simulação] " + " ".join(str(a) for a in args)
    try:
        kw = {"creationflags": CREATE_NO_WINDOW} if IS_WIN else {}
        if env: kw["env"] = {**os.environ, **{k: str(v) for k, v in env.items()}}
        # stdin fechado: nenhum comando filho fica esperando entrada nem herda um handle inválido (app sem console).
        with _winget_path() if IS_WIN and args[0] == "winget" else contextlib.nullcontext(tool_path(args[0])) as exe:
            p = subprocess.run([exe, *args[1:]], capture_output=True, stdin=subprocess.DEVNULL, timeout=timeout, **kw)
        return p.returncode, (decode_output(p.stdout, encoding) + "\n" + decode_output(p.stderr, encoding)).strip()
    except subprocess.TimeoutExpired as e:
        # Timeout não deve parecer uma falha misteriosa nem deixar o usuário sem contexto.
        out = decode_output(e.stdout or b"", encoding)
        err = decode_output(e.stderr or b"", encoding)
        detail = (out + "\n" + err).strip()
        return -2, f"Tempo limite excedido ({timeout}s)." + (f" {detail}" if detail else "")
    except FileNotFoundError:
        return -1, f"Comando não encontrado: {args[0] if args else '(vazio)'}"
    except Exception as e: return -1, f"{type(e).__name__}: {e}"

def _spawn_as_user(cmdline, out_handle, in_handle):
    """Abre um comando com as permissões normais de quem está usando o PC: copia o token do Explorer, que nunca é administrador.
    Devolve (handle do processo, pid)."""
    class Startup(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("lpReserved", wintypes.LPWSTR), ("lpDesktop", wintypes.LPWSTR), ("lpTitle", wintypes.LPWSTR),
                    *[(n, wintypes.DWORD) for n in ("dwX", "dwY", "dwXSize", "dwYSize", "dwXCountChars", "dwYCountChars", "dwFillAttribute", "dwFlags")],
                    ("wShowWindow", wintypes.WORD), ("cbReserved2", wintypes.WORD), ("lpReserved2", ctypes.c_void_p),
                    ("hStdInput", wintypes.HANDLE), ("hStdOutput", wintypes.HANDLE), ("hStdError", wintypes.HANDLE)]
    class ProcInfo(ctypes.Structure):
        _fields_ = [("hProcess", wintypes.HANDLE), ("hThread", wintypes.HANDLE), ("dwProcessId", wintypes.DWORD), ("dwThreadId", wintypes.DWORD)]
    H, D, P = wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p
    k32, adv, u32 = (ctypes.WinDLL(n, use_last_error=True) for n in ("kernel32", "advapi32", "user32"))
    u32.GetShellWindow.restype = H; u32.GetWindowThreadProcessId.argtypes = [H, P]
    k32.OpenProcess.restype = H; k32.OpenProcess.argtypes = [D, wintypes.BOOL, D]; k32.CloseHandle.argtypes = [H]
    adv.OpenProcessToken.argtypes = [H, D, P]; adv.DuplicateTokenEx.argtypes = [H, D, P, ctypes.c_int, ctypes.c_int, P]
    adv.CreateProcessWithTokenW.argtypes = [H, D, wintypes.LPCWSTR, wintypes.LPWSTR, D, P, wintypes.LPCWSTR, P, P]
    pid = D(); u32.GetWindowThreadProcessId(u32.GetShellWindow(), ctypes.byref(pid))
    if not pid.value: raise OSError("o Explorer não está aberto")
    opened = []
    def need(ok):
        if not ok: raise ctypes.WinError(ctypes.get_last_error())
    try:
        proc = k32.OpenProcess(0x1000, False, pid.value); need(proc); opened.append(proc)   # PROCESS_QUERY_LIMITED_INFORMATION
        tok = H(); need(adv.OpenProcessToken(proc, 0x2, ctypes.byref(tok))); opened.append(tok.value)   # TOKEN_DUPLICATE
        dup = H(); need(adv.DuplicateTokenEx(tok, 0x18B, None, 2, 1, ctypes.byref(dup))); opened.append(dup.value)   # as permissões que o CreateProcessWithTokenW pede
        si = Startup(); si.cb = ctypes.sizeof(si); si.dwFlags = 0x101   # STARTF_USESTDHANDLES + janela escondida (wShowWindow 0)
        si.hStdInput, si.hStdOutput, si.hStdError = in_handle, out_handle, out_handle
        pi = ProcInfo(); line = ctypes.create_unicode_buffer(cmdline)
        need(adv.CreateProcessWithTokenW(dup, 0, None, line, CREATE_NO_WINDOW, None, SYSTEM_DIR, ctypes.byref(si), ctypes.byref(pi)))
        k32.CloseHandle(pi.hThread); return pi.hProcess, pi.dwProcessId
    finally:
        for h in opened: k32.CloseHandle(h)

def run_as_user(args, timeout=90, encoding=None):
    """Como run(), mas sem administrador. Só para o winget: ele se recusa a mexer como administrador em programa instalado só para o usuário.
    Passa pelo cmd porque o winget.exe é um atalho especial; os argumentos já vêm conferidos (WINGET_ID_RE e WINGET_ANY_ID_RE não deixam
    passar nenhum símbolo do cmd)."""
    if SIM: return 0, "[simulação] " + " ".join(str(a) for a in args)
    if re.search(r'[&|<>^%!"\r\n]', " ".join(args)): return -1, "Comando recusado"
    try:
        import msvcrt
        k32 = ctypes.WinDLL("kernel32")
        k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]; k32.CloseHandle.argtypes = [wintypes.HANDLE]
        k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
        with _winget_path() as exe, open(os.devnull, "rb") as nul:
            r, w = os.pipe(); chunks = []
            try:
                for fd in (w, nul.fileno()): os.set_handle_inheritable(msvcrt.get_osfhandle(fd), True)
                line = f'"{tool_path("cmd")}" /d /s /c ""{exe}" {subprocess.list2cmdline(args[1:])}"'
                proc, pid = _spawn_as_user(line, msvcrt.get_osfhandle(w), msvcrt.get_osfhandle(nul.fileno()))
            except BaseException: os.close(r); raise
            finally: os.close(w)   # senão a leitura abaixo nunca vê o fim
            def read():
                with open(r, "rb", 0) as f:
                    while part := f.read(65536): chunks.append(part)
            reader = threading.Thread(target=read, daemon=True); reader.start()
            try:
                late = k32.WaitForSingleObject(proc, int(timeout * 1000)) != 0
                if late: run(["taskkill", "/F", "/T", "/PID", str(pid)], timeout=30)
                code = wintypes.DWORD(); k32.GetExitCodeProcess(proc, ctypes.byref(code))
            finally: k32.CloseHandle(proc)
            reader.join(5)
        out = decode_output(b"".join(chunks), encoding).strip()
        return (-2, f"Tempo limite excedido ({timeout}s). {out}".strip()) if late else (code.value, out)
    except FileNotFoundError: return -1, f"Comando não encontrado: {args[0]}"
    except Exception as e: return -1, f"{type(e).__name__}: {e}"

# Sem isso o PowerShell escreve na página de código OEM e acentos ("João", "Conexão") chegam corrompidos.
# Módulos só da pasta do Windows: a lista normal começa em Documentos do usuário, onde um programa comum pode pôr um módulo falso.
PS_UTF8_PREFIX = "$env:PSModulePath=\"$PSHOME\\Modules\";try{[Console]::OutputEncoding=[System.Text.Encoding]::UTF8}catch{};"

def ps(script, timeout=90, env=None):
    """Roda PowerShell. Valor vindo de fora (nome de arquivo, tarefa, pacote, título) vai SEMPRE em `env`
    e é lido no script como $env:NOME. Nunca interpole esses valores no texto: o PowerShell também aceita
    aspas tipográficas (‘ ’) como delimitador, e escapar só o apóstrofo comum deixa passar injeção."""
    return run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command",
                PS_UTF8_PREFIX + script], timeout, encoding="utf-8", env=env)

HIVES = {}
if IS_WIN:
    HIVES = {"HKLM": winreg.HKEY_LOCAL_MACHINE, "HKCU": winreg.HKEY_CURRENT_USER, "HKCR": winreg.HKEY_CLASSES_ROOT, "HKU": winreg.HKEY_USERS}
KINDS = {"sz": 1, "expand": 2, "binary": 3, "dword": 4, "multi_sz": 7, "qword": 11}
KINDS_INV = {v:k for k,v in KINDS.items()}

def reg_set_raw(path, name, reg_type, value):
    if SIM: return True
    hive, sub = split_path(path)
    if hive not in HIVES: return False
    try:
        k = winreg.CreateKeyEx(HIVES[hive], sub, 0, winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY)
        try: winreg.SetValueEx(k, name, 0, int(reg_type), value)
        finally: winreg.CloseKey(k)
        return True
    except (OSError, TypeError, ValueError): return False

def reg_get_typed(path,name):
    if SIM: return False,None,None
    hive,sub=split_path(path)
    if hive not in HIVES: return False,None,None
    try:
        with winreg.OpenKey(HIVES[hive],sub,0,winreg.KEY_READ|winreg.KEY_WOW64_64KEY) as k:
            value,kind=winreg.QueryValueEx(k,name)
            return True,value,KINDS_INV.get(kind,kind)
    except (FileNotFoundError,OSError):
        return False,None,None

def split_path(path):
    hive, _, sub = path.partition("\\")
    hive = hive.upper()
    if hive == "HKCU" and REDIRECT_SID:   # HKCU da conta de quem usa o PC, não do admin que aprovou o UAC
        return "HKU", REDIRECT_SID + ("\\" + sub if sub else "")
    return hive, sub

def reg_get(path, name):
    if SIM: return False, None
    hive, sub = split_path(path)
    if hive not in HIVES: return False, None
    try:
        with winreg.OpenKey(HIVES[hive], sub, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            value, _ = winreg.QueryValueEx(k, name)
            return True, value
    except (FileNotFoundError, OSError): return False, None

def reg_set(path, name, kind, value):
    return reg_set_raw(path, name, KINDS.get(kind, KINDS["sz"]), value)

def reg_del_value(path, name):
    if SIM: return True
    hive, sub = split_path(path)
    if hive not in HIVES: return False
    try:
        with winreg.OpenKey(HIVES[hive], sub, 0, winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as k:
            winreg.DeleteValue(k, name)
        return True
    except OSError: return False

def reg_key_exists(path):
    if SIM: return False
    hive, sub = split_path(path)
    if hive not in HIVES: return False
    try:
        with winreg.OpenKey(HIVES[hive], sub, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY): return True
    except OSError: return False

def reg_subkeys(path):
    if SIM: return []
    hive, sub = split_path(path)
    if hive not in HIVES: return []
    out = []
    try:
        with winreg.OpenKey(HIVES[hive], sub, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            i = 0
            while True:
                try: out.append(winreg.EnumKey(k, i)); i += 1
                except OSError: break
    except OSError: pass
    return out

def reg_values(path):
    if SIM: return []
    hive, sub = split_path(path)
    if hive not in HIVES: return []
    out = []
    try:
        with winreg.OpenKey(HIVES[hive], sub, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            i = 0
            while True:
                try:
                    name, value, kind = winreg.EnumValue(k, i)
                    out.append({"name": name, "value": value, "kind": kind})
                    i += 1
                except OSError: break
    except OSError: pass
    return out

# --------------------------------------------------------------------------
# Diário & Favoritos & Config
# --------------------------------------------------------------------------
def _load_json_file(path, default):
    try:
        with FILE_LOCK, open(path,'r',encoding='utf-8') as f: return json.load(f)
    except (OSError,ValueError,TypeError): return default

def _save_json_file(path,data):
    ensure_dirs(); tmp=f'{path}.{uuid.uuid4().hex}.tmp'   # nome que não dá para adivinhar: ninguém deixa um link esperando
    if not no_links(os.path.dirname(path)): return False
    try:
        if os.path.normcase(os.path.dirname(path))==os.path.normcase(SECURE_DIR): os.makedirs(SECURE_DIR,exist_ok=True)   # histórico fica fora de DATA_DIR
        with FILE_LOCK:
            with open(tmp,'x',encoding='utf-8') as f: json.dump(data,f,ensure_ascii=False,indent=1)
            os.replace(tmp,path)
        return True
    except (OSError,TypeError,ValueError):
        try:
            if os.path.exists(tmp): os.remove(tmp)
        except OSError: pass
        return False

def _json_encode_value(value):
    if isinstance(value, bytes):
        return {"__pc_turbo_type__":"bytes","hex":value.hex()}
    if isinstance(value, bytearray):
        return {"__pc_turbo_type__":"bytes","hex":bytes(value).hex()}
    if isinstance(value, tuple):
        return [_json_encode_value(v) for v in value]
    if isinstance(value, list):
        return [_json_encode_value(v) for v in value]
    if isinstance(value, dict):
        return {str(k):_json_encode_value(v) for k,v in value.items()}
    return value

def _json_decode_value(value):
    if isinstance(value, dict) and value.get("__pc_turbo_type__")=="bytes":
        try: return bytes.fromhex(str(value.get("hex","")))
        except ValueError: return b""
    if isinstance(value, list): return [_json_decode_value(v) for v in value]
    if isinstance(value, dict): return {k:_json_decode_value(v) for k,v in value.items()}
    return value

_ADMINS, _SYSTEM, _USERS = "*S-1-5-32-544", "*S-1-5-18", "*S-1-5-32-545"

def lock_secure_dir(path=None):
    """Pasta só de administrador: dono = Administradores, a pasta com permissões próprias (sem herança) e cada arquivo
    herdando dela; usuários comuns só leem, e a chave nem isso. Devolve True se o Windows aceitou tudo."""
    path = path or SECURE_DIR
    if not IS_WIN or not is_admin(): return False
    try: os.makedirs(path, exist_ok=True)
    except OSError: return False
    def go(args, what):
        code, out = run(args, 90)
        if code != 0: write_log(f"pasta protegida: {what} falhou ({code}): {out[:300]}")
        return code == 0
    # Posse primeiro: arquivos de versões antigas podiam ter dono/permissões que nem o administrador mexia ("Acesso negado").
    # Sem /D: a resposta do aviso muda com o idioma do Windows.
    go(["takeown", "/F", path, "/A", "/R"], "tomar posse")
    # Só a pasta leva as permissões com (OI)(CI); arquivo não aceita essas marcas e ficava sem permissão nenhuma.
    ok = go(["icacls", path, "/inheritance:r", "/grant:r", f"{_ADMINS}:(OI)(CI)F", f"{_SYSTEM}:(OI)(CI)F", f"{_USERS}:(OI)(CI)RX", "/Q"], "permissões da pasta")
    for root_dir, dirs, files in os.walk(path):
        for name in dirs + files:
            ok = go(["icacls", os.path.join(root_dir, name), "/reset", "/Q"], f"herdar em {name}") and ok
    key = os.path.join(path, "journal.key")   # a chave nem leitura dá para usuário comum
    if os.path.isfile(key): ok = go(["icacls", key, "/inheritance:r", "/grant:r", f"{_ADMINS}:F", f"{_SYSTEM}:F", "/Q"], "permissões da chave") and ok
    return ok

_SIGN_SKIP = ("mac", "restored_at", "task")   # campos que mudam depois de gravada a entrada

def _svc_was_running(name):
    from .system import svc_running   # import tardio: system importa core
    return svc_running(name)=="Running"

def _refresh_user_settings(entries):
    """Mouse, animações e teclas de acessibilidade desfeitos: avisa o Windows, para valer sem sair da conta."""
    if any(str(e.get('key','')).upper().startswith('HKCU\\CONTROL PANEL') for e in entries):
        from .system import refresh_user_settings
        refresh_user_settings()

class Journal:
    """Histórico transacional e reversível do PC Turbo."""
    def __init__(self):
        self.entries=[]
        self.actions=[]
        self.current_action=None
        self._key=None
        self.load()

    def _mac_key(self):
        """Chave secreta do histórico (32 bytes ao lado dele). Só administrador lê: um programa comum não consegue forjar entradas."""
        kp=os.path.join(os.path.dirname(JOURNAL_FILE),"journal.key")
        if self._key and self._key[0] in (kp,"teste"): return self._key[1]   # "teste": chave fixa do self-test, sem tocar no disco
        try:
            with open(kp,"rb") as f: k=f.read()
        except FileNotFoundError:
            k=os.urandom(32)
            try:
                if os.path.normcase(os.path.dirname(kp))==os.path.normcase(SECURE_DIR): os.makedirs(SECURE_DIR,exist_ok=True)
                with open(kp,"xb") as f: f.write(k)
                if IS_WIN and os.path.normcase(os.path.dirname(kp))==os.path.normcase(SECURE_DIR):
                    run(["icacls",kp,"/inheritance:r","/grant:r",f"{_ADMINS}:F",f"{_SYSTEM}:F","/Q"],30)
            except FileExistsError:
                with open(kp,"rb") as f: k=f.read()
            except OSError: return None
        except OSError: return None
        self._key=(kp,k); return k

    def _mac(self,e):
        k=self._mac_key()
        if not k: return None
        body=json.dumps({x:v for x,v in e.items() if x not in _SIGN_SKIP},sort_keys=True,ensure_ascii=False,default=str)
        return hmac.new(k,body.encode("utf-8"),hashlib.sha256).hexdigest()

    def entry_ok(self,e):
        """A entrada foi gravada pelo PC Turbo e não mudou depois (só o PC Turbo, como administrador, tem a chave)."""
        m=self._mac(e) if isinstance(e,dict) else None
        return bool(m) and hmac.compare_digest(m,str(e.get("mac","")))

    def sign_all(self):
        for e in self.entries:
            if isinstance(e,dict): e["mac"]=self._mac(e)
        return self.save()

    def load(self):
        try:
            with FILE_LOCK, open(JOURNAL_FILE,'r',encoding='utf-8') as f:
                data=json.load(f)
            if isinstance(data,dict):
                self.entries=data.get('entries',[]) if isinstance(data.get('entries',[]),list) else []
                self.actions=data.get('actions',[]) if isinstance(data.get('actions',[]),list) else []
            elif isinstance(data,list):
                self.entries=data; self.actions=[]
                if self.entries:
                    legacy_id='legacy'
                    first_at=next((e.get('at') for e in self.entries if isinstance(e,dict) and e.get('at')),datetime.now().isoformat(timespec='seconds'))
                    self.actions.append({'id':legacy_id,'label':'Alterações anteriores ao PC Turbo 4.0','at':first_at,'status':'active','legacy':True})
                    for e in self.entries:
                        if isinstance(e,dict):
                            e.setdefault('action_id',legacy_id)
                            e.setdefault('action_label','Alterações anteriores ao PC Turbo 4.0')
            changed=False
            for action in self.actions:
                if action.get('status')=='running':
                    action['status']='interrupted'; changed=True
            if changed: self.save()
        except FileNotFoundError:
            self.entries=[]; self.actions=[]   # primeira execução: ainda não há histórico
        except Exception as ex:
            # Nunca apaga silenciosamente um histórico potencialmente recuperável.
            try:
                if os.path.isfile(JOURNAL_FILE):
                    bad=JOURNAL_FILE+f".corrupt.{datetime.now():%Y%m%d-%H%M%S}"
                    shutil.copy2(JOURNAL_FILE,bad)
            except OSError: pass
            self.entries=[]; self.actions=[]; write_log(f"journal corrompido: {ex}")

    def save(self):
        return _save_json_file(JOURNAL_FILE, {'version':3,'entries':self.entries,'actions':self.actions})

    def begin_action(self,label):
        action_id=datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6]
        action={'id':action_id,'label':label,'at':datetime.now().isoformat(timespec='seconds'),'status':'running','entries':0}
        self.actions.append(action); self.current_action=action_id
        # Falha aqui não aborta: _append aborta antes da primeira alteração, dentro do try de quem aplica.
        if not self.save(): write_log(f"atenção: histórico não gravado ao iniciar '{label}'")
        return action_id

    def update_action(self,action_id,**changes):
        for action in self.actions:
            if action.get('id')==action_id:
                action.update(changes); self.save(); return True
        return False

    def end_action(self,action_id,status='completed',summary=''):
        ok=self.update_action(action_id,status=status,summary=summary)
        if self.current_action==action_id: self.current_action=None
        return ok

    def _has(self,kind,key,action_id=None):
        aid=action_id or self.current_action
        return any(e.get('kind')==kind and e.get('key')==key and e.get('action_id')==aid and not e.get('restored_at') for e in self.entries)

    def _append(self,entry):
        entry['action_id']=self.current_action
        entry['action_label']=next((a.get('label') for a in reversed(self.actions) if a.get('id')==self.current_action),'Alteração manual')
        entry['mac']=self._mac(entry)
        self.entries.append(entry)
        for action in reversed(self.actions):
            if action.get('id')==self.current_action:
                action['entries']=int(action.get('entries',0))+1; break
        if not self.save():
            # O registro do valor antigo é gravado ANTES da alteração. Sem ele não dá para desfazer, então não altera.
            self.entries.pop()
            for action in reversed(self.actions):
                if action.get('id')==self.current_action: action['entries']=max(0,int(action.get('entries',1))-1); break
            raise RuntimeError("não foi possível gravar o histórico de desfazer (disco cheio ou sem permissão); nada foi alterado")

    def record_reg(self,path,name,kind,new_value):
        key=f'{path}|{name}'
        if not self._has('reg',key):
            existed,old,old_kind=reg_get_typed(path,name)
            self._append({'kind':'reg','key':key,'path':path,'name':name,'type':kind,'old_kind':old_kind or kind,'existed':existed,'old':_json_encode_value(old),'new':_json_encode_value(new_value),'at':datetime.now().isoformat(timespec='seconds')})

    def record_service(self,service,old_start):
        key=service.lower()
        if not self._has('service',key): self._append({'kind':'service','key':key,'service':service,'old':old_start,'running':_svc_was_running(service),'at':datetime.now().isoformat(timespec='seconds')})

    def record_schtask(self,path):
        """Tarefa agendada que estava ligada e vai ser desligada."""
        key=path.lower()
        if not self._has('schtask',key): self._append({'kind':'schtask','key':key,'path':path,'at':datetime.now().isoformat(timespec='seconds')})

    def record_power(self,old_guid,settings=None):
        if not self._has('power','scheme'):
            self._append({'kind':'power','key':'scheme','old':old_guid,'settings':settings or [],'at':datetime.now().isoformat(timespec='seconds')})

    def record_power_setting(self,subgroup,setting,old_ac=None,old_dc=None,scheme_guid=None):
        key=f'power-setting|{scheme_guid or "CURRENT"}|{subgroup}|{setting}'
        if not self._has('power_setting',key):
            self._append({'kind':'power_setting','key':key,'scheme_guid':scheme_guid,'subgroup':subgroup,'setting':setting,'old_ac':old_ac,'old_dc':old_dc,'at':datetime.now().isoformat(timespec='seconds')})

    def record_file(self,path):
        key=f'file|{os.path.abspath(path).lower()}'
        if self._has('file',key):
            return next((e for e in reversed(self.entries) if e.get('kind')=='file' and e.get('key')==key and not e.get('restored_at')), None)
        existed=os.path.isfile(path); backup=''
        if existed:
            backup=f'{path}.pcturbo.{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}.bak'
            try: shutil.copy2(path,backup)
            except OSError as ex: raise RuntimeError(f'não foi possível criar backup de {path}: {ex}')
        entry={'kind':'file','key':key,'path':path,'backup':backup,'existed':existed,'at':datetime.now().isoformat(timespec='seconds')}
        self._append(entry); return entry

    def action_entries(self,action_id):
        return [e for e in self.entries if e.get('action_id')==action_id and not e.get('restored_at')]

    def get_actions(self): return list(reversed(self.actions))

    def _restore_entry(self,e,log):
        if not self.entry_ok(e):
            log(f"ignorado    {e.get('key')}: o histórico foi alterado fora do PC Turbo (nada foi gravado)"); return False
        kind=e.get('kind'); ok=True
        if kind=='reg':
            if e.get('existed'):
                old_kind=e.get('old_kind',e.get('type','sz'))
                reg_type=KINDS.get(old_kind,old_kind if isinstance(old_kind,int) else KINDS.get(e.get('type','sz'),KINDS['sz']))
                ok=reg_set_raw(e['path'],e['name'],reg_type,_json_decode_value(e.get('old')))
            else:
                ok=reg_del_value(e['path'],e['name'])
                if not ok and not reg_get(e['path'],e['name'])[0]: ok=True
            log(f"{'restaurado  ' if ok else 'falhou      '}{e.get('path')}\\{e.get('name')}")
            return ok
        if kind=='service':
            from .system import svc_set_start, svc_start   # import tardio: system importa core
            ok=svc_set_start(e['service'],int(e['old']))
            if ok and int(e['old'])!=4 and e.get('running',int(e['old'])==2) and not svc_start(e['service']): log(f"atenção     serviço {e['service']}: volta a rodar quando o PC reiniciar")
            log(f"{'restaurado  ' if ok else 'falhou      '}serviço {e.get('service')}"); return ok
        if kind=='schtask':
            from .system import sched_task_file, sched_set_enabled
            if not os.path.isfile(sched_task_file(e['path'])): log(f"ignorado    tarefa {e['path']}: não existe mais"); return True   # driver reinstalado ou removido
            ok=sched_set_enabled(e['path'],True)
            log(f"{'restaurado  ' if ok else 'falhou      '}tarefa {e['path']}"); return ok
        if kind=='power':
            old=e.get('old'); ok=True
            if old: ok=run(['powercfg','/setactive',old])[0]==0
            for item in e.get('settings',[]) or []:
                subgroup=item.get('subgroup'); setting=item.get('setting')
                if subgroup and setting:
                    if item.get('old_ac') is not None: ok=(run(['powercfg','/setacvalueindex',old or 'SCHEME_CURRENT',subgroup,setting,str(item['old_ac'])])[0]==0) and ok
                    if item.get('old_dc') is not None: ok=(run(['powercfg','/setdcvalueindex',old or 'SCHEME_CURRENT',subgroup,setting,str(item['old_dc'])])[0]==0) and ok
            if old: run(['powercfg','/setactive',old])
            log(f"{'restaurado  ' if ok else 'falhou      '}plano de energia"); return ok
        if kind=='power_setting':
            scheme=e.get('scheme_guid') or 'SCHEME_CURRENT'; subgroup=e.get('subgroup'); setting=e.get('setting'); ok=True
            if subgroup and setting:
                if e.get('old_ac') is not None: ok=(run(['powercfg','/setacvalueindex',scheme,subgroup,setting,str(e['old_ac'])])[0]==0) and ok
                if e.get('old_dc') is not None: ok=(run(['powercfg','/setdcvalueindex',scheme,subgroup,setting,str(e['old_dc'])])[0]==0) and ok
            log(f"{'restaurado  ' if ok else 'falhou      '}energia {e.get('key')}"); return ok
        if kind=='file':
            path=e.get('path'); backup=e.get('backup')
            if path and not no_links(path,os.path.dirname(path)): log(f"ignorado    {path}: virou um link para outro lugar"); return False
            try:
                if e.get('existed'):
                    if not backup or not os.path.isfile(backup): return False
                    shutil.copy2(backup,path)
                elif path and os.path.exists(path): os.remove(path)
            except OSError: ok=False
            log(f"{'restaurado  ' if ok else 'falhou      '}arquivo {path}"); return ok
        return True

    def undo_action(self,action_id,log):
        action=next((a for a in self.actions if a.get('id')==action_id),None)
        if not action: return False,'A execução não foi encontrada.'
        if action.get('status')=='restored': return False,'Esta execução já foi restaurada.'
        entries=self.action_entries(action_id)
        if not entries:
            action['status']='restored'; self.save(); return True,'A execução não possuía alterações reversíveis.'
        restored=failed=0; notes=[]; console=log
        def log(line):   # guarda o motivo de cada falha, para a tela Restauração explicar depois
            console(line)
            if line.startswith(("bloqueado","falhou","ignorado")): notes.append(line)
        action_index=next((i for i,a in enumerate(self.actions) if a.get('id')==action_id),len(self.actions))
        later_active_ids={a.get('id') for a in self.actions[action_index+1:] if a.get('status') not in ('restored',)}
        for e in reversed(entries):
            if later_active_ids and any(le.get('action_id') in later_active_ids and le.get('kind')==e.get('kind') and le.get('key')==e.get('key') and not le.get('restored_at') for le in self.entries):
                failed+=1; log(f"bloqueado   {e.get('key')}: existe uma alteração posterior ainda ativa"); continue
            try:
                ok=self._restore_entry(e,log)
                if ok:
                    e['restored_at']=datetime.now().isoformat(timespec='seconds'); restored+=1; self.save()
                else: failed+=1
            except Exception as ex:
                failed+=1; log(f"falhou      {e.get('key')}: {ex}")
        _refresh_user_settings(entries)
        action['undo_failures']=notes if failed else []
        action['status']='restored' if failed==0 else 'partially_restored'; action['restored_at']=datetime.now().isoformat(timespec='seconds'); self.save()
        if failed: return False,f'{restored} alterações restauradas; {failed} falharam.'
        return True,f'{restored} alterações desta execução foram restauradas.'

    def task_entries(self,task_id,title="",reg_keys=(),hints=()):
        """Alterações ainda ativas que um ajuste fez: as marcadas com o id dele (desde a 6.2.9), as do registro que ele declara
        e as de execuções só dele (mesmo nome). Fica só a mais antiga de cada chave: ela guarda o valor de antes do PC Turbo."""
        found={}
        for e in self.entries:
            if e.get('restored_at'): continue
            key=str(e.get('key',''))
            if not self.entry_ok(e): continue
            if e.get('task')==task_id or (e.get('kind')=='reg' and key in reg_keys) or (title and e.get('action_label')==title) or any(h in key for h in hints):
                found.setdefault((e.get('kind'),e.get('key')),e)
        return list(found.values())

    def undo_entries(self,entries,log):
        """Desfaz só estas alterações (do fim para o começo). Marca como restauradas todas as entradas ativas da mesma chave."""
        restored=failed=0
        for e in reversed(entries):
            try: ok=self._restore_entry(e,log)
            except Exception as ex: ok=False; log(f"falhou      {e.get('key')}: {ex}")
            if not ok: failed+=1; continue
            now=datetime.now().isoformat(timespec='seconds')
            for x in self.entries:
                if x.get('kind')==e.get('kind') and x.get('key')==e.get('key') and not x.get('restored_at'): x['restored_at']=now
            restored+=1
        for a in self.actions:   # execução que ficou sem nada para desfazer sai da conta da tela Restauração
            if a.get('status') not in ('restored','running') and int(a.get('entries') or 0) and not self.action_entries(a.get('id')): a['status']='restored'
        self.save(); _refresh_user_settings(entries)
        return restored,failed

    def undo_all(self,log):
        # sem alteração anotada (limpeza, hibernação, reparo da rede) não há o que desfazer: não vira "Desfeita"
        actions=[a for a in self.actions if a.get('status') not in ('restored',) and self.action_entries(a.get('id'))]
        if not actions: return True,'Não há alterações reversíveis pendentes.'
        restored=failed=0
        for action in reversed(actions):
            ok,msg=self.undo_action(action.get('id'),log)
            if ok: restored+=1
            else: failed+=1; log(msg)
        return (False,f'{restored} execuções restauradas; {failed} apresentaram falhas.') if failed else (True,f'{restored} execuções restauradas. O histórico foi preservado.')

    def clear(self):
        self.entries=[]; self.actions=[]; self.current_action=None; self.save()

def file_owner(path):
    """SID do dono de um arquivo ou pasta, ou "" se o Windows não deixou ler."""
    adv = ctypes.WinDLL("advapi32"); k32 = ctypes.WinDLL("kernel32"); k32.LocalFree.argtypes = [ctypes.c_void_p]
    adv.GetNamedSecurityInfoW.argtypes = [ctypes.c_wchar_p, ctypes.c_int, wintypes.DWORD] + [ctypes.c_void_p] * 5
    adv.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    sid, desc, text = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
    if adv.GetNamedSecurityInfoW(path, 1, 1, ctypes.byref(sid), None, None, None, ctypes.byref(desc)) != 0: return ""   # SE_FILE_OBJECT, OWNER
    try:
        if not adv.ConvertSidToStringSidW(sid, ctypes.byref(text)): return ""
        try: return ctypes.wstring_at(text.value)
        finally: k32.LocalFree(text)
    finally: k32.LocalFree(desc)

def protect_journal(log=None):
    """Ao abrir, como administrador: tranca a pasta do histórico. Se quem a criou não foi um administrador (um programa comum pode
    criá-la antes da primeira vez, já com uma chave que ele conhece) ou se ela é um link, o que está nela não é usado: vai para o lado."""
    log = log or write_log
    if not IS_WIN or not is_admin(): return
    if os.path.lexists(SECURE_DIR) and (_is_link(SECURE_DIR) or "*" + file_owner(SECURE_DIR) not in (_ADMINS, _SYSTEM)):
        aside = SECURE_DIR + f".suspeito-{datetime.now():%Y%m%d-%H%M%S}"
        log(f"segurança: {SECURE_DIR} não foi criada por um administrador; o conteúdo não será usado (guardado em {aside})")
        os.rename(SECURE_DIR, aside)   # se nem isso der, o erro impede de abrir: melhor que confiar no conteúdo
        JOURNAL._key = None; JOURNAL.load()
    lock_secure_dir()

JOURNAL = Journal()

# (texto que aparece no erro, o que aconteceu, o que fazer). Vale a primeira que bater.
FAILURE_REASONS = (
    (r"alteração posterior ainda ativa", "Uma execução mais nova mexeu na mesma configuração. Desfazer esta antes daria um valor errado.",
     "Restaure primeiro a execução mais nova que mexeu nisso e depois volte nesta."),
    (r"alterado fora do PC Turbo", "O registro desta mudança não tem a assinatura do PC Turbo, então ele não usou o valor guardado. Nada foi gravado.",
     "Se precisar voltar, use um ponto de restauração do Windows."),
    (r"ponto de restauração|não criou o ponto", "O Windows não criou o ponto de restauração, e por isso nada foi alterado.",
     "Procure \"Criar ponto de restauração\" no menu Iniciar e veja se a proteção do disco C: está ligada. O Windows também costuma recusar um segundo ponto em menos de 24 horas."),
    (r"validação (do SysMain )?não confirmou", "O PC Turbo fez a mudança, mas ao conferir logo depois o Windows ainda mostrava o valor antigo.",
     "Reinicie o PC e veja se o ajuste aparece como Aplicado. Se não aparecer, outro programa ou uma regra da empresa está voltando o valor."),
    (r"gravar o histórico de desfazer", "Não deu para guardar o valor de antes. Sem ele não haveria como desfazer, então nada foi alterado.",
     "Veja se o disco C: tem espaço livre e tente de novo."),
    (r"como administrador|acesso negado|access is denied|WinError 5\b|requer elevação", "O Windows negou o acesso.",
     "Abra o PC Turbo como administrador e tente de novo. Se já estava, um antivírus ou uma regra da empresa está protegendo essa configuração."),
    (r"tempo limite excedido", "O Windows demorou demais para responder, e o PC Turbo parou de esperar.", "Feche programas pesados ou reinicie o PC, e tente de novo."),
    (r"counter-strike 2 não foi encontrado", "O Counter-Strike 2 não está instalado neste PC, ou está numa pasta que o PC Turbo não achou.", "Instale o jogo pela Steam e tente de novo."),
    (r"plano|turbo boost|powercfg", "O Windows não aceitou a mudança no plano de energia. Alguns notebooks e PCs de empresa só liberam o plano do fabricante.",
     "Reinicie o PC e tente de novo. Se repetir, este PC não aceita esse ajuste, e isso não causa problema."),
    (r"comando não encontrado", "Este Windows não tem o programa que faz essa mudança.", "Atualize o Windows e tente de novo. Se repetir, o ajuste não serve para esta edição do Windows."),
    (r"falh|não pude|não foi possível|não permitiu", "O Windows não deixou gravar uma ou mais configurações.",
     "Reinicie o PC e tente de novo. Se repetir, um antivírus ou uma regra da empresa pode estar protegendo essa configuração."),
)

def explain_failure(text):
    """(o que aconteceu, o que fazer) em português simples, a partir da mensagem de erro."""
    for pattern, why, fix in FAILURE_REASONS:
        if re.search(pattern, str(text or ""), re.I): return why, fix
    return "O Windows devolveu um erro que o PC Turbo não reconhece.", "Reinicie o PC e tente de novo. Se repetir, gere o pacote de suporte em Diagnóstico e envie para quem ajuda você."

def log_failures(start, end, text=None):
    """Linhas de falha do pc_turbo.log entre dois momentos: é onde está o motivo das execuções de antes da 6.6.2."""
    if text is None:
        try:
            with open(LOG_FILE, encoding="utf-8", errors="replace") as f: text = f.read()
        except OSError: return []
    out = []
    for when, line in re.findall(r"^\[(\d\d/\d\d/\d{4} \d\d:\d\d:\d\d)\] (.*)$", text, re.M):
        try: at = datetime.strptime(when, "%d/%m/%Y %H:%M:%S")
        except ValueError: continue
        if start <= at <= end and re.match(r"falh|erro|bloqueado", line, re.I): out.append(line.strip())
    return out[:40]

def action_failures(action, actions=(), log_text=None):
    """O que não deu certo numa execução do histórico: [{title, why, fix, details}]. Lista vazia = nada falhou."""
    status = action.get("status")
    if status == "interrupted":
        return [{"title": "Execução interrompida", "why": "O PC Turbo foi fechado ou o PC desligou no meio, antes de terminar.",
                 "fix": "Restaure esta execução para voltar o que chegou a mudar, ou aplique o ajuste de novo.", "details": []}]
    if status == "partially_restored":
        notes = action.get("undo_failures") or []; why, fix = explain_failure("\n".join(notes) or "falhou")
        return [{"title": "Parte não foi desfeita", "why": why, "fix": fix, "details": notes}]
    if status not in ("failed", "partial"): return []
    saved = action.get("failures")
    if saved: return [{"title": f.get("title", ""), **dict(zip(("why", "fix"), explain_failure(f.get("msg")))), "details": [ln for ln in str(f.get("msg") or "").splitlines() if ln.strip()] + list(f.get("log") or [])} for f in saved]
    summary = str(action.get("summary") or ""); details = []
    try:
        start = datetime.fromisoformat(str(action.get("at"))); later = [str(a.get("at")) for a in actions if str(a.get("at")) > str(action.get("at"))]
        end = datetime.fromtimestamp(start.timestamp() + 900)
        details = log_failures(start, min([end] + [datetime.fromisoformat(x) for x in later]), log_text)
    except ValueError: pass
    names = re.findall(r"^• (.+)$", summary, re.M); reason = "\n".join(details) if names else summary + "\n" + "\n".join(details)
    if names and not any(re.search(r"HK|serviço|:", d) for d in details):   # grupo antigo: só o nome do ajuste ficou guardado
        why, fix = "Esta execução é de uma versão que ainda não guardava o motivo da falha.", "Aplique o ajuste de novo. Se falhar outra vez, o motivo certo aparece aqui."
    else: why, fix = explain_failure(reason)
    return [{"title": ", ".join(names) or action.get("label", "Execução"), "why": why, "fix": fix, "details": ([] if names else [ln for ln in summary.splitlines() if ln.strip()]) + details}]

class Favorites:
    def __init__(self):
        self.ids=set(); self.load()
    def load(self):
        data=_load_json_file(FAVORITES_FILE,[])
        self.ids=set(x for x in data if isinstance(x,str)) if isinstance(data,list) else set()
    def save(self):
        return _save_json_file(FAVORITES_FILE,sorted(self.ids))
    def toggle(self,tid):
        before=set(self.ids)
        if tid in self.ids: self.ids.discard(tid)
        else: self.ids.add(tid)
        ok=self.save()
        if not ok: self.ids=before
        return ok
    def __contains__(self,tid): return tid in self.ids

FAVORITES = Favorites()

def load_settings():
    data=_load_json_file(SETTINGS_FILE,{})
    return data if isinstance(data,dict) else {}

def save_settings(**kv):
    data=load_settings(); data.update(kv); ok=_save_json_file(SETTINGS_FILE,data)
    if ok: SETTINGS.clear(); SETTINGS.update(data)   # no lugar: os outros módulos usam o mesmo dict
    return ok

SETTINGS=load_settings()

# --------------------------------------------------------------------------
# Arquivos de fora em que o programa (que é administrador) não pode confiar
# --------------------------------------------------------------------------
def is_local_path(path):
    """True para caminho completo num disco deste PC, sem passar por atalho de pasta. Um valor do registro do usuário pode apontar para
    a rede (\\\\servidor\\x), e só de olhar o arquivo o Windows mandaria a senha (NTLM) de quem abriu o programa."""
    text = str(path or "").replace("/", "\\") if IS_WIN else str(path or "")
    if not IS_WIN: return text.startswith("/") and not text.startswith("//")
    if not re.match(r"[A-Za-z]:\\", text) or ctypes.windll.kernel32.GetDriveTypeW(text[:3]) in (0, 1, 4): return False   # 4 = unidade de rede
    at = text[:3]
    for part in text[3:].split("\\"):   # de cima para baixo: para no primeiro link, sem seguir
        at = os.path.join(at, part)
        if os.path.islink(at): return False
    return True

class LockedFile:
    """Arquivo ou pasta aberto só para leitura, que ninguém consegue gravar, renomear, trocar nem apagar enquanto estiver aberto. O .exe pode ser executado."""
    def __init__(self, path):
        self.path = path; self.file = None
        if not IS_WIN: self.file = open(path, "rb"); return
        import msvcrt
        from ctypes import wintypes as W
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, ctypes.c_void_p, W.DWORD, W.DWORD, ctypes.c_void_p]; k.CreateFileW.restype = ctypes.c_void_p
        k.CloseHandle.argtypes = [ctypes.c_void_p]; k.GetFileInformationByHandleEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, W.DWORD]
        k.GetFinalPathNameByHandleW.argtypes = [ctypes.c_void_p, W.LPWSTR, W.DWORD, W.DWORD]
        h = k.CreateFileW(path, 0x80000000, 1, None, 3, 0x02200000, None)   # GENERIC_READ, só FILE_SHARE_READ, OPEN_EXISTING, aceita pasta e não segue link
        if h in (None, ctypes.c_void_p(-1).value): raise ctypes.WinError(ctypes.get_last_error())
        try:
            info = (W.DWORD * 2)()
            if not k.GetFileInformationByHandleEx(h, 9, info, 8) and ctypes.get_last_error() not in (1, 50, 87):   # atributos e tipo de link
                raise ctypes.WinError(ctypes.get_last_error())   # 1, 50 e 87: pendrive em FAT32 ou exFAT, que nem tem link
            if info[0] & 0x400 and info[1] in (0xA000000C, 0xA0000003): raise OSError("o arquivo virou um atalho para outro lugar")
            buf = ctypes.create_unicode_buffer(32768); n = k.GetFinalPathNameByHandleW(h, buf, 32768, 0)
            if 0 < n < 32768: self.path = "\\\\" + buf.value[8:] if buf.value.startswith("\\\\?\\UNC\\") else buf.value.removeprefix("\\\\?\\")   # o endereço de verdade, sem depender de link no caminho
            if info[0] & 0x10: self.close = lambda: k.CloseHandle(h)   # pasta: não vira arquivo do Python
            else: self.file = os.fdopen(msvcrt.open_osfhandle(h, os.O_RDONLY), "rb")
        except BaseException:
            k.CloseHandle(h); raise
    def sha256(self):
        self.file.seek(0); h = hashlib.sha256()
        for block in iter(lambda: self.file.read(1 << 20), b""): h.update(block)
        return h.hexdigest()
    def close(self): self.file.close()

EXTRACT_DIR = r"C:\Program Files\PC Turbo\temp"   # o mesmo runtime_tmpdir do PC_Turbo_v6.spec

def close_extract_dir(path=None, level="H"):
    """O .exe se extrai em EXTRACT_DIR toda vez que abre, e o PyInstaller dá ao usuário permissão total na pasta de cada abertura:
    um programa comum poderia pôr uma DLL ali e ganhar administrador. A etiqueta de integridade alta, herdada por tudo que nasce
    dentro, barra a gravação de quem não foi aberto como administrador. Também apaga o que sobrou de aberturas que travaram."""
    path = path or EXTRACT_DIR
    if not IS_WIN or not os.path.isdir(path): return False
    code, out = run(["icacls", path, "/setintegritylevel", f"(OI)(CI){level}", "/Q"], 60)
    if code: write_log(f"pasta de extração: não deu para fechar ({code}): {out[:200]}")
    for name in os.listdir(path):
        d = os.path.join(path, name)
        try:
            if not name.startswith("_MEI") or os.path.normcase(d) == os.path.normcase(getattr(sys, "_MEIPASS", "")) or time.time() - os.path.getmtime(d) < 86400: continue
            os.rename(d, d + ".velha"); shutil.rmtree(d + ".velha", ignore_errors=True)   # em uso, o Windows recusa renomear
        except OSError: pass
    return code == 0

# --------------------------------------------------------------------------
# Recursos e instância única
# --------------------------------------------------------------------------
def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # raiz do projeto, acima de pcturbo/
    return os.path.join(base, name)


_SINGLE_INSTANCE_HANDLE = None

def acquire_single_instance(wait=0.0):
    """True se esta é a única instância. Duas instâncias gravariam o histórico (journal.json) ao mesmo tempo.
    wait: segundos esperando a outra fechar (depois de atualizar ou instalar, a versão nova abre antes da antiga sair)."""
    global _SINGLE_INSTANCE_HANDLE
    if not IS_WIN: return True
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateMutexW.restype = ctypes.c_void_p; k32.CloseHandle.argtypes = [ctypes.c_void_p]
        end = time.monotonic() + wait
        while True:
            h = k32.CreateMutexW(None, False, "Local\\PCTurbo_SingleInstance")
            if not h: return True
            if ctypes.get_last_error() != 183:   # ERROR_ALREADY_EXISTS
                _SINGLE_INSTANCE_HANDLE = h   # mantém o mutex vivo até o processo terminar
                return True
            k32.CloseHandle(h)
            if time.monotonic() >= end: return False
            time.sleep(0.5)
    except Exception: return True

def fresh_child_env():
    """Prepara o ambiente para abrir uma cópia NOVA e independente do .exe (PyInstaller, um arquivo só).
    Sem isso o processo novo herda as variáveis do atual e tenta usar a pasta temporária dele (_MEIxxxx),
    que é apagada quando este fecha: o PC Turbo atualizado abria com "Can't find a usable init.tcl"."""
    os.environ["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    for k in list(os.environ):
        if k.startswith("_PYI") or k in ("_MEIPASS2", "TCL_LIBRARY", "TK_LIBRARY"): os.environ.pop(k, None)

def relaunch(exe, args="--after-update"):
    """Abre o .exe pelo Windows (ShellExecute): funciona com o pedido de administrador do .exe, que o Popen recusa."""
    if not IS_WIN: return False
    fresh_child_env()
    return ctypes.windll.shell32.ShellExecuteW(None, "open", exe, args, os.path.dirname(exe), 1) > 32

def reopen_after_update(argv):
    """.exe aberto pela versão anterior logo depois de atualizar: sempre reabre uma vez, limpo (--fresh)."""
    return bool(getattr(sys, "frozen", False) and "--after-update" in argv and "--fresh" not in argv)

# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
