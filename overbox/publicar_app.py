# Publica atualizacao do proprio Overbox no R2 (o app confere o app.json toda vez que abre).
#
#   python publicar_app.py telas      so as telas (pasta ui): sobe a versao.txt, zipa e publica.
#                                     Chega em todo mundo na proxima vez que abrir, sem reinstalar.
#   python publicar_app.py programa   o programa inteiro: compila (app\build.bat), zipa exe + dlls + as telas
#                                     JA PUBLICADAS (ui-N.zip), gera o instalador novo e publica. Antes, suba a
#                                     VERSAO no Overbox.cs. Telas novas: publique as telas antes do programa.
#
# O app.json fica assim: {"app": {versao, url, sha256}, "ui": {versao, app_min, url, sha256}}
import hashlib, json, os, re, shutil, subprocess, sys, zipfile
import boto3

AQUI = os.path.dirname(os.path.abspath(__file__))
UI = os.path.join(AQUI, "ui")
SRC = os.path.join(AQUI, os.environ.get("OVERBOX_APP", "app"))   # pasta do código (padrão app; OVERBOX_APP=app_0610 publica outra)
DIST = os.path.join(SRC, "dist")
BASE = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/"
CRED = json.load(open(os.path.join(AQUI, "..", "jogos-nativos", ".r2")))
s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % CRED["conta"], aws_access_key_id=CRED["chave"],
                  aws_secret_access_key=CRED["segredo"], region_name="auto")
FORA_UI = ("capas", "previa.html")   # capas vem do R2 pelo catalogo; previa e so pra testar no navegador


def versao_app():
    t = open(os.path.join(SRC, "Overbox.cs"), encoding="utf-8-sig").read()
    return re.search(r'VERSAO = "([^"]+)"', t).group(1)


def sha(arq):
    h = hashlib.sha256()
    with open(arq, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def zipar_ui(z, pasta, prefixo=""):
    for raiz, ds, fs in os.walk(pasta):
        rel = os.path.relpath(raiz, pasta)
        ds[:] = [d for d in ds if not (rel == "." and d in FORA_UI)]
        for f in fs:
            if rel == "." and f in FORA_UI: continue
            a = os.path.join(raiz, f)
            z.write(a, os.path.join(prefixo, os.path.relpath(a, pasta)))


def subir(arq, chave, tipo):
    s3.upload_file(arq, CRED["bucket"], chave, ExtraArgs={"ContentType": tipo, "CacheControl": "no-cache"})
    return BASE + chave


def app_json():
    try:
        return json.loads(s3.get_object(Bucket=CRED["bucket"], Key="app.json")["Body"].read())
    except Exception:
        return {}


def gravar(info):
    p = os.path.join(AQUI, "app", "saida", "app.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(info, open(p, "w", encoding="utf-8"), indent=1)
    subir(p, "app.json", "application/json; charset=utf-8")
    print("app.json:", json.dumps(info))


def telas():
    vf = os.path.join(UI, "versao.txt")
    v = int(open(vf).read().strip() or 0) + 1
    open(vf, "w").write(str(v))
    zp = os.path.join(AQUI, "app", "saida", "ui-%d.zip" % v)
    os.makedirs(os.path.dirname(zp), exist_ok=True)
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z: zipar_ui(z, UI)
    info = app_json()
    # a tela nova pode usar algo do programa atual: quem estiver num programa mais velho espera ele se atualizar
    info["ui"] = {"versao": v, "app_min": versao_app(), "url": subir(zp, "_app/ui-%d.zip" % v, "application/zip"), "sha256": sha(zp)}
    gravar(info)
    print("telas publicadas: versao", v)


def ui_publicada(info):
    # o programa leva as telas que estao no ar, nao a pasta ui local (que pode ter mudancas ainda nao publicadas):
    # com a mesma versao, o app usa as telas que vem no programa, entao qualquer diferenca iria pra todo mundo
    u = info.get("ui") or {}
    zp = os.path.join(AQUI, "app", "saida", "ui-%s.zip" % u.get("versao"))
    if not u.get("versao") or not os.path.exists(zp) or sha(zp) != u.get("sha256"):
        sys.exit("nao achei o zip das telas publicadas (ui-%s.zip com o sha do app.json)" % u.get("versao"))
    d = os.path.join(DIST, "ui")
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    with zipfile.ZipFile(zp) as z: z.extractall(d)
    print("telas dentro do programa: as publicadas (versao %s)" % u["versao"])


def programa():
    v = versao_app()
    info = app_json()
    if (info.get("app") or {}).get("versao") == v:
        sys.exit("a versao %s ja esta publicada: suba a VERSAO no Overbox.cs (e no Overbox_setup.iss) antes" % v)
    iss = os.path.join(SRC, "Overbox_setup.iss")
    t = open(iss, encoding="utf-8").read()
    open(iss, "w", encoding="utf-8").write(re.sub(r'#define Versao "[^"]+"', '#define Versao "%s"' % v, t))
    subprocess.run(["cmd", "/c", os.path.join(SRC, "build.bat")], check=True)
    ui_publicada(info)   # (pra mudar as telas junto com o programa: publique as telas antes, depois o programa)
    zp = os.path.join(AQUI, "app", "saida", "overbox-%s.zip" % v)
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for f in os.listdir(DIST):
            a = os.path.join(DIST, f)
            if os.path.isfile(a): z.write(a, f)
        zipar_ui(z, os.path.join(DIST, "ui"), "ui")
    iscc = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "Inno Setup 6", "ISCC.exe")
    subprocess.run([iscc, "/Q", iss], check=True)
    setup = subir(os.path.join(SRC, "saida", "Overbox-Setup.exe"), "_app/Overbox-Setup.exe", "application/octet-stream")
    info["app"] = {"versao": v, "url": subir(zp, "_app/overbox-%s.zip" % v, "application/zip"), "sha256": sha(zp)}
    info["instalador"] = setup
    gravar(info)
    print("programa publicado: versao", v, "| instalador:", setup)


if __name__ == "__main__":
    {"telas": telas, "programa": programa}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit(__doc__ or "uso: publicar_app.py telas|programa"))()
