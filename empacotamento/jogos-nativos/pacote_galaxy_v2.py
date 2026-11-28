# Pacote v2 do Super Mario Galaxy (Nebula 1.0.2 + versão SSE2 pra processador sem AVX2, "Mario legacy").
# Reaproveita o galaxy-002.zip do ar (só o game.pak, idêntico byte a byte ao que o Setup 1.0.2 gerou) e faz:
#   galaxy-004.zip = atalho seletor + Nebula\ (1.0.2 AVX2) + shadercache-seed + os arquivos pequenos do content
#   galaxy-005.zip = Nebula\sse2\ (runtime e módulos SSE2)
# Nenhum arquivo em dois pacotes. Quem tem a v1 baixa só o 004 e o 005.
# Uso: py pacote_galaxy_v2.py <pasta montada (montagem\galaxy_sse2\pacote_v2)> <saída>
import json, os, sys, urllib.request
import empacotar

sys.stdout.reconfigure(encoding="utf-8")
inst, saida = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.makedirs(saida, exist_ok=True)
ar = json.loads(urllib.request.urlopen(urllib.request.Request(
    "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/galaxy/manifest.json?t=%d" % os.getpid(), headers={"User-Agent": "Overbox"}), timeout=30).read())
assert ar["versao"] == 1, "o ar não está na v1"
p002 = [p for p in ar["packs"] if p["nome"] == "galaxy-002.zip"][0]
assert p002["instalado"] == os.path.getsize(os.path.join(inst, "Nebula", "content", "game.pak"))

itens = empacotar.listar(inst)
nomes = [r for r, _ in itens]
assert "Nebula/content/game.pak" in nomes and "Super Mario Galaxy.exe" in nomes and "Nebula/sse2/NebulaRuntime.exe" in nomes
assert not any(r.endswith("Nebula.exe") and "/" not in r.replace("Nebula/", "", 1) for r in nomes if r == "Nebula/Nebula.exe")
sse2 = [(r, t) for r, t in itens if r.startswith("Nebula/sse2/")]
resto = [(r, t) for r, t in itens if not r.startswith("Nebula/sse2/") and r != "Nebula/content/game.pak"]
packs = [p002]
for nome, lista in (("galaxy-004.zip", resto), ("galaxy-005.zip", sse2)):
    p = empacotar.fazer((inst, saida, nome, lista))
    print("%s: %d arquivos, %.1f MB (instalado %.1f MB)" % (nome, p["arquivos"], p["bytes"] / 2**20, p["instalado"] / 2**20))
    packs.append(p)
man = {"jogo": "galaxy", "versao": 2, "baixar_bytes": sum(p["bytes"] for p in packs),
       "instalado_bytes": sum(p["instalado"] for p in packs), "abrir": "Super Mario Galaxy.exe", "packs": packs}
assert sum(p["arquivos"] for p in packs) == len(itens), "arquivo sobrando ou repetido"
json.dump(man, open(os.path.join(saida, "manifest.json"), "w"), indent=1)
print("manifest v2: baixar %d | instalado %d | quem tem v1 baixa %.1f MB" % (
    man["baixar_bytes"], man["instalado_bytes"], sum(p["bytes"] for p in packs[1:]) / 2**20))
