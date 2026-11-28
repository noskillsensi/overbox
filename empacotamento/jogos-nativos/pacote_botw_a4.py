# Gera o pacote do Zelda BotW pro Savage Wind Alpha 4 (ou mais nova) a partir da pasta montada pelo montar_botw_a4.py
# e recompilada pelo compilar_botw.py. A Alpha 4 lê a pasta extracted/romfs/ (não o romfs.bin), então os arquivos do
# jogo vão em pacotes de ~500 MB. Nomes novos (botw4-*) pra os pacotes da v2 (botw-001/002/003) continuarem no R2: voltar
# pra v2 = subir o pacotes\manifest_botw_v2.json como botw/manifest.json.
# Pacotes: botw4-programa (Savage Wind + exefs + atalho + shaders já traduzidos), botw4-codigo (swgame.dll, compilado
# aqui) e botw4-romfs-NNN. Numa versão nova do Savage Wind da mesma série, só os dois primeiros mudam.
# Uso: py pacote_botw_a4.py <zip do release Windows> <pasta montada> <pasta de saída>
# Depois: py subir_r2.py <pasta de saída> botw  e, no overbox\catalogo.json, botw com a versão e os bytes que este script mostra.
import json, os, shutil, sys, zipfile
from multiprocessing import Pool
import empacotar

AQUI = os.path.dirname(os.path.abspath(__file__))
SO_COMPILAR = ("Savage Wind/swgen/", "Savage Wind/zig/", "Savage Wind/gamelib-src/", "Savage Wind/savagewind.dll.a")
EX = "Savage Wind/extracted/"
# o que o setup cria em extracted/ e não vai: log, marcadores do setup e a imagem antiga
EX_FORA = ("romfs.bin", "extract.log", ".extract")
ALVO = 500 * 1024 * 1024

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    zipp, montada, saida = sys.argv[1:4]
    if os.path.exists(os.path.join(saida, "manifest.json")): raise SystemExit("a pasta de saída já tem um manifest.json")
    antigo = json.load(open(os.path.join(AQUI, "pacotes", "manifest_botw.json"), encoding="utf-8"))
    lanc = os.path.join(montada, "Zelda Breath of the Wild.exe")
    shutil.copy2(os.path.join(AQUI, "jogar-botw", "Zelda Breath of the Wild.exe"), lanc)

    with zipfile.ZipFile(zipp) as z:
        programa = {n for n in z.namelist() if n.startswith("Savage Wind/") and not n.endswith("/") and not n.startswith(SO_COMPILAR)}
    programa.add("Zelda Breath of the Wild.exe")
    ex = os.path.join(montada, "Savage Wind", "extracted")
    programa |= {EX + "exefs/" + f for f in os.listdir(os.path.join(ex, "exefs"))}
    # shaders já traduzidos (pré-compilação do setup): servem em qualquer PC e tiram o engasgo da primeira vez de cada
    # efeito. Fica de fora o que é da placa de vídeo deste PC (vk_precompiled.bin, vk_pipelines.bin, precompiled.txt).
    cache = os.path.join(montada, "Savage Wind", "cache")
    for sub in ("xlate", "spirv"):
        for raiz, _, fs in os.walk(os.path.join(cache, sub)):
            programa |= {os.path.relpath(os.path.join(raiz, f), montada).replace("\\", "/") for f in fs}
    if os.path.isfile(os.path.join(cache, "vk_shader_keys.list")): programa.add("Savage Wind/cache/vk_shader_keys.list")
    # o código do jogo: tudo que o setup deixou solto em extracted/ (swgame.dll, .id, .gamebuild...)
    codigo = {EX + f for f in os.listdir(ex) if os.path.isfile(os.path.join(ex, f)) and f not in EX_FORA}
    if not {EX + "swgame.dll", EX + "swgame.dll.id"} <= codigo: raise SystemExit("falta o swgame.dll: rode o compilar_botw.py antes")
    romfs = []
    for raiz, _, fs in os.walk(os.path.join(ex, "romfs")):
        romfs += [os.path.relpath(os.path.join(raiz, f), montada).replace("\\", "/") for f in fs]
    if any(r.endswith("/LEIA.txt") for r in romfs): raise SystemExit("a pasta romfs tem o LEIA.txt do pacote antigo")
    print("programa %d arquivos | código %d (%s) | romfs %d" % (len(programa), len(codigo), ", ".join(sorted(c[len(EX):] for c in codigo)), len(romfs)), flush=True)

    tam = lambda r: os.path.getsize(os.path.join(montada, r))
    grupos, atual, soma = [], [], 0
    for r in sorted(romfs):
        t = tam(r)
        if atual and soma + t > ALVO: grupos.append(atual); atual, soma = [], 0
        atual.append((r, t)); soma += t
    if atual: grupos.append(atual)
    tarefas = [(montada, saida, "botw4-programa.zip", sorted((r, tam(r)) for r in programa)),
               (montada, saida, "botw4-codigo.zip", sorted((r, tam(r)) for r in codigo))]
    tarefas += [(montada, saida, "botw4-romfs-%03d.zip" % (i + 1), g) for i, g in enumerate(grupos)]
    os.makedirs(saida, exist_ok=True)
    packs = []
    with Pool(6) as pool:
        for p in pool.imap(empacotar.fazer, tarefas):
            packs.append(p)
            print("%s %.0f MB (%d arquivos) %d/%d" % (p["nome"], p["bytes"] / 2**20, p["arquivos"], len(packs), len(tarefas)), flush=True)
    man = {"jogo": "botw", "versao": antigo["versao"] + 1, "baixar_bytes": sum(p["bytes"] for p in packs),
           "instalado_bytes": sum(p["instalado"] for p in packs), "abrir": "Zelda Breath of the Wild.exe", "packs": packs}
    json.dump(man, open(os.path.join(saida, "manifest.json"), "w"), indent=1)
    print("versão %d: %d pacotes, download %.2f GB, instalado %.2f GB | catálogo: versao %d, baixar_bytes %d, instalado_bytes %d"
          % (man["versao"], len(packs), man["baixar_bytes"] / 2**30, man["instalado_bytes"] / 2**30, man["versao"],
             man["baixar_bytes"], man["instalado_bytes"]))
