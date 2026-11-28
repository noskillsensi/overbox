# Põe o Zelda: Ocarina of Time (remake do Switch 2, recompilação Longshot) no catalogo.json local (no topo), com tamanhos
# e versão do manifest gerado no empacotamento (jogos-nativos\pacotes\manifest_oot.json). Depois: py publicar_novos.py oot
# É OUTRO jogo do "zeldaoot" (Ocarina of Time 3D do 3DS, TriAevum), que continua no catálogo.
# Opções no %APPDATA%\Longshot\longshot_options.ini (o mesmo arquivo que o menu do jogo grava; chaves do vk_menu.cpp do Longshot).
import json, os

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/"
INI = lambda chave: [{"tipo": "ini", "arquivo": "%APPDATA%/Longshot/longshot_options.ini", "chave": chave}]
J = {
    "id": "oot", "nome": "Zelda: Ocarina of Time", "plataforma": "Switch 2", "tipo": "Recompilação", "genero": "Ação e aventura", "ano": 2026,
    "idioma": "Português",
    "descricao": "O remake de Ocarina of Time do Switch 2, recompilado para rodar direto no PC em português, com tela cheia e até 120 FPS.",
    "fps": "60 FPS",
    "requisito": "Pede processador com AVX2, placa de vídeo com Vulkan e 16 GB de RAM. Na primeira vez o jogo prepara os gráficos para a sua placa de vídeo e pode levar uns 20 minutos para chegar no menu; das próximas vezes abre rápido. Tem DLSS (NVIDIA), FSR (AMD) e XeSS (Intel). Insert abre o menu de configurações do jogo.",
    "origem": BASE + "oot/", "abrir": "Zelda Ocarina of Time.exe",
    "opcoes": [
        {"id": "tela", "grupo": "Tela", "nome": "Modo de tela", "valores": [["1", "Tela cheia"], ["0", "Janela"]], "padrao": "1",
         "onde": INI("fullscreen"), "dica": "F11 também troca durante o jogo."},
        {"id": "fps", "grupo": "Desempenho", "nome": "Limite de FPS", "valores": [["-1", "30"], ["0", "60 (original)"], ["2", "120"], ["6", "Sem limite"]],
         "padrao": "0", "onde": INI("frame_rate_cap")},
        {"id": "qualidade", "grupo": "Desempenho", "nome": "Qualidade", "valores": [["6", "Automática (este PC)"], ["1", "Mínima (placa de 4 GB)"],
         ["2", "Baixa (6 GB)"], ["3", "Equilibrada (8 GB)"], ["4", "Alta (12 GB)"], ["5", "Ultra (16 GB ou mais)"]], "padrao": "6",
         "onde": INI("quality_preset"), "dica": "Escolha pela memória da sua placa de vídeo. Automática testa o PC e escolhe sozinha."},
        {"id": "mostrar_fps", "grupo": "Tela", "nome": "Mostrar FPS na tela", "valores": [["0", "Desligado"], ["1", "Ligado"]], "padrao": "0",
         "onde": INI("fps_counter")},
    ],
}

m = json.load(open(os.path.join(AQUI, "..", "jogos-nativos", "pacotes", "manifest_oot.json")))
j = dict(J, baixar_bytes=m["baixar_bytes"], instalado_bytes=m["instalado_bytes"], versao=m.get("versao", 1))
cat_arq = os.path.join(AQUI, "catalogo.json")
cat = json.load(open(cat_arq, encoding="utf-8"))
antigo = next((x for x in cat["jogos"] if x["id"] == "oot"), None)
if antigo:
    for k in ("capa", "destaque", "banners"):
        if k in antigo: j[k] = antigo[k]
cat["jogos"] = [j] + [x for x in cat["jogos"] if x["id"] != "oot"]
json.dump(cat, open(cat_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("oot: %.2f GB download, %.2f GB instalado, v%d" % (j["baixar_bytes"] / 2**30, j["instalado_bytes"] / 2**30, j["versao"]))
