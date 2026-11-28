# Confere uma lista de opções de configuração de um jogo do Overbox ANTES de ir pro catálogo.
# Uso: py validar_opcoes.py <id do jogo> <opcoes.json>      (sem o 2º argumento confere as opções que já estão no catalogo.json)
# Confere o formato (o que o Overbox.cs entende), as regras da copy e, nos arquivos que vêm no pacote do jogo (lidos do R2
# sem baixar o pacote), se a chave existe, se o valor de fábrica está na lista e se o TOML continua válido depois de salvar.
# Lembretes do Overbox.cs: ini/toml trocam TODAS as linhas "chave = ..." do arquivo (não olham [seção]) e, se a chave não
# existe, acrescentam no FIM do arquivo; json só mexe em chave do 1º nível; "aspas" tem que ser true (booleano).
import io, json, os, re, sys, tomllib, urllib.request, zipfile
import boto3

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
GRUPOS = ("Tela", "Desempenho", "Imagem", "Áudio", "Controles", "Outros")
R2 = json.load(open(os.path.join(AQUI, "..", "jogos-nativos", ".r2")))
s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % R2["conta"], aws_access_key_id=R2["chave"],
                  aws_secret_access_key=R2["segredo"], region_name="auto")


class Remoto(io.RawIOBase):
    def __init__(s, k): s.k, s.p = k, 0; s.t = s3.head_object(Bucket=R2["bucket"], Key=k)["ContentLength"]
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, d=0): s.p = o if d == 0 else (s.p + o if d == 1 else s.t + o); return s.p
    def readinto(s, b):
        n = min(len(b), s.t - s.p)
        if n <= 0: return 0
        d = s3.get_object(Bucket=R2["bucket"], Key=s.k, Range="bytes=%d-%d" % (s.p, s.p + n - 1))["Body"].read()
        b[:len(d)] = d; s.p += len(d); return len(d)


jid = sys.argv[1]
cat = json.load(open(os.path.join(AQUI, "catalogo.json"), encoding="utf-8"))
jogo = next(j for j in cat["jogos"] if j["id"] == jid)
ops = json.load(open(sys.argv[2], encoding="utf-8")) if len(sys.argv) > 2 else jogo.get("opcoes", [])
erros, avisos = [], []
E = lambda m: erros.append(m)
A = lambda m: avisos.append(m)

# ---------- formato ----------
ids = [o.get("id") for o in ops]
if len(set(ids)) != len(ids): E("id repetido: %s" % [i for i in ids if ids.count(i) > 1])
lugares = {}
for o in ops:
    n = o.get("id", "?")
    for k in ("id", "nome", "valores", "padrao", "onde"):
        if k not in o: E("%s: falta %s" % (n, k))
    if o.get("grupo") not in GRUPOS: E("%s: grupo %r fora de %s" % (n, o.get("grupo"), GRUPOS))
    vals = o.get("valores") or []
    if len(vals) < 2: E("%s: menos de 2 valores" % n)
    if any(not isinstance(p, list) or len(p) != 2 or not all(isinstance(x, str) for x in p) for p in vals): E("%s: valores têm que ser [texto, texto]" % n)
    vs = [p[0] for p in vals if isinstance(p, list) and p]
    if len(set(vs)) != len(vs): E("%s: valor repetido" % n)
    if o.get("padrao") not in vs: E("%s: padrão %r não está nos valores %s" % (n, o.get("padrao"), vs))
    textos = [o.get("nome", ""), o.get("dica", "")] + [p[1] for p in vals if isinstance(p, list) and len(p) == 2]
    for t in textos:
        if "—" in t or "–" in t: E("%s: travessão em %r" % (n, t))
        if re.search("[\U0001F300-\U0001FAFF☀-➿]", t): E("%s: emoji em %r" % (n, t))
    if len(o.get("nome", "")) > 32: A("%s: nome comprido (%d letras)" % (n, len(o["nome"])))
    for w in o.get("onde") or []:
        t = w.get("tipo")
        if t not in ("ini", "toml", "json", "env"): E("%s: tipo %r" % (n, t)); continue
        if not w.get("chave"): E("%s: onde sem chave" % n)
        if t != "env" and not w.get("arquivo"): E("%s: onde sem arquivo" % n)
        if "aspas" in w and w["aspas"] is not True: E("%s: aspas tem que ser true (booleano) ou não existir" % n)
        if "parte" in w:
            if not isinstance(w["parte"], int) or w["parte"] < 0: E("%s: parte %r" % (n, w["parte"]))
            elif any(len(v.split("x")) <= w["parte"] for v in vs): E("%s: parte %d, mas há valor com menos pedaços separados por 'x' (%s)" % (n, w["parte"], vs))
        if t == "toml":
            for v in vs:
                if not w.get("aspas") and not re.fullmatch(r"true|false|-?\d+(\.\d+)?", v if "parte" not in w else v.split("x")[w["parte"]]):
                    E("%s: valor %r no toml sem aspas = TOML inválido (o jogo ignora o arquivo todo)" % (n, v))
                if v in ("True", "False"): E("%s: %r maiúsculo no toml é inválido" % (n, v))
        lugar = (w.get("arquivo", "").lower().replace("\\", "/"), w.get("chave"), w.get("tipo"))
        if lugar in lugares and lugares[lugar] != n: E("%s e %s gravam no mesmo lugar %s" % (lugares[lugar], n, lugar))
        lugares[lugar] = n
    ondes = o.get("onde") or []
    if ondes and any("parte" in w for w in ondes) and "parte" not in ondes[0]:
        A("%s: o 1º onde não tem parte (o Overbox lê só ele)" % n)

# ---------- arquivos do pacote ----------
man = json.loads(urllib.request.urlopen(urllib.request.Request(jogo["origem"] + "manifest.json?t=1", headers={"User-Agent": "Overbox"}), timeout=30).read())
indice = {}
for p in man["packs"]:
    z = zipfile.ZipFile(io.BufferedReader(Remoto(jid + "/" + p["nome"]), 1 << 16))
    for i in z.infolist(): indice[i.filename.lower()] = (z, i.filename)
arquivos = sorted({w["arquivo"] for o in ops for w in o.get("onde") or [] if w.get("tipo") != "env"})
conteudo = {}
for a in arquivos:
    if "%" in a or re.match(r"^[A-Za-z]:", a): A("arquivo fora da pasta do jogo (criado pelo port, não confiro): %s" % a); continue
    k = a.replace("\\", "/").lower()
    if k not in indice: A("o pacote NÃO traz %s (o Overbox cria só com as chaves das opções)" % a); continue
    z, nome = indice[k]
    conteudo[a] = z.read(nome).decode("utf-8-sig", "replace")

for a, txt in conteudo.items():
    linhas = txt.splitlines()
    secoes = [l.strip() for l in linhas if re.fullmatch(r"\s*\[[^\]]+\]\s*", l)]
    tipo = next(w["tipo"] for o in ops for w in o["onde"] if w.get("arquivo") == a)
    if tipo == "json":
        try: d = json.loads(txt)
        except Exception as e: E("%s: json inválido no pacote (%s)" % (a, e)); continue
    for o in ops:
        for idx, w in enumerate(o["onde"]):
            if w.get("arquivo") != a: continue
            n, ch = o["id"], w["chave"]
            if tipo == "json":
                no = d   # "a/b/c" = dentro de objetos (Overbox 0.7.4)
                for parte in ch.split("/")[:-1]: no = no.get(parte) if isinstance(no, dict) else None
                if "/" in ch and o.get("app_min", "0") < "0.7.4": E("%s: chave com / precisa de \"app_min\": \"0.7.4\"" % n)
                if any(w2.get("numero") for w2 in o["onde"]) and o.get("app_min", "0") < "0.7.4": E("%s: numero precisa de \"app_min\": \"0.7.4\"" % n)
                ult = ch.split("/")[-1]
                if not isinstance(no, dict) or ult not in no: A("%s: chave %s não existe em %s (vai ser criada)" % (n, ch, a)); continue
                v = no[ult]; atual = ("true" if v else "false") if isinstance(v, bool) else str(v)   # o Overbox lê 1.0 como "1.0" (decimal)
            else:
                achadas = [l for l in linhas if "=" in l and not l.strip().startswith(("#", ";")) and l.split("=", 1)[0].strip() == ch]
                if not achadas:
                    # "fim_ok": true no onde = a chave é mesmo da última seção (ex: PerfOverlay em [GT4GS] no GT4)
                    (E if secoes and not w.get("fim_ok") else A)("%s: chave %s não existe em %s%s" % (n, ch, a, " (que tem seções: seria gravada no fim, na seção %s)" % secoes[-1] if secoes else " (vai pro fim do arquivo)"))
                    continue
                if len(achadas) > 1: A("%s: chave %s aparece %d vezes em %s (o Overbox troca todas)" % (n, ch, len(achadas), a))
                atual = achadas[0].split("=", 1)[1].strip().strip("\"'")
            if idx == 0 or "parte" not in w:
                if "parte" in w: continue
                vs = [p[0] for p in o["valores"]]
                if atual not in vs: A("%s: o arquivo do pacote tem %s=%r, fora da lista %s (nenhum botão marcado até salvar)" % (n, ch, atual, vs))
                elif atual != o["padrao"]: A("%s: o pacote vem com %r mas o padrão diz %r" % (n, atual, o["padrao"]))
    if tipo == "toml":
        # simula o Overbox salvando o padrão de todas as opções e confere se o TOML continua válido
        novo = list(linhas)
        for o in ops:
            for w in o["onde"]:
                if w.get("arquivo") != a: continue
                v = o["padrao"] if "parte" not in w else o["padrao"].split("x")[w["parte"]]
                l2 = w["chave"] + " = " + ('"%s"' % v if w.get("aspas") else v); ach = False
                for i, l in enumerate(novo):
                    if "=" in l and not l.strip().startswith(("#", ";")) and l.split("=", 1)[0].strip() == w["chave"]: novo[i] = l2; ach = True
                if not ach: novo.append(l2)
        try: tomllib.loads("\n".join(novo))
        except Exception as e: E("%s: depois de salvar o TOML fica inválido: %s" % (a, e))
        try: tomllib.loads(txt)
        except Exception as e: E("%s: o TOML do PACOTE já é inválido: %s" % (a, e))

print("%s: %d opções | %s" % (jid, len(ops), ", ".join("%s(%d)" % (g, sum(1 for o in ops if o.get("grupo") == g)) for g in GRUPOS if any(o.get("grupo") == g for o in ops))))
for m in avisos: print("  aviso:", m)
for m in erros: print("  ERRO:", m)
print("OK" if not erros else "COM ERROS (%d)" % len(erros))
sys.exit(1 if erros else 0)
