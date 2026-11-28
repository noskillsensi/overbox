# Monta o Zelda BotW com uma versão nova do Savage Wind sem precisar dos arquivos originais do jogo: usa o exefs e o
# romfs.bin da instalação (o romfs.bin entra como hardlink, sem copiar 15 GB) e recompila só o código do jogo
# (extracted/swgame.dll) com a ferramenta do próprio Savage Wind, com a janela escondida.
# Depois: py pacote_botw.py pra gerar os pacotes da versão nova (o romfs.bin continua no mesmo pacote, ninguém baixa de novo).
# Uso: py atualizar_savagewind.py <zip do release Windows> <pasta do BotW instalado> <pasta de montagem nova>
import os, shutil, stat, subprocess, sys, time, zipfile

zipp, instalado, montagem = sys.argv[1:4]
origem = os.path.join(instalado, "Savage Wind", "extracted")
sw = os.path.join(montagem, "Savage Wind")
ex = os.path.join(sw, "extracted")
if os.path.exists(montagem): raise SystemExit("a pasta de montagem já existe: " + montagem)

# 1) o release: só a pasta "Savage Wind/" do zip
os.makedirs(montagem)
base = os.path.normpath(montagem)
with zipfile.ZipFile(zipp) as z:
    for i in z.infolist():
        if not i.filename.startswith("Savage Wind/"): continue
        alvo = os.path.normpath(os.path.join(montagem, i.filename))
        if not alvo.startswith(base + os.sep): continue
        if i.is_dir(): os.makedirs(alvo, exist_ok=True); continue
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        with z.open(i) as f, open(alvo, "wb") as o: shutil.copyfileobj(f, o, 4 << 20)
print("release extraído", flush=True)

# 2) os arquivos do jogo já montados: exefs (cópia), romfs.bin (hardlink, só leitura enquanto monta) e a pasta romfs/,
#    que o Savage Wind só confere se existe (o jogo lê tudo do romfs.bin)
os.makedirs(os.path.join(ex, "romfs"))
shutil.copytree(os.path.join(origem, "exefs"), os.path.join(ex, "exefs"))
rb = os.path.join(ex, "romfs.bin")
os.link(os.path.join(origem, "romfs.bin"), rb)
modo = os.stat(rb).st_mode
os.chmod(rb, stat.S_IREAD)
print("exefs + romfs.bin prontos", flush=True)

# 3) recompila o código do jogo: SAVAGEWIND_LAUNCHER_EXTRACT vazio = "arquivos já copiados, só o código novo"
env = dict(os.environ, SAVAGEWIND_LAUNCHER_EXTRACT="", SAVAGEWIND_HIDDEN="1")
t0 = time.time()
try:
    r = subprocess.run([os.path.join(sw, "savagewind.exe"), "extracted"], cwd=sw, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
finally:
    os.chmod(rb, modo)
saida = r.stdout or ""
open(os.path.join(montagem, "montagem.log"), "w", encoding="utf-8").write(saida)
print(saida[-2500:])
pronto = os.path.exists(os.path.join(ex, "swgame.dll")) and "-> READY" in saida
print("código do jogo: %s em %.1f min (saída %d)" % ("PRONTO" if pronto else "FALHOU", (time.time() - t0) / 60, r.returncode))
sys.exit(0 if pronto else 1)
