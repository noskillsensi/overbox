# Põe o Burnout 3: Takedown no catalogo.json local (no topo), com tamanhos e versão do manifest do empacotamento
# (jogos-nativos\pacotes\burnout3\manifest.json). Depois: py publicar_novos.py burnout3
# Recompilação: Takedawn 0.3.1 (xenophobentx/takedawn), montada por jogos-nativos\montagem\montar_burnout3.py, em modo portátil
# (portable.txt: saves, cache e dados em data\ ao lado do Takedawn.exe). O Overbox abre o Takedawn.exe direto, sem atalho.
# Opções por variável de ambiente (tipo "env"): o settings.toml do jogo tem seções e o gravador de ini do Overbox não lida.
# As 4 variáveis abaixo foram conferidas no log do jogo ("[SETTINGS] ... is set in the environment" e o [ENHANCE] com o valor).
# Uma opção salva pelo Overbox fica travada no menu F1 do jogo (variável ganha do arquivo); o resto se muda no F1.
import json, os

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/"
ENV = lambda chave: [{"tipo": "env", "chave": chave}]
J = {
    "id": "burnout3", "nome": "Burnout 3: Takedown", "plataforma": "Xbox", "tipo": "Recompilação", "genero": "Corrida",
    "ano": 2004, "idioma": "Inglês",
    "descricao": "O Burnout mais amado, com corridas em alta velocidade em que jogar os rivais contra o trânsito é o objetivo, "
                 "recompilado do Xbox para rodar direto no PC em widescreen, até 4 vezes a resolução original e 60 FPS.",
    "fps": "60 FPS",
    "requisito": "Pede placa de vídeo com Vulkan 1.3. Para os 60 FPS, um processador de 4 núcleos (Ryzen 3000, Intel de 8ª "
                 "geração ou melhor). Nas primeiras corridas o jogo prepara os gráficos e pode dar umas travadinhas.",
    "origem": BASE + "burnout3/", "abrir": "Takedawn.exe",
    "opcoes": [
        {"id": "res", "grupo": "Desempenho", "nome": "Resolução interna",
         "valores": [["1", "640x480 (original)"], ["2", "1280x960"], ["3", "1920x1440"], ["4", "2560x1920"]],
         "padrao": "3", "onde": ENV("RECOMP_RENDER_SCALE"), "dica": "Resolução menor deixa o jogo mais leve em placa de vídeo fraca."},
        {"id": "pc_fraco", "grupo": "Desempenho", "nome": "Modo PC fraco", "valores": [["0", "Desligado"], ["1", "Ligado"]],
         "padrao": "0", "onde": ENV("RECOMP_GAME_RACE_CLOCK"),
         "dica": "Se o PC não chega a 60 FPS, o começo da corrida fica em câmera lenta. Ligado, o jogo pula quadros para manter a velocidade certa."},
        {"id": "formato", "grupo": "Tela", "nome": "Formato da tela",
         "valores": [["16:9", "16:9 (widescreen)"], ["16:10", "16:10"], ["4:3", "4:3 (original)"]],
         "padrao": "16:9", "onde": ENV("RECOMP_PRESENT_ASPECT")},
        {"id": "esquema", "grupo": "Controles", "nome": "Jeito de pilotar",
         "valores": [["xbox", "Xbox (gatilho direito acelera)"], ["ps2", "PlayStation 2 (botão X acelera)"]],
         "padrao": "xbox", "onde": ENV("RECOMP_INPUT_CONTROL_SCHEME")},
    ],
    "controles": [
        ["teclado", "[W] ou a seta para cima acelera, [S] ou a seta para baixo freia e dá ré, [A] e [D] ou as setas viram. "
                    "[Espaço] dá o turbo, [Shift] olha para trás, [Ctrl] troca a câmera, [Enter] pausa e [F1] abre as configurações do jogo."],
        ["trocar", "Controle de Xbox e DualSense funcionam direto: gatilho direito acelera, gatilho esquerdo freia e A dá o turbo. "
                   "As teclas e as outras configurações mudam no menu do próprio jogo ([F1] ou Back + Start)."],
    ],
}

m = json.load(open(os.path.join(AQUI, "..", "jogos-nativos", "pacotes", "manifest_burnout3.json")))
assert m.get("abrir") == J["abrir"], "o manifest abre outro exe: %s" % m.get("abrir")
j = dict(J, baixar_bytes=m["baixar_bytes"], instalado_bytes=m["instalado_bytes"], versao=m.get("versao", 1))
cat_arq = os.path.join(AQUI, "catalogo.json")
cat = json.load(open(cat_arq, encoding="utf-8"))
antigo = next((x for x in cat["jogos"] if x["id"] == "burnout3"), None)
if antigo:
    for k in ("capa", "destaque", "banners"):
        if k in antigo: j[k] = antigo[k]
cat["jogos"] = [j] + [x for x in cat["jogos"] if x["id"] != "burnout3"]
json.dump(cat, open(cat_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("burnout3: %.2f GB download, %.2f GB instalado, v%d" % (j["baixar_bytes"] / 2**30, j["instalado_bytes"] / 2**30, j["versao"]))
