# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['PC_Turbo_v6.py'],
    pathex=[],
    binaries=[],
    datas=[('assets\\pc_turbo.ico', '.'), ('CHANGELOG.md', '.'), ('assets\\menu\\*.png', 'assets\\menu'), ('assets\\icons3d\\*.png', 'assets\\icons3d'),  ('assets\\pc_turbo_icon.png', 'assets'), ('assets\\pc_turbo_icon_34.png', 'assets')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='PC_Turbo_6',
    icon='assets\\pc_turbo.ico',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    # Onde o .exe se extrai ao abrir: em Arquivos de Programas, e não no TEMP do usuário (ver close_extract_dir em core.py).
    # Endereço fixo de propósito: %ProgramFiles% poderia ser trocado nas variáveis de ambiente do usuário.
    runtime_tmpdir='C:\\Program Files\\PC Turbo\\temp',
    console=False,
    uac_admin=True,   # o Windows pede Administrador ao abrir o .exe (manifesto requireAdministrator)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
