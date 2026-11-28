# O 7-Zip extraiu os links do GPBOX como arquivos "IntxLNK" (link antigo do Windows: 'IntxLNK\x01' + caminho em UTF-16).
# Emulador nenhum segue isso. Troca cada um pelo arquivo de verdade pra onde ele aponta (copia), na pasta do GPBOX.
import os, shutil, stat, sys

R = sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\PC\Downloads\GPBOXPC\gpbox'
MAGIA = b'IntxLNK\x01'
achados = []
for raiz, ds, fs in os.walk(R):
    for f in fs:
        p = os.path.join(raiz, f)
        try:
            if os.path.getsize(p) > 4096: continue
            with open(p, 'rb') as h: b = h.read()
        except Exception: continue
        if b.startswith(MAGIA): achados.append((p, b[len(MAGIA):].decode('utf-16-le').rstrip('\x00')))

ok = falha = 0
for _ in range(5):                    # link que aponta pra outro link: resolve em rodadas
    pend = []
    for p, alvo in achados:
        destino = os.path.normpath(os.path.join(os.path.dirname(p), alvo.replace('/', os.sep)))
        try:
            with open(destino, 'rb') as h: eh_link = h.read(8) == MAGIA
        except Exception: eh_link = None
        if eh_link is None: print('alvo nao existe:', p, '->', alvo); falha += 1; continue
        if eh_link: pend.append((p, alvo)); continue
        os.chmod(p, stat.S_IWRITE); os.remove(p)
        shutil.copyfile(destino, p); ok += 1
    achados = pend
    if not pend: break
print('resolvidos:', ok, '| sem alvo:', falha, '| sobraram:', len(achados))
