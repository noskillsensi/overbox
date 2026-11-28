# Empacota um jogo pra download: divide a pasta em pacotes .zip de ~500 MB (cada um baixa, confere e
# extrai sozinho, entao o download pode pausar e continuar) e gera o manifest.json com tamanho e sha256.
# Uso: python empacotar.py <pasta do jogo instalado> <pasta de saida> <prefixo> [exe que abre o jogo]
import os, sys, json, zipfile, hashlib, time, shutil
from multiprocessing import Pool

ALVO = 500 * 1024 * 1024                          # tamanho de origem por pacote
SEM_COMPRIMIR = (".zs", ".bsf", ".mp4", ".png", ".jpg", ".zip", ".at9", ".mkv", ".big")   # ja vem comprimido (.big do UFC 3: 1 a 3% so)
# gerado em cada PC / saves e cache pessoais
FORA_PASTAS = ("gow3-windows/out", "gow3-windows/user", "bbport-windows/out", "bbport-windows/user", "port/savedata", "port/cache", "saves", "SaveData", "shader_cache")
FORA_ARQUIVOS = ("jogo.log", "jogo_erro.log", "saida_teste.txt", "gow3.ini", "patches.json", "bbport.ini", "input.ini", "last_run.log", "black.log", "bt3_pipelines.txt", "install.log", "Log_File_For_Tera.log")

def listar(raiz):
    itens = []
    for d, subs, fs in os.walk(raiz):
        rel = os.path.relpath(d, raiz).replace("\\", "/")
        if any(rel == p or rel.startswith(p + "/") for p in FORA_PASTAS): subs[:] = []; continue
        for f in fs:
            if f in FORA_ARQUIVOS or f.lower().endswith(".bat"): continue
            p = os.path.join(d, f)
            itens.append((f if rel == "." else rel + "/" + f, os.path.getsize(p)))
    return sorted(itens)

def fazer(arg):
    raiz, saida, nome, arquivos = arg
    destino = os.path.join(saida, nome)
    with zipfile.ZipFile(destino, "w", allowZip64=True) as z:
        for rel, _ in arquivos:
            modo = zipfile.ZIP_STORED if rel.lower().endswith(SEM_COMPRIMIR) else zipfile.ZIP_DEFLATED
            try:
                z.write(os.path.join(raiz, rel), rel, compress_type=modo, compresslevel=6)
            except (OSError, ValueError):
                # data do arquivo invalida (arquivos de disco de Xbox/PS2 as vezes vem assim): usa uma data fixa
                zi = zipfile.ZipInfo(rel, date_time=(2006, 1, 1, 0, 0, 0))
                zi.compress_type = modo
                with open(os.path.join(raiz, rel), "rb") as f, z.open(zi, "w", force_zip64=True) as w:
                    shutil.copyfileobj(f, w, 4 << 20)
    h = hashlib.sha256()
    with open(destino, "rb") as f:
        for b in iter(lambda: f.read(4 << 20), b""): h.update(b)
    return {"nome": nome, "bytes": os.path.getsize(destino), "sha256": h.hexdigest(),
            "arquivos": len(arquivos), "instalado": sum(t for _, t in arquivos)}

if __name__ == "__main__":
    raiz, saida, prefixo = sys.argv[1], sys.argv[2], sys.argv[3]
    abrir = sys.argv[4] if len(sys.argv) > 4 else "God of War III.exe"
    os.makedirs(saida, exist_ok=True)
    itens = listar(raiz)
    grupos, atual, soma = [], [], 0
    for it in itens:
        if atual and soma + it[1] > ALVO: grupos.append(atual); atual, soma = [], 0
        atual.append(it); soma += it[1]
    if atual: grupos.append(atual)
    tarefas = [(raiz, saida, "%s-%03d.zip" % (prefixo, i + 1), g) for i, g in enumerate(grupos)]
    print("arquivos:", len(itens), "| pacotes:", len(tarefas), "| instalado: %.2f GB" % (sum(t for _, t in itens) / 2**30), flush=True)
    t0, packs = time.time(), []
    with Pool(6) as pool:
        for r in pool.imap(fazer, tarefas):
            packs.append(r)
            print("%s  %.0f MB  (%d/%d, %.0f min)" % (r["nome"], r["bytes"] / 2**20, len(packs), len(tarefas), (time.time() - t0) / 60), flush=True)
    man = {"jogo": prefixo, "versao": 1, "baixar_bytes": sum(p["bytes"] for p in packs),
           "instalado_bytes": sum(p["instalado"] for p in packs), "abrir": abrir, "packs": packs}
    json.dump(man, open(os.path.join(saida, "manifest.json"), "w"), indent=1)
    print("PRONTO: download %.2f GB, instalado %.2f GB" % (man["baixar_bytes"] / 2**30, man["instalado_bytes"] / 2**30), flush=True)
