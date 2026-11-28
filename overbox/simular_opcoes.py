# Simula o "Salvar" das configurações de um jogo com o MESMO código do Overbox: copia a classe Json e as funções
# ArquivoOpcao/ValorParte/LerChave/GravarChave/Lista do app\Overbox.cs, compila um programinha com o csc do Windows e
# grava os valores escolhidos nos arquivos de uma pasta de jogo (de teste). Depois lê de volta como a janela lê.
# Uso: py simular_opcoes.py <pasta do jogo> <opcoes.json | id do jogo no catalogo.json> [valores.json] [--appdata <pasta>]
#   sem valores.json grava o padrão de cada opção; --appdata troca %APPDATA% e %LOCALAPPDATA% por uma pasta de teste
#   (pra não mexer nas configurações de verdade deste PC). Variáveis de ambiente (tipo env) só são mostradas.
import json, os, re, subprocess, sys, tempfile

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
FONTE = os.path.join(AQUI, "app", "Overbox.cs")
CSC = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"


def bloco(texto, inicio):
    """Pega do índice 'inicio' até fechar a chave do bloco que começa ali."""
    i = texto.index("{", inicio); n = 0
    for k in range(i, len(texto)):
        if texto[k] == "{": n += 1
        elif texto[k] == "}":
            n -= 1
            if n == 0: return texto[inicio:k + 1]
    raise ValueError("bloco sem fim")


def extrair():
    t = open(FONTE, encoding="utf-8").read()
    partes = [bloco(t, t.index("static class Json"))]
    for nome in ("static string ArquivoOpcao(", "static string ValorParte(", "static Dictionary<string, object> NoJson(",
                 "static string LerChave(", "static void GravarChave(", "static IEnumerable<Dictionary<string, object>> Lista("):
        if nome in t: partes.append(bloco(t, t.index(nome)))   # NoJson só existe a partir do 0.7.4
    # o resto da classe Json e as funções ficam como no Overbox; os métodos viram membros da classe Sim
    return partes[0], "\n\n".join(partes[1:])


MAIN = r'''
    static int Main(string[] a)
    {
        string pasta = a[0];
        var ops = (System.Collections.ArrayList)Json.Ler("{\"o\":" + File.ReadAllText(a[1], Encoding.UTF8) + "}")["o"];
        var valores = Json.Ler(File.ReadAllText(a[2], Encoding.UTF8));
        foreach (object oo in ops)
        {
            var op = (Dictionary<string, object>)oo;
            string v = Json.Txt(valores, Json.Txt(op, "id"));
            bool valido = false;
            foreach (object o in (System.Collections.ArrayList)op["valores"]) { var par = o as System.Collections.ArrayList; if (par != null && Convert.ToString(par[0]) == v) valido = true; }
            if (!valido) { Console.WriteLine("pulei " + Json.Txt(op, "id") + " (valor fora da lista: " + v + ")"); continue; }
            foreach (var onde in Lista(op, "onde"))
            {
                string tipo = Json.Txt(onde, "tipo"), chave = Json.Txt(onde, "chave"), vv = ValorParte(v, onde);
                if (tipo == "env") Console.WriteLine("ENV " + chave + "=" + vv);
                else GravarChave(ArquivoOpcao(pasta, Json.Txt(onde, "arquivo")), tipo, chave, vv, Json.Txt(onde, "aspas") == "True", Json.Txt(onde, "numero") == "True");
            }
        }
        // lê de volta como o MandarOpcoes (env não: aqui não tem o estado do Overbox)
        foreach (object oo in ops)
        {
            var op = (Dictionary<string, object>)oo; string atual = null;
            var partes = new List<string>();
            foreach (var onde in Lista(op, "onde"))
            {
                string tipo = Json.Txt(onde, "tipo"), chave = Json.Txt(onde, "chave");
                if (tipo == "env") { partes = null; break; }
                string v = LerChave(ArquivoOpcao(pasta, Json.Txt(onde, "arquivo")), tipo, chave);
                if (v == null) { partes = null; break; }
                if (onde.ContainsKey("parte")) partes.Add(v); else { atual = v; break; }
            }
            if (atual == null && partes != null && partes.Count > 0) atual = string.Join("x", partes);
            Console.WriteLine("LIDO " + Json.Txt(op, "id") + "=" + (atual ?? "(padrão: " + Json.Txt(op, "padrao") + ")"));
        }
        return 0;
    }
'''

if __name__ == "__main__":
    args = sys.argv[1:]; appdata = None
    if "--appdata" in args:
        i = args.index("--appdata"); appdata = os.path.abspath(args[i + 1]); del args[i:i + 2]
    pasta, fonte_ops = os.path.abspath(args[0]), args[1]
    if os.path.isfile(fonte_ops): ops = json.load(open(fonte_ops, encoding="utf-8"))
    else: ops = next(j for j in json.load(open(os.path.join(AQUI, "catalogo.json"), encoding="utf-8"))["jogos"] if j["id"] == fonte_ops)["opcoes"]
    valores = json.load(open(args[2], encoding="utf-8")) if len(args) > 2 else {o["id"]: o["padrao"] for o in ops}
    tmp = tempfile.mkdtemp(prefix="simop_")
    js, funcs = extrair()
    cs = ("using System; using System.Collections.Generic; using System.IO; using System.Linq; using System.Text;\n"
          "using System.Web.Script.Serialization;\n" + js + "\nstatic class Sim\n{\n" + funcs + "\n" + MAIN + "\n}\n")
    open(os.path.join(tmp, "sim.cs"), "w", encoding="utf-8").write(cs)
    json.dump(ops, open(os.path.join(tmp, "ops.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(valores, open(os.path.join(tmp, "val.json"), "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run([CSC, "/nologo", "/out:" + os.path.join(tmp, "sim.exe"), "/r:System.Web.Extensions.dll", os.path.join(tmp, "sim.cs")],
                       capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); sys.exit("não compilou")
    env = dict(os.environ)
    if appdata:
        env["APPDATA"] = os.path.join(appdata, "Roaming"); env["LOCALAPPDATA"] = os.path.join(appdata, "Local")
        os.makedirs(env["APPDATA"], exist_ok=True); os.makedirs(env["LOCALAPPDATA"], exist_ok=True)
    r = subprocess.run([os.path.join(tmp, "sim.exe"), pasta, os.path.join(tmp, "ops.json"), os.path.join(tmp, "val.json")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    print(r.stdout.strip()); print(r.stderr.strip()) if r.stderr.strip() else None
    sys.exit(r.returncode)
