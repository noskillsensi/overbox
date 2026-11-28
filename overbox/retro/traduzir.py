# Traduz pro portugues as descricoes dos jogos que vieram em ingles (LaunchBox).
# Guarda em traducoes.json {texto original: traducao}; o finalizar.py troca na hora de montar o catalogo.
# Pode parar e rodar de novo: so traduz o que falta.
import json, os, re, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
ARQ = os.path.join(AQUI, 'traducoes.json')
EN = re.compile(r'\b(the|and|you|your|game|with|is|of|to|in|players?)\b', re.I)
PT = re.compile(r'\b(o|os|as|você|jogo|com|é|de|do|da|em|que|um|uma)\b', re.I)
ingles = lambda s: len(EN.findall(s)) > len(PT.findall(s))

def traduzir(s):
    dados = urllib.parse.urlencode({'q': s}).encode()
    u = 'https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=pt&dt=t'
    for tent in range(5):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, data=dados), timeout=30))
            return ''.join(x[0] for x in r[0] if x[0])
        except Exception:
            time.sleep(5 * (tent + 1))
    return None

if __name__ == '__main__':
    d = json.load(open(os.path.join(AQUI, 'retro.json'), encoding='utf-8'))
    feito = json.load(open(ARQ, encoding='utf-8')) if os.path.exists(ARQ) else {}
    falta = sorted({g['d'] for c in d['consoles'] for g in c['jogos'] if g.get('d') and ingles(g['d']) and g['d'] not in feito})
    print('a traduzir:', len(falta), flush=True)
    def um(s):
        t = traduzir(s); time.sleep(0.2); return s, t
    with ThreadPoolExecutor(4) as ex:
        for n, (s, t) in enumerate(ex.map(um, falta), 1):
            if t: feito[s] = t
            if n % 100 == 0 or n == len(falta):
                json.dump(feito, open(ARQ, 'w', encoding='utf-8'), ensure_ascii=False)
                print(n, '/', len(falta), flush=True)
    print('PRONTO', len(feito), flush=True)
