# Prepara o Pokémon Legends Z-A (ZA Recomp) sem janela: importa o jogo do .nsp + prod.keys e recompila o código do jogo
# nas duas versões (x86-64-v3 = PCs com AVX2, rápido; x86-64-v2 = processadores antigos), pra o cliente não precisar
# recompilar nada (no PC dele isso levaria de 10 a 30 min).
# Uso: py preparar_za.py "<pasta do ZA Recomp>" "<pasta com o .nsp e as keys>"
import os, subprocess, sys, time

za, fonte = sys.argv[1], sys.argv[2]
exe = os.path.join(za, "lasrecomp.exe")

def rodar(nome, **extra):
    env = dict(os.environ, LARECOMP_HIDDEN="1", LARECOMP_NO_UPDATE_CHECK="1", **extra)
    t0 = time.time()
    r = subprocess.run([exe], cwd=za, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    saida = r.stdout or ""
    open(os.path.join(za, "preparar_%s.log" % nome), "w", encoding="utf-8").write(saida)
    print("== %s: saída %d em %.1f min" % (nome, r.returncode, (time.time() - t0) / 60), flush=True)
    print(saida[-3000:], flush=True)
    return saida

# 1) importa + compila pra este processador (AVX2 -> v3)
s1 = rodar("v3", LARECOMP_LAUNCHER_SETUP=fonte)
# 2) compila de novo forçando a versão de processador antigo (v2), aproveitando os arquivos já importados
s2 = rodar("v2", LARECOMP_LAUNCHER_SETUP=fonte, LARECOMP_OLD_CPU="1")
for raiz, _, arqs in os.walk(za):
    for a in arqs:
        if a.startswith("lasgame") or a.endswith(".id"): print(os.path.join(raiz, a), os.path.getsize(os.path.join(raiz, a)))
