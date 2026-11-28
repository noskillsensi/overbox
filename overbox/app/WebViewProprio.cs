// Cópia própria do WebView2 Runtime, pra PCs em que o WebView2 do Windows falta ou está quebrado
// (otimizadores que bloqueiam o Windows Update/Edge, instalação pela metade). Baixa uma vez do R2
// (_app/webview2.json + webview2-x64.zip, publicados por subir_webview2.py) pra DADOS\webview2\<versão>.
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Text;

static class WebViewProprio
{
    const string INFO = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/_app/webview2.json";
    static readonly string RAIZ = Path.Combine(Cfg.DADOS, "webview2");

    // pasta de uma cópia já baixada (ou null)
    public static string Existente()
    {
        try
        {
            if (!Directory.Exists(RAIZ)) return null;
            foreach (string d in Directory.GetDirectories(RAIZ))
                if (File.Exists(Path.Combine(d, "msedgewebview2.exe"))) return d;
        }
        catch { }
        return null;
    }

    // garante a cópia: usa a que já existe ou baixa. prog(porcentagem, texto) mostra o andamento.
    public static string Garantir(Action<int, string> prog)
    {
        string ja = Existente(); if (ja != null) return ja;
        ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;
        Dictionary<string, object> info;
        using (var wc = new WebClient()) { wc.Encoding = Encoding.UTF8; wc.Headers["User-Agent"] = "Overbox"; info = Json.Ler(wc.DownloadString(INFO + "?v=" + DateTime.UtcNow.Ticks)); }
        string versao = Json.Txt(info, "versao"), url = Json.Txt(info, "url");
        long total = Json.Num(info, "bytes");
        Directory.CreateDirectory(RAIZ);
        string zip = Path.Combine(RAIZ, "baixando.zip"), tmp = Path.Combine(RAIZ, "_extraindo"), destino = Path.Combine(RAIZ, versao);
        Log.Escrever("webview2 proprio: baixando " + versao + " (" + (total / 1048576) + " MB)");
        var req = (HttpWebRequest)WebRequest.Create(url); req.UserAgent = "Overbox"; req.Timeout = 30000; req.ReadWriteTimeout = 60000;
        long tem = File.Exists(zip) ? new FileInfo(zip).Length : 0;
        if (tem >= total) tem = 0;
        if (tem > 0) req.AddRange(tem);
        using (var resp = (HttpWebResponse)req.GetResponse())
        {
            if (tem > 0 && resp.StatusCode != HttpStatusCode.PartialContent) tem = 0;
            using (Stream s = resp.GetResponseStream())
            using (var f = new FileStream(zip, tem > 0 ? FileMode.Append : FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20))
            {
                byte[] b = new byte[1 << 18]; int n; long feito = tem; int ultimo = -1;
                while ((n = s.Read(b, 0, b.Length)) > 0)
                {
                    f.Write(b, 0, n); feito += n;
                    int p = (int)(feito * 90 / Math.Max(1, total));
                    if (p != ultimo) { ultimo = p; prog(p, "Baixando um componente da Microsoft que falta neste PC (" + (feito / 1048576) + " de " + (total / 1048576) + " MB)"); }
                }
            }
        }
        prog(92, "Instalando o componente...");
        if (Directory.Exists(tmp)) Directory.Delete(tmp, true);
        ZipFile.ExtractToDirectory(zip, tmp);
        if (Directory.Exists(destino)) Directory.Delete(destino, true);
        Directory.Move(tmp, destino);
        File.Delete(zip);
        Log.Escrever("webview2 proprio: pronto em " + destino);
        prog(100, "Pronto");
        return destino;
    }
}
