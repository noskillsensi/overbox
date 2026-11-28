# Põe o Zelda: Tears of the Kingdom no catalogo.json local (no topo), com tamanhos e versão do manifest gerado no
# empacotamento (jogos-nativos\pacotes\manifest_totk.json). Depois: py publicar_novos.py totk
import json, os

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/"
INI = lambda chave: [{"tipo": "ini", "arquivo": "totk.ini", "chave": chave}]
J = {
    "id": "totk", "nome": "Zelda: Tears of the Kingdom", "plataforma": "Switch", "tipo": "Recompilação", "genero": "Ação e aventura", "ano": 2023,
    "idioma": "Português (textos)",
    "descricao": "Link explora os céus e as profundezas de Hyrule, recompilado para rodar direto no PC a 60 FPS e em português.",
    "fps": "60 FPS",
    "requisito": "Pede processador com AVX2 e placa de vídeo com Vulkan 1.3. Na primeira vez o jogo pode travar um pouco nos primeiros minutos enquanto prepara os gráficos. F1 abre o menu de configurações do jogo.",
    "origem": BASE + "totk/", "abrir": "Zelda Tears of the Kingdom.exe",
    "opcoes": [
        {"id": "tela", "nome": "Modo de tela", "valores": [["1", "Tela cheia"], ["0", "Janela"]], "padrao": "1", "onde": INI("fullscreen")},
        {"id": "fps", "nome": "Limite de FPS", "valores": [["30", "30 (como no Switch)"], ["60", "60"]], "padrao": "60", "onde": INI("fps_limit")},
        {"id": "res", "nome": "Resolução do jogo", "valores": [["1920x1080", "1080p"], ["2560x1440", "1440p"], ["3840x2160", "4K"]], "padrao": "1920x1080",
         "onde": INI("output_res"), "dica": "Acima de 1080p fica mais nítido e bem mais pesado."},
        {"id": "mostrar_fps", "nome": "Mostrar FPS na tela", "valores": [["off", "Desligado"], ["fps", "Ligado"]], "padrao": "off", "onde": INI("perf_overlay")},
    ],
}

m = json.load(open(os.path.join(AQUI, "..", "jogos-nativos", "pacotes", "manifest_totk.json")))
j = dict(J, baixar_bytes=m["baixar_bytes"], instalado_bytes=m["instalado_bytes"], versao=m.get("versao", 1))
cat_arq = os.path.join(AQUI, "catalogo.json")
cat = json.load(open(cat_arq, encoding="utf-8"))
antigo = next((x for x in cat["jogos"] if x["id"] == "totk"), None)
if antigo:
    for k in ("capa", "destaque", "banners"):
        if k in antigo: j[k] = antigo[k]
cat["jogos"] = [j] + [x for x in cat["jogos"] if x["id"] != "totk"]
json.dump(cat, open(cat_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("totk: %.2f GB download, %.2f GB instalado, v%d" % (j["baixar_bytes"] / 2**30, j["instalado_bytes"] / 2**30, j["versao"]))
