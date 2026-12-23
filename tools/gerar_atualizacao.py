# -*- coding: utf-8 -*-
"""Gera dist_v6/atualizacao.json para a atualização automática (o "Gerar EXE v6.bat" chama sozinho).
Suba esse arquivo junto com o PC_Turbo_6.exe na versão nova em Releases do GitHub (ver docs/PUBLICAR.md)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pcturbo.core import VERSION
from pcturbo.updates import build_manifest, validate_manifest, release_notes

exe = os.path.join(ROOT, "dist_v6", "PC_Turbo_6.exe")
if not os.path.isfile(exe):
    sys.exit("dist_v6\\PC_Turbo_6.exe não existe: gere o .exe antes.")
with open(exe, "rb") as f:
    try:   # as novidades vão no arquivo de versão: o aviso de versão nova mostra antes de instalar
        with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as ch: notes = release_notes(ch.read(), VERSION)
    except OSError: notes = ""
    manifest = validate_manifest(build_manifest(VERSION, f.read(), notes))
out = os.path.join(ROOT, "dist_v6", "atualizacao.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)
print(f"atualizacao.json da versão {VERSION} gerado (SHA-256 {manifest['sha256'][:16]}…)")
