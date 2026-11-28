# "Como jogar" de cada jogo do Overbox: o quadro que aparece na tela de Carregando, com o teclado e onde trocar as
# teclas e os botões. Grava o campo "controles" no catalogo.json (lista de [tipo, texto]; [Tecla] vira a tecla
# desenhada). Só entra o que foi conferido na documentação de cada port (README de cada projeto, 28/10/2026);
# jogo sem informação conferida fica sem o quadro. Para mudar: edite aqui, rode e publique o catálogo.
# Uso: py controles_jogos.py   (depois: py publicar_catalogo.py)
import json, os

AQUI = os.path.dirname(os.path.abspath(__file__))

CONTROLES = {
    "bloodborne": [["teclado", "[W] [A] [S] [D] anda, as setas mexem a câmera e [Espaço] é o ✕ do controle."],
                   ["trocar", "Trocar teclas e botões: [Insert] (ou [L3] + [R3] no controle), página Controles."]],
    "gow3": [["teclado", "[W] [A] [S] [D] anda, as setas mexem a câmera, [Espaço] pula e os botões do mouse atacam."],
             ["trocar", "[Insert] (ou [R3] + [L2] no controle) abre o menu do jogo."]],
    "botw": [["teclado", "[W] [A] [S] [D] anda, o mouse mexe a câmera, [Espaço] pula e [Shift] corre."],
             ["trocar", "Trocar teclas: no menu do jogo, Opções > Controles."]],
    "zelda": [["teclado", "Teclado e controle funcionam."],
              ["trocar", "Trocar teclas e botões: na tela inicial, Settings > Controls."]],
    "zeldaoot": [["teclado", "Teclado, mouse e controle funcionam."],
                 ["trocar", "[F1] abre todas as configurações, inclusive os controles."]],
    "zeldaww": [["teclado", "Teclado e controle funcionam."],
                ["trocar", "[F1] ou [Esc] abre as configurações. Em Controls você troca teclas e botões."]],
    "forza": [["teclado", "[W] acelera, [S] freia, [A] [D] ou as setas viram e [Espaço] é o freio de mão."],
              ["trocar", "Trocar teclas: [F6] > CONTROLS. No controle, segure Back + Start pra abrir as configurações."]],
    "dbzbt3": [["teclado", "Teclado e controle funcionam, até pra dois jogadores."],
               ["trocar", "[F1] (ou START + SELECT no controle) abre as configurações. Em Controls você troca teclas e botões."]],
    "black": [["teclado", "Teclado e mouse funcionam: o mouse mira."],
              ["trocar", "Trocar teclas: Opções > PC SETTINGS > CONTROLS > KEY BINDINGS."]],
    "tlg": [["teclado", "Teclado e mouse funcionam: o mouse gira a câmera."],
            ["trocar", "[Insert] (ou [R3] + [L2] no controle) abre o menu do jogo."]],
    "infamous": [["teclado", "Teclado e mouse funcionam: o mouse gira a câmera."],
                 ["trocar", "[Insert] abre o menu do jogo, com a aba Controles."]],
    "sotc": [["teclado", "[W] [A] [S] [D] anda, as setas mexem a câmera e [Espaço] é o ✕ do controle. Clique na janela pra girar a câmera com o mouse."]],
    "uncharted": [["teclado", "Teclado, mouse e controle funcionam juntos."]],
    "dante": [["teclado", "Teclado e mouse funcionam."]],
    "downpour": [["teclado", "Teclado e mouse funcionam."]],
    "galaxy": [["teclado", "Teclado, mouse e controle funcionam."]],
}

if __name__ == "__main__":
    arq = os.path.join(AQUI, "catalogo.json")
    cat = json.load(open(arq, encoding="utf-8"))
    ids = {j["id"] for j in cat["jogos"]}
    for k in CONTROLES:
        if k not in ids: raise SystemExit("jogo que não existe no catálogo: " + k)
    com = []
    for j in cat["jogos"]:
        if j["id"] in CONTROLES: j["controles"] = CONTROLES[j["id"]]; com.append(j["id"])
        else: j.pop("controles", None)
    json.dump(cat, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("controles gravados em %d jogos: %s" % (len(com), ", ".join(com)))
    print("sem quadro (falta conferir):", ", ".join(j["id"] for j in cat["jogos"] if j["id"] not in CONTROLES))
