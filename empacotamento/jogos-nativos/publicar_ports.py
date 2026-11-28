# Publica a atualização dos ports (atualizar_port_pacote.py) e do Forza com versão compatível (pacote_forza_compat.py):
# confere que os zips estão no R2, guarda o manifest do ar como pacotes\manifest_<id>_v<N>.json (voltar = subir ele),
# sobe o manifest novo, e acerta o catálogo (versao, bytes, tag_pacote do port) + os ajustes das opções que a revisão
# achou (GoW3 3.0 lê spartanport.ini; SotC usa fps_mode; Bloodborne grava fps_mode no bbport.ini).
# Sem --executar só mostra o que faria. Depois roda o overbox\publicar_catalogo.py.
import copy, glob, json, os, shutil, subprocess, sys, urllib.request
import boto3

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
OVERBOX = os.path.join(AQUI, "..", "overbox")
EXEC = "--executar" in sys.argv
C = json.load(open(os.path.join(AQUI, ".r2")))
s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % C["conta"], aws_access_key_id=C["chave"],
                  aws_secret_access_key=C["segredo"], region_name="auto")
BASE = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/"

saidas = {}
for d in glob.glob(os.path.join(AQUI, "ports", "*", "saida_*")):
    saidas[os.path.basename(os.path.dirname(d))] = (d, os.path.basename(d)[len("saida_"):])
saidas["forza"] = (os.path.join(AQUI, "pacotes", "forza_v2"), None)
pedidos = [a for a in sys.argv[1:] if not a.startswith("--")] or sorted(saidas)

cat_arq = os.path.join(OVERBOX, "catalogo.json")
raw = open(cat_arq, encoding="utf-8").read()
cat = json.loads(raw); antes = copy.deepcopy(cat)
jogos = {j["id"]: j for j in cat["jogos"]}

for jid in pedidos:
    pasta, tag = saidas[jid]
    man = json.load(open(os.path.join(pasta, "manifest.json")))
    ar = json.loads(urllib.request.urlopen(urllib.request.Request(BASE + jid + "/manifest.json?t=1", headers={"User-Agent": "Overbox"}), timeout=30).read())
    assert man["versao"] == ar["versao"] + 1, "%s: manifest do ar mudou (v%s)" % (jid, ar["versao"])
    for p in man["packs"]:
        tam = s3.head_object(Bucket=C["bucket"], Key=jid + "/" + p["nome"])["ContentLength"]
        assert tam == p["bytes"], "%s: %s no R2 com tamanho errado" % (jid, p["nome"])
    j = jogos[jid]
    j["versao"], j["baixar_bytes"], j["instalado_bytes"] = man["versao"], man["baixar_bytes"], man["instalado_bytes"]
    if tag: j["port"]["tag_pacote"] = tag
    print("%-10s v%d -> v%d%s | %d pacotes conferidos no R2" % (jid, ar["versao"], man["versao"], (" | port " + tag) if tag else "", len(man["packs"])))
    if EXEC:
        json.dump(ar, open(os.path.join(AQUI, "pacotes", "manifest_%s_v%d.json" % (jid, ar["versao"])), "w"), indent=1)
        s3.upload_file(os.path.join(pasta, "manifest.json"), C["bucket"], jid + "/manifest.json",
                       ExtraArgs={"ContentType": "application/json", "CacheControl": "no-cache"})
        shutil.copy2(os.path.join(pasta, "manifest.json"), os.path.join(AQUI, "pacotes", "manifest_%s.json" % jid))

# ajustes das opções (valem pro port velho e pro novo)
if "gow3" in pedidos:
    for op in jogos["gow3"].get("opcoes", []):
        ondes = op["onde"]
        if ondes and ondes[0].get("arquivo") == "gow3-windows/gow3.ini":
            novo = dict(ondes[0]); novo["arquivo"] = "gow3-windows/spartanport.ini"
            op["onde"] = [novo] + ondes          # 3.0 lê spartanport.ini; o gow3.ini fica pro port velho
if "sotc" in pedidos:
    for op in jogos["sotc"].get("opcoes", []):
        if op["id"] == "fps" and op["onde"][0]["chave"] == "fps60":
            op["onde"][0]["chave"] = "fps_mode"   # o jogo usa fps_mode; fps60 só quando fps_mode falta
            op["valores"] = [["30", op["valores"][0][1]], ["60", op["valores"][1][1]]]; op["padrao"] = "30"
if "bloodborne" in pedidos:
    for op in jogos["bloodborne"].get("opcoes", []):
        if op["id"] == "fps" and len(op["onde"]) == 1:
            op["onde"].append({"tipo": "ini", "arquivo": "bbport-windows/bbport.ini", "chave": "fps_mode"})   # o menu do jogo mostra o mesmo valor

for jid in pedidos:
    a = next(x for x in antes["jogos"] if x["id"] == jid); d = jogos[jid]
    mud = [k for k in d if d.get(k) != a.get(k)]
    print("  catálogo %s: %s" % (jid, ", ".join(mud)))
if EXEC:
    shutil.copy2(cat_arq, os.path.join(OVERBOX, "_backup_catalogo_antes_ports_0211.json"))
    ind = 1 if raw.startswith("{\n ") and not raw.startswith("{\n  ") else 2
    open(cat_arq, "w", encoding="utf-8").write(json.dumps(cat, ensure_ascii=False, indent=ind) + ("\n" if raw.endswith("\n") else ""))
    r = subprocess.run([sys.executable, "publicar_catalogo.py"], cwd=OVERBOX, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    print(r.stdout[-1500:], r.stderr[-1500:])
else:
    print("(só mostrei; pra publicar: py publicar_ports.py --executar)")
