# Põe o UFC 3 no catalogo.json local (no topo), com tamanhos e versão do manifest gerado no empacotamento
# (jogos-nativos\pacotes\manifest_ufc3.json). Depois: py publicar_novos.py ufc3
# Port: GNSB/UFC-3-PS4-PORT-LINUX-WINDOWS (UFC3Native). O atalho "UFC 3.exe" (jogos-nativos\jogar-ufc3) abre
# "UFC3.exe --play" com os dados do port em dados\ (BB_DATA_DIR): as opções abaixo editam dados\sacredfire.ini (o que o
# launcher do port grava) e dados\bbport.ini (FPS na tela). Os padrões daqui são os que o atalho grava na 1ª vez.
import json, os

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/"
SF = lambda chave: [{"tipo": "ini", "arquivo": "dados/sacredfire.ini", "chave": chave}]
J = {
    "id": "ufc3", "nome": "UFC 3", "plataforma": "PS4", "tipo": "Port nativo", "genero": "Luta", "ano": 2018,
    "idioma": "Português (textos)",
    "descricao": "Socos, chutes e finalizações no octógono do UFC, rodando nativo no PC em tela cheia e em português.",
    "fps": "Até 240 FPS",
    "requisito": "Pede uns 7 GB de memória livre, placa de vídeo com Vulkan 1.3 (6 GB de vídeo ou mais) e processador Intel de 4ª geração ou mais novo, ou AMD Ryzen. Na primeira vez o jogo leva alguns segundos preparando os arquivos antes de abrir.",
    "origem": BASE + "ufc3/", "abrir": "UFC 3.exe",
    "port": {"repo": "GNSB/UFC-3-PS4-PORT-LINUX-WINDOWS", "asset": "UFC3Native-*-windows-x86_64.zip", "zip_raiz": "UFC3Native/",
             "pasta": "UFC3Native", "preservar": [], "tag_pacote": "ufc3-v0.1.14"},
    "opcoes": [
        {"id": "tela", "nome": "Modo de tela", "valores": [["1", "Tela cheia"], ["0", "Janela"]], "padrao": "1", "onde": SF("fullscreen")},
        {"id": "fps", "nome": "Limite de FPS", "valores": [["60", "60"], ["90", "90"], ["120", "120"], ["144", "144"], ["240", "240"], ["0", "Sem limite"]],
         "padrao": "0", "onde": SF("fps_limit"), "dica": "Sem limite vai até 240 FPS. Com 60 a imagem fica mais estável e a placa trabalha menos."},
        {"id": "res", "nome": "Resolução do jogo", "valores": [["0", "720p"], ["1", "1080p"], ["2", "1440p (experimental)"], ["3", "4K (experimental)"]],
         "padrao": "1", "onde": SF("resolution"),
         "dica": "1440p e 4K são experimentais e bem mais pesados. Neles, escolha dentro do jogo, em Vídeo, a opção que favorece a resolução."},
        {"id": "pro", "nome": "Modo PS4 Pro", "valores": [["0", "Desligado"], ["1", "Ligado"]], "padrao": "0", "onde": SF("neo"),
         "dica": "Desenha a luta em 1080p em vez de 900p: imagem mais nítida, FPS menor."},
        {"id": "mostrar_fps", "nome": "Mostrar FPS na tela", "valores": [["0", "Desligado"], ["1", "Ligado"]], "padrao": "0",
         "onde": [{"tipo": "ini", "arquivo": "dados/bbport.ini", "chave": "show_fps"}]},
    ],
    "controles": [
        ["teclado", "[W] [A] [S] [D] move o lutador e as setas fazem o analógico direito. [E] [Q] [Espaço] e [Shift] são □ △ ✕ ○, [1] e [3] são L1 e R1, [R] e [F] são L2 e R2 e [Enter] pausa."],
        ["trocar", "Controle já vem pronto: DualSense e controle de Xbox funcionam direto e cada controle ligado entra como um jogador. [Insert] (ou [L3] + [R3]) abre o menu do port."],
    ],
}

m = json.load(open(os.path.join(AQUI, "..", "jogos-nativos", "pacotes", "manifest_ufc3.json")))
assert m.get("abrir") == J["abrir"], "o manifest abre outro exe: %s" % m.get("abrir")
j = dict(J, baixar_bytes=m["baixar_bytes"], instalado_bytes=m["instalado_bytes"], versao=m.get("versao", 1))
cat_arq = os.path.join(AQUI, "catalogo.json")
cat = json.load(open(cat_arq, encoding="utf-8"))
antigo = next((x for x in cat["jogos"] if x["id"] == "ufc3"), None)
if antigo:
    for k in ("capa", "destaque", "banners"):
        if k in antigo: j[k] = antigo[k]
cat["jogos"] = [j] + [x for x in cat["jogos"] if x["id"] != "ufc3"]
json.dump(cat, open(cat_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ufc3: %.2f GB download, %.2f GB instalado, v%d" % (j["baixar_bytes"] / 2**30, j["instalado_bytes"] / 2**30, j["versao"]))
