# Opcoes de configuracao (FPS, resolucao, tela) de cada jogo do Overbox, gravadas no catalogo.json.
# O app mostra uma fileira de botoes por opcao e grava o valor escolhido nos lugares de "onde".
# Uso: python opcoes_jogos.py   (depois: python publicar_catalogo.py)
import json, os

AQUI = os.path.dirname(os.path.abspath(__file__))


def op(id, nome, valores, padrao, onde, dica=None):
    d = {"id": id, "nome": nome, "valores": valores, "padrao": padrao, "onde": onde}
    if dica: d["dica"] = dica
    return d


def ini(arq, chave, **k): return dict(tipo="ini", arquivo=arq, chave=chave, **k)
def toml(arq, chave, **k): return dict(tipo="toml", arquivo=arq, chave=chave, **k)
def js(arq, chave): return dict(tipo="json", arquivo=arq, chave=chave)
def env(chave): return dict(tipo="env", chave=chave)


LIGA = [["true", "Ligado"], ["false", "Desligado"]]
LIGA01 = [["1", "Ligado"], ["0", "Desligado"]]
TELA_HAYATO = [["Borderless", "Tela cheia"], ["Fullscreen", "Tela cheia exclusiva"], ["Windowed", "Janela"]]

GOW3 = "gow3-windows/gow3.ini"
BB = "bbport-windows/bbport.ini"
TO = "TOport/bbport.ini"
ISS = "%APPDATA%/infamous-launcher/settings.json"
TLG = "%APPDATA%/tlg-launcher/settings.json"
BLACK = "port/black.ini"
BT3 = "bt3_settings.txt"
DP = "downpour.toml"
BOTW = "Savage Wind/savagewind.ini"
DANTE = "Dante/dantes_inferno.toml"
TP = "%APPDATA%/TwilitRealm/Dusklight/config.json"
WW = "%APPDATA%/BlueWake/settings.ini"
LIGA_TELA = [["true", "Tela cheia"], ["false", "Janela"]]
ZELDA = "LAS Recomp/larecomp.ini"
SOTC = "%APPDATA%/sotc-launcher/settings.json"

OPCOES = {
    "gow3": [
        op("tela", "Modo de tela", [["borderless", "Tela cheia"], ["fullscreen", "Tela cheia exclusiva"], ["windowed", "Janela"]], "borderless", [ini(GOW3, "display_mode")]),
        op("fps", "FPS do jogo", [["60", "60"], ["120", "120"], ["240", "240"]], "120", [ini(GOW3, "engine_fps")]),
        op("limite", "Limite de FPS", [["30", "30"], ["60", "60"], ["120", "120"], ["240", "240"], ["0", "Sem limite"]], "0", [ini(GOW3, "fps_limit")],
           "Segura o FPS num valor fixo. Ajuda a deixar o jogo mais estável em PC mais fraco."),
        op("res", "Resolução", [["480p", "480p"], ["720p", "720p"], ["native", "1080p"], ["1440p", "1440p"], ["1800p", "1800p"], ["4K", "4K"]], "native", [ini(GOW3, "render_resolution")],
           "Resolução menor deixa o jogo mais leve."),
        op("vsync", "VSync", LIGA01, "1", [ini(GOW3, "vsync")]),
        op("mostrar_fps", "Mostrar FPS na tela", LIGA01, "0", [ini(GOW3, "show_fps")]),
    ],
    "theorder": [
        op("fps", "FPS", [["30", "30 (como no PS4)"], ["60", "60"], ["90", "90"], ["120", "120"]], "60", [ini(TO, "fps_limit")]),
        op("res", "Resolução", [["1280x720", "720p"], ["1920x1080", "1080p"], ["2560x1440", "1440p"], ["3840x2160", "4K"]], "1920x1080", [ini(TO, "output_res")],
           "Resolução menor deixa o jogo mais leve."),
        op("aa", "Anti-aliasing", [["game", "Do jogo"], ["quality", "DLSS qualidade"], ["balanced", "DLSS equilibrado"], ["performance", "DLSS desempenho"]], "game", [ini(TO, "order_aa")],
           "DLSS só funciona em placa NVIDIA RTX."),
        op("mostrar_fps", "Mostrar FPS na tela", LIGA01, "0", [ini(TO, "show_fps")]),
    ],
    "bloodborne": [
        op("fps", "FPS", [["30", "30 (como no PS4)"], ["60", "60"], ["90", "90"], ["uncap", "Sem limite"]], "uncap", [env("BB_FPS")]),
        op("res", "Resolução", [["1280x720", "720p"], ["1920x1080", "1080p"], ["2560x1440", "1440p"], ["3840x2160", "4K"]], "1920x1080", [ini(BB, "output_res")],
           "Resolução menor deixa o jogo mais leve."),
        op("mostrar_fps", "Mostrar FPS na tela", LIGA01, "1", [ini(BB, "show_fps")]),
    ],
    "uncharted": [
        op("fps", "FPS", [["60", "60 (como no PS4)"], ["120", "120"], ["144", "144"], ["165", "165"], ["240", "240"]], "60", [env("BB_VBLANK_HZ")],
           "Acima de 120 ainda é experimental. Se algo ficar rápido demais, volte para 60 ou 120."),
    ],
    "infamous": [
        op("tela", "Modo de tela", TELA_HAYATO, "Borderless", [js(ISS, "display_mode")]),
        op("vsync", "VSync", LIGA, "true", [js(ISS, "vsync")]),
        op("mostrar_fps", "Mostrar FPS na tela", LIGA, "false", [js(ISS, "show_fps")]),
    ],
    "tlg": [
        op("tela", "Modo de tela", TELA_HAYATO, "Borderless", [js(TLG, "display_mode")]),
        op("fps", "FPS", [["30", "30 (como no PS4)"], ["60", "60"], ["unlocked", "Sem limite"]], "30", [js(TLG, "frame_rate")],
           "60 e sem limite ainda são experimentais no port."),
        op("vsync", "VSync", LIGA, "true", [js(TLG, "vsync")]),
        op("mostrar_fps", "Mostrar FPS na tela", LIGA, "false", [js(TLG, "show_fps")]),
    ],
    "black": [
        op("tela", "Modo de tela", [["1", "Tela cheia"], ["0", "Janela"]], "1", [ini(BLACK, "fullscreen")]),
        op("fps", "FPS", [["30", "30 (original)"], ["60", "60"]], "60", [ini(BLACK, "fps")]),
        op("res", "Resolução", [["720", "720p"], ["1080", "1080p"], ["1440", "1440p"], ["2160", "4K"], ["native", "Máxima (2x a tela)"]], "native", [ini(BLACK, "render")],
           "Resolução menor deixa o jogo mais leve. A máxima desenha no dobro da tela e reduz, a mais nítida."),
        op("fov", "Campo de visão", [["70", "70 (original)"], ["86", "86"], ["100", "100"], ["120", "120"]], "120", [ini(BLACK, "fov")]),
    ],
    "dbzbt3": [
        op("tela", "Modo de tela", [["1", "Tela cheia"], ["0", "Janela"]], "1", [ini(BT3, "fullscreen")]),
        op("res", "Resolução interna", [["1", "1x (PS2)"], ["2", "2x"], ["3", "3x"], ["4", "4x"], ["6", "6x"], ["8", "8x"]], "2", [ini(BT3, "scale")],
           "Quanto maior, mais nítido e mais pesado. 3x já passa de 1080p."),
        op("proporcao", "Proporção da tela", [["1333", "4:3 (original)"], ["1778", "16:9"], ["2370", "21:9"]], "1778", [ini(BT3, "aspect_milli")]),
    ],
    "zeldatp": [
        op("tela", "Modo de tela", LIGA_TELA, "true", [js(TP, "video.enableFullscreen")]),
        op("vsync", "VSync", LIGA, "true", [js(TP, "video.enableVsync")]),
        op("mostrar_fps", "Mostrar FPS na tela", LIGA, "false", [js(TP, "game.enableFpsOverlay")]),
    ],
    "zeldaww": [
        op("tela", "Modo de tela", [["1", "Tela cheia"], ["0", "Janela"]], "1", [ini(WW, "fullscreen")]),
        op("fps", "FPS", [["60", "60"], ["120", "120 (monitor de 120 Hz)"]], "60", [ini(WW, "smooth_motion_fps")]),
        op("proporcao", "Proporção da tela", [["16:9", "16:9"], ["4:3", "4:3 (original)"]], "16:9", [ini(WW, "aspect")]),
        op("mostrar_fps", "Mostrar FPS na tela", LIGA01, "0", [ini(WW, "show_fps")]),
    ],
    "dante": [
        op("tela", "Modo de tela", [["True", "Tela cheia"], ["False", "Janela"]], "True", [toml(DANTE, "fullscreen")]),
        op("fps", "FPS", [["30", "30 (original)"], ["60", "60"], ["120", "120"]], "120", [toml(DANTE, "frame_rate")]),
        op("res", "Resolução", [["1280x720", "720p"], ["1920x1080", "1080p"], ["2560x1440", "1440p"], ["3840x2160", "4K"]], "1920x1080", [toml(DANTE, "render_resolution", aspas=True)],
           "Resolução menor deixa o jogo mais leve."),
        op("mostrar_fps", "Mostrar FPS na tela", [["True", "Ligado"], ["False", "Desligado"]], "False", [toml(DANTE, "show_fps_overlay")]),
    ],
    "botw": [
        op("tela", "Modo de tela", [["1", "Tela cheia"], ["0", "Janela"]], "1", [ini(BOTW, "fullscreen")]),
        op("fps", "FPS", [["30", "30 (como no Switch)"], ["60", "60"], ["120", "120"]], "60", [ini(BOTW, "frame_rate")],
           "Acima de 30 o jogo fica mais fluido, mas é um alfa: se algo ficar estranho, volte para 30."),
        op("mostrar_fps", "Mostrar FPS na tela", [["off", "Desligado"], ["fps", "Ligado"]], "off", [ini(BOTW, "perf_overlay")]),
    ],
    "zelda": [
        op("tela", "Modo de tela", [["1", "Tela cheia"], ["0", "Janela"]], "1", [ini(ZELDA, "fullscreen")]),
        op("mostrar_fps", "Mostrar FPS na tela", LIGA01, "0", [ini(ZELDA, "show_fps")]),
    ],
    "sotc": [
        op("tela", "Modo de tela", [["true", "Tela cheia"], ["false", "Janela"]], "true", [js(SOTC, "fullscreen")]),
        op("fps", "FPS", [["false", "30 (como no PS4)"], ["true", "60 (experimental)"]], "false", [js(SOTC, "fps60")],
           "O 60 FPS ainda é experimental: pode cair em áreas pesadas."),
        op("res", "Resolução", [["1280x720", "720p"], ["1920x1080", "1080p"], ["2560x1440", "1440p"], ["3840x2160", "4K"]], "1920x1080", [js(SOTC, "output_res")],
           "Resolução menor deixa o jogo mais leve."),
        op("mostrar_fps", "Mostrar FPS na tela", LIGA, "false", [js(SOTC, "show_fps")]),
    ],
    "downpour": [
        op("tela", "Modo de tela", [["true", "Tela cheia"], ["false", "Janela"]], "true", [toml(DP, "fullscreen")]),
        op("res", "Resolução", [["1280x720", "720p"], ["1600x900", "900p"], ["1920x1080", "1080p"], ["2560x1440", "1440p"], ["3840x2160", "4K"]], "1920x1080",
           [toml(DP, "window_width", parte=0), toml(DP, "window_height", parte=1), toml(DP, "video_mode_width", parte=0), toml(DP, "video_mode_height", parte=1)]),
        op("escala", "Escala interna", [["1", "1x (Xbox 360)"], ["2", "2x"], ["3", "3x"]], "2", [toml(DP, "resolution_scale")],
           "Quanto maior, mais nítido e mais pesado."),
        op("fps", "Limite de FPS", [["30.0", "30 (original)"], ["60.0", "60"]], "60.0", [toml(DP, "d3d12_present_frame_limiter_fps")]),
        op("vsync", "VSync", LIGA, "true", [toml(DP, "vsync")]),
        op("mostrar_fps", "Mostrar FPS na tela", LIGA, "false", [toml(DP, "show_fps_counter")]),
    ],
}

if __name__ == "__main__":
    # Desde 02/11/2026 as opções completas (com grupo e padrão real de cada port) ficam direto no catalogo.json.
    # Esta lista é a antiga: rodar isto apagaria as novas (e as do UFC 3 e do Link's Awakening, que nem estão aqui).
    raise SystemExit("opcoes_jogos.py está desatualizado: edite as opções direto no catalogo.json.")
    p = os.path.join(AQUI, "catalogo.json")
    cat = json.load(open(p, encoding="utf-8"))
    for j in cat["jogos"]:
        if j["id"] in OPCOES: j["opcoes"] = OPCOES[j["id"]]
        else: j.pop("opcoes", None)
    cat["versao_catalogo"] = cat.get("versao_catalogo", 1) + 1
    json.dump(cat, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("opcoes em:", [j["id"] for j in cat["jogos"] if "opcoes" in j])
