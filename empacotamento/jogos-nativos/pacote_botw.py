# Gera a versão nova do pacote do Zelda BotW a partir da pasta montada pelo atualizar_savagewind.py, sem refazer o pacote
# grande: o romfs.bin (15 GB) continua no botw-002.zip que já está no R2. Quem já tem o jogo baixa só o botw-001 (programa)
# e o botw-003 (código do jogo recompilado), uns 100 MB; o Overbox baixa só os pacotes que mudaram.
# Entra só o que é do Savage Wind (lista do zip do release, sem as ferramentas de compilar), do jogo e os shaders já
# traduzidos: save, configurações e o cache da placa de vídeo criados na pasta montada ficam de fora.
# Uso: py pacote_botw.py <zip do release Windows> <pasta montada> <pasta de saída>
# Depois: py subir_r2.py <pasta de saída> botw   e, no overbox\catalogo.json, botw com a versão e os bytes que este script mostra.
import json, os, shutil, sys, zipfile
import empacotar

zipp, montada, saida = sys.argv[1:4]
AQUI = os.path.dirname(os.path.abspath(__file__))
ROMFS = "Savage Wind/extracted/romfs.bin"
SO_COMPILAR = ("Savage Wind/swgen/", "Savage Wind/zig/", "Savage Wind/gamelib-src/", "Savage Wind/savagewind.dll.a")

antigo = json.load(open(os.path.join(AQUI, "pacotes", "manifest_botw.json"), encoding="utf-8"))
grande = antigo["packs"][1]
if grande["nome"] != "botw-002.zip" or grande["arquivos"] != 1: raise SystemExit("o manifest antigo não tem o romfs.bin sozinho no botw-002")

# a pasta romfs/ precisa existir pro Savage Wind considerar o jogo instalado (a tela de configuração confere);
# o pacote só leva arquivos, então vai um arquivo de aviso dentro dela
ex = os.path.join(montada, "Savage Wind", "extracted")
aviso = os.path.join(ex, "romfs", "LEIA.txt")
if not os.path.exists(aviso):
    os.makedirs(os.path.dirname(aviso), exist_ok=True)
    open(aviso, "w", encoding="utf-8").write("Pasta vazia de propósito: o jogo lê tudo do romfs.bin, ao lado. Não apague.\n")
lanc = os.path.join(montada, "Zelda Breath of the Wild.exe")
if not os.path.exists(lanc): shutil.copy2(os.path.join(AQUI, "jogar-botw", "Zelda Breath of the Wild.exe"), lanc)

with zipfile.ZipFile(zipp) as z:
    quero = {n for n in z.namelist() if n.startswith("Savage Wind/") and not n.endswith("/") and not n.startswith(SO_COMPILAR)}
quero |= {"Savage Wind/extracted/exefs/" + f for f in os.listdir(os.path.join(ex, "exefs"))}
quero |= {ROMFS, "Savage Wind/extracted/swgame.dll", "Savage Wind/extracted/swgame.dll.id", "Savage Wind/extracted/romfs/LEIA.txt",
          "Zelda Breath of the Wild.exe"}
# shaders já traduzidos (pré-compilação do setup): servem em qualquer PC e tiram o engasgo da primeira vez de cada efeito.
# Fica de fora o que é da placa de vídeo deste PC (vk_precompiled.bin, vk_pipelines.bin, precompiled.txt): o jogo refaz.
cache = os.path.join(montada, "Savage Wind", "cache")
for sub in ("xlate", "spirv"):
    for raiz, _, fs in os.walk(os.path.join(cache, sub)):
        quero |= {os.path.relpath(os.path.join(raiz, f), montada).replace("\\", "/") for f in fs}
if os.path.isfile(os.path.join(cache, "vk_shader_keys.list")): quero.add("Savage Wind/cache/vk_shader_keys.list")
faltam = sorted(r for r in quero if not os.path.isfile(os.path.join(montada, r)))
if faltam: raise SystemExit("faltam na montagem: " + ", ".join(faltam[:10]))
itens = sorted((r, os.path.getsize(os.path.join(montada, r))) for r in quero)
if dict(itens)[ROMFS] != grande["instalado"]: raise SystemExit("o romfs.bin da montagem não é o mesmo do botw-002 (tamanho diferente)")
antes = [it for it in itens if it[0] < ROMFS]     # programa + exefs     -> botw-001
depois = [it for it in itens if it[0] > ROMFS]    # código do jogo e cia  -> botw-003

os.makedirs(saida, exist_ok=True)
p1 = empacotar.fazer((montada, saida, "botw-001.zip", antes))
p3 = empacotar.fazer((montada, saida, "botw-003.zip", depois))
for novo, velho in ((p1, antigo["packs"][0]), (p3, antigo["packs"][2])):
    if novo["bytes"] == velho["bytes"] and novo["sha256"] != velho["sha256"]:
        print("ATENÇÃO: %s tem o mesmo tamanho do antigo; o subir_r2.py pularia ele. Suba esse na mão." % novo["nome"])
packs = [p1, grande, p3]
man = {"jogo": "botw", "versao": antigo.get("versao", 1) + 1, "baixar_bytes": sum(p["bytes"] for p in packs),
       "instalado_bytes": sum(p["instalado"] for p in packs), "abrir": "Zelda Breath of the Wild.exe", "packs": packs}
json.dump(man, open(os.path.join(saida, "manifest.json"), "w"), indent=1)
# (o pacotes\manifest_botw.json só vira o novo depois de subir; o antigo fica como manifest_botw_v1.json)
print("versão %d: %s %.0f MB (%d arquivos) + %s (o mesmo, já no R2) + %s %.0f MB (%d arquivos)" % (
    man["versao"], p1["nome"], p1["bytes"] / 2**20, p1["arquivos"], grande["nome"], p3["nome"], p3["bytes"] / 2**20, p3["arquivos"]))
print("quem já tem o jogo baixa %.0f MB | catálogo: versao %d, baixar_bytes %d, instalado_bytes %d"
      % ((p1["bytes"] + p3["bytes"]) / 2**20, man["versao"], man["baixar_bytes"], man["instalado_bytes"]))
