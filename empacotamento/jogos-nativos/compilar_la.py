# Monta o Zelda Link's Awakening no LAS Recomp sem janela: copia exefs/romfs da pasta de origem pro extracted\ da pasta
# de dados e compila o código do jogo (lasgame), como o "Set up" da tela inicial (receita do tools/linux/smoketest.sh do
# projeto: LARECOMP_LAUNCHER_EXTRACT=<origem> + LARECOMP_DATA_ROOT). Escreve montagem.log e confere "-> READY".
# Uso: py compilar_la.py <pasta "LAS Recomp" montada> <origem com exefs\ e romfs\>
import os, subprocess, sys, time

sys.stdout.reconfigure(encoding="utf-8")
las, origem = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
for p in ("exefs/main", "exefs/main.npdm", "romfs/region_common"):
    if not os.path.exists(os.path.join(origem, p)): raise SystemExit("origem sem " + p)
env = dict(os.environ, LARECOMP_DATA_ROOT=las, LARECOMP_LAUNCHER_EXTRACT=origem, LARECOMP_NO_UPDATE_CHECK="1",
           LARECOMP_NO_AUDIO="1", LARECOMP_HIDDEN="1", LARECOMP_SETTINGS=os.path.join(las, "larecomp.ini"))
t0 = time.time()
with open(os.path.join(las, "montagem.log"), "w", encoding="utf-8") as log:
    r = subprocess.run([os.path.join(las, "lasrecomp.exe")], cwd=las, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=3600)
texto = open(os.path.join(las, "montagem.log"), encoding="utf-8", errors="replace").read()
log2 = os.path.join(las, "lasrecomp.log")
if os.path.exists(log2): texto += open(log2, encoding="utf-8", errors="replace").read()
linha = next((l for l in texto.splitlines() if "[launcher] setup:" in l), "(sem linha de resultado)")
libs = [f for f in os.listdir(os.path.join(las, "extracted")) if f.startswith("lasgame")] if os.path.isdir(os.path.join(las, "extracted")) else []
print("saída %s em %.1f min | %s | %s" % (r.returncode, (time.time() - t0) / 60, linha.strip(), libs))
print("PRONTO" if "-> READY" in linha and libs else "FALHOU: ver montagem.log / lasrecomp.log")
