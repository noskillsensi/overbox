# Empacota e sobe pro R2 ao mesmo tempo, apagando cada pacote do disco depois de subir.
# Pra quando o disco nao tem espaco pro jogo inteiro empacotado. Mesmo formato do empacotar.py + subir_r2.py.
# Uso: python empacotar_e_subir.py <pasta do jogo instalado> <pasta temporaria> <prefixo> <exe que abre o jogo>
import os, sys, json, time
from multiprocessing import Pool
import boto3
import empacotar

if __name__ == "__main__":
    raiz, saida, prefixo, abrir = sys.argv[1:5]
    os.makedirs(saida, exist_ok=True)
    cred = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".r2")))
    s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % cred["conta"], aws_access_key_id=cred["chave"],
                      aws_secret_access_key=cred["segredo"], region_name="auto")
    itens = empacotar.listar(raiz)
    grupos, atual, soma = [], [], 0
    for it in itens:
        if atual and soma + it[1] > empacotar.ALVO: grupos.append(atual); atual, soma = [], 0
        atual.append(it); soma += it[1]
    if atual: grupos.append(atual)
    tarefas = [(raiz, saida, "%s-%03d.zip" % (prefixo, i + 1), g) for i, g in enumerate(grupos)]
    print("arquivos:", len(itens), "| pacotes:", len(tarefas), "| instalado: %.2f GB" % (sum(t for _, t in itens) / 2**30), flush=True)
    t0, packs = time.time(), []
    ja = {}                                     # o que ja esta no bucket (retomada: pula pacote igual)
    for pag in s3.get_paginator("list_objects_v2").paginate(Bucket=cred["bucket"], Prefix=prefixo + "/"):
        for o in pag.get("Contents", []): ja[o["Key"]] = o["Size"]
    # de 3 em 3: faz, sobe e apaga antes de fazer os proximos (o imap sozinho faria todos de uma vez e lota o disco)
    with Pool(3) as pool:
      for i in range(0, len(tarefas), 3):
        for r in pool.map(empacotar.fazer, tarefas[i:i + 3]):
            arq = os.path.join(saida, r["nome"])
            if ja.get(prefixo + "/" + r["nome"]) == r["bytes"]:
                os.remove(arq); packs.append(r); print("%s ja estava no bucket" % r["nome"], flush=True); continue
            for tentativa in range(5):
                try: s3.upload_file(arq, cred["bucket"], prefixo + "/" + r["nome"], ExtraArgs={"ContentType": "application/zip"}); break
                except Exception:
                    if tentativa == 4: raise
                    time.sleep(5)
            os.remove(arq)
            packs.append(r)
            print("%s subiu (%d/%d, %.0f min)" % (r["nome"], len(packs), len(tarefas), (time.time() - t0) / 60), flush=True)
    man = {"jogo": prefixo, "versao": 1, "baixar_bytes": sum(p["bytes"] for p in packs),
           "instalado_bytes": sum(p["instalado"] for p in packs), "abrir": abrir, "packs": packs}
    mp = os.path.join(os.path.dirname(os.path.abspath(saida)), "manifest_%s.json" % prefixo)
    json.dump(man, open(mp, "w"), indent=1)
    s3.upload_file(mp, cred["bucket"], prefixo + "/manifest.json", ExtraArgs={"ContentType": "application/json", "CacheControl": "no-cache"})
    os.rmdir(saida)
    print("PRONTO: download %.2f GB, instalado %.2f GB, manifest em %s" % (man["baixar_bytes"] / 2**30, man["instalado_bytes"] / 2**30, mp), flush=True)
