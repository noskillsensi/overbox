# Troca (ou acrescenta) arquivos dentro de UM pacote de um jogo do Overbox: baixa o pacote do R2, grava um pacote novo com
# nome novo (o próximo número livre) e prepara o manifest da versão seguinte em pacotes\<id>_v<N>\. Não sobe nada.
# Quem já tem o jogo baixa só esse pacote. Ex.: trocar o atalho do UFC 3:
#   py trocar_no_pacote.py ufc3 ufc3-022.zip "UFC 3.exe=jogar-ufc3\UFC 3.exe"
import hashlib, json, os, re, shutil, sys, urllib.request, zipfile
import boto3

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
# --manifest <arquivo>: em vez do manifest do ar, troca dentro de um manifest ainda NÃO publicado (mesma versão, o
# arquivo é atualizado no lugar e o pacote novo vai pra pasta dele). Ex.: o pacote de uma atualização de port pendente.
args = sys.argv[1:]
pendente = None
if "--manifest" in args:
    i = args.index("--manifest"); pendente = os.path.abspath(args[i + 1]); del args[i:i + 2]
jid, pacote, trocas = args[0], args[1], dict(a.split("=", 1) for a in args[2:])
C = json.load(open(os.path.join(AQUI, ".r2")))
s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % C["conta"], aws_access_key_id=C["chave"],
                  aws_secret_access_key=C["segredo"], region_name="auto")
cat = json.load(open(os.path.join(AQUI, "..", "overbox", "catalogo.json"), encoding="utf-8"))
origem = next(j for j in cat["jogos"] if j["id"] == jid)["origem"]
if pendente: man = json.load(open(pendente))
else: man = json.loads(urllib.request.urlopen(urllib.request.Request(origem + "manifest.json?t=1", headers={"User-Agent": "Overbox"}), timeout=30).read())
assert any(p["nome"] == pacote for p in man["packs"]), "%s não está no manifest" % pacote
for local in trocas.values(): assert os.path.isfile(os.path.join(AQUI, local)), "não achei " + local

ja = set()
for pag in s3.get_paginator("list_objects_v2").paginate(Bucket=C["bucket"], Prefix=jid + "/"):
    ja |= {o["Key"].split("/", 1)[1] for o in pag.get("Contents", [])}
num = max([int(m.group(1)) for k in ja for m in [re.match(re.escape(jid) + r"-(\d+)\.zip$", k)] if m]) + 1
novo_nome = "%s-%03d.zip" % (jid, num)
saida = os.path.dirname(pendente) if pendente else os.path.join(AQUI, "pacotes", "%s_v%d" % (jid, man["versao"] + 1))
os.makedirs(saida, exist_ok=True)
velho = os.path.join(saida, "_velho_" + pacote)
if not os.path.isfile(velho): s3.download_file(C["bucket"], jid + "/" + pacote, velho)

destino = os.path.join(saida, novo_nome); instalado = 0; n = 0; feitos = set()
with zipfile.ZipFile(velho) as zi, zipfile.ZipFile(destino, "w", allowZip64=True) as zo:
    for i in zi.infolist():
        if i.filename in trocas:
            zo.write(os.path.join(AQUI, trocas[i.filename]), i.filename, compress_type=zipfile.ZIP_DEFLATED); feitos.add(i.filename)
            instalado += os.path.getsize(os.path.join(AQUI, trocas[i.filename]))
        else:
            with zi.open(i) as src, zo.open(i, "w", force_zip64=True) as dst: shutil.copyfileobj(src, dst, 4 << 20)
            instalado += i.file_size
        n += 1
    for nome, local in trocas.items():   # arquivo que o pacote não tinha: entra novo
        if nome not in feitos:
            zo.write(os.path.join(AQUI, local), nome, compress_type=zipfile.ZIP_DEFLATED); instalado += os.path.getsize(os.path.join(AQUI, local)); n += 1
os.remove(velho)
h = hashlib.sha256()
with open(destino, "rb") as f:
    for b in iter(lambda: f.read(4 << 20), b""): h.update(b)
p_novo = {"nome": novo_nome, "bytes": os.path.getsize(destino), "sha256": h.hexdigest(), "arquivos": n, "instalado": instalado}
packs = [p_novo if p["nome"] == pacote else p for p in man["packs"]]
novo = {**{k: v for k, v in man.items() if k != "packs"}, "versao": man["versao"] + (0 if pendente else 1),
        "baixar_bytes": sum(p["bytes"] for p in packs), "instalado_bytes": sum(p["instalado"] for p in packs), "packs": packs}
json.dump(novo, open(pendente or os.path.join(saida, "manifest.json"), "w"), indent=1)
print("%s -> %s (%.1f MB, %d arquivos) | catálogo %s: versao %d, baixar_bytes %d, instalado_bytes %d | saída %s"
      % (pacote, novo_nome, p_novo["bytes"] / 2**20, n, jid, novo["versao"], novo["baixar_bytes"], novo["instalado_bytes"], saida))
