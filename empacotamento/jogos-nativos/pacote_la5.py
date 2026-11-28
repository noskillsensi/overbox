# Pacote do Zelda Link's Awakening com o LAS Recomp beta 5 (ou mais novo), a partir da pasta montada pelo compilar_la.py.
# Desde a beta 5 o jogo fica em PASTAS (extracted\exefs e extracted\romfs), não mais no romfs.bin da v2 (beta 4): o atalho
# novo (jogar-zelda) apaga o romfs.bin que sobrar em quem atualizar. Nomes novos (zelda5-*) pros pacotes da v2
# (zelda-001..004) continuarem no R2: voltar = subir pacotes\manifest_zelda_v2.json como zelda/manifest.json.
#   zelda5-programa: LAS Recomp do release + atalho + shaders já traduzidos (cache\spirv, servem em qualquer placa)
#   zelda5-codigo:   o código do jogo compilado aqui (extracted\lasgame.dll + .id) + extracted\exefs
#   zelda5-romfs-NNN: extracted\romfs em pacotes de ~500 MB
# Fica de fora: extracted\.gamebuild (sobras da compilação), cache\vk_pipelines.bin* (da placa de vídeo deste PC), logs.
# Uso: py pacote_la5.py <zip do release Windows> <pasta "LAS Recomp" montada> <saída>
import json, os, shutil, sys, urllib.request, zipfile
from multiprocessing import Pool
import empacotar

AQUI = os.path.dirname(os.path.abspath(__file__))
ALVO = 500 * 1024 * 1024

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    zipp, las, saida = sys.argv[1:4]
    if os.path.exists(os.path.join(saida, "manifest.json")): raise SystemExit("a pasta de saída já tem um manifest.json")
    man = json.loads(urllib.request.urlopen(urllib.request.Request(
        "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/zelda/manifest.json?t=1", headers={"User-Agent": "Overbox"}), timeout=30).read())
    raiz = os.path.dirname(os.path.abspath(las))   # os pacotes têm "LAS Recomp/..." e o atalho na raiz
    atalho = os.path.join(raiz, "Zelda Link's Awakening.exe")
    shutil.copy2(os.path.join(AQUI, "jogar-zelda", "Zelda Link's Awakening.exe"), atalho)
    base = os.path.basename(os.path.abspath(las))  # "LAS Recomp"

    with zipfile.ZipFile(zipp) as z:
        programa = {n for n in z.namelist() if n.startswith("LAS Recomp/") and not n.endswith("/")}
    programa = {base + n[len("LAS Recomp"):] for n in programa}
    programa.add("Zelda Link's Awakening.exe")
    for r, _, fs in os.walk(os.path.join(las, "cache", "spirv")):
        programa |= {os.path.relpath(os.path.join(r, f), raiz).replace("\\", "/") for f in fs}
    ex = os.path.join(las, "extracted")
    for f in ("lasgame.dll", "lasgame.dll.id"):
        if not os.path.isfile(os.path.join(ex, f)): raise SystemExit("falta extracted/%s: rode o compilar_la.py antes" % f)
    codigo = {base + "/extracted/" + f for f in ("lasgame.dll", "lasgame.dll.id")}
    codigo |= {base + "/extracted/exefs/" + f for f in os.listdir(os.path.join(ex, "exefs"))}
    romfs = []
    for r, _, fs in os.walk(os.path.join(ex, "romfs")):
        romfs += [os.path.relpath(os.path.join(r, f), raiz).replace("\\", "/") for f in fs]
    if not any(x.endswith("/region_common/movie/opening.webm") for x in romfs): print("AVISO: sem region_common/movie/opening.webm")
    print("programa %d | código %d | romfs %d" % (len(programa), len(codigo), len(romfs)), flush=True)

    tam = lambda rel: os.path.getsize(os.path.join(raiz, rel))
    grupos, atual, soma = [], [], 0
    for rel in sorted(romfs):
        t = tam(rel)
        if atual and soma + t > ALVO: grupos.append(atual); atual, soma = [], 0
        atual.append((rel, t)); soma += t
    if atual: grupos.append(atual)
    tarefas = [(raiz, saida, "zelda5-programa.zip", sorted((r, tam(r)) for r in programa)),
               (raiz, saida, "zelda5-codigo.zip", sorted((r, tam(r)) for r in codigo))]
    tarefas += [(raiz, saida, "zelda5-romfs-%03d.zip" % (i + 1), g) for i, g in enumerate(grupos)]
    todos = [r for _, _, _, it in tarefas for r, _ in it]
    assert len(todos) == len(set(todos)), "arquivo em dois pacotes"
    os.makedirs(saida, exist_ok=True)
    packs = []
    with Pool(6) as pool:
        for p in pool.imap(empacotar.fazer, tarefas):
            packs.append(p); print("%s %.0f MB (%d arquivos) %d/%d" % (p["nome"], p["bytes"] / 2**20, p["arquivos"], len(packs), len(tarefas)), flush=True)
    novo = {"jogo": "zelda", "versao": man["versao"] + 1, "baixar_bytes": sum(p["bytes"] for p in packs),
            "instalado_bytes": sum(p["instalado"] for p in packs), "abrir": man.get("abrir", "Zelda Link's Awakening.exe"), "packs": packs}
    json.dump(novo, open(os.path.join(saida, "manifest.json"), "w"), indent=1)
    json.dump(man, open(os.path.join(AQUI, "pacotes", "manifest_zelda_v%d.json" % man["versao"]), "w"), indent=1)
    print("versão %d: %d pacotes, download %.2f GB, instalado %.2f GB | catálogo: versao %d, baixar_bytes %d, instalado_bytes %d"
          % (novo["versao"], len(packs), novo["baixar_bytes"] / 2**30, novo["instalado_bytes"] / 2**30, novo["versao"],
             novo["baixar_bytes"], novo["instalado_bytes"]))
