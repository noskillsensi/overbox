# Teste escondido do Link's Awakening montado (LAS Recomp): direto no jogo (sem a tela inicial), sem som, sem ler
# teclado/controle (roteiro de botões), saves/config numa pasta de teste, foto a cada 2 s (build\frame_*.png na pasta de
# dados, movidas pra saída). Começa um jogo NOVO: A pra avançar, + pra confirmar o nome. Uso: py la_teste.py <LAS Recomp> <saída> <segundos>
import os, shutil, subprocess, sys, time

sys.stdout.reconfigure(encoding="utf-8")
las, saida, seg = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), int(sys.argv[3])
if os.path.exists(saida): shutil.rmtree(saida)
os.makedirs(os.path.join(saida, "save"))
ini = os.path.join(saida, "larecomp.ini")
open(ini, "w").write("fullscreen = 0\nlanguage = auto\n")
botoes = []
for f in range(600, 2400, 100): botoes += ["%d:L:12" % f, "%d:R:12" % f, "%d:A:6" % (f + 50)]   # título: L+R, menu: A
for f in range(2400, 18000, 90): botoes += ["%d:DOWN:6" % f, "%d:A:6" % (f + 40)]                  # desce até OK, A; depois as falas
env = dict(os.environ, LARECOMP_NO_LAUNCHER="1", LARECOMP_HIDDEN="1", LARECOMP_NO_AUDIO="1", LARECOMP_NO_UPDATE_CHECK="1",
           LARECOMP_SAVE_DIR=os.path.join(saida, "save"), LARECOMP_SETTINGS=ini, LARECOMP_DATA_ROOT=las,
           LARECOMP_INPUT=",".join(sorted(botoes, key=lambda b: int(b.split(":")[0]))), LARECOMP_SCREENSHOT_EVERY="120")
for d in ("build",): shutil.rmtree(os.path.join(las, d), ignore_errors=True)
os.makedirs(os.path.join(las, "build"), exist_ok=True)
r = subprocess.run('tasklist /FI "IMAGENAME eq lasrecomp.exe" /FO CSV /NH', shell=True, capture_output=True, text=True)
if "lasrecomp.exe" in r.stdout: raise SystemExit("já tem um lasrecomp aberto: não testo")
t0 = time.time()
with open(os.path.join(saida, "jogo.log"), "w", encoding="utf-8") as log:
    p = subprocess.Popen([os.path.join(las, "lasrecomp.exe"), "extracted", "--play"], cwd=las, env=env, stdout=log, stderr=subprocess.STDOUT)
    try: cod = p.wait(timeout=seg)
    except subprocess.TimeoutExpired:
        p.kill(); p.wait(); cod = "rodando (fechei aos %d s)" % seg
lg = os.path.join(las, "lasrecomp.log")
if os.path.exists(lg): shutil.move(lg, os.path.join(saida, "lasrecomp.log"))
fotos = sorted(f for f in os.listdir(os.path.join(las, "build")) if f.endswith(".png"))
for f in fotos: shutil.move(os.path.join(las, "build", f), os.path.join(saida, f))
shutil.rmtree(os.path.join(las, "build"), ignore_errors=True)
print("saída: %s em %.0f s | fotos: %d" % (cod, time.time() - t0, len(fotos)))
