# Põe Super Mario Odyssey (smo) e God of War: Ghost of Sparta (gowgos) no topo do catalogo.json local, com tamanhos e
# versão dos manifests gerados (jogos-nativos\pacotes\<id>_v1\manifest.json). Depois: py publicar_novos.py smo gowgos
# smo: Power Moon Recomp 0.2.1 (gitlab zzzarathustra-dev/power-moon-recomp), montado por jogos-nativos\montagem\montar_smo.py;
#      tradução PT-BR (AlvinLC & JumpManClub Brasil) no idioma USen = "en-US". Exige AVX2 (x86-64-v3).
#      As opções editam "Power Moon Recomp/powermoon.ini" (o mesmo arquivo do menu F1 do jogo); o atalho completa os padrões.
# gowgos: gow-psp-recomp 1.3.1 (DrummingBird1), ISO dublada PT-BR (base americana UCUS98737), montado por montar_gos.py.
#      O jogo só aceita opções por linha de comando: o atalho (jogos-nativos\jogar-gos) lê "Ghost of Sparta/overbox.ini".
# Sem bloco "port": versão nova de qualquer um dos dois precisa recompilar/preparar aqui e sai como pacote novo.
import json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/"
LIGA = [["1", "Ligado"], ["0", "Desligado"]]
PM = lambda chave: [{"tipo": "ini", "arquivo": "Power Moon Recomp/powermoon.ini", "chave": chave}]
GS = lambda chave: [{"tipo": "ini", "arquivo": "Ghost of Sparta/overbox.ini", "chave": chave}]

SMO = {
    "id": "smo", "nome": "Super Mario Odyssey", "plataforma": "Switch", "tipo": "Recompilação", "genero": "Aventura e plataforma",
    "ano": 2017, "idioma": "Português (textos)",
    "descricao": "Mario e o Cappy viajam por reinos cheios de luas para salvar a Peach do casamento do Bowser, recompilado para rodar direto no PC a 60 FPS, em alta resolução e traduzido para o português.",
    "fps": "60 FPS",
    "requisito": "Pede processador com AVX2 (Intel de 4ª geração ou mais novo, ou AMD Ryzen) e placa de vídeo com Vulkan 1.3. Na primeira vez o jogo prepara os gráficos por alguns minutos (aparece \"Preparing shaders\"); depois abre direto.",
    "origem": BASE + "smo/", "abrir": "Super Mario Odyssey.exe",
    "opcoes": [
        {"id": "tela", "grupo": "Tela", "nome": "Modo de tela", "valores": [["1", "Tela cheia"], ["0", "Janela"]], "padrao": "1",
         "onde": PM("fullscreen"), "dica": "F11 ou Alt+Enter também troca durante o jogo."},
        {"id": "proporcao", "grupo": "Tela", "nome": "Proporção da tela", "valores": [["16:9", "16:9 original"], ["fill", "Preencher a tela"]],
         "padrao": "16:9", "onde": PM("aspect"), "dica": "Em monitor mais largo que 16:9, Preencher mostra mais do mundo dos lados."},
        {"id": "res", "grupo": "Desempenho", "nome": "Resolução interna",
         "valores": [["50%", "50% da tela"], ["75%", "75% da tela"], ["match", "Igual à tela"], ["1x", "1080p"], ["2x", "4K"]],
         "padrao": "match", "onde": PM("resolution"), "dica": "Menor deixa o jogo mais leve: 50% e 75% usam AMD FSR para manter a imagem nítida."},
        {"id": "interp", "grupo": "Desempenho", "nome": "Quadros intermediários", "valores": [["0", "Desligado"], ["1", "Ligado"]], "padrao": "0",
         "onde": PM("frame_interp"), "dica": "Só para monitor de 120 Hz ou mais: mostra 120 imagens por segundo. O jogo continua a 60."},
        {"id": "aa", "grupo": "Imagem", "nome": "Anti-serrilhado", "valores": [["off", "Desligado"], ["smaa", "SMAA"]], "padrao": "off",
         "onde": PM("antialias"), "dica": "Suaviza as bordas serrilhadas."},
        {"id": "degrade", "grupo": "Imagem", "nome": "Degradês suaves", "valores": LIGA, "padrao": "1",
         "onde": PM("deband"), "dica": "Tira os degraus de cor do céu, da neblina e das áreas escuras."},
        {"id": "vibracao", "grupo": "Controles", "nome": "Vibração do controle", "valores": [["1", "Ligada"], ["0", "Desligada"]], "padrao": "1",
         "onde": PM("vibration")},
        {"id": "mostrar_fps", "grupo": "Outros", "nome": "Mostrar FPS na tela", "valores": [["0", "Desligado"], ["1", "Ligado"]], "padrao": "0",
         "onde": PM("show_fps")},
    ],
    "controles": [
        ["teclado", "[W] [A] [S] [D] anda, as setas do teclado numérico ([8] [4] [5] [6]) mexem a câmera, [K] ou [J] pulam, [I] ou [L] jogam o boné, [1] ou [3] agacham e [Enter] pausa."],
        ["trocar", "[F1] ou [Esc] abrem o menu do jogo: em Controls você troca teclas e botões do controle. No controle, o botão Home abre o mesmo menu."],
    ],
}

GOS = {
    "id": "gowgos", "nome": "God of War: Ghost of Sparta", "plataforma": "PSP", "tipo": "Recompilação", "genero": "Ação",
    "ano": 2010, "idioma": "Português (dublado e legendado)",
    "descricao": "Kratos vai atrás do irmão perdido e do passado de Esparta, recompilado para rodar direto no PC em alta resolução, dublado e legendado em português.",
    "fps": "60 FPS ou mais",
    "requisito": "Versão em desenvolvimento: o jogo ainda não foi testado do começo ao fim, então pode ter erro perto do final. Pede placa de vídeo com DirectX 12 ou Vulkan.",
    "origem": BASE + "gowgos/", "abrir": "God of War Ghost of Sparta.exe",
    "opcoes": [
        {"id": "tela", "grupo": "Tela", "nome": "Modo de tela", "valores": [["1", "Tela cheia"], ["0", "Janela"]], "padrao": "1",
         "onde": GS("fullscreen"), "dica": "F11 ou Alt+Enter também troca durante o jogo."},
        {"id": "proporcao", "grupo": "Tela", "nome": "Proporção da tela", "valores": [["native", "Original"], ["21:9", "21:9 (ultrawide)"], ["4:3", "4:3"]],
         "padrao": "native", "onde": GS("aspect")},
        {"id": "res", "grupo": "Desempenho", "nome": "Resolução interna",
         "valores": [["2", "544p"], ["3", "816p"], ["4", "1088p"], ["6", "1632p"], ["8", "4K"]],
         "padrao": "4", "onde": GS("res_scale"), "dica": "O PSP desenha em 272p. Menor deixa o jogo mais leve."},
        {"id": "fps", "grupo": "Desempenho", "nome": "Limite de FPS", "valores": [["60", "60"], ["120", "120"], ["144", "144"]], "padrao": "60",
         "onde": GS("fps")},
        {"id": "vsync", "grupo": "Desempenho", "nome": "Sincronização vertical (V-Sync)", "valores": LIGA[::-1], "padrao": "0", "onde": GS("vsync")},
        {"id": "aa", "grupo": "Imagem", "nome": "Anti-serrilhado (MSAA)", "valores": [["1", "Desligado"], ["2", "2x"], ["4", "4x"], ["8", "8x"]],
         "padrao": "4", "onde": GS("msaa")},
        {"id": "texturas", "grupo": "Imagem", "nome": "Filtragem de texturas", "valores": [["1", "Do jogo"], ["4", "4x"], ["16", "16x"]], "padrao": "4",
         "onde": GS("aniso"), "dica": "Chão e paredes ficam nítidos de longe. Pesa pouco."},
        {"id": "vibracao", "grupo": "Controles", "nome": "Vibração do controle", "valores": [["1", "Ligada"], ["0", "Desligada"]], "padrao": "1",
         "onde": GS("rumble")},
        {"id": "mostrar_fps", "grupo": "Outros", "nome": "Mostrar FPS na tela", "valores": [["0", "Desligado"], ["1", "Ligado"]], "padrao": "0",
         "onde": GS("show_fps"), "dica": "[F3] também liga e desliga durante o jogo."},
    ],
    "controles": [
        ["teclado", "As setas são o direcional, [I] [J] [K] [L] o analógico, [Z] é o X, [X] a bola, [A] o quadrado, [S] o triângulo, [Q] / [W] são L e R e [Enter] pausa."],
        ["trocar", "Controle de Xbox e DualSense funcionam direto, no layout do PSP. O analógico direito faz a esquiva. [Esc] pergunta se quer sair."],
    ],
}

cat_arq = os.path.join(AQUI, "catalogo.json")
cat = json.load(open(cat_arq, encoding="utf-8"))
novos = []
for J in (SMO, GOS):
    m = json.load(open(os.path.join(AQUI, "..", "jogos-nativos", "pacotes", "%s_v1" % J["id"], "manifest.json")))
    assert m.get("abrir") == J["abrir"], "%s: o manifest abre outro exe: %s" % (J["id"], m.get("abrir"))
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
