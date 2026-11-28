# Pacote do Forza Horizon com duas versões do Pinyon Shift: a rápida (FMA3, a que estava no ar) e a compatível (SSE4.1,
# pra processador sem AVX2/FMA, ex. i7 3770). O Pinyon\pinyon_shift.exe vira o seletor (seletor-forza) que abre
# Pinyon\fma\ ou Pinyon\sse41\. Troca só o pacote do programa (forza-011): os dados do jogo e o atalho não mudam.
# Uso: py pacote_forza_compat.py <pasta do build sse4.1 (out\build\win-amd64-release)> <pasta com o programa do ar> <saída>
# Depois: subir os zips, o manifest e no catálogo forza: versao/bytes que este script mostra.
import hashlib, json, os, shutil, sys, urllib.request
import empacotar

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
build, no_ar, saida = sys.argv[1:4]
BIN = ("pinyon_shift.exe", "pinyon_shift_SpeechFacade_default.dll", "pinyon_shift_XMediaFacade_default.dll", "rexgpu-fh1.dll", "rexruntime.dll")
man = json.loads(urllib.request.urlopen(urllib.request.Request(
    "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/forza/manifest.json?t=1", headers={"User-Agent": "Overbox"}), timeout=30).read())
assert [p["nome"] for p in man["packs"]][-1] == "forza-011.zip", "o pacote do programa mudou: confira antes"

mont = os.path.join(AQUI, "montagem", "forza_v%d" % (man["versao"] + 1))
if os.path.exists(mont): shutil.rmtree(mont)
os.makedirs(os.path.join(mont, "Pinyon", "fma")); os.makedirs(os.path.join(mont, "Pinyon", "sse41"))
shutil.copy2(os.path.join(AQUI, "seletor-forza", "pinyon_shift.exe"), os.path.join(mont, "Pinyon", "pinyon_shift.exe"))
for f in BIN + ("pinyon_shift_build.json",): shutil.copy2(os.path.join(no_ar, f), os.path.join(mont, "Pinyon", "fma", f))
for f in BIN: shutil.copy2(os.path.join(build, f), os.path.join(mont, "Pinyon", "sse41", f))
base = json.load(open(os.path.join(no_ar, "pinyon_shift_build.json"), encoding="utf-8-sig"))
h = hashlib.sha256(open(os.path.join(build, "pinyon_shift.exe"), "rb").read()).hexdigest().upper()
base.update({"cpu_baseline": "sse4.1", "executable_sha256": h, "created_utc": None,
             "nota": "compilada pelo Overbox sem o git (tarball do commit acima), cpu_baseline sse4.1"})
json.dump(base, open(os.path.join(mont, "Pinyon", "sse41", "pinyon_shift_build.json"), "w", encoding="utf-8"), indent=1)

itens = []
for raiz, _, fs in os.walk(mont):
    for f in fs:
        rel = os.path.relpath(os.path.join(raiz, f), mont).replace("\\", "/")
        itens.append((rel, os.path.getsize(os.path.join(raiz, f))))
os.makedirs(saida, exist_ok=True)
novo_pack = empacotar.fazer((mont, saida, "forza-012.zip", sorted(itens)))
packs = man["packs"][:-1] + [novo_pack]
novo = {**{k: v for k, v in man.items() if k != "packs"}, "versao": man["versao"] + 1,
        "baixar_bytes": sum(p["bytes"] for p in packs), "instalado_bytes": sum(p["instalado"] for p in packs), "packs": packs}
json.dump(novo, open(os.path.join(saida, "manifest.json"), "w"), indent=1)
print("forza-012.zip %.0f MB (%d arquivos) | quem já tem baixa só ele | catálogo: versao %d, baixar_bytes %d, instalado_bytes %d"
      % (novo_pack["bytes"] / 2**20, novo_pack["arquivos"], novo["versao"], novo["baixar_bytes"], novo["instalado_bytes"]))
