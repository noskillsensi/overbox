# Abre o BotW montado escondido (sem janela, sem som, sem ler teclado/controle), tira fotos da tela em alguns quadros e
# fecha sozinho. Save e configurações vão pra uma pasta de teste, nada fica na montagem (só as fotos em build/frames).
# Uso: py testar_botw_oculto.py <pasta de montagem> <pasta de teste> [quadros das fotos, ex. 600,1500,2400] [botões]
# botões = roteiro do Savage Wind, "quadro:BOTÃO:quadros,...", ex. 900:A:6,1100:A:6 (aperta A no título)
import os, shutil, subprocess, sys, time

sys.stdout.reconfigure(encoding="utf-8")
montagem, teste = sys.argv[1], os.path.abspath(sys.argv[2])
fotos = sys.argv[3] if len(sys.argv) > 3 else "600,1500,2400"
sw = os.path.join(montagem, "Savage Wind")
os.makedirs(os.path.join(teste, "save"), exist_ok=True)
ini = os.path.join(teste, "savagewind.ini")
if not os.path.exists(ini): open(ini, "w").write("fullscreen = 0\nlanguage = auto\nframe_rate = 60\n")
env = dict(os.environ, SAVAGEWIND_HIDDEN="1", SAVAGEWIND_NO_AUDIO="1", SAVAGEWIND_NO_USER_INPUT="1",
           SAVAGEWIND_SAVE_DIR=os.path.join(teste, "save"), SAVAGEWIND_SETTINGS=ini,
           SAVAGEWIND_WINDOW_SHOT_AT=fotos, SAVAGEWIND_EXIT_AT=str(int(fotos.split(",")[-1]) + 60))
if len(sys.argv) > 4: env["SAVAGEWIND_INPUT"] = sys.argv[4]
os.makedirs(os.path.join(sw, "build", "frames"), exist_ok=True)  # (o Savage Wind só cria a última pasta)
t0 = time.time()
try:
    r = subprocess.run([os.path.join(sw, "savagewind.exe"), "extracted", "--play"], cwd=sw, env=env, timeout=900,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    saida, cod = r.stdout or "", r.returncode
except subprocess.TimeoutExpired as e:
    saida, cod = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), "tempo esgotado"
open(os.path.join(teste, "jogo.log"), "w", encoding="utf-8").write(saida)
fr = os.path.join(sw, "build", "frames")
for f in sorted(os.listdir(fr)) if os.path.isdir(fr) else []:
    shutil.move(os.path.join(fr, f), os.path.join(teste, f))
shutil.rmtree(os.path.join(sw, "build"), ignore_errors=True)
print(saida[-2500:])
print("saída %s em %.1f min | fotos: %s" % (cod, (time.time() - t0) / 60, sorted(f for f in os.listdir(teste) if f.endswith(".png"))))
