# Versão nova do pacote do Zelda TotK a partir da instalação já atualizada (TotK-Setup em modo update), mandando pros
# clientes só o que mudou. Generaliza o pacote_totk_v2.py:
#   - compara a instalação com cada pacote que está no ar (conteudo_totk_vN.json do montagem\listar_pacotes.py, por
#     tamanho e CRC; o romfs.bin de 16 GB só por tamanho): pacote com TODOS os arquivos iguais é reaproveitado (o
#     cliente não baixa de novo); os outros saem do manifest e os arquivos deles entram nos pacotes novos
#   - nenhum arquivo em dois pacotes (a ordem em que o Overbox extrai não importa)
#   - fica de fora o mesmo da v2: totk.ini (cada cliente mantém o seu; o atalho cria se faltar), profile\, logs\,
#     totk-install.json, o cache da placa (pipeline-*.bin, shader-answers.bin, shader-programs.bin) e os arquivos
#     soltos do shader-cache (só o shader-cache.pack vai)
# Uso: py pacote_totk_novo.py <instalação atualizada> <conteudo_totk_vN.json> <pasta de saída>
# Depois: py subir_r2.py <pasta de saída> totk ; catálogo com a versão/bytes que este script mostra.
import json, os, sys, zlib
import empacotar

inst, conteudo, saida = sys.argv[1:4]
AQUI = os.path.dirname(os.path.abspath(__file__))
FORA_PASTAS = ("profile", "logs", "_baixando", "build-cache")   # build-cache/rebuild.txt (0.3.1+) aponta pro TotK-Setup deste PC: no cliente não existe
FORA_ARQ = ("totk.ini", "totk-install.json", "pipeline-cache.bin", "pipeline-keys.bin", "shader-answers.bin", "shader-programs.bin")
ROMFS = "romfs/romfs.bin"

v = json.load(open(conteudo, encoding="utf-8"))
man, listas = v["manifest"], v["pacotes"]

agora = {}
for raiz, dirs, arqs in os.walk(inst):
    rel_r = os.path.relpath(raiz, inst).replace("\\", "/")
    if rel_r == ".": dirs[:] = [d for d in dirs if d not in FORA_PASTAS]
    for a in arqs:
        rel = a if rel_r == "." else rel_r + "/" + a
        if rel in FORA_ARQ: continue
        if rel.startswith("shader-cache/") and rel != "shader-cache/shader-cache.pack": continue
        agora[rel] = os.path.getsize(os.path.join(raiz, a))
for need in ("totk.exe", "totk_xlate.exe", "shader-prepared.bin", "shader-cache/shader-cache.pack", ROMFS, "Zelda Tears of the Kingdom.exe"):
    if need not in agora: raise SystemExit("falta na instalação: " + need)

_crc = {}
def crc(rel):
    if rel not in _crc:
        c = 0
        with open(os.path.join(inst, rel), "rb") as f:
            for b in iter(lambda: f.read(1 << 22), b""): c = zlib.crc32(b, c)
        _crc[rel] = c & 0xFFFFFFFF
    return _crc[rel]

reusa, cobertos, sumiram = [], set(), []
for p in man["packs"]:
    itens = listas[p["nome"]]
    sumiram += [n for n, _, _ in itens if n not in agora]
    igual = all(n in agora and agora[n] == t and (n == ROMFS or crc(n) == c) for n, t, c in itens)
    print("%-13s %5d arquivos -> %s" % (p["nome"], len(itens), "REAPROVEITA" if igual else "refaz"))
    if igual: reusa.append(p); cobertos |= {n for n, _, _ in itens}
if ROMFS not in cobertos: raise SystemExit("o romfs.bin mudou?! não refaço o pacote de 16 GB por aqui")
if sumiram: print("arquivos que existiam e sumiram na versão nova (ficam no PC de quem já tem):", sumiram[:20])

resto = sorted((rel, t) for rel, t in agora.items() if rel not in cobertos)
mont = os.path.join(AQUI, "montagem", "totk_v%d" % (man["versao"] + 1))
if os.path.exists(mont): raise SystemExit("já existe: " + mont)
for rel, _ in resto:
    b = os.path.join(mont, rel); os.makedirs(os.path.dirname(b), exist_ok=True)
    os.link(os.path.join(inst, rel), b)
grupos, atual, soma = [], [], 0
for it in resto:
    if atual and soma + it[1] > empacotar.ALVO: grupos.append(atual); atual, soma = [], 0
    atual.append(it); soma += it[1]
if atual: grupos.append(atual)

# nomes novos depois do maior que já existiu (os da v1, 001 a 006, continuam no R2)
prox = max([int(n[5:8]) for n in listas] + [6]) + 1
os.makedirs(saida, exist_ok=True)
novos = [empacotar.fazer((mont, saida, "totk-%03d.zip" % (prox + i), g)) for i, g in enumerate(grupos)]
packs = reusa + novos
novo = {"jogo": "totk", "versao": man["versao"] + 1, "baixar_bytes": sum(p["bytes"] for p in packs),
        "instalado_bytes": sum(p["instalado"] for p in packs), "abrir": man["abrir"], "packs": packs}
json.dump(novo, open(os.path.join(saida, "manifest.json"), "w"), indent=1)
for p in novos: print("novo %s %.0f MB (%d arquivos, %.0f MB instalados)" % (p["nome"], p["bytes"] / 2**20, p["arquivos"], p["instalado"] / 2**20))
print("versão %d: quem já tem a v%d baixa %.0f MB | catálogo: versao %d, baixar_bytes %d, instalado_bytes %d" % (
    novo["versao"], man["versao"], sum(p["bytes"] for p in novos) / 2**20, novo["versao"], novo["baixar_bytes"], novo["instalado_bytes"]))
