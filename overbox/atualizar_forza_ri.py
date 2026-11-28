# Troca a ficha do Forza Horizon no catalogo.json local pelo port Forza Horizon 1: ReImagined (v3 do jogo, 12/11/2026):
# opções novas (gravam em ReImagined\forza.toml, que o atalho copia pro jogo ao abrir), texto, controles e os tamanhos
# do manifest de jogos-nativos\pacotes\forza_v3. O jogo fica no mesmo lugar da lista.
# Depois: jogos-nativos\publicar_manifest.py forza  e  publicar_catalogo.py.
# Montagem: jogos-nativos\montagem\montar_forza_ri.py; atalho jogar-forza-ri; pacotes pacote_forza_ri.py.
# As chaves são as do launcher do ReImagined (launcher/forza_launcher/schema.py, v0.3.5); overbox_online é do nosso atalho.
import json, os

AQUI = os.path.dirname(os.path.abspath(__file__))
ARQ = "ReImagined/forza.toml"
SIM = [["true", "Ligado"], ["false", "Desligado"]]


def T(chave, aspas=False, parte=None):
    o = {"tipo": "toml", "arquivo": ARQ, "chave": chave}
    if aspas: o["aspas"] = True
    if parte is not None: o["parte"] = parte
    return o


OPCOES = [
    {"id": "tela", "grupo": "Tela", "nome": "Modo de tela", "valores": [["true", "Tela cheia"], ["false", "Janela"]], "padrao": "true", "onde": [T("fullscreen")]},
    {"id": "vsync", "grupo": "Tela", "nome": "Sincronização vertical (V-Sync)", "valores": SIM, "padrao": "true", "onde": [T("vsync")]},
    {"id": "fps", "grupo": "Desempenho", "nome": "Limite de FPS", "valores": [["30", "30 (como no Xbox 360)"], ["60", "60"], ["120", "120"], ["144", "144"]],
     "padrao": "60", "onde": [T("frame_rate")], "dica": "Quantos quadros por segundo o jogo desenha. Se o PC não segurar 60, use 30."},
    {"id": "escala", "grupo": "Desempenho", "nome": "Resolução interna", "valores": [["1", "1x (720p)"], ["2", "2x (1440p)"]], "padrao": "1",
     "onde": [T("resolution_scale")], "dica": "2x deixa a imagem bem mais nítida e pede placa de vídeo forte."},
    {"id": "detalhe", "grupo": "Desempenho", "nome": "Detalhe do mundo", "padrao": "consolexconsolexconsole",
     "valores": [["consolexconsolexconsole", "Original"], ["highxhighxhigh", "Alto"], ["ultraxultraxultra", "Máximo"]],
     "onde": [T("world_shadow_detail", True, 0), T("world_texture_detail", True, 1), T("world_car_detail", True, 2)],
     "dica": "Sombras, texturas e carros com detalhe mais longe. Em PC fraco, deixe em Original."},
    {"id": "api", "grupo": "Desempenho", "nome": "Motor gráfico", "valores": [["vulkan", "Vulkan (recomendado)"], ["d3d12", "Direct3D 12"]], "padrao": "vulkan",
     "onde": [T("gpu_backend", True)], "dica": "Se a tela ficar preta ou piscando no Vulkan, tente o Direct3D 12."},
    {"id": "ampliacao", "grupo": "Imagem", "nome": "Ampliação para a tela", "valores": [["fsr", "AMD FSR 1 (mais nítido)"], ["bilinear", "Simples"]], "padrao": "fsr",
     "onde": [T("present_effect", True)]},
    {"id": "aniso", "grupo": "Imagem", "nome": "Filtro anisotrópico", "valores": [["-1", "Do jogo"], ["3", "4x"], ["4", "8x"], ["5", "16x"]], "padrao": "3",
     "onde": [T("anisotropic_override")], "dica": "Deixa o asfalto e as placas nítidos à distância."},
    {"id": "blur", "grupo": "Imagem", "nome": "Desfoque de movimento", "valores": SIM, "padrao": "true", "onde": [T("motion_blur")]},
    {"id": "teclado", "grupo": "Controles", "nome": "Jogar no teclado", "valores": SIM, "padrao": "true", "onde": [T("mnk_mode")],
     "dica": "Com controle ligado no PC, o controle funciona de qualquer jeito."},
    {"id": "mouse", "grupo": "Controles", "nome": "Mouse mexe a câmera", "valores": SIM, "padrao": "false", "onde": [T("mnk_mouse")]},
    {"id": "vibracao", "grupo": "Controles", "nome": "Vibração do controle", "valores": SIM, "padrao": "true", "onde": [T("vibration")]},
    {"id": "online", "grupo": "Outros", "nome": "Jogar online", "valores": SIM, "padrao": "true", "onde": [T("overbox_online")],
     "dica": "Mundo aberto com outros jogadores, ranking e amigos num servidor da comunidade. Desligado, o jogo fica só no seu PC."},
    {"id": "idioma", "grupo": "Outros", "nome": "Idioma do jogo", "valores": [["9x13", "Português (Brasil)"], ["1x103", "Inglês (EUA)"], ["5x71", "Espanhol (México)"]],
     "padrao": "9x13", "onde": [T("user_language", parte=0), T("user_country", parte=1)], "dica": "Textos e vozes do jogo."},
    {"id": "abertura", "grupo": "Outros", "nome": "Vídeos de abertura", "valores": [["false", "Mostrar"], ["true", "Pular"]], "padrao": "false", "onde": [T("skip_startup_movies")]},
]
FICHA = {
    "tipo": "Recompilação", "idioma": "Português",
    "descricao": "O festival Horizon no Colorado: corridas de rua, estradas de montanha e mais de 100 carros, recompilado do Xbox 360 para rodar direto no PC, em português e com o online de volta: mundo aberto com até 8 jogadores, ranking e amigos.",
    "fps": "60 FPS",
    "requisito": "Pede placa de vídeo com Vulkan 1.3 ou Direct3D 12. O online usa um servidor da comunidade e pode ficar fora do ar; o jogo continua funcionando sozinho.",
    "opcoes": OPCOES,
    "controles": [
        ["teclado", "[A] [D] viram, [E] acelera, [Q] freia e dá ré, [Espaço] é o freio de mão e [3] troca a câmera. Nos menus: [W] [A] [S] [D] andam, [Espaço] confirma, [Backspace] volta e [Enter] pausa."],
        ["trocar", "Controle de Xbox e DualSense funcionam direto. [F8] abre a lista de amigos e [F9] o chat do online."],
    ],
}

cat_arq = os.path.join(AQUI, "catalogo.json")
cat = json.load(open(cat_arq, encoding="utf-8"))
m = json.load(open(os.path.join(AQUI, "..", "jogos-nativos", "pacotes", "forza_v3", "manifest.json")))
j = next(x for x in cat["jogos"] if x["id"] == "forza")
assert m["abrir"] == j["abrir"] and m["versao"] == 3
j.update(FICHA); j.update(baixar_bytes=m["baixar_bytes"], instalado_bytes=m["instalado_bytes"], versao=m["versao"])
json.dump(cat, open(cat_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("forza: v%d, %.2f GB download, %.2f GB instalado, %d opções" % (j["versao"], j["baixar_bytes"] / 2**30, j["instalado_bytes"] / 2**30, len(OPCOES)))
