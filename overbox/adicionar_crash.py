# Põe o Crash of the Titans no catalogo.json local (no topo), com tamanhos e versão do manifest gerado no empacotamento
# (jogos-nativos\pacotes\manifest_crash.json). Depois: py publicar_novos.py crash
# Recompilação: CrashRecomp v1.07 (VitoMiguelF/crashott-pc), montada por jogos-nativos\montagem\montar_crash.py.
# Sem bloco "port": versão nova do CrashRecomp precisa recompilar a partir do jogo (CrashSetup), então sai como pacote novo.
# O atalho "Crash of the Titans.exe" (jogos-nativos\jogar-crash) abre o CrashOTTDE.exe e faz a ponte entre
# userdata\overbox.ini (o que as opções abaixo editam) e o userdata\settings.toml do jogo. Os padrões daqui são os mesmos
# que o atalho grava na 1ª vez (tela cheia sem borda, 60 FPS, 1080p, legendas).
import json, os

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/"
OB = lambda chave: [{"tipo": "ini", "arquivo": "userdata/overbox.ini", "chave": chave}]
LIGA = [["true", "Ligado"], ["false", "Desligado"]]
J = {
    "id": "crash", "nome": "Crash of the Titans", "plataforma": "Xbox 360", "tipo": "Recompilação", "genero": "Ação e plataforma",
    "ano": 2007, "idioma": "Português (textos e legendas)",
    "descricao": "Crash monta nos Titãs e usa os monstros contra o exército do Cortex, recompilado para rodar direto no PC em português, com legendas e co-op para dois.",
    "fps": "60 FPS ou mais",
    "requisito": "Pede placa de vídeo com Vulkan 1.3 e processador com AVX. Na primeira vez pode aparecer \"PREPARING SHADERS\" por alguns segundos enquanto o jogo prepara os gráficos.",
    "origem": BASE + "crash/", "abrir": "Crash of the Titans.exe",
    "opcoes": [
        {"id": "tela", "nome": "Modo de tela", "valores": [["borderless", "Tela cheia"], ["fullscreen", "Tela cheia exclusiva"], ["windowed", "Janela"]],
         "padrao": "borderless", "onde": OB("window")},
        {"id": "fps", "nome": "Limite de FPS", "valores": [["30", "30 (original)"], ["60", "60"], ["120", "120"], ["0", "Sem limite"]],
         "padrao": "60", "onde": OB("fps_limit")},
        {"id": "res", "nome": "Resolução do jogo", "valores": [["1280x720", "720p (original)"], ["1600x900", "900p"], ["1920x1080", "1080p"],
                                                              ["2560x1440", "1440p"], ["3840x2160", "4K"]],
         "padrao": "1920x1080", "onde": OB("resolution"), "dica": "Resolução menor deixa o jogo mais leve."},
        {"id": "vsync", "nome": "Sincronização vertical (V-Sync)", "valores": LIGA, "padrao": "false", "onde": OB("vsync")},
        {"id": "legendas", "nome": "Legendas", "valores": LIGA, "padrao": "true", "onde": OB("subtitles"),
         "dica": "As vozes são em inglês. As legendas mostram as falas em português."},
        {"id": "mostrar_fps", "nome": "Mostrar FPS na tela", "valores": [["off", "Desligado"], ["fps", "Ligado"]], "padrao": "off", "onde": OB("overlay")},
    ],
    "controles": [
        ["teclado", "[W] [A] [S] [D] anda, [Espaço] pula, o botão esquerdo do mouse (ou [J]) dá o golpe fraco e o direito (ou [K]) o golpe forte. [Shift] defende, [R] gira, [E] interage, [F] finaliza e [Esc] pausa."],
        ["trocar", "Controle de Xbox e DualSense funcionam direto, e um segundo controle entra como jogador 2. As teclas mudam no menu SETTINGS do próprio jogo."],
    ],
}

m = json.load(open(os.path.join(AQUI, "..", "jogos-nativos", "pacotes", "manifest_crash.json")))
assert m.get("abrir") == J["abrir"], "o manifest abre outro exe: %s" % m.get("abrir")
j = dict(J, baixar_bytes=m["baixar_bytes"], instalado_bytes=m["instalado_bytes"], versao=m.get("versao", 1))
cat_arq = os.path.join(AQUI, "catalogo.json")
cat = json.load(open(cat_arq, encoding="utf-8"))
antigo = next((x for x in cat["jogos"] if x["id"] == "crash"), None)
if antigo:
    for k in ("capa", "destaque", "banners"):
        if k in antigo: j[k] = antigo[k]
cat["jogos"] = [j] + [x for x in cat["jogos"] if x["id"] != "crash"]
json.dump(cat, open(cat_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("crash: %.2f GB download, %.2f GB instalado, v%d" % (j["baixar_bytes"] / 2**30, j["instalado_bytes"] / 2**30, j["versao"]))
