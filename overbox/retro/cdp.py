# Controla a tela do Overbox aberto com depuração remota (WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=9333).
# Uso: python cdp.py js "<codigo>"      roda JavaScript na tela e mostra o resultado
#      python cdp.py foto <arquivo.png>  tira foto da tela
import base64, json, sys, urllib.request
import websocket

alvo = [t for t in json.load(urllib.request.urlopen('http://127.0.0.1:9333/json')) if t.get('type') == 'page'][0]
ws = websocket.create_connection(alvo['webSocketDebuggerUrl'], timeout=60, suppress_origin=True)
n = [0]
def cmd(metodo, **p):
    n[0] += 1; ws.send(json.dumps({'id': n[0], 'method': metodo, 'params': p}))
    while True:
        r = json.loads(ws.recv())
        if r.get('id') == n[0]: return r
if sys.argv[1] == 'js':
    r = cmd('Runtime.evaluate', expression=sys.argv[2], awaitPromise=True, returnByValue=True)
    print(json.dumps(r.get('result', {}).get('result', {}).get('value', r), ensure_ascii=False)[:3000])
elif sys.argv[1] == 'foto':
    r = cmd('Page.captureScreenshot', format='png')
    open(sys.argv[2], 'wb').write(base64.b64decode(r['result']['data'])); print('ok')
