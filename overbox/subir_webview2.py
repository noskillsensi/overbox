# Empacota o WebView2 Runtime que funciona neste PC (sem a pasta Installer) e sobe pro R2 em _app/webview2-x64.zip.
# O Overbox baixa essa cópia quando o WebView2 do Windows está faltando ou quebrado (ver WebViewProprio no Overbox.cs).
# Uso: python subir_webview2.py
import json, os, zipfile, boto3

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(os.environ['ProgramFiles(x86)'], 'Microsoft', 'EdgeWebView', 'Application')
versao = sorted((d for d in os.listdir(BASE) if d[0].isdigit()), key=lambda v: [int(x) for x in v.split('.')])[-1]
pasta = os.path.join(BASE, versao)
assert os.path.exists(os.path.join(pasta, 'msedgewebview2.exe'))
saida = os.path.join(os.environ['TEMP'], 'webview2-x64.zip')
with zipfile.ZipFile(saida, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for raiz, ds, fs in os.walk(pasta):
        ds[:] = [d for d in ds if d.lower() != 'installer']
        for f in fs:
            p = os.path.join(raiz, f)
            z.write(p, os.path.relpath(p, pasta))
CRED = json.load(open(os.path.join(AQUI, '..', 'jogos-nativos', '.r2')))
s3 = boto3.client('s3', endpoint_url='https://%s.r2.cloudflarestorage.com' % CRED['conta'], aws_access_key_id=CRED['chave'],
                  aws_secret_access_key=CRED['segredo'], region_name='auto')
s3.upload_file(saida, CRED['bucket'], '_app/webview2-x64.zip', ExtraArgs={'ContentType': 'application/zip'})
info = {'versao': versao, 'bytes': os.path.getsize(saida), 'url': 'https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/_app/webview2-x64.zip'}
s3.put_object(Bucket=CRED['bucket'], Key='_app/webview2.json', Body=json.dumps(info).encode(), ContentType='application/json', CacheControl='no-cache')
os.remove(saida)
print(info)
