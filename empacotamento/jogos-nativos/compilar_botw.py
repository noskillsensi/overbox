# Recompila o código do jogo (extracted/swgame.dll) numa pasta montada pelo montar_botw_a4.py, com a ferramenta do
# próprio Savage Wind e a janela escondida, e pré-compila os shaders. Leva uns 7 a 15 minutos.
# SAVAGEWIND_LAUNCHER_EXTRACT vazio = "arquivos do jogo já copiados, só o código novo".
# Uso: py compilar_botw.py <pasta de montagem>
import os, subprocess, sys, time

sys.stdout.reconfigure(encoding="utf-8")
montagem = sys.argv[1]
sw = os.path.join(montagem, "Savage Wind")
ex = os.path.join(sw, "extracted")
env = dict(os.environ, SAVAGEWIND_LAUNCHER_EXTRACT="", SAVAGEWIND_HIDDEN="1")
t0 = time.time()
r = subprocess.run([os.path.join(sw, "savagewind.exe"), "extracted"], cwd=sw, env=env,
                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
saida = r.stdout or ""
open(os.path.join(montagem, "montagem.log"), "w", encoding="utf-8").write(saida)
print(saida[-3000:])
pronto = os.path.exists(os.path.join(ex, "swgame.dll")) and "-> READY" in saida
print("código do jogo: %s em %.1f min (saída %d)" % ("PRONTO" if pronto else "FALHOU", (time.time() - t0) / 60, r.returncode))
sys.exit(0 if pronto else 1)
