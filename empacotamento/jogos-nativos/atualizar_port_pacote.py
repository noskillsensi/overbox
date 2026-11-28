# Atualiza o port (o programa que roda o jogo) DENTRO dos pacotes de um jogo do Overbox, pra quem instala já vir com a
# versão nova e quem já tem baixar só o programa. Faz o mesmo que o botão "Atualizar programa" do Overbox
# (AtualizarPort): pega o zip do release no GitHub, tira a pasta de cima (zip_raiz), pula o que está em "preservar" e
# põe na pasta do port.
#   - os pacotes com os dados do jogo não mudam (quem já tem não baixa de novo)
#   - o(s) pacote(s) onde estava o port velho são refeitos SEM os arquivos do port velho (o resto deles, como o atalho,
#     arquivos pequenos do jogo e configurações que já vinham no pacote, continua igual, com nome novo)
#   - o port novo vai em pacote(s) próprio(s); nenhum arquivo fica em dois pacotes (o Overbox extrai 3 ao mesmo tempo)
# Saída em ports\<id>\saida_<tag>\: os zips novos + manifest.json (versao + 1). Não sobe nada.
# Uso: py atualizar_port_pacote.py <id> [tag]     (sem tag = a última versão estável, a mesma que o Overbox vê)
import fnmatch, io, json, os, re, shutil, sys, urllib.request, zipfile
import boto3
import empacotar

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
CAT = os.path.join(AQUI, "..", "overbox", "catalogo.json")
UA = {"User-Agent": "Overbox"}
# o exe que o atalho (ou o "abrir" do catálogo) abre, relativo à pasta do jogo: tem que existir na versão nova
EXE = {"gow3": "gow3-windows/God of War III.exe", "uncharted": "uc-windows/Uncharted.exe",
       "bloodborne": "bbport-windows/Bloodborne.exe", "infamous": "iss-windows/inFAMOUS Second Son.exe",
       "tlg": "tlg-windows/The Last Guardian.exe", "sotc": "SotC.exe", "black": "port/black.exe",
       "dbzbt3": "Tenkaichi3Decomp.exe", "dante": "Dante/dantes_inferno.exe",
       "ufc3": "UFC3Native/UFC3.exe", "downpour": None}
DOC = (".md", ".txt")   # arquivo de documentação que só bate com um pacote de dados: fica a versão velha

C = json.load(open(os.path.join(AQUI, ".r2")))
s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % C["conta"], aws_access_key_id=C["chave"],
                  aws_secret_access_key=C["segredo"], region_name="auto")


class Remoto(io.RawIOBase):   # lê um zip do R2 por pedaços (só o índice, sem baixar o pacote)
    def __init__(s, k): s.k, s.p = k, 0; s.t = s3.head_object(Bucket=C["bucket"], Key=k)["ContentLength"]
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, d=0): s.p = o if d == 0 else (s.p + o if d == 1 else s.t + o); return s.p
    def readinto(s, b):
        n = min(len(b), s.t - s.p)
        if n <= 0: return 0
        d = s3.get_object(Bucket=C["bucket"], Key=s.k, Range="bytes=%d-%d" % (s.p, s.p + n - 1))["Body"].read()
        b[:len(d)] = d; s.p += len(d); return len(d)


def ultima_tag(repo):
    with urllib.request.urlopen(urllib.request.Request("https://github.com/%s/releases/latest" % repo, headers=UA), timeout=30) as r:
        return r.geturl().rstrip("/").rsplit("/", 1)[-1]


def url_asset(repo, tag, asset):
    if "*" not in asset: return "https://github.com/%s/releases/download/%s/%s" % (repo, tag, asset)
    page = urllib.request.urlopen(urllib.request.Request("https://github.com/%s/releases/expanded_assets/%s" % (repo, tag), headers=UA), timeout=30).read().decode("utf-8", "replace")
    nomes = sorted(set(re.findall(r'/releases/download/[^/"]+/([^"]+)"', page)))
    ok = [n for n in nomes if fnmatch.fnmatch(n.lower(), asset.lower())]
    if not ok: raise SystemExit("o release %s não tem %s (tem: %s)" % (tag, asset, nomes))
    return "https://github.com/%s/releases/download/%s/%s" % (repo, tag, ok[0])


def baixar(url, dest):
    if os.path.isfile(dest) and os.path.getsize(dest) > 0: return dest
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r, open(dest + ".part", "wb") as f:
        shutil.copyfileobj(r, f, 4 << 20)
    os.replace(dest + ".part", dest); return dest


def mapear(zp, port):
    """{caminho na pasta do jogo: nome no zip} dos arquivos que o botão "Atualizar programa" extrairia"""
    raiz, pasta = port["zip_raiz"], port["pasta"].strip("/")
    out = {}
    for i in zipfile.ZipFile(zp).infolist():
        rel = i.filename.replace("\\", "/")
        if raiz:
            if not rel.lower().startswith(raiz.lower()): continue
            rel = rel[len(raiz):]
        if rel == "" or rel.endswith("/") or any(rel.lower().startswith(p.lower()) for p in port["preservar"]): continue
        out[(pasta + "/" + rel) if pasta else rel] = i.filename
    return out


if __name__ == "__main__":
    jid = sys.argv[1]
    cat = json.load(open(CAT, encoding="utf-8"))
    j = next(x for x in cat["jogos"] if x["id"] == jid)
    port = j["port"]; repo = port["repo"]
    velha = port["tag_pacote"]; nova = sys.argv[2] if len(sys.argv) > 2 else ultima_tag(repo)
    print("%s: pacote tem %s, versão nova %s" % (jid, velha, nova), flush=True)
    if nova == velha: raise SystemExit("já está na versão nova")
    base = os.path.join(AQUI, "ports", jid)
    zn = baixar(url_asset(repo, nova, port["asset"]), os.path.join(base, "release_" + nova + ".zip"))
    mn = mapear(zn, port)
    try:
        mv = mapear(baixar(url_asset(repo, velha, port["asset"]), os.path.join(base, "release_" + velha + ".zip")), port)
    except urllib.error.HTTPError as e:
        # o autor apagou o release velho: o port velho = tudo que os pacotes têm na pasta do port, menos o preservado
        if not port["pasta"].strip("/"): raise SystemExit("o release %s sumiu do GitHub e o port fica na raiz: não sei separar o port velho" % velha)
        mv = None; print("release %s não existe mais no GitHub (%s): port velho = a pasta %s/ dos pacotes" % (velha, e.code, port["pasta"]), flush=True)
    if not mn: raise SystemExit("o zip da versão nova não tem a pasta %r" % port["zip_raiz"])
    exe = EXE.get(jid)
    if exe and exe.lower() not in {k.lower() for k in mn}: raise SystemExit("a versão nova não tem %s (o atalho abre ele)" % exe)

    man = json.loads(urllib.request.urlopen(urllib.request.Request(j["origem"] + "manifest.json?t=1", headers=UA), timeout=30).read())
    listas = {}
    for p in man["packs"]:
        z = zipfile.ZipFile(io.BufferedReader(Remoto(jid + "/" + p["nome"]), 1 << 16))
        listas[p["nome"]] = [(i.filename, i.file_size) for i in z.infolist() if not i.filename.endswith("/")]
    if mv is None:
        pre = port["pasta"].strip("/") + "/"
        mv = {n: n for it in listas.values() for n, _ in it if n.lower().startswith(pre.lower())
              and not any(n[len(pre):].lower().startswith(x.lower()) for x in port["preservar"])}
    print("port velho %d arquivos, novo %d (%d novos, %d sumiram)" % (len(mv), len(mn), len({k.lower() for k in mn} - {k.lower() for k in mv}),
          len({k.lower() for k in mv} - {k.lower() for k in mn})), flush=True)
    velhos = {k.lower() for k in mv}; novos = {k.lower(): k for k in mn}
    mexe, pular_doc = [], set()
    for p in man["packs"]:
        do_port = [n for n, _ in listas[p["nome"]] if n.lower() in velhos or n.lower() in novos]
        if not do_port: continue
        if all(n.lower().endswith(DOC) for n in do_port):
            pular_doc |= {n.lower() for n in do_port}; continue       # ex. CHANGELOG.md num pacote de dados: não refaz 300 MB por isso
        mexe.append(p["nome"])
    velhos -= pular_doc
    for d in pular_doc: novos.pop(d)
    print("pacotes refeitos: %s%s" % (mexe, (" | doc que fica a velha: %s" % sorted(pular_doc)) if pular_doc else ""), flush=True)

    # monta a pasta: o resto dos pacotes refeitos + o port novo
    mont = os.path.join(base, "montagem_" + nova)
    if os.path.exists(mont): shutil.rmtree(mont)
    resto = []
    for nome in mexe:
        local = os.path.join(base, "pacotes_velhos", nome)
        if not os.path.isfile(local):
            os.makedirs(os.path.dirname(local), exist_ok=True); s3.download_file(C["bucket"], jid + "/" + nome, local)
        with zipfile.ZipFile(local) as z:
            for i in z.infolist():
                if i.filename.endswith("/") or i.filename.lower() in velhos or i.filename.lower() in novos: continue
                z.extract(i, mont); resto.append((i.filename, i.file_size))
    with zipfile.ZipFile(zn) as z:
        portn = []
        for low, dest in novos.items():
            i = z.getinfo(mn[dest]); alvo = os.path.join(mont, dest.replace("/", os.sep))
            os.makedirs(os.path.dirname(alvo), exist_ok=True)
            with z.open(i) as src, open(alvo, "wb") as f: shutil.copyfileobj(src, f, 4 << 20)
            portn.append((dest, i.file_size))
    nomes_todos = [n for n, _ in resto] + [n for n, _ in portn]
    assert len({n.lower() for n in nomes_todos}) == len(nomes_todos), "arquivo repetido"
    fora = {n.lower() for p in man["packs"] if p["nome"] not in mexe for n, _ in listas[p["nome"]]}
    assert not ({n.lower() for n in nomes_todos} & fora), "arquivo do pacote novo também está num pacote que fica"

    def grupos(itens):
        g, at, soma = [], [], 0
        for it in sorted(itens):
            if at and soma + it[1] > empacotar.ALVO: g.append(at); at, soma = [], 0
            at.append(it); soma += it[1]
        return g + ([at] if at else [])
    ja = set()
    for pag in s3.get_paginator("list_objects_v2").paginate(Bucket=C["bucket"], Prefix=jid + "/"):
        ja |= {o["Key"].split("/", 1)[1] for o in pag.get("Contents", [])}
    num = max([int(m.group(1)) for k in ja for m in [re.match(re.escape(jid) + r"-(\d+)\.zip$", k)] if m] + [0]) + 1
    saida = os.path.join(base, "saida_" + nova)
    if os.path.exists(saida): shutil.rmtree(saida)
    os.makedirs(saida)
    tarefas = []
    for g in grupos(resto) + grupos(portn):
        tarefas.append((mont, saida, "%s-%03d.zip" % (jid, num), g)); num += 1
    packs_novos = [empacotar.fazer(t) for t in tarefas]
    packs = [p for p in man["packs"] if p["nome"] not in mexe] + packs_novos
    novo = {**{k: v for k, v in man.items() if k != "packs"}, "versao": man["versao"] + 1,
            "baixar_bytes": sum(p["bytes"] for p in packs), "instalado_bytes": sum(p["instalado"] for p in packs), "packs": packs}
    json.dump(novo, open(os.path.join(saida, "manifest.json"), "w"), indent=1)
    for p in packs_novos: print("novo %s %.0f MB (%d arquivos)" % (p["nome"], p["bytes"] / 2**20, p["arquivos"]))
    print("RESULTADO %s: quem já tem baixa %.0f MB | catálogo: versao %d, baixar_bytes %d, instalado_bytes %d, tag_pacote %s"
          % (jid, sum(p["bytes"] for p in packs_novos) / 2**20, novo["versao"], novo["baixar_bytes"], novo["instalado_bytes"], nova))
