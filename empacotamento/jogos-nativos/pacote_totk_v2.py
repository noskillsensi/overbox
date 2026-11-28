# Gera a versão 2 do pacote do Zelda TotK (TotK-Setup 0.1.9) a partir de uma instalação já atualizada, sem refazer o
# pacote grande: o romfs.bin (16 GB) continua no totk-002.zip que já está no R2.
#   totk-007.zip  = o que era o totk-001 (SDL3, exefs, romfs-index, romfs-patches...) com o atalho novo, que cria o
#                   totk.ini com os padrões quando ele não existe
#   totk-002.zip  = o mesmo de antes (romfs.bin)
#   totk-008.zip+ = totk.exe 0.1.9, tradutor, seeds, shader-prepared.bin, shader-cache\shader-cache.pack (a 0.1.9 junta os
#                   ~117 mil arquivos soltos do cache num arquivo só; o jogo lê o pack primeiro) e as pastas novas da 0.1.9
#                   (romfs-patches-<ultrawide> e romfs-patches-xbox)
# Fica de fora: o totk.ini (quem já tem o jogo não perde o que escolheu, nem os botões do menu F1), profile\ (saves),
# logs\, totk-install.json e o cache da placa de vídeo (pipeline-*.bin, shader-answers.bin, shader-programs.bin).
# Nenhum arquivo aparece em dois pacotes (a ordem em que o Overbox extrai não importa). Quem já tem o jogo baixa só
# o 007 e o 008+; os arquivos soltos antigos do shader-cache ficam no PC dele (o jogo lê o pack antes deles).
# Uso: py pacote_totk_v2.py <instalação atualizada> <conteudo_totk_v1.json> <pasta de saída>
# Depois: py subir_r2.py <pasta de saída> totk   e, no catálogo, totk com a versão e os bytes que este script mostra.
import json, os, shutil, sys
import empacotar

inst, conteudo, saida = sys.argv[1:4]
AQUI = os.path.dirname(os.path.abspath(__file__))
FORA_PASTAS = ("profile", "logs", "_baixando")
FORA_ARQ = ("totk.ini", "totk-install.json", "pipeline-cache.bin", "pipeline-keys.bin", "shader-answers.bin", "shader-programs.bin")
ATALHO = "Zelda Tears of the Kingdom.exe"

v1 = json.load(open(conteudo, encoding="utf-8"))
antigo = v1["manifest"]
grande = antigo["packs"][1]
if grande["nome"] != "totk-002.zip" or grande["arquivos"] != 1: raise SystemExit("o manifest v1 não tem o romfs.bin sozinho no totk-002")
ROMFS = v1["pacotes"]["totk-002.zip"][0][0]
programa = [n for n, _, _ in v1["pacotes"]["totk-001.zip"]]

# montagem por hardlinks (mesmo disco), com o atalho novo
mont = os.path.join(AQUI, "montagem", "totk_v2")
if os.path.exists(mont): raise SystemExit("já existe: " + mont)
itens = []
for raiz, dirs, arqs in os.walk(inst):
    rel_r = os.path.relpath(raiz, inst).replace("\\", "/")
    if rel_r == ".": dirs[:] = [d for d in dirs if d not in FORA_PASTAS]
    for a in arqs:
        rel = a if rel_r == "." else rel_r + "/" + a
        if rel in FORA_ARQ or rel == ROMFS: continue
        if rel.startswith("shader-cache/") and rel != "shader-cache/shader-cache.pack": continue   # só o pack (sem o que o jogo traduziu depois)
        b = os.path.join(mont, rel); os.makedirs(os.path.dirname(b), exist_ok=True)
        if rel == ATALHO: shutil.copy2(os.path.join(AQUI, "jogar-totk", ATALHO), b)
        else: os.link(os.path.join(raiz, a), b)
        itens.append((rel, os.path.getsize(b)))
itens.sort()
nomes = {n for n, _ in itens}
faltam = [n for n in programa if n not in nomes and n != ROMFS]
if faltam: raise SystemExit("faltam arquivos do pacote de programa: %s" % faltam)
for need in ("totk.exe", "totk_xlate.exe", "shader-prepared.bin", "shader-cache/shader-cache.pack", "seed-programs.bin"):
    if need not in nomes: raise SystemExit("falta " + need)
if os.path.getsize(os.path.join(inst, ROMFS)) != grande["instalado"]: raise SystemExit("o romfs.bin não é o mesmo do totk-002")

parte_prog = [it for it in itens if it[0] in programa]
resto = [it for it in itens if it[0] not in programa]
grupos, atual, soma = [], [], 0
for it in resto:
    if atual and soma + it[1] > empacotar.ALVO: grupos.append(atual); atual, soma = [], 0
    atual.append(it); soma += it[1]
if atual: grupos.append(atual)

os.makedirs(saida, exist_ok=True)
p7 = empacotar.fazer((mont, saida, "totk-007.zip", parte_prog))
novos = [empacotar.fazer((mont, saida, "totk-%03d.zip" % (8 + i), g)) for i, g in enumerate(grupos)]
packs = [p7, grande] + novos
man = {"jogo": "totk", "versao": antigo.get("versao", 1) + 1, "baixar_bytes": sum(p["bytes"] for p in packs),
       "instalado_bytes": sum(p["instalado"] for p in packs), "abrir": antigo["abrir"], "packs": packs}
json.dump(man, open(os.path.join(saida, "manifest.json"), "w"), indent=1)
for p in [p7] + novos:
    print("%s %.0f MB (%d arquivos, %.0f MB instalados)" % (p["nome"], p["bytes"] / 2**20, p["arquivos"], p["instalado"] / 2**20))
print("versão %d: quem já tem o jogo baixa %.0f MB | catálogo: versao %d, baixar_bytes %d, instalado_bytes %d" % (
    man["versao"], sum(p["bytes"] for p in [p7] + novos) / 2**20, man["versao"], man["baixar_bytes"], man["instalado_bytes"]))
