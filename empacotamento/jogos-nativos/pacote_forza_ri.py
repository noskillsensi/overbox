# Pacotes do Forza Horizon com o port Forza Horizon 1: ReImagined (v3 do jogo no Overbox, 12/11/2026), a partir de
# montagem\forza_ri (montar_forza_ri.py). Os dados do jogo não mudam: os pacotes 002..010 do ar continuam. Saem:
#   - forza-001 (dados + o atalho antigo): refeito sem o atalho como forza-013 (mesmos arquivos de Pinyon\game)
#   - forza-012 (Pinyon Shift fma/sse41): sai do manifest (o atalho novo apaga essas pastas em quem atualizou)
#   - forza-014: atalho novo + ReImagined\ (v3, base, forza.toml)
# Quem já tem o jogo baixa só o 013 e o 014. Saída: pacotes\forza_v3\ (zips + manifest.json). Não sobe nada.
# Uso: py -I pacote_forza_ri.py   (precisa de pacotes\forza_v2\forza-001.zip, pra saber o que era dele)
import json, os, sys, urllib.request, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import empacotar

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
MONT = os.path.join(AQUI, "montagem", "forza_ri")
SAIDA = os.path.join(AQUI, "pacotes", "forza_v3"); os.makedirs(SAIDA, exist_ok=True)
man = json.loads(urllib.request.urlopen(urllib.request.Request(
    "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/forza/manifest.json?t=1", headers={"User-Agent": "Overbox"}), timeout=30).read())
assert man["versao"] == 2 and [p["nome"] for p in man["packs"]][0] == "forza-001.zip" and man["packs"][-1]["nome"] == "forza-012.zip", "manifest do ar mudou"


def itens(rels): return sorted((r, os.path.getsize(os.path.join(MONT, r.replace("/", os.sep)))) for r in rels)


velho = [i.filename for i in zipfile.ZipFile(os.path.join(AQUI, "pacotes", "forza_v2", "forza-001.zip")).infolist() if not i.is_dir()]
dados = [r for r in velho if r.startswith("Pinyon/game/")]
assert len(dados) == len(velho) - 1 and "Forza Horizon.exe" in velho
prog = ["Forza Horizon.exe"] + [os.path.relpath(os.path.join(r, f), MONT).replace("\\", "/")
                                for r, _, fs in os.walk(os.path.join(MONT, "ReImagined")) for f in fs]
p13 = empacotar.fazer((MONT, SAIDA, "forza-013.zip", itens(dados)))
p14 = empacotar.fazer((MONT, SAIDA, "forza-014.zip", itens(prog)))
packs = [p13] + man["packs"][1:-1] + [p14]
# nenhum arquivo do jogo ficou de fora: o total de arquivos de Pinyon\game bate com a montagem
n_jogo = sum(len(fs) for _, _, fs in os.walk(os.path.join(MONT, "Pinyon", "game")))
assert sum(p["arquivos"] for p in packs[:-1]) == n_jogo, "arquivos do jogo: pacotes %d, montagem %d" % (sum(p["arquivos"] for p in packs[:-1]), n_jogo)
novo = {**{k: v for k, v in man.items() if k != "packs"}, "versao": 3, "baixar_bytes": sum(p["bytes"] for p in packs),
        "instalado_bytes": sum(p["instalado"] for p in packs), "packs": packs}
json.dump(novo, open(os.path.join(SAIDA, "manifest.json"), "w"), indent=1)
print("013: %.0f MB (%d arq) | 014: %.0f MB (%d arq) | v3: baixar %.2f GB, instalado %.2f GB, %d pacotes"
      % (p13["bytes"] / 2**20, p13["arquivos"], p14["bytes"] / 2**20, p14["arquivos"], novo["baixar_bytes"] / 2**30,
         novo["instalado_bytes"] / 2**30, len(packs)))
