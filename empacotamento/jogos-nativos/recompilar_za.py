# Recompila só o código do Pokémon Z-A (extracted\lasgame.dll) a partir dos arquivos já importados (exefs + romfs.bin),
# sem importar de novo, com a janela escondida. Fecha o ZA Recomp quando a compilação termina (ele abriria o jogo).
# Uso: py recompilar_za.py "<pasta do ZA Recomp>" [v2]      (v2 = versão pra processador sem AVX2)
import os, subprocess, sys, time

za = sys.argv[1]
v2 = len(sys.argv) > 2 and sys.argv[2] == "v2"
dll = os.path.join(za, "extracted", "lasgame.dll")
env = dict(os.environ, LARECOMP_HIDDEN="1", LARECOMP_NO_UPDATE_CHECK="1", LARECOMP_LAUNCHER_EXTRACT="")
if v2: env["LARECOMP_OLD_CPU"] = "1"
log = open(os.path.join(za, "recompilar%s.log" % ("_v2" if v2 else "")), "w", encoding="utf-8", errors="replace")
t0 = time.time()
p = subprocess.Popen([os.path.join(za, "lasrecomp.exe"), "extracted"], cwd=za, env=env, stdout=log, stderr=subprocess.STDOUT)
viu_compilar = False
while p.poll() is None:
    time.sleep(10)
    log.flush()
    texto = open(log.name, encoding="utf-8", errors="replace").read()
    if "[gamebuild]" in texto: viu_compilar = True
    if ("[gamebuild] done" in texto and os.path.exists(dll + ".id")) or "[gamebuild] failed" in texto and texto.count("[gamebuild] failed") >= 2:
        time.sleep(5); p.kill(); break
    if time.time() - t0 > 3600: p.kill(); print("demorou demais"); break
texto = open(log.name, encoding="utf-8", errors="replace").read()
print("\n".join(l for l in texto.splitlines() if "gamebuild]" in l and "progress" not in l)[-2500:])
print("id:", open(dll + ".id").read().strip() if os.path.exists(dll + ".id") else "(sem lasgame.dll)", "| %.1f min" % ((time.time() - t0) / 60))
