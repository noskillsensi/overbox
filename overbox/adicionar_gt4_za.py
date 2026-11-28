# Põe o Gran Turismo 4 e o Pokémon Legends Z-A no catalogo.json local (no topo), com tamanhos e versão do manifest
# gerado no empacotamento (jogos-nativos\pacotes\manifest_<id>.json). Uso: py adicionar_gt4_za.py [gt4] [pokeza]
import json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/"
PAC = os.path.join(AQUI, "..", "jogos-nativos", "pacotes")
SIM_NAO = lambda lig, des: [["1", lig], ["0", des]]

JOGOS = {
    "gt4": {
        "id": "gt4", "nome": "Gran Turismo 4", "plataforma": "PS2", "tipo": "Recompilação", "genero": "Corrida", "ano": 2004,
        "idioma": "Inglês",
        "descricao": "Mais de 700 carros e 50 pistas, recompilado para rodar direto no PC a 60 FPS, em widescreen e alta resolução.",
        "fps": "60 FPS", "requisito": "Pede placa de vídeo com Vulkan.",
        "origem": BASE + "gt4/", "abrir": "Gran Turismo 4.exe",
        "opcoes": [
            {"id": "tela", "nome": "Modo de tela", "valores": [["1", "Tela cheia"], ["0", "Janela"]], "padrao": "1",
             "onde": [{"tipo": "ini", "arquivo": "overbox.ini", "chave": "tela"}]},
            {"id": "escala", "nome": "Resolução interna",
             "valores": [["auto", "Automática (pela tela)"], ["2", "2x"], ["3", "3x (1080p)"], ["4", "4x"], ["6", "6x (4K)"]], "padrao": "auto",
             "onde": [{"tipo": "ini", "arquivo": "overbox.ini", "chave": "escala"}],
             "dica": "Quanto maior, mais nítido e mais pesado. A automática acompanha a resolução do monitor."},
            {"id": "fps", "nome": "Mostrar FPS na tela", "valores": [["0", "Desligado"], ["1", "Ligado"]], "padrao": "0",
             "onde": [{"tipo": "ini", "arquivo": "overbox.ini", "chave": "fps"}]},
        ],
        "controles": [
            ["teclado", "[W] acelera, [S] freia, [A] [D] ou as setas viram, [Espaço] é o freio de mão, [Shift] o nitro e [R] / [F] trocam a marcha."],
            ["trocar", "Controle já vem pronto, com gatilhos de pressão no acelerador e no freio. [Backspace] volta e [P] pausa."],
        ],
    },
    "pokeza": {
        "id": "pokeza", "nome": "Pokémon Legends Z-A", "plataforma": "Switch", "tipo": "Recompilação", "genero": "RPG", "ano": 2025,
        "idioma": "Inglês",
        "descricao": "Aventura na Cidade de Lumiose com batalhas em tempo real, recompilada para rodar direto no PC a 60 FPS (no Switch roda a 30).",
        "fps": "60 FPS",
        "requisito": "Versão em desenvolvimento: pode ter tela preta rápida e alguns ícones do Switch. No começo o nome do personagem é digitado no teclado. Pede placa de vídeo com Vulkan 1.3.",
        "origem": BASE + "pokeza/", "abrir": "Pokemon Legends Z-A.exe",
        "opcoes": [
            {"id": "tela", "nome": "Modo de tela", "valores": [["1", "Tela cheia"], ["0", "Janela"]], "padrao": "1",
             "onde": [{"tipo": "ini", "arquivo": "ZA Recomp/larecomp.ini", "chave": "fullscreen"}]},
            {"id": "fps", "nome": "FPS", "valores": [["1", "60"], ["0", "30 (como no Switch)"]], "padrao": "1",
             "onde": [{"tipo": "ini", "arquivo": "ZA Recomp/larecomp.ini", "chave": "fps60"}]},
            {"id": "res", "nome": "Resolução interna", "valores": [["1x", "1080p"], ["1.5x", "1620p"], ["2x", "4K"]], "padrao": "1x",
             "onde": [{"tipo": "ini", "arquivo": "ZA Recomp/larecomp.ini", "chave": "resolution"}],
             "dica": "Acima de 1080p fica mais nítido e bem mais pesado."},
            {"id": "mostrar_fps", "nome": "Mostrar FPS na tela", "valores": [["0", "Desligado"], ["1", "Ligado"]], "padrao": "0",
             "onde": [{"tipo": "ini", "arquivo": "ZA Recomp/larecomp.ini", "chave": "show_fps"}]},
        ],
        "controles": [
            ["teclado", "[W] [A] [S] [D] anda, botão direito do mouse + mouse mexe a câmera, [Enter] confirma e [Backspace] volta."],
            ["trocar", "[F1] abre o menu do jogo: em Controls você troca teclas e botões do controle."],
        ],
    },
}

cat_arq = os.path.join(AQUI, "catalogo.json")
cat = json.load(open(cat_arq, encoding="utf-8"))
for oid in sys.argv[1:] or list(JOGOS):
    m = json.load(open(os.path.join(PAC, "manifest_%s.json" % oid)))
    j = dict(JOGOS[oid], baixar_bytes=m["baixar_bytes"], instalado_bytes=m["instalado_bytes"], versao=m.get("versao", 1))
    antigo = next((x for x in cat["jogos"] if x["id"] == oid), None)
    if antigo:
        for k in ("capa", "destaque", "banners"):
            if k in antigo: j[k] = antigo[k]
    cat["jogos"] = [j] + [x for x in cat["jogos"] if x["id"] != oid]
    print("%-7s %.2f GB download, %.2f GB instalado, v%d" % (oid, j["baixar_bytes"] / 2**30, j["instalado_bytes"] / 2**30, j["versao"]))
json.dump(cat, open(cat_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
