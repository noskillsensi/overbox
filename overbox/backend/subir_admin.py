# Sobe pro R2 o painel de admin (painel/overbox-admin.html) e a pagina publica do Selecionados (selecionados).
# A seguranca e a senha, conferida no Supabase.
import json, os
import boto3

AQUI = os.path.dirname(os.path.abspath(__file__))
CRED = json.load(open(os.path.join(AQUI, '..', '..', 'jogos-nativos', '.r2')))
s3 = boto3.client('s3', endpoint_url='https://%s.r2.cloudflarestorage.com' % CRED['conta'], aws_access_key_id=CRED['chave'],
                  aws_secret_access_key=CRED['segredo'], region_name='auto')
BASE = 'https://overbox.overisestore.com.br/'
for origem, destino in ((os.path.join('admin', 'index.html'), 'painel/overbox-admin.html'),
                        (os.path.join('selecionados', 'index.html'), 'selecionados')):
    s3.upload_file(os.path.join(AQUI, origem), CRED['bucket'], destino,
                   ExtraArgs={'ContentType': 'text/html; charset=utf-8', 'CacheControl': 'no-cache'})
    print(BASE + destino)
