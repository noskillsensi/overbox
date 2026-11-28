# Lê UM arquivo de dentro de um pacote de um jogo no R2 sem baixar o pacote (só os pedaços do zip que precisa).
# Uso: py ler_do_pacote.py <id do jogo> <caminho dentro do jogo, ex. "Pinyon/game/default.xex"> <arquivo de saída>
#      py ler_do_pacote.py <id do jogo> --listar [filtro]      (lista os arquivos de todos os pacotes do manifest no ar)
import io, json, os, re, sys, urllib.request, zipfile
import boto3

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(os.path.join(AQUI, ".r2")))
s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % C["conta"], aws_access_key_id=C["chave"],
                  aws_secret_access_key=C["segredo"], region_name="auto")


class Remoto(io.RawIOBase):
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


jid = sys.argv[1]
man = json.loads(urllib.request.urlopen(urllib.request.Request(
    "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/%s/manifest.json?t=1" % jid, headers={"User-Agent": "Overbox"}), timeout=30).read())
if sys.argv[2] == "--listar":
    filtro = re.compile(sys.argv[3], re.I) if len(sys.argv) > 3 else None
    for p in man["packs"]:
        z = zipfile.ZipFile(io.BufferedReader(Remoto(jid + "/" + p["nome"]), 1 << 16))
        for i in z.infolist():
            if not i.filename.endswith("/") and (not filtro or filtro.search(i.filename)): print("%s\t%d\t%s" % (p["nome"], i.file_size, i.filename))
    sys.exit(0)
alvo, saida = sys.argv[2], sys.argv[3]
for p in man["packs"]:
    z = zipfile.ZipFile(io.BufferedReader(Remoto(jid + "/" + p["nome"]), 1 << 16))
    if alvo in z.namelist():
        os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
        open(saida, "wb").write(z.read(alvo)); print("ok: %s (%s) -> %s" % (alvo, p["nome"], saida)); sys.exit(0)
raise SystemExit("não achei %s nos pacotes de %s" % (alvo, jid))
