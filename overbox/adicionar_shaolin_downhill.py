# Põe Mortal Kombat: Shaolin Monks (OpenShao 0.4.1, Xbox) e Downhill Domination (Downhill Revived 0.7.14, PS2) no
# catalogo.json local (no topo), com tamanhos e versão dos manifests do empacotamento (jogos-nativos\pacotes\manifest_<id>.json).
# Depois: py publicar_novos.py shaolin downhill
# Montagem: jogos-nativos\montagem\montar_shaolin_downhill.py; atalhos jogar-shaolin e jogar-downhill (abrem direto no jogo).
# Opções conferidas em teste escondido (09/11/2026): o jogo leu cada chave do arquivo e mostrou no log.
#  Shaolin: dados\settings.toml, só chaves do topo do arquivo (antes das [seções]); o fps_cap = 120 NÃO pegou (ficou 60).
#  Downhill: dhd.ini (chave = valor, sem seções); o atalho grava iso, window, skip_movies e auto_update = off.
import json, os

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/"
LIGA = [["true", "Ligado"], ["false", "Desligado"]]
UM = [["1", "Ligado"], ["0", "Desligado"]]


def T(arq, chave, aspas=False, tipo="toml"):
    o = {"tipo": tipo, "arquivo": arq, "chave": chave}
    if aspas: o["aspas"] = True
    return [o]


JOGOS = [{
    "id": "shaolin", "nome": "Mortal Kombat: Shaolin Monks", "plataforma": "Xbox", "tipo": "Recompilação", "genero": "Ação e luta",
    "ano": 2005, "idioma": "Inglês",
    "descricao": "Liu Kang e Kung Lao atravessam os reinos de Mortal Kombat num beat 'em up cheio de combos e Fatalities, recompilado do Xbox para rodar direto no PC, com co-op para dois.",
    "fps": "60 FPS",
    "requisito": "Pede placa de vídeo com Direct3D 12 ou Vulkan. Na primeira vez em cada área o jogo prepara os gráficos e pode dar umas travadinhas.",
    "origem": BASE + "shaolin/", "abrir": "Mortal Kombat Shaolin Monks.exe",
    "opcoes": [
        {"id": "tela", "grupo": "Tela", "nome": "Modo de tela", "valores": [["borderless", "Tela cheia"], ["windowed", "Janela"]],
         "padrao": "borderless", "onde": T("dados/settings.toml", "display_mode", True)},
        {"id": "vsync", "grupo": "Tela", "nome": "Sincronização vertical (V-Sync)", "valores": LIGA, "padrao": "true", "onde": T("dados/settings.toml", "vsync")},
        {"id": "res", "grupo": "Desempenho", "nome": "Resolução interna", "valores": [["100", "100% (padrão)"], ["150", "150%"], ["200", "200%"]],
         "padrao": "100", "onde": T("dados/settings.toml", "render_percent"), "dica": "Mais alto deixa a imagem mais nítida e pesa mais na placa de vídeo."},
        {"id": "mostrar_fps", "grupo": "Desempenho", "nome": "Mostrar FPS na tela", "valores": LIGA, "padrao": "false", "onde": T("dados/settings.toml", "show_fps")},
    ],
    "controles": [
        ["teclado", "Joga com teclado e mouse ou com controle. As teclas aparecem e mudam em Konfigure Recompilation, no menu principal ou no menu de pausa. [F9] mostra o FPS e [F10] solta o mouse."],
        ["trocar", "Controle de Xbox e DualSense funcionam direto. No modo cooperativo, o primeiro jogador usa teclado e mouse (ou um controle) e o segundo usa outro controle."],
    ],
}, {
    "id": "downhill", "nome": "Downhill Domination", "plataforma": "PS2", "tipo": "Port nativo", "genero": "Corrida",
    "ano": 2003, "idioma": "Inglês",
    "descricao": "Corrida de mountain bike ladeira abaixo, com manobras, atalhos e porrada entre os ciclistas, num port nativo do PS2 para o PC em widescreen, com resolução até 4 vezes maior e corridas online.",
    "fps": "60 FPS",
    "requisito": "Pede placa de vídeo com Direct3D 12 ou Vulkan.",
    "origem": BASE + "downhill/", "abrir": "Downhill Domination.exe",
    "opcoes": [
        {"id": "tela", "grupo": "Tela", "nome": "Modo de tela", "valores": [["borderless", "Tela cheia"], ["fullscreen", "Tela cheia exclusiva"], ["windowed", "Janela"]],
         "padrao": "borderless", "onde": T("dhd.ini", "window", tipo="ini")},
        {"id": "widescreen", "grupo": "Tela", "nome": "Widescreen 16:9", "valores": UM, "padrao": "1", "onde": T("dhd.ini", "widescreen", tipo="ini")},
        {"id": "vsync", "grupo": "Tela", "nome": "Sincronização vertical (V-Sync)", "valores": UM, "padrao": "1", "onde": T("dhd.ini", "vsync", tipo="ini")},
        {"id": "escala", "grupo": "Desempenho", "nome": "Resolução", "valores": [["1", "Original"], ["2", "2 vezes (padrão)"], ["3", "3 vezes"], ["4", "4 vezes"]],
         "padrao": "2", "onde": T("dhd.ini", "scale", tipo="ini"), "dica": "Mais alto deixa a imagem mais nítida e pesa mais na placa de vídeo."},
        {"id": "sombras", "grupo": "Desempenho", "nome": "Sombras dos ciclistas", "valores": UM, "padrao": "1", "onde": T("dhd.ini", "shadows", tipo="ini"),
         "dica": "Desligar deixa o jogo mais leve em PC fraco."},
        {"id": "particulas", "grupo": "Desempenho", "nome": "Poeira e partículas", "valores": UM, "padrao": "1", "onde": T("dhd.ini", "particles", tipo="ini"),
         "dica": "Desligar deixa o jogo mais leve em PC fraco."},
        {"id": "videos", "grupo": "Outros", "nome": "Pular os vídeos de abertura", "valores": UM, "padrao": "1", "onde": T("dhd.ini", "skip_movies", tipo="ini")},
    ],
    "controles": [
        ["teclado", "Setas guiam e inclinam o ciclista. [Espaço] pedala (duas vezes: sprint), [S] freia, [Z] e [C] dão soco e chute, [A] [D] [Q] e [E] fazem manobras, [Enter] pausa e [Esc] volta."],
        ["trocar", "Controle de Xbox, DualSense e a maioria dos controles funcionam direto. As teclas e botões mudam em OPTIONS, REVIVED SETTINGS, Controls."],
    ],
}]

cat_arq = os.path.join(AQUI, "catalogo.json")
cat = json.load(open(cat_arq, encoding="utf-8"))
novos = []
for J in JOGOS:
    m = json.load(open(os.path.join(AQUI, "..", "jogos-nativos", "pacotes", "manifest_%s.json" % J["id"])))
    assert m.get("abrir") == J["abrir"], "%s: o manifest abre outro exe (%s)" % (J["id"], m.get("abrir"))
    j = dict(J, baixar_bytes=m["baixar_bytes"], instalado_bytes=m["instalado_bytes"], versao=m.get("versao", 1))
    antigo = next((x for x in cat["jogos"] if x["id"] == J["id"]), None)
    if antigo:
        for k in ("capa", "destaque", "banners"):
            if k in antigo: j[k] = antigo[k]
    novos.append(j)
    print("%s: %.2f GB download, %.2f GB instalado, v%d" % (j["id"], j["baixar_bytes"] / 2**30, j["instalado_bytes"] / 2**30, j["versao"]))
ids = {j["id"] for j in novos}
cat["jogos"] = novos + [x for x in cat["jogos"] if x["id"] not in ids]
json.dump(cat, open(cat_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
