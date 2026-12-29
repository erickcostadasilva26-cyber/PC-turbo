# -*- coding: utf-8 -*-
"""Gera e assina dist_v6/atualizacao.json para a atualização automática (o "Gerar EXE v6.bat" chama sozinho).
Suba esse arquivo junto com o PC_Turbo_6.exe na versão nova em Releases do GitHub (ver docs/PUBLICAR.md).
Com --chave: só confere (ou cria, na primeira vez) a chave de assinatura. Roda antes de gerar o .exe, que leva a parte pública dentro."""
import base64, json, os, re, sys
import xml.etree.ElementTree as ET
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pcturbo.core import VERSION, ps
from pcturbo.update_key import UPDATE_KEY
from pcturbo.updates import build_manifest, release_notes, signature_block, signed_bytes, validate_manifest

KEY_DIR = os.path.join(os.path.expanduser("~"), "PC Turbo - chave de atualizacao")   # fora do projeto: nunca vai para o GitHub
KEY_FILE = os.path.join(KEY_DIR, "chave-privada.xml")
PUBLIC_FILE = os.path.join(ROOT, "pcturbo", "update_key.py")
NEW_KEY_PS = ("$r=New-Object System.Security.Cryptography.RSACryptoServiceProvider 3072; $r.PersistKeyInCsp=$false; "
              "[IO.File]::WriteAllText($env:PCT_KEY,$r.ToXmlString($true)); $r.Dispose()")
README = ("Esta chave assina as versões novas do PC Turbo. Os programas instalados só se atualizam com ela.\n\n"
          "- Guarde uma cópia desta pasta num pendrive. Se perder, quem já instalou vai ter que baixar o instalador à mão.\n"
          "- Não mande para ninguém e não ponha no GitHub nem na nuvem. Quem tiver a chave pode publicar uma versão falsa.\n")

def load_key(path):
    """(n, d) da chave privada."""
    x = ET.parse(path).getroot(); num = lambda tag: int.from_bytes(base64.b64decode(x.findtext(tag)), "big")
    return num("Modulus"), num("D")

def ensure_key():
    """Confere se a chave privada deste PC é o par da pública do programa. Só cria uma se o programa ainda não tem nenhuma."""
    if not os.path.isfile(KEY_FILE):
        if UPDATE_KEY: sys.exit(f"A chave de assinatura não está neste PC. Copie do pendrive para:\n{KEY_FILE}\nNão crie outra: os PC Turbo instalados recusariam a atualização.")
        os.makedirs(KEY_DIR, exist_ok=True)
        code, out = ps(NEW_KEY_PS, timeout=120, env={"PCT_KEY": KEY_FILE})
        if code != 0 or not os.path.isfile(KEY_FILE): sys.exit(f"Não deu para criar a chave de assinatura: {out}")
        with open(os.path.join(KEY_DIR, "LEIA-ME.txt"), "w", encoding="utf-8") as f: f.write(README)
        print(f"Chave de assinatura criada em:\n{KEY_DIR}\nCopie essa pasta para um pendrive.")
    n, d = load_key(KEY_FILE)
    if not UPDATE_KEY:
        with open(PUBLIC_FILE, encoding="utf-8") as f: text = f.read()
        with open(PUBLIC_FILE, "w", encoding="utf-8", newline="\n") as f: f.write(re.sub(r'UPDATE_KEY = ""', f'UPDATE_KEY = "{n:x}"', text))
    elif int(UPDATE_KEY, 16) != n: sys.exit(f"A chave em {KEY_FILE} não é o par da que está no programa. Use a chave original.")
    return n, d

def sign(manifest, n, d):
    size = (n.bit_length() + 7) // 8
    return {**manifest, "sig": pow(int.from_bytes(signature_block(signed_bytes(manifest), size), "big"), d, n).to_bytes(size, "big").hex()}

def main():
    n, d = ensure_key()
    if "--chave" in sys.argv: return
    exe = os.path.join(ROOT, "dist_v6", "PC_Turbo_6.exe")
    if not os.path.isfile(exe): sys.exit("dist_v6\\PC_Turbo_6.exe não existe: gere o .exe antes.")
    with open(exe, "rb") as f:
        try:   # as novidades vão no arquivo de versão: o aviso de versão nova mostra antes de instalar
            with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as ch: notes = release_notes(ch.read(), VERSION)
        except OSError: notes = ""
        manifest = sign(build_manifest(VERSION, f.read(), notes), n, d)
    validate_manifest(manifest, f"{n:x}")   # a mesma conferência que o programa instalado faz
    with open(os.path.join(ROOT, "dist_v6", "atualizacao.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"atualizacao.json da versão {VERSION} gerado e assinado (SHA-256 {manifest['sha256'][:16]}…)")

if __name__ == "__main__": main()
