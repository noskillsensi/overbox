// Overbox: hub dos jogos nativos (Overise).
// A janela e um WebView2 com a tela em HTML (pasta ui ao lado do exe). A lista de jogos vem do catalogo.json
// online (R2): jogo novo no catalogo aparece sozinho, sem atualizar o programa. Instalar = baixar os pacotes do
// jogo (manifest.json), conferir sha256 e extrair; Atualizar = baixar so os pacotes que mudaram.
// Compilar: build.bat  (csc.exe do .NET Framework que ja vem no Windows; codigo em C# 5)
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

[assembly: AssemblyTitle("Overbox")]
[assembly: AssemblyCompany("Overise")]
[assembly: AssemblyProduct("Overbox")]
[assembly: AssemblyCopyright("Copyright (C) 2026 Overise")]
[assembly: AssemblyVersion("0.7.1.0")]
[assembly: AssemblyFileVersion("0.7.1.0")]

static class Cfg
{
    public const string VERSAO = "0.7.4";
    public const string CATALOGO = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/catalogo.json";
    public const string RETRO = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/retro/retro.json";   // catalogo dos jogos retro
    public const string ATUALIZACAO = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/app.json";   // versao nova do programa e das telas
    // versão de marketing: o launcher "Overbox Marketing.exe" põe marketing.txt ao lado do exe (telas de marketing na pasta ui,
    // dados à parte, sem login e sem atualização automática); o Overbox normal não tem esse arquivo
    public static readonly bool Marketing = File.Exists(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "marketing.txt"));
    public static readonly string DADOS = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), Marketing ? "OverboxMarketing\\dados" : "Overbox");
    public static readonly string RAIZ = AppDomain.CurrentDomain.BaseDirectory;
    // --previa: cópia de teste com telas novas (pasta previa-app), perfil do navegador separado do Overbox normal
    public static bool Previa;
    public static string PastaWebView { get { return Path.Combine(DADOS, Previa ? "webview-previa" : "webview"); } }
}

// ---------- log (pra saber por que nao abriu no PC de alguem) ----------
static class Log
{
    static readonly object trava = new object();
    public static readonly string ARQ = Path.Combine(Cfg.DADOS, "overbox.log");
    public static void Escrever(string txt)
    {
        try
        {
            lock (trava)
            {
                Directory.CreateDirectory(Cfg.DADOS);
                if (File.Exists(ARQ) && new FileInfo(ARQ).Length > 512 * 1024) File.Delete(ARQ);
                File.AppendAllText(ARQ, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "  " + (Cfg.Previa ? "[previa] " : "") + txt + Environment.NewLine, Encoding.UTF8);
            }
        }
        catch { }
    }
}

static class Json
{
    static readonly JavaScriptSerializer js = new JavaScriptSerializer { MaxJsonLength = 64 * 1024 * 1024 };
    public static string De(object o) { return js.Serialize(o); }
    public static Dictionary<string, object> Ler(string s) { return js.Deserialize<Dictionary<string, object>>(s); }
    public static string Txt(Dictionary<string, object> d, string k) { object v; return d != null && d.TryGetValue(k, out v) && v != null ? Convert.ToString(v, System.Globalization.CultureInfo.InvariantCulture) : ""; }
    public static long Num(Dictionary<string, object> d, string k) { object v; return d != null && d.TryGetValue(k, out v) && v != null ? Convert.ToInt64(v) : 0; }
    public static Dictionary<string, object> Obj(Dictionary<string, object> d, string k) { object v; return d != null && d.TryGetValue(k, out v) ? v as Dictionary<string, object> : null; }
}

// ---------- atualizacao do proprio Overbox ----------
// app.json no R2: { "app": {versao, url, sha256}, "ui": {versao, app_min, url, sha256} } (publicar_app.py gera).
// - telas (pasta ui): baixa o zip pra DADOS\ui e usa essa pasta quando ela for mais nova que a que veio instalada.
// - programa: baixa o zip (exe + dlls + ui), troca os arquivos da pasta (o antigo vira .old) e reabre.
static class Atualizador
{
    public static Dictionary<string, object> Info;

    static WebClient Cliente()
    {
        ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;
        var wc = new WebClient(); wc.Headers["User-Agent"] = "Overbox"; wc.Proxy = WebRequest.GetSystemWebProxy(); return wc;
    }

    // so espera uns segundos: sem internet o Overbox abre normal
    public static void Ler()
    {
        try
        {
            ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;
            string url = Environment.GetEnvironmentVariable("OVERBOX_APPJSON");                     // so pra testar
            if (string.IsNullOrEmpty(url)) url = Cfg.ATUALIZACAO;
            var req = (HttpWebRequest)WebRequest.Create(url + "?v=" + DateTime.UtcNow.Ticks);
            req.Timeout = 4000; req.ReadWriteTimeout = 4000; req.UserAgent = "Overbox"; req.Proxy = WebRequest.GetSystemWebProxy();
            using (var r = req.GetResponse()) using (var s = new StreamReader(r.GetResponseStream(), Encoding.UTF8)) Info = Json.Ler(s.ReadToEnd());
        }
        catch (Exception e) { Log.Escrever("atualizacao: nao consegui ver se tem versao nova (" + e.Message + ")"); Info = null; }
    }

    public static bool Maior(string a, string b)
    {
        try { return new Version(a) > new Version(b); } catch { return false; }
    }

    public static string AppNova()
    {
        var a = Json.Obj(Info, "app"); string v = Json.Txt(a, "versao");
        return v != "" && Json.Txt(a, "url") != "" && Maior(v, Cfg.VERSAO) ? v : null;
    }

    static long VersaoUi(string pasta)
    {
        try { return File.Exists(Path.Combine(pasta, "index.html")) ? long.Parse(File.ReadAllText(Path.Combine(pasta, "versao.txt")).Trim()) : -1; } catch { return 0; }
    }

    // pasta das telas que a janela deve usar: a baixada (DADOS\ui) se for mais nova que a instalada
    public static string PastaUi()
    {
        string inst = Path.Combine(Cfg.RAIZ, "ui"), baix = Path.Combine(Cfg.DADOS, "ui");
        return VersaoUi(baix) > VersaoUi(inst) ? baix : inst;
    }

    static void Baixar(string url, string destino, string sha, Action<int> prog)
    {
        if (File.Exists(destino)) File.Delete(destino);
        using (var wc = Cliente())
        {
            var fim = new ManualResetEvent(false); Exception erro = null;
            wc.DownloadProgressChanged += (o, e) => { if (prog != null) prog(e.ProgressPercentage); };
            wc.DownloadFileCompleted += (o, e) => { erro = e.Error; fim.Set(); };
            wc.DownloadFileAsync(new Uri(url), destino);
            if (!fim.WaitOne(TimeSpan.FromMinutes(10))) { wc.CancelAsync(); throw new Exception("demorou demais"); }
            if (erro != null) throw erro;
        }
        if (sha != "")
            using (var h = System.Security.Cryptography.SHA256.Create()) using (var f = File.OpenRead(destino))
                if (BitConverter.ToString(h.ComputeHash(f)).Replace("-", "").ToLowerInvariant() != sha.ToLowerInvariant())
                    throw new Exception("o arquivo baixado veio corrompido");
    }

    // telas novas: rapido (menos de 1 MB), sem tela de espera
    public static void AtualizarUi()
    {
        var u = Json.Obj(Info, "ui");
        if (u == null || Json.Txt(u, "url") == "") return;
        long nova = Json.Num(u, "versao");
        string min = Json.Txt(u, "app_min");
        if (min != "" && Maior(min, Cfg.VERSAO)) return;                                   // telas pedem um programa mais novo
        if (nova <= VersaoUi(PastaUi())) return;
        string zip = Path.Combine(Cfg.DADOS, "ui.zip"), nova_p = Path.Combine(Cfg.DADOS, "ui_nova"), pasta = Path.Combine(Cfg.DADOS, "ui");
        try
        {
            Baixar(Json.Txt(u, "url"), zip, Json.Txt(u, "sha256"), null);
            if (Directory.Exists(nova_p)) Directory.Delete(nova_p, true);
            ZipFile.ExtractToDirectory(zip, nova_p);
            if (VersaoUi(nova_p) != nova) throw new Exception("zip das telas sem versao.txt certo");
            if (Directory.Exists(pasta)) Directory.Delete(pasta, true);
            Directory.Move(nova_p, pasta);
            Log.Escrever("atualizacao: telas atualizadas para a versao " + nova);
        }
        catch (Exception e) { Log.Escrever("atualizacao: telas nao atualizaram (" + e.Message + ")"); }
        finally { try { File.Delete(zip); } catch { } }
    }

    // programa novo: troca os arquivos e devolve true se ja abriu a versao nova (a atual deve fechar)
    public static bool AtualizarApp(Action<int, string> prog)
    {
        var a = Json.Obj(Info, "app"); string v = Json.Txt(a, "versao");
        string zip = Path.Combine(Cfg.DADOS, "overbox_novo.zip"), novo = Path.Combine(Cfg.DADOS, "overbox_novo");
        var trocados = new List<string>();
        try
        {
            Baixar(Json.Txt(a, "url"), zip, Json.Txt(a, "sha256"), p => prog(p * 9 / 10, null));
            prog(92, "Instalando");
            if (Directory.Exists(novo)) Directory.Delete(novo, true);
            ZipFile.ExtractToDirectory(zip, novo);
            if (!File.Exists(Path.Combine(novo, "Overbox.exe"))) throw new Exception("zip sem o Overbox.exe");
            // o Windows deixa renomear o exe e as dlls em uso: o antigo vira .old e o novo entra no lugar
            foreach (string arq in Directory.GetFiles(novo, "*", SearchOption.AllDirectories))
            {
                string rel = arq.Substring(novo.Length).TrimStart('\\'), dest = Path.Combine(Cfg.RAIZ, rel), velho = dest + ".old";
                Directory.CreateDirectory(Path.GetDirectoryName(dest));
                if (File.Exists(velho)) File.Delete(velho);
                if (File.Exists(dest)) File.Move(dest, velho);
                trocados.Add(dest);
                File.Move(arq, dest);
            }
            prog(100, "Abrindo a versão nova");
            Log.Escrever("atualizacao: programa trocado para a versao " + v + ", reabrindo");
            Process.Start(new ProcessStartInfo(Path.Combine(Cfg.RAIZ, "Overbox.exe"), "--atualizado " + Process.GetCurrentProcess().Id) { UseShellExecute = false, WorkingDirectory = Cfg.RAIZ });
            return true;
        }
        catch (Exception e)
        {
            Log.Escrever("atualizacao: programa nao atualizou (" + e.Message + "), desfazendo");
            foreach (string dest in trocados)   // volta o que ja tinha trocado: o Overbox continua na versao de antes
                try { if (File.Exists(dest)) File.Delete(dest); if (File.Exists(dest + ".old")) File.Move(dest + ".old", dest); } catch { }
            return false;
        }
        finally { try { File.Delete(zip); } catch { } try { if (Directory.Exists(novo)) Directory.Delete(novo, true); } catch { } }
    }

    // sobras da troca (.old) que ficaram da atualizacao anterior
    public static void Limpar()
    {
        try { foreach (string f in Directory.GetFiles(Cfg.RAIZ, "*.old", SearchOption.AllDirectories)) try { File.Delete(f); } catch { } } catch { }
    }
}

// ---------- estado salvo no PC (jogos instalados, pasta padrao) ----------
static class Estado
{
    static readonly string ARQ = Path.Combine(Cfg.DADOS, "estado.json");
    static readonly object trava = new object();
    public static Dictionary<string, object> D;

    public static void Carregar()
    {
        try { D = Json.Ler(File.ReadAllText(ARQ)); } catch { D = null; }
        if (D == null) D = new Dictionary<string, object>();
        if (Json.Obj(D, "jogos") == null) D["jogos"] = new Dictionary<string, object>();
        if (Json.Txt(D, "pasta") == "") D["pasta"] = PastaSugerida();
        // jogo apagado na mao (pasta sumiu): deixa de aparecer como instalado
        foreach (var id in Jogos.Keys.ToList())
        {
            var j = Json.Obj(Jogos, id);
            if (j == null || !Directory.Exists(Json.Txt(j, "pasta"))) { Jogos.Remove(id); Log.Escrever("pasta de " + id + " sumiu: marcado como nao instalado"); }
        }
    }

    public static void Salvar()
    {
        lock (trava)
        {
            Directory.CreateDirectory(Cfg.DADOS);
            string tmp = ARQ + ".tmp";
            File.WriteAllText(tmp, Json.De(D), Encoding.UTF8);
            if (File.Exists(ARQ)) File.Delete(ARQ);
            File.Move(tmp, ARQ);
        }
    }

    // disco fixo com mais espaco livre
    static string PastaSugerida()
    {
        string melhor = "C:\\"; long livre = -1;
        foreach (DriveInfo d in DriveInfo.GetDrives())
            try { if (d.DriveType == DriveType.Fixed && d.IsReady && d.AvailableFreeSpace > livre) { livre = d.AvailableFreeSpace; melhor = d.Name; } } catch { }
        return Path.Combine(melhor, "Overbox", "Jogos");
    }

    public static Dictionary<string, object> Jogos { get { return Json.Obj(D, "jogos"); } }
    public static Dictionary<string, object> Jogo(string id) { return Json.Obj(Jogos, id); }
}

// ---------- um download/instalacao ----------
class Tarefa
{
    public string Id, Nome, Origem, Pasta, Abrir;
    public long Total, Baixado, Velocidade;
    public string Fase = "fila", Erro = "";
    public volatile bool Parar;
    public long Versao;
    public string PortPacote = "";
    Dictionary<string, string> feitos = new Dictionary<string, string>();   // pacote -> sha ja instalado
    readonly object trava = new object();
    // depois de baixar um pacote: conferir (sha) e instalar (descompactar). A tela mostra essas etapas com progresso.
    long confFeito, confTotal, instFeito, instTotal; int nConf, nInst;

    public Dictionary<string, object> Info()
    {
        var d = new Dictionary<string, object>();
        d["id"] = Id; d["fase"] = Fase; d["baixado"] = Baixado; d["total"] = Total; d["velocidade"] = Velocidade; d["erro"] = Erro;
        if (nInst > 0) { d["etapa"] = "instalando"; d["etapa_feito"] = Interlocked.Read(ref instFeito); d["etapa_total"] = Interlocked.Read(ref instTotal); }
        else if (nConf > 0) { d["etapa"] = "conferindo"; d["etapa_feito"] = Interlocked.Read(ref confFeito); d["etapa_total"] = Interlocked.Read(ref confTotal); }
        return d;
    }

    // sha256 do arquivo, parando na hora se a pessoa fechar o Overbox
    string Sha(string arq)
    {
        long tam = new FileInfo(arq).Length, lido = 0;
        Interlocked.Increment(ref nConf); Interlocked.Add(ref confTotal, tam);
        try
        {
            using (SHA256 sha = SHA256.Create())
            using (FileStream f = new FileStream(arq, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20))
            {
                byte[] b = new byte[1 << 20]; int n;
                while ((n = f.Read(b, 0, b.Length)) > 0)
                {
                    if (Parar) throw new OperationCanceledException();
                    sha.TransformBlock(b, 0, n, null, 0); lido += n; Interlocked.Add(ref confFeito, n);
                }
                sha.TransformFinalBlock(b, 0, 0);
                return BitConverter.ToString(sha.Hash).Replace("-", "").ToLowerInvariant();
            }
        }
        finally { Interlocked.Add(ref confFeito, -lido); Interlocked.Add(ref confTotal, -tam); Interlocked.Decrement(ref nConf); }
    }

    public void Rodar(Action<Tarefa> aviso)
    {
        Fase = "baixando"; Erro = ""; Parar = false; aviso(this);
        ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;
        ServicePointManager.DefaultConnectionLimit = 16;
        Dictionary<string, object> man;
        using (WebClient wc = new WebClient()) { wc.Encoding = Encoding.UTF8; wc.Headers["User-Agent"] = "Overbox"; man = Json.Ler(wc.DownloadString(Origem.TrimEnd('/') + "/manifest.json?v=" + DateTime.UtcNow.Ticks)); }
        Versao = Json.Num(man, "versao");
        if (Json.Txt(man, "abrir") != "") Abrir = Json.Txt(man, "abrir");
        var pacotes = ((System.Collections.ArrayList)man["packs"]).Cast<Dictionary<string, object>>().ToList();

        // o que ja esta instalado (atualizacao baixa so o que mudou)
        var antes = Json.Obj(Estado.Jogo(Id), "pacotes");
        if (antes != null) foreach (var kv in antes) feitos[kv.Key] = Convert.ToString(kv.Value);
        string temp = Path.Combine(Pasta, "_baixando");
        Directory.CreateDirectory(temp);
        string arqFeitos = Path.Combine(temp, "feitos.txt");
        if (File.Exists(arqFeitos))
            foreach (string l in File.ReadAllLines(arqFeitos)) { string[] p = l.Split('|'); if (p.Length == 2) feitos[p[0]] = p[1]; }

        var falta = pacotes.Where(p => !feitos.ContainsKey(Json.Txt(p, "nome")) || feitos[Json.Txt(p, "nome")] != Json.Txt(p, "sha256")).ToList();
        // barra do jogo todo: conta tambem os pacotes que ja vieram nas tentativas anteriores deste download
        // (sem isso, ao clicar em Continuar/Tentar de novo a barra voltava pro zero e parecia que recomecou)
        var doTrabalho = pacotes.Where(p => antes == null || !antes.ContainsKey(Json.Txt(p, "nome")) || Convert.ToString(antes[Json.Txt(p, "nome")]) != Json.Txt(p, "sha256")).ToList();
        Total = doTrabalho.Sum(p => Json.Num(p, "bytes"));
        Baixado = doTrabalho.Where(p => !falta.Contains(p)).Sum(p => Json.Num(p, "bytes"));
        foreach (var p in falta) { string parte = Path.Combine(temp, Json.Txt(p, "nome") + ".part"); if (File.Exists(parte)) Baixado += Math.Min(new FileInfo(parte).Length, Json.Num(p, "bytes")); }

        long precisa = falta.Sum(p => Json.Num(p, "instalado")) + 2L * 1073741824 - falta.Sum(p => { string pt = Path.Combine(temp, Json.Txt(p, "nome") + ".part"); return File.Exists(pt) ? new FileInfo(pt).Length : 0L; });
        long livre = new DriveInfo(Path.GetPathRoot(Path.GetFullPath(Pasta))).AvailableFreeSpace;
        if (livre < precisa) throw new Exception("Falta espaço no disco: precisa de " + (precisa / 1073741824.0).ToString("0.0") + " GB livres e tem " + (livre / 1073741824.0).ToString("0.0") + " GB.");

        var fila = new Queue<Dictionary<string, object>>(falta);
        Exception falha = null;
        Log.Escrever("download de " + Id + ": " + (Baixado / 1048576) + " de " + (Total / 1048576) + " MB ja no PC, faltam " + falta.Count + " pacotes");
        long ultimo = Baixado; DateTime quando = DateTime.Now;
        var relogio = new System.Threading.Timer(delegate
        {
            double s = (DateTime.Now - quando).TotalSeconds;
            long agora = Interlocked.Read(ref Baixado);
            long v = (long)((agora - ultimo) / Math.Max(0.5, s));
            Velocidade = Velocidade == 0 ? v : (long)(Velocidade * 0.6 + v * 0.4);
            ultimo = agora; quando = DateTime.Now; aviso(this);
        }, null, 1000, 1000);
        var ts = new List<Thread>();
        for (int n = 0; n < 3; n++)
        {
            var t = new Thread(delegate()
            {
                while (!Parar && falha == null)
                {
                    Dictionary<string, object> p;
                    lock (trava) { if (fila.Count == 0) return; p = fila.Dequeue(); }
                    try { Um(p, temp, arqFeitos); }
                    catch (Exception e) { if (!Parar) falha = e; return; }
                }
            });
            t.IsBackground = true; t.Start(); ts.Add(t);
        }
        foreach (var t in ts) t.Join();
        relogio.Dispose();
        if (falha != null) throw falha;
        if (Parar) { if (Fase != "cancelado") Fase = "pausado"; aviso(this); return; }

        // concluido: guarda no estado o que esta instalado
        var jogo = new Dictionary<string, object>();
        jogo["pasta"] = Pasta; jogo["versao"] = Versao; jogo["abrir"] = Abrir;
        var pk = new Dictionary<string, object>();
        foreach (var p in pacotes) pk[Json.Txt(p, "nome")] = Json.Txt(p, "sha256");
        jogo["pacotes"] = pk;
        jogo["port_tag"] = PortPacote;                                   // o pacote traz o port nessa versao
        Estado.Jogos[Id] = jogo; Estado.Salvar();
        try { Directory.Delete(temp, true); } catch { }
        Fase = "pronto"; Baixado = Total; aviso(this);
    }

    void Um(Dictionary<string, object> p, string temp, string arqFeitos)
    {
        string nome = Json.Txt(p, "nome"), sha = Json.Txt(p, "sha256"); long tam = Json.Num(p, "bytes");
        string parte = Path.Combine(temp, nome + ".part");
        for (int tentativa = 1; ; tentativa++)
        {
            try
            {
                Baixar(nome, tam, parte);
                if (Parar) return;
                if (Sha(parte) == sha) break;
                long tinha = new FileInfo(parte).Length; File.Delete(parte); Interlocked.Add(ref Baixado, -tinha);
                if (tentativa >= 3) throw new Exception("O arquivo " + nome + " chegou corrompido 3 vezes. Tente de novo mais tarde.");
            }
            catch (Exception e)
            {
                // conexao que cai no meio (WebException, IOException e o ObjectDisposedException
                // "System.Net.Connection" do .NET quando o servidor fecha a conexao): espera e continua
                // de onde parou, que o .part guarda o que ja veio
                if (Parar) return;
                if (e.Message.StartsWith("O arquivo ")) throw;
                Log.Escrever("conexao caiu em " + nome + " (tentativa " + tentativa + "): " + e.GetType().Name + ": " + e.Message);
                if (tentativa >= 12) throw new Exception("A conexão caiu várias vezes seguidas. Clique em Tentar de novo: o download continua de onde parou.");
                Thread.Sleep(Math.Min(30000, 2000 * tentativa));
            }
        }
        string raiz = Path.GetFullPath(Pasta).TrimEnd('\\') + "\\";
        long total = 0, feito = 0;
        using (ZipArchive z = ZipFile.OpenRead(parte))
        {
            foreach (ZipArchiveEntry e in z.Entries) total += e.Length;
            Interlocked.Increment(ref nInst); Interlocked.Add(ref instTotal, total);
            try
            {
                byte[] b = new byte[1 << 20];
                foreach (ZipArchiveEntry e in z.Entries)
                {
                    string alvo = Path.GetFullPath(Path.Combine(Pasta, e.FullName.Replace('/', '\\')));
                    if (!alvo.StartsWith(raiz, StringComparison.OrdinalIgnoreCase)) continue;      // nunca grava fora da pasta do jogo
                    if (e.FullName.EndsWith("/")) { Directory.CreateDirectory(alvo); continue; }
                    Directory.CreateDirectory(Path.GetDirectoryName(alvo));
                    // descompacta em pedaços: mostra o progresso e para na hora se a pessoa fechar o Overbox
                    using (Stream src = e.Open())
                    using (var dst = new FileStream(alvo, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20))
                    {
                        int n;
                        while ((n = src.Read(b, 0, b.Length)) > 0)
                        {
                            if (Parar) throw new OperationCanceledException();
                            dst.Write(b, 0, n); feito += n; Interlocked.Add(ref instFeito, n);
                        }
                    }
                    try { File.SetLastWriteTime(alvo, e.LastWriteTime.DateTime); } catch { }
                }
            }
            finally { Interlocked.Add(ref instFeito, -feito); Interlocked.Add(ref instTotal, -total); Interlocked.Decrement(ref nInst); }
        }
        lock (trava) { File.AppendAllText(arqFeitos, nome + "|" + sha + Environment.NewLine); feitos[nome] = sha; }
        File.Delete(parte);
    }

    void Baixar(string nome, long tam, string parte)
    {
        long tem = File.Exists(parte) ? new FileInfo(parte).Length : 0;
        if (tem > tam) { File.Delete(parte); Interlocked.Add(ref Baixado, -tem); tem = 0; }
        if (tem == tam) return;
        var req = (HttpWebRequest)WebRequest.Create(Origem.TrimEnd('/') + "/" + nome);
        req.UserAgent = "Overbox"; req.Timeout = 30000; req.ReadWriteTimeout = 60000;
        req.KeepAlive = false;          // conexao nova por pedaco: evita reaproveitar conexao que o servidor ja fechou
        if (tem > 0) req.AddRange(tem);
        using (var resp = (HttpWebResponse)req.GetResponse())
        {
            if (tem > 0 && resp.StatusCode != HttpStatusCode.PartialContent) { Interlocked.Add(ref Baixado, -tem); tem = 0; }
            using (Stream s = resp.GetResponseStream())
            using (var f = new FileStream(parte, tem > 0 ? FileMode.Append : FileMode.Create, FileAccess.Write, FileShare.Read, 1 << 20))
            {
                byte[] buf = new byte[1 << 18]; int n;
                while (!Parar && (n = s.Read(buf, 0, buf.Length)) > 0) { f.Write(buf, 0, n); Interlocked.Add(ref Baixado, n); }
            }
        }
    }
}

// ---------- janela ----------
partial class Janela : Form
{
    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int t);

    WebView2 web;
    Dictionary<string, object> catalogo;
    readonly List<Tarefa> fila = new List<Tarefa>();
    Tarefa atual;
    readonly bool dev;
    public static string TesteInstalar = "", TestePasta = "";
    // --teste-instalar <id> [pasta]: instala sozinho (testes)
    public static bool SemAtualizar, ForcarWebViewProprio;   // --webview-proprio: usa a copia propria do WebView2 (testes)   // --sem-atualizar: abre sem procurar versao nova

    public Janela(bool dev)
    {
        this.dev = dev;
        Text = Cfg.Previa ? "Overbox (prévia)" : "Overbox"; BackColor = Color.FromArgb(7, 8, 10);
        StartPosition = FormStartPosition.CenterScreen;
        Rectangle area = Screen.PrimaryScreen.WorkingArea;
        Size = new Size(Math.Min(1440, area.Width - 40), Math.Min(900, area.Height - 40));
        MinimumSize = new Size(1100, 700);
        try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }
        web = new WebView2 { Dock = DockStyle.Fill, DefaultBackgroundColor = Color.FromArgb(7, 8, 10) };
        Controls.Add(web);
        Activated += (s, e) => { try { web.Focus(); } catch { } };
        Load += async delegate { await Iniciar(); };
        FormClosing += delegate { foreach (var t in fila) t.Parar = true; if (atual != null) atual.Parar = true; };
    }

    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        try
        {
            int um = 1; DwmSetWindowAttribute(Handle, 20, ref um, 4);                        // barra de titulo escura
            int cor = 0x000A0807; DwmSetWindowAttribute(Handle, 35, ref cor, 4);             // e da cor do fundo (Windows 11)
            int txt = 0x00F4F1EE; DwmSetWindowAttribute(Handle, 36, ref txt, 4);
        }
        catch { }
    }

    // baixa a cópia própria do WebView2 mostrando o andamento na janela (a tela normal ainda não existe)
    async Task<string> BaixarWebViewProprio()
    {
        var aviso = new Label
        {
            Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleCenter, ForeColor = Color.FromArgb(220, 224, 228),
            BackColor = Color.FromArgb(7, 8, 10), Font = new Font("Segoe UI", 12f), Text = "Preparando o Overbox..."
        };
        Controls.Add(aviso); aviso.BringToFront();
        try
        {
            return await Task.Run(() => WebViewProprio.Garantir((p, txt) =>
            {
                try { BeginInvoke((MethodInvoker)delegate { aviso.Text = "Preparando o Overbox\n\n" + txt + "\n" + p + "%"; }); } catch { }
            }));
        }
        finally { Controls.Remove(aviso); aviso.Dispose(); }
    }

    Exception erroWv;   // o último erro ao abrir o WebView2 (vai na mensagem se nada abrir)
    // som liberado desde o começo: a abertura toca sozinha e os sons funcionam com o controle
    // (o navegador não conta botão de controle como clique, então sem isso o som só sairia depois do primeiro clique)
    static CoreWebView2EnvironmentOptions OpcoesWv(bool comSom) { return comSom ? new CoreWebView2EnvironmentOptions("--autoplay-policy=no-user-gesture-required") : null; }

    // uma tentativa de abrir o WebView2 (pastaWv null = o do Windows), se preciso num controle novo (o que falhou não serve mais)
    async Task<bool> TentarWebView(string pastaWv, bool comSom, bool controleNovo)
    {
        try
        {
            if (controleNovo)
            {
                Controls.Remove(web); try { web.Dispose(); } catch { }
                web = new WebView2 { Dock = DockStyle.Fill, DefaultBackgroundColor = Color.FromArgb(7, 8, 10) };
                Controls.Add(web);
            }
            var env = await CoreWebView2Environment.CreateAsync(pastaWv, Cfg.PastaWebView, OpcoesWv(comSom));
            await web.EnsureCoreWebView2Async(env);
            if (!comSom) Log.Escrever("WebView2 aberto sem o som liberado");
            return true;
        }
        catch (Exception e)
        {
            erroWv = e;
            Log.Escrever("ERRO ao iniciar o WebView2" + (pastaWv != null ? " (copia propria)" : "") + (comSom ? "" : " (sem som liberado)") + ": " + e.Message);
            return false;
        }
    }

    async Task Iniciar()
    {
        // 1) o WebView2 do Windows; 2) se faltar ou estiver quebrado, a cópia própria do Overbox (baixa uma vez)
        string pastaWv = null; bool iniciou = false;
        erroWv = null;
        try
        {
            string versaoWv = null;
            try { versaoWv = CoreWebView2Environment.GetAvailableBrowserVersionString(); }
            catch (Exception e0) { Log.Escrever("WebView2 do Windows nao encontrado: " + e0.Message); }
            if (string.IsNullOrEmpty(versaoWv) || ForcarWebViewProprio) pastaWv = WebViewProprio.Existente() ?? await BaixarWebViewProprio();
            else Log.Escrever("WebView2 instalado: " + versaoWv);
        }
        catch (Exception ex0) { erroWv = ex0; Log.Escrever("ERRO preparando o WebView2: " + ex0); }
        if (erroWv == null)
        {
            iniciou = await TentarWebView(pastaWv, true, false);
            // a versão anterior pode ter acabado de fechar com o navegador dela ainda aberto (com outras opções):
            // espera ele sair e tenta de novo; em último caso abre sem o som liberado (só a abertura fica muda)
            if (!iniciou) { await Task.Delay(2000); iniciou = await TentarWebView(pastaWv, true, true) || await TentarWebView(pastaWv, false, true); }
        }
        if (!iniciou && pastaWv == null)
        {
            // o do Windows existe mas não abre (instalação quebrada): tenta com a cópia própria num controle novo
            try
            {
                pastaWv = WebViewProprio.Existente() ?? await BaixarWebViewProprio();
                iniciou = await TentarWebView(pastaWv, true, true);
            }
            catch (Exception ex1) { erroWv = ex1; Log.Escrever("ERRO com a copia propria do WebView2: " + ex1); }
        }
        if (iniciou) Log.Escrever("WebView2 iniciado" + (pastaWv != null ? " (copia propria: " + pastaWv + ")" : ""));
        else
        {
            Exception ex = erroWv ?? new Exception("WebView2");
            if (MessageBox.Show("O Overbox precisa do componente WebView2 da Microsoft, que não foi encontrado neste PC.\n\nQuer abrir a página de download? Depois de instalar, abra o Overbox de novo.\n\n(" + ex.Message + ")", "Overbox", MessageBoxButtons.YesNo, MessageBoxIcon.Warning) == DialogResult.Yes)
                Process.Start("https://go.microsoft.com/fwlink/p/?LinkId=2124703");
            Close(); return;
        }
        PrepararTelaCheia();   // F11 = tela cheia sem bordas (TelaCheia.cs)
        var s = web.CoreWebView2.Settings;
        s.AreDefaultContextMenusEnabled = dev; s.AreDevToolsEnabled = dev; s.IsZoomControlEnabled = false; s.IsStatusBarEnabled = false;
        string uiInstalada = Path.Combine(Cfg.RAIZ, "ui");
        web.CoreWebView2.SetVirtualHostNameToFolderMapping("app.overbox", uiInstalada, CoreWebView2HostResourceAccessKind.Allow);
        web.CoreWebView2.WebMessageReceived += (o, e) => { try { Comando(Json.Ler(e.WebMessageAsJson)); } catch (Exception ex) { Log.Escrever("ERRO no comando: " + ex); Aviso("Algo deu errado: " + ex.Message); } };
        web.CoreWebView2.NewWindowRequested += (o, e) => { e.Handled = true; Abrir(e.Uri); };
        web.CoreWebView2.NavigationCompleted += (o, e) => Log.Escrever("tela carregada: " + (e.IsSuccess ? "ok" : "FALHOU (" + e.WebErrorStatus + ")"));
        web.CoreWebView2.ProcessFailed += (o, e) => Log.Escrever("ERRO: processo do WebView2 caiu (" + e.ProcessFailedKind + ")");
        Controles.Iniciar(Enviar, Handle);   // controle lido direto (o WebView2 não vê o DualSense por Bluetooth)

        // versao nova do programa ou das telas (no modo dev nao: la a tela e a local)
        if (!dev && !SemAtualizar && !Cfg.Previa && !Cfg.Marketing)
        {
            await Task.Run(() => Atualizador.Ler());
            string nova = Atualizador.AppNova();
            if (nova != null)
            {
                Log.Escrever("atualizacao: versao " + nova + " disponivel (esta e a " + Cfg.VERSAO + ")");
                web.CoreWebView2.Navigate("https://app.overbox/atualizando.html?v=" + Uri.EscapeDataString(nova));
                bool reabriu = await Task.Run(() => Atualizador.AtualizarApp((p, texto) => BeginInvoke((MethodInvoker)delegate
                {
                    try { web.CoreWebView2.ExecuteScriptAsync("typeof p=='function'&&p(" + p + "," + Json.De(texto) + ")"); } catch { }
                })));
                if (reabriu) { Close(); return; }
            }
            await Task.Run(() => Atualizador.AtualizarUi());
        }
        string ui = Cfg.Previa || Cfg.Marketing ? uiInstalada : Atualizador.PastaUi();   // (a prévia usa sempre as telas da pasta dela)
        if (ui != uiInstalada)
        {
            web.CoreWebView2.ClearVirtualHostNameToFolderMapping("app.overbox");
            web.CoreWebView2.SetVirtualHostNameToFolderMapping("app.overbox", ui, CoreWebView2HostResourceAccessKind.Allow);
            Log.Escrever("telas: usando as baixadas (" + ui + ")");
        }
        web.CoreWebView2.Navigate("https://app.overbox/index.html");
    }

    void Enviar(Dictionary<string, object> msg)
    {
        string j = Json.De(msg);
        if (InvokeRequired) { BeginInvoke((MethodInvoker)delegate { Enviar(msg); }); return; }
        if (web.CoreWebView2 != null) web.CoreWebView2.PostWebMessageAsJson(j);
    }

    void Aviso(string texto) { var m = new Dictionary<string, object>(); m["tipo"] = "aviso"; m["texto"] = texto; Enviar(m); }

    static void Abrir(string url) { try { Process.Start(new ProcessStartInfo(url) { UseShellExecute = true }); } catch { } }

    // ---------- catalogo ----------
    Dictionary<string, object> LerCatalogo()
    {
        string cache = Path.Combine(Cfg.DADOS, "catalogo.json");
        try
        {
            ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;
            using (WebClient wc = new WebClient())
            {
                wc.Encoding = Encoding.UTF8; wc.Headers["User-Agent"] = "Overbox"; wc.Proxy = WebRequest.GetSystemWebProxy();
                string t = wc.DownloadString(Cfg.CATALOGO + "?v=" + DateTime.UtcNow.Ticks);
                var d = Json.Ler(t);
                Directory.CreateDirectory(Cfg.DADOS); File.WriteAllText(cache, t, Encoding.UTF8);
                d["offline"] = false; return d;
            }
        }
        catch (Exception ex)
        {
            Log.Escrever("catalogo online falhou, usando o salvo: " + ex.Message);
            foreach (string arq in new[] { cache, Path.Combine(Cfg.RAIZ, "ui", "catalogo.json") })
                try { var d = Json.Ler(File.ReadAllText(arq, Encoding.UTF8)); d["offline"] = true; return d; } catch { }
        }
        var vazio = new Dictionary<string, object>(); vazio["jogos"] = new System.Collections.ArrayList(); vazio["offline"] = true; return vazio;
    }

    Dictionary<string, object> CatalogoSalvo()
    {
        foreach (string arq in new[] { Path.Combine(Cfg.DADOS, "catalogo.json"), Path.Combine(Cfg.RAIZ, "ui", "catalogo.json") })
            try { var d = Json.Ler(File.ReadAllText(arq, Encoding.UTF8)); d["offline"] = false; return d; } catch { }
        return null;
    }

    Dictionary<string, object> JogoCatalogo(string id)
    {
        foreach (Dictionary<string, object> j in (System.Collections.ArrayList)catalogo["jogos"]) if (Json.Txt(j, "id") == id) return j;
        return null;
    }

    void MandarEstado()
    {
        var m = new Dictionary<string, object>();
        m["tipo"] = "estado"; m["catalogo"] = catalogo; m["instalados"] = Estado.Jogos; m["pasta"] = Json.Txt(Estado.D, "pasta");
        long livre = 0; try { livre = new DriveInfo(Path.GetPathRoot(Path.GetFullPath(Json.Txt(Estado.D, "pasta")))).AvailableFreeSpace; } catch { }
        m["livre"] = livre; m["versao"] = Cfg.VERSAO;
        var f = new System.Collections.ArrayList(); foreach (var t in fila) f.Add(t.Info()); m["fila"] = f;
        lock (atualizandoPort) m["atualizandoPort"] = atualizandoPort.ToList();
        Enviar(m);
    }

    // jogo que o plano da pessoa nao libera: a tela mostra o upgrade
    public void ForaDoPlano() { var m = new Dictionary<string, object>(); m["tipo"] = "foraDoPlano"; Enviar(m); }

    // ---------- comandos da tela ----------
    void Comando(Dictionary<string, object> c)
    {
        string cmd = Json.Txt(c, "cmd"), id = Json.Txt(c, "id");
        // licenca: sem login nao baixa nem abre jogo
        if (cmd == "licenca") { Task.Run(() => Enviar(Licenca.Checar())); return; }
        if (cmd == "entrar") { string em = Json.Txt(c, "email"); Task.Run(() => Enviar(Licenca.Entrar(em))); return; }
        if (cmd == "sairConta") { Licenca.Sair(); Enviar(Licenca.Checar()); return; }
        if (!Licenca.Ok && (cmd == "instalar" || cmd == "continuar" || cmd == "jogar" || cmd == "retroJogar" || cmd == "atualizarPort"))
        { Task.Run(() => Enviar(Licenca.Checar())); return; }
        if ((cmd == "instalar" || cmd == "continuar" || cmd == "jogar" || cmd == "atualizarPort") && !Licenca.Permite("nativos", id))
        { ForaDoPlano(); return; }
        switch (cmd)
        {
            case "iniciar":
                Controles.Reenviar();   // a tela acabou de carregar: manda de novo quais controles estão ligados
                Task.Run(() => { var salvo = CatalogoSalvo(); if (salvo != null) { catalogo = salvo; MandarEstado(); } catalogo = LerCatalogo(); MandarEstado(); VerificarPorts(); if (TesteInstalar != "") BeginInvoke((MethodInvoker)delegate { if (TestePasta != "") { Estado.D["pasta"] = TestePasta; } Instalar(TesteInstalar); TesteInstalar = ""; }); });
                break;
            case "instalar": Instalar(id, Json.Txt(c, "base")); break;
            case "discos": MandarDiscos(id); break;
            case "pausar": foreach (var t in fila) if (t.Id == id) { t.Parar = true; if (t != atual) { t.Fase = "pausado"; Progresso(t); } } break;
            case "continuar": foreach (var t in fila) if (t.Id == id && t.Fase != "baixando") { t.Fase = "fila"; t.Parar = false; Progresso(t); } Proximo(); break;
            case "cancelar":
                // cancelar o que está rodando libera a fila na hora (dá pra baixar de novo, até em outra pasta)
                foreach (var t in fila.ToList()) if (t.Id == id) { t.Parar = true; t.Fase = "cancelado"; Progresso(t); fila.Remove(t); if (atual == t) atual = null; }
                Proximo();
                MandarEstado(); break;
            case "jogar": Jogar(id, Json.Txt(c, "parte")); break;
            case "pasta":
                { var j = Estado.Jogo(id); if (j != null) Abrir(Json.Txt(j, "pasta")); }
                break;
            case "desinstalar": Desinstalar(id); break;
            case "escolherPasta":
                using (var d = new FolderBrowserDialog { Description = "Escolha onde o Overbox vai instalar os jogos", SelectedPath = Json.Txt(Estado.D, "pasta") })
                    if (d.ShowDialog(this) == DialogResult.OK) { Estado.D["pasta"] = d.SelectedPath; Estado.Salvar(); MandarEstado(); }
                break;
            case "link": Abrir(Json.Txt(c, "url")); break;
            case "recarregar": Task.Run(() => { lock (ultimaTag) ultimaTag.Clear(); catalogo = LerCatalogo(); MandarEstado(); VerificarPorts(); }); break;
            case "voltarPort": VoltarPort(id); break;
            case "atualizarPort": PedirAtualizarPort(id); break;
            case "opcoes": MandarOpcoes(id); break;
            case "salvarOpcoes": SalvarOpcoes(id, Json.Obj(c, "valores")); break;
            case "retro": MandarRetro(); break;
            case "retroJogar": RetroJogar(id, Json.Obj(c, "conf")); break;
            case "retroSalvarOpcoes": RetroSalvarOpcoes(id, Json.Obj(c, "valores")); break;
            case "retroCancelar": RetroCancelar(id); break;
            case "retroApagar": RetroApagar(id); break;
            case "retroApagarTudo": RetroApagarTudo(); break;
            case "retroDisco": MandarRetroDisco(); break;
            case "pausa":   // menu do Overbox por cima do jogo retrô (Pausa.cs)
                if (Json.Txt(c, "acao") == "teclasMudaram") teclasPendentes = Json.Obj(c, "conf");   // (aplicadas ao continuar)
                else PausaAcao(Json.Txt(c, "acao"));
                break;
            case "steam": AdicionarSteam(id); break;
            case "telaCheia": AlternarTelaCheia(!telaCheia, true); break;   // (F11 faz o mesmo: TelaCheia.cs)
        }
    }

    // ---------- configuracoes do jogo (FPS, resolucao, modo de tela) ----------
    // O catalogo diz, por jogo, em "opcoes": [{id, nome, valores: [[valor, rotulo], ...], padrao, onde: [...]}].
    // Cada "onde" e um lugar onde o valor vai: {tipo, arquivo, chave, parte, aspas, numero}
    //   tipo ini  = linhas chave=valor (o resto do arquivo fica como esta); toml = igual, texto entre aspas se aspas=true
    //   tipo json = arquivo json (ex: %APPDATA%\tlg-launcher\settings.json); chave "a/b/c" = dentro de objetos (0.7.4);
    //               numero=true grava número mesmo sem a chave no arquivo (0.7.4); tipo env = variavel passada ao abrir o jogo
    //   opção com "app_min" (ex: "0.7.4") só aparece na janela pra quem tem o programa nessa versão ou mais nova
    //   arquivo relativo = dentro da pasta do jogo; parte 0/1 = so a largura/altura de um valor "1920x1080"
    static string ArquivoOpcao(string pastaJogo, string arq)
    {
        arq = Environment.ExpandEnvironmentVariables(arq.Replace('/', '\\'));
        return Path.IsPathRooted(arq) ? arq : Path.Combine(pastaJogo, arq);
    }

    static string ValorParte(string valor, Dictionary<string, object> onde)
    {
        if (!onde.ContainsKey("parte")) return valor;
        string[] p = valor.Split('x'); int i = (int)Json.Num(onde, "parte");
        return i < p.Length ? p[i] : valor;
    }

    // json: chave com "/" anda dentro dos objetos (ex: "Graphics/FrameRate/Mode" no TriAevum.json do Ocarina 3D).
    // Devolve o objeto onde fica a última parte (criar = cria os objetos que faltam; sem criar, null se faltar).
    static Dictionary<string, object> NoJson(Dictionary<string, object> d, string chave, bool criar, out string ultima)
    {
        string[] p = chave.Split('/'); ultima = p[p.Length - 1];
        for (int i = 0; i < p.Length - 1 && d != null; i++)
        {
            object v; d.TryGetValue(p[i], out v);
            var filho = v as Dictionary<string, object>;
            if (filho == null && criar) { filho = new Dictionary<string, object>(); d[p[i]] = filho; }
            d = filho;
        }
        return d;
    }

    static string LerChave(string arquivo, string tipo, string chave)
    {
        if (!File.Exists(arquivo)) return null;
        if (tipo == "json")
        {
            string ultima; var d = NoJson(Json.Ler(File.ReadAllText(arquivo, Encoding.UTF8)), chave, false, out ultima); object v;
            if (d == null || !d.TryGetValue(ultima, out v) || v == null) return null;
            return v is bool ? ((bool)v ? "true" : "false") : Convert.ToString(v, System.Globalization.CultureInfo.InvariantCulture);
        }
        foreach (string linha in File.ReadAllLines(arquivo))
        {
            string l = linha.Trim(); int ig = l.IndexOf('=');
            if (ig <= 0 || l.StartsWith("#") || l.StartsWith(";")) continue;
            if (l.Substring(0, ig).Trim() == chave) return l.Substring(ig + 1).Trim().Trim('"', '\'');
        }
        return null;
    }

    // numero = grava como número no json mesmo quando a chave ainda não existe (o Twilight Princess ignora "2" entre aspas)
    static void GravarChave(string arquivo, string tipo, string chave, string valor, bool aspas, bool numero = false)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(arquivo));
        if (tipo == "json")
        {
            // arquivo com defeito NÃO vira um arquivo novo só com a nossa chave (apagaria as outras configurações do jogo)
            string txt = File.Exists(arquivo) ? File.ReadAllText(arquivo, Encoding.UTF8) : "";
            var raiz = txt.Trim() == "" ? null : Json.Ler(txt);
            if (raiz == null) raiz = new Dictionary<string, object>();
            string ultima; var d = NoJson(raiz, chave, true, out ultima);
            object antes; d.TryGetValue(ultima, out antes);
            decimal n;   // decimal mantém o número como está na lista ("1.0" continua 1.0, "2" continua 2)
            if (valor == "true" || valor == "false") d[ultima] = valor == "true";
            else if ((numero || antes is int || antes is long || antes is decimal || antes is double) && decimal.TryParse(valor, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out n)) d[ultima] = n;
            else d[ultima] = valor;
            File.WriteAllText(arquivo, Json.De(raiz), new UTF8Encoding(false));
            return;
        }
        string texto = aspas ? "\"" + valor + "\"" : valor;
        var linhas = File.Exists(arquivo) ? File.ReadAllLines(arquivo).ToList() : new List<string>();
        // mantem o jeito do arquivo: "chave = valor" (toml, black.ini) ou "chave=valor"
        bool espaco = tipo == "toml" || linhas.Any(x => !x.TrimStart().StartsWith("#") && x.Contains(" = "));
        string nova = chave + (espaco ? " = " : "=") + texto;
        bool achou = false;
        for (int i = 0; i < linhas.Count; i++)
        {
            string l = linhas[i].Trim(); int ig = l.IndexOf('=');
            if (ig <= 0 || l.StartsWith("#") || l.StartsWith(";") || l.Substring(0, ig).Trim() != chave) continue;
            linhas[i] = nova; achou = true;
        }
        if (!achou) linhas.Add(nova);
        File.WriteAllText(arquivo, string.Join("\r\n", linhas) + "\r\n", new UTF8Encoding(false));
    }

    static IEnumerable<Dictionary<string, object>> Lista(Dictionary<string, object> d, string k)
    {
        object v; if (d == null || !d.TryGetValue(k, out v) || !(v is System.Collections.ArrayList)) yield break;
        foreach (object o in (System.Collections.ArrayList)v) if (o is Dictionary<string, object>) yield return (Dictionary<string, object>)o;
    }

    void MandarOpcoes(string id)
    {
        var ins = Estado.Jogo(id); var j = JogoCatalogo(id); if (ins == null || j == null) return;
        string pasta = Json.Txt(ins, "pasta");
        var env = Json.Obj(ins, "env") ?? new Dictionary<string, object>();
        var valores = new Dictionary<string, object>();
        foreach (var op in Lista(j, "opcoes"))
        {
            string atual = null;
            try
            {
                var partes = new List<string>();
                foreach (var onde in Lista(op, "onde"))
                {
                    string tipo = Json.Txt(onde, "tipo"), chave = Json.Txt(onde, "chave");
                    string v = tipo == "env" ? (env.ContainsKey(chave) ? Json.Txt(env, chave) : null) : LerChave(ArquivoOpcao(pasta, Json.Txt(onde, "arquivo")), tipo, chave);
                    if (v == null) { partes = null; break; }
                    if (onde.ContainsKey("parte")) partes.Add(v); else { atual = v; break; }
                }
                if (atual == null && partes != null && partes.Count > 0) atual = string.Join("x", partes);
            }
            catch (Exception e) { Log.Escrever("opcoes de " + id + ": " + e.Message); }
            valores[Json.Txt(op, "id")] = atual ?? Json.Txt(op, "padrao");
        }
        var m = new Dictionary<string, object>(); m["tipo"] = "opcoes"; m["id"] = id; m["valores"] = valores; Enviar(m);
    }

    void SalvarOpcoes(string id, Dictionary<string, object> valores)
    {
        var ins = Estado.Jogo(id); var j = JogoCatalogo(id); if (ins == null || j == null || valores == null) return;
        string pasta = Json.Txt(ins, "pasta");
        if (JogoRodando(pasta)) { Aviso("Feche o jogo antes de mudar as configurações."); return; }
        var env = Json.Obj(ins, "env") ?? new Dictionary<string, object>();
        try
        {
            foreach (var op in Lista(j, "opcoes"))
            {
                string v = Json.Txt(valores, Json.Txt(op, "id"));
                // so aceita um valor da lista do catalogo
                bool valido = false;
                foreach (object o in (System.Collections.ArrayList)op["valores"]) { var par = o as System.Collections.ArrayList; if (par != null && Convert.ToString(par[0]) == v) valido = true; }
                if (!valido) continue;
                foreach (var onde in Lista(op, "onde"))
                {
                    string tipo = Json.Txt(onde, "tipo"), chave = Json.Txt(onde, "chave"), vv = ValorParte(v, onde);
                    if (tipo == "env") env[chave] = vv;
                    else GravarChave(ArquivoOpcao(pasta, Json.Txt(onde, "arquivo")), tipo, chave, vv, Json.Txt(onde, "aspas") == "True", Json.Txt(onde, "numero") == "True");
                }
            }
            ins["env"] = env; Estado.Salvar();
            Log.Escrever("opcoes de " + id + " salvas: " + Json.De(valores));
            Aviso("Configurações salvas. Valem na próxima vez que o jogo abrir.");
        }
        catch (Exception e) { Log.Escrever("ERRO salvando opcoes de " + id + ": " + e); Aviso("Não consegui salvar as configurações: " + e.Message); }
    }

    static string NomePasta(string nome)
    {
        foreach (char ch in Path.GetInvalidFileNameChars()) nome = nome.Replace(ch.ToString(), "");
        return nome.Trim();
    }

    // HDs do PC (fixos) com o espaço livre, pra escolher onde instalar um jogo novo
    void MandarDiscos(string id)
    {
        var lista = new System.Collections.ArrayList();
        string padrao = "";
        try { padrao = Path.GetPathRoot(Path.GetFullPath(Json.Txt(Estado.D, "pasta"))); } catch { }
        foreach (var d in DriveInfo.GetDrives())
        {
            try
            {
                if (d.DriveType != DriveType.Fixed || !d.IsReady) continue;
                var x = new Dictionary<string, object>();
                x["raiz"] = d.RootDirectory.FullName; x["nome"] = d.VolumeLabel; x["livre"] = d.AvailableFreeSpace; x["total"] = d.TotalSize;
                // no HD padrão vale a pasta escolhida nas Configurações; nos outros, X:\Overbox\Jogos
                x["base"] = string.Equals(d.RootDirectory.FullName, padrao, StringComparison.OrdinalIgnoreCase) ? Json.Txt(Estado.D, "pasta") : Path.Combine(d.RootDirectory.FullName, "Overbox", "Jogos");
                x["padrao"] = string.Equals(d.RootDirectory.FullName, padrao, StringComparison.OrdinalIgnoreCase);
                lista.Add(x);
            }
            catch { }
        }
        var m = new Dictionary<string, object>(); m["tipo"] = "discos"; m["id"] = id; m["lista"] = lista; Enviar(m);
    }

    void Instalar(string id, string baseEscolhida = "")
    {
        var j = JogoCatalogo(id); if (j == null) return;
        if (fila.Any(t => t.Id == id && t.Fase != "erro")) return;
        fila.RemoveAll(t => t.Id == id);
        var ja = Estado.Jogo(id);
        string baseJogos = Json.Txt(Estado.D, "pasta");
        try { if (baseEscolhida != "" && Path.IsPathRooted(baseEscolhida)) { Directory.CreateDirectory(baseEscolhida); baseJogos = baseEscolhida; } }
        catch (Exception e) { Aviso("Não consegui usar essa pasta (" + e.Message + "). O jogo vai pra pasta padrão."); }
        { string bj = baseJogos; Task.Run(() => { try { Directory.CreateDirectory(bj); } catch { } PastaIcone.Aplicar(bj); }); }
        var tarefa = new Tarefa
        {
            Id = id, Nome = Json.Txt(j, "nome"), Origem = Json.Txt(j, "origem"), Abrir = Json.Txt(j, "abrir"),
            Pasta = ja != null ? Json.Txt(ja, "pasta") : Path.Combine(baseJogos, NomePasta(Json.Txt(j, "nome"))),
            PortPacote = Json.Obj(j, "port") != null ? Json.Txt(Json.Obj(j, "port"), "tag_pacote") : ""
        };
        fila.Add(tarefa); Progresso(tarefa); Proximo();
    }

    void Proximo()
    {
        if (atual != null) return;
        var t = fila.FirstOrDefault(x => x.Fase == "fila");
        if (t == null) return;
        atual = t;
        var th = new Thread(delegate()
        {
            try { t.Rodar(Progresso); }
            catch (Exception e) { t.Fase = "erro"; t.Erro = e.Message; Progresso(t); Log.Escrever("ERRO instalando " + t.Id + ": " + e); }
            BeginInvoke((MethodInvoker)delegate
            {
                if (atual == t) atual = null;
                if (t.Fase == "pronto") { fila.Remove(t); MandarEstado(); Task.Run(() => VerificarPorts()); }
                else if (t.Fase == "cancelado") { fila.Remove(t); MandarEstado(); }
                Proximo();
            });
        });
        th.IsBackground = true; th.Start();
    }

    void Progresso(Tarefa t) { var m = t.Info(); m["tipo"] = "progresso"; Enviar(m); }

    // ---------- atualizacao automatica do port (o programa que roda o jogo) ----------
    // O catalogo diz de onde vem o port de cada jogo (repositorio do autor no GitHub, nome do zip, pasta).
    // Ao abrir, o Overbox compara a versao instalada com a ultima publicada e troca so o port (uns 100 MB),
    // sem mexer nos arquivos do jogo nem nos saves. Antes de trocar, guarda o port antigo em _port_anterior
    // (da pra voltar pelo menu dos tres pontos).
    readonly HashSet<string> atualizandoPort = new HashSet<string>();
    readonly Dictionary<string, string> ultimaTag = new Dictionary<string, string>();

    static bool JogoRodando(string pasta)
    {
        string p = Path.GetFullPath(pasta).TrimEnd('\\') + "\\";
        foreach (Process pr in Process.GetProcesses())
        {
            try { if (pr.MainModule.FileName.StartsWith(p, StringComparison.OrdinalIgnoreCase)) return true; } catch { }
        }
        return false;
    }

    string UltimaVersao(string repo)
    {
        lock (ultimaTag) { if (ultimaTag.ContainsKey(repo)) return ultimaTag[repo]; }
        var req = (HttpWebRequest)WebRequest.Create("https://api.github.com/repos/" + repo + "/releases/latest");
        req.UserAgent = "Overbox"; req.Accept = "application/vnd.github+json"; req.Timeout = 15000;
        using (var resp = req.GetResponse())
        using (var sr = new StreamReader(resp.GetResponseStream(), Encoding.UTF8))
        {
            string tag = Json.Txt(Json.Ler(sr.ReadToEnd()), "tag_name");
            lock (ultimaTag) ultimaTag[repo] = tag;
            return tag;
        }
    }

    // nome do zip pode ter * quando muda a cada versao (ex: DownpourRecomp-*.zip): procura na lista do release
    static string UrlDoAsset(string repo, string tag, string asset)
    {
        if (!asset.Contains("*")) return "https://github.com/" + repo + "/releases/download/" + tag + "/" + asset;
        var req = (HttpWebRequest)WebRequest.Create("https://api.github.com/repos/" + repo + "/releases/tags/" + tag);
        req.UserAgent = "Overbox"; req.Accept = "application/vnd.github+json"; req.Timeout = 15000;
        string padrao = "^" + System.Text.RegularExpressions.Regex.Escape(asset).Replace("\\*", ".*") + "$";
        using (var resp = req.GetResponse())
        using (var sr = new StreamReader(resp.GetResponseStream(), Encoding.UTF8))
            foreach (Dictionary<string, object> a in (System.Collections.ArrayList)Json.Ler(sr.ReadToEnd())["assets"])
                if (System.Text.RegularExpressions.Regex.IsMatch(Json.Txt(a, "name"), padrao, System.Text.RegularExpressions.RegexOptions.IgnoreCase))
                    return Json.Txt(a, "browser_download_url");
        throw new Exception("o release " + tag + " nao tem o arquivo " + asset);
    }

    void VerificarPorts()
    {
        if (catalogo == null) return;
        foreach (Dictionary<string, object> j in (System.Collections.ArrayList)catalogo["jogos"])
        {
            string id = Json.Txt(j, "id");
            var port = Json.Obj(j, "port"); var ins = Estado.Jogo(id);
            if (port == null || ins == null || Json.Txt(port, "repo") == "") continue;
            if (fila.Any(t => t.Id == id && t.Fase != "erro")) continue;          // jogo baixando agora
            lock (atualizandoPort) { if (atualizandoPort.Contains(id)) continue; }
            string atual = Json.Txt(ins, "port_tag"); if (atual == "") atual = Json.Txt(port, "tag_pacote");
            string nova;
            try { nova = UltimaVersao(Json.Txt(port, "repo")); }
            catch (Exception e) { Log.Escrever("port " + id + ": nao consegui ver a versao nova (" + e.Message + ")"); continue; }
            string antes = Json.Txt(ins, "port_disponivel");
            ins["port_disponivel"] = nova;                                     // a tela mostra o botao "Atualizar programa"
            if (antes != nova) { Estado.Salvar(); if (nova != atual) Log.Escrever("port " + id + ": versao " + nova + " disponivel (instalada: " + atual + ")"); }
        }
        MandarEstado();
    }

    // o cliente clicou em "Atualizar programa"
    void PedirAtualizarPort(string id)
    {
        var j = JogoCatalogo(id); var ins = Estado.Jogo(id);
        var port = j != null ? Json.Obj(j, "port") : null;
        if (port == null || ins == null) return;
        string atual = Json.Txt(ins, "port_tag"); if (atual == "") atual = Json.Txt(port, "tag_pacote");
        string nova = Json.Txt(ins, "port_disponivel");
        if (nova == "" || nova == atual) { Aviso("O programa deste jogo já está na versão mais nova."); return; }
        if (JogoRodando(Json.Txt(ins, "pasta"))) { Aviso("Feche o jogo antes de atualizar o programa."); return; }
        lock (atualizandoPort) { if (atualizandoPort.Contains(id)) return; }
        Task.Run(() => AtualizarPort(id, Json.Txt(j, "nome"), port, ins, atual, nova));
    }

    void AtualizarPort(string id, string nome, Dictionary<string, object> port, Dictionary<string, object> ins, string atual, string nova)
    {
        lock (atualizandoPort) atualizandoPort.Add(id);
        MandarEstado();
        string pasta = Json.Txt(ins, "pasta");
        string zip = Path.Combine(pasta, "_port_novo.zip");
        try
        {
            Log.Escrever("port " + id + ": atualizando de " + atual + " para " + nova);
            Aviso("Atualizando o programa do " + nome + " para a versão " + nova + "...");
            string url = UrlDoAsset(Json.Txt(port, "repo"), nova, Json.Txt(port, "asset"));
            using (WebClient wc = new WebClient()) { wc.Headers["User-Agent"] = "Overbox"; wc.DownloadFile(url, zip); }

            string raizZip = Json.Txt(port, "zip_raiz");                 // pasta de cima dentro do zip (ex: gow3-windows/)
            string destino = Path.GetFullPath(Path.Combine(pasta, Json.Txt(port, "pasta").Replace('/', '\\'))).TrimEnd('\\') + "\\";
            string guarda = Path.Combine(pasta, "_port_anterior");
            var preservar = new List<string>();
            object pv; if (port.TryGetValue("preservar", out pv) && pv is System.Collections.ArrayList) foreach (object o in (System.Collections.ArrayList)pv) preservar.Add(Convert.ToString(o));

            if (Directory.Exists(guarda)) Directory.Delete(guarda, true);
            int extraidos = 0;
            using (ZipArchive z = ZipFile.OpenRead(zip))
                foreach (ZipArchiveEntry e in z.Entries)
                {
                    string rel = e.FullName.Replace('\\', '/');      // alguns zips feitos no Windows vem com barra invertida
                    if (raizZip != "") { if (!rel.StartsWith(raizZip, StringComparison.OrdinalIgnoreCase)) continue; rel = rel.Substring(raizZip.Length); }
                    if (rel == "" || preservar.Any(p => rel.StartsWith(p, StringComparison.OrdinalIgnoreCase))) continue;
                    string alvo = Path.GetFullPath(Path.Combine(destino, rel.Replace('/', '\\')));
                    if (!alvo.StartsWith(destino, StringComparison.OrdinalIgnoreCase)) continue;
                    if (rel.EndsWith("/")) { Directory.CreateDirectory(alvo); continue; }
                    if (File.Exists(alvo))
                    {
                        string bk = Path.Combine(guarda, rel.Replace('/', '\\'));
                        Directory.CreateDirectory(Path.GetDirectoryName(bk));
                        File.Copy(alvo, bk, true);
                    }
                    Directory.CreateDirectory(Path.GetDirectoryName(alvo));
                    e.ExtractToFile(alvo, true);
                    extraidos++;
                }
            if (extraidos == 0) throw new Exception("o zip da versao nova nao tem os arquivos esperados (pasta " + raizZip + ")");
            Directory.CreateDirectory(guarda);
            File.WriteAllText(Path.Combine(guarda, "versao.txt"), atual);
            ins["port_tag"] = nova; Estado.Salvar();
            Log.Escrever("port " + id + ": atualizado para " + nova);
            Aviso("Programa do " + nome + " atualizado para a versão " + nova + ".");
        }
        catch (Exception e)
        {
            Log.Escrever("ERRO atualizando o port de " + id + ": " + e);
            Aviso("Não consegui atualizar o programa do " + nome + " agora. O jogo continua na versão anterior.");
        }
        finally
        {
            try { File.Delete(zip); } catch { }
            lock (atualizandoPort) atualizandoPort.Remove(id);
            MandarEstado();
        }
    }

    void VoltarPort(string id)
    {
        var ins = Estado.Jogo(id); if (ins == null) return;
        string pasta = Json.Txt(ins, "pasta"), guarda = Path.Combine(pasta, "_port_anterior");
        var j = JogoCatalogo(id); var port = j != null ? Json.Obj(j, "port") : null;
        if (port == null || !Directory.Exists(guarda)) { Aviso("Não há versão anterior guardada deste programa."); return; }
        if (JogoRodando(pasta)) { Aviso("Feche o jogo antes de voltar a versão."); return; }
        Task.Run(() =>
        {
            try
            {
                string destino = Path.Combine(pasta, Json.Txt(port, "pasta").Replace('/', '\\'));
                string antes = File.Exists(Path.Combine(guarda, "versao.txt")) ? File.ReadAllText(Path.Combine(guarda, "versao.txt")).Trim() : "";
                foreach (string f in Directory.GetFiles(guarda, "*", SearchOption.AllDirectories))
                {
                    string rel = f.Substring(guarda.Length).TrimStart('\\');
                    if (rel == "versao.txt") continue;
                    string alvo = Path.Combine(destino, rel);
                    Directory.CreateDirectory(Path.GetDirectoryName(alvo));
                    File.Copy(f, alvo, true);
                }
                ins["port_tag"] = antes;
                Estado.Salvar(); Directory.Delete(guarda, true);
                Log.Escrever("port " + id + ": voltou para " + antes);
                Aviso("Pronto, o programa voltou para a versão " + antes + ".");
            }
            catch (Exception e) { Log.Escrever("ERRO voltando o port de " + id + ": " + e); Aviso("Não consegui voltar a versão: " + e.Message); }
            MandarEstado();
        });
    }

    // parte: jogo de uma colecao (ex: u1/u2/u3 da trilogia Uncharted), passado como argumento pro atalho
    void Jogar(string id, string parte)
    {
        var j = Estado.Jogo(id); if (j == null) return;
        lock (atualizandoPort) { if (atualizandoPort.Contains(id)) { Aviso("Espere um instante: o programa do jogo está sendo atualizado."); return; } }
        string exe = Path.Combine(Json.Txt(j, "pasta"), Json.Txt(j, "abrir").Replace('/', '\\'));
        if (!File.Exists(exe)) { Aviso("Não encontrei o jogo na pasta de instalação. Instale de novo."); return; }
        if (parte != "" && !System.Text.RegularExpressions.Regex.IsMatch(parte, "^[A-Za-z0-9_-]{1,20}$")) parte = "";
        PrepararPastas(id, Json.Txt(j, "pasta"));
        // jogo que só aceita controle de Xbox: o DualSense vira um controle de Xbox enquanto ele roda (ControleXbox.cs)
        var cj = catalogo != null ? JogoCatalogo(id) : null;
        if (ControleXbox.Precisa(cj))
        {
            if (!ControleXbox.DriverInstalado() && !ControleXbox.NaoPerguntar && Controles.DualSenseLigado() && !ControleXbox.OutroProgramaCuida())
            {
                var r = MessageBox.Show(this, "Este jogo só reconhece controle de Xbox. Pra jogar com o DualSense, o Overbox precisa instalar um componente gratuito do Windows (ViGEmBus). É uma vez só e o Windows vai pedir permissão.\n\nInstalar agora?",
                    "Overbox", MessageBoxButtons.YesNo, MessageBoxIcon.Information);
                if (r == DialogResult.Yes)
                {
                    string jogoId = id, jogoParte = parte;
                    Aviso("Instalando o componente do controle. Aceite a janela do Windows e o jogo abre em seguida.");
                    Task.Run(() =>
                    {
                        string erro = ControleXbox.InstalarDriver();
                        Log.Escrever("driver ViGEmBus: " + (erro == "" ? "instalado" : erro));
                        if (erro != "") ControleXbox.NaoPerguntar = true;
                        BeginInvoke((MethodInvoker)delegate { if (erro != "") Aviso("O componente do controle não foi instalado (" + erro + "). O jogo abre mesmo assim."); Jogar(jogoId, jogoParte); });
                    });
                    return;
                }
                ControleXbox.NaoPerguntar = true;
            }
            ControleXbox.Ligar(id, ControleXbox.LayoutNintendo(cj));
        }
        // configuracoes que o port le de variavel de ambiente (ex: FPS do Bloodborne e do Uncharted) vao junto
        var psi = new ProcessStartInfo(exe) { WorkingDirectory = Path.GetDirectoryName(exe), UseShellExecute = false, Arguments = parte };
        var env = Json.Obj(j, "env");
        if (env != null) foreach (var kv in env) psi.EnvironmentVariables[kv.Key] = Json.Txt(env, kv.Key);
        try { AcompanharJogo(Process.Start(psi), id); }   // (Jogo.cs: "carregando" na tela e o Overbox sai da frente quando o jogo aparece)
        catch (Exception e) { ControleXbox.Desligar(id); Aviso("Não consegui abrir o jogo: " + e.Message); MandarJogo(id, "erro"); }
    }

    // pastas que o jogo precisa achar já criadas. O Zelda TotK só guarda a conta e os saves na pasta "profile" ao lado do
    // totk.exe se ela existir; sem ela, usa a pasta do PC onde foi montado (C:\Users\PC\Downloads\Zelda TotK\profile) e
    // fecha na abertura com "account: cannot create C:/Users/PC (error 5)" em todo PC com outro usuário (30/10/2026)
    internal static void PrepararPastas(string id, string pasta)
    {
        if (id != "totk" || pasta == "") return;
        try { Directory.CreateDirectory(Path.Combine(pasta, "profile")); }
        catch (Exception e) { Log.Escrever("profile do " + id + ": " + e.Message); }
    }

    // põe o jogo instalado na biblioteca da Steam (abre pelo Overbox: Overbox.exe --jogar id)
    void AdicionarSteam(string id)
    {
        var j = Estado.Jogo(id); if (j == null) { Aviso("Instale o jogo antes de pôr na Steam."); return; }
        Dictionary<string, object> c = null;
        if (catalogo != null) foreach (Dictionary<string, object> x in (System.Collections.ArrayList)catalogo["jogos"]) if (Json.Txt(x, "id") == id) c = x;
        string nome = c != null ? Json.Txt(c, "nome") : id;
        string exe = Path.Combine(Json.Txt(j, "pasta"), Json.Txt(j, "abrir").Replace('/', '\\'));
        string capa = c != null ? Json.Txt(c, "capa") : "", fundo = c != null ? Json.Txt(c, "destaque") : "";
        Task.Run(() =>
        {
            string r;
            try { r = SteamAtalho.Adicionar(id, nome, Json.Txt(j, "pasta"), exe, capa, fundo == "" ? null : fundo, true); }
            catch (Exception e) { Log.Escrever("ERRO steam: " + e); r = "erro:Não consegui pôr na Steam: " + e.Message; }
            var m = new Dictionary<string, object>(); m["tipo"] = "steam"; m["id"] = id; m["ok"] = r.StartsWith("ok:"); m["texto"] = r.Substring(r.IndexOf(':') + 1); Enviar(m);
        });
    }

    void Desinstalar(string id)
    {
        var j = Estado.Jogo(id); if (j == null) return;
        string pasta = Json.Txt(j, "pasta");
        Task.Run(() =>
        {
            try
            {
                if (Directory.Exists(pasta)) Directory.Delete(pasta, true);
                Estado.Jogos.Remove(id); Estado.Salvar(); MandarEstado();
            }
            catch (Exception e) { Aviso("Não consegui apagar tudo. Feche o jogo e tente de novo. (" + e.Message + ")"); MandarEstado(); }
        });
    }
}

static class Programa
{
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int c);

    static void Falha(string onde, Exception e)
    {
        Log.Escrever("ERRO (" + onde + "): " + e);
        MessageBox.Show("O Overbox encontrou um erro e precisa fechar.\n\n" + e.Message + "\n\nSe continuar, mande para o suporte o arquivo:\n" + Log.ARQ, "Overbox", MessageBoxButtons.OK, MessageBoxIcon.Error);
    }

    // aberto pela Steam: confere a licença e abre o jogo. Se não der, segue abrindo o Overbox normal.
    static bool JogarDireto(string id, string parte)
    {
        try
        {
            Directory.CreateDirectory(Cfg.DADOS);
            Estado.Carregar();
            var j = Estado.Jogo(id);
            if (j == null) { Log.Escrever("--jogar " + id + ": jogo nao instalado"); return false; }
            Licenca.Checar();
            if (!Licenca.Ok || !Licenca.Permite("nativos", id)) { Log.Escrever("--jogar " + id + ": sem licenca, abrindo o Overbox"); return false; }
            string exe = Path.Combine(Json.Txt(j, "pasta"), Json.Txt(j, "abrir").Replace('/', '\\'));
            if (!File.Exists(exe)) return false;
            if (parte != "" && !System.Text.RegularExpressions.Regex.IsMatch(parte, "^[A-Za-z0-9_-]{1,20}$")) parte = "";
            Janela.PrepararPastas(id, Json.Txt(j, "pasta"));
            var cj = ControleXbox.JogoSalvo(id);
            bool xbox = ControleXbox.Precisa(cj);
            if (xbox) ControleXbox.Ligar(id, ControleXbox.LayoutNintendo(cj));
            var psi = new ProcessStartInfo(exe) { WorkingDirectory = Path.GetDirectoryName(exe), UseShellExecute = false, Arguments = parte };
            var env = Json.Obj(j, "env");
            if (env != null) foreach (var kv in env) psi.EnvironmentVariables[kv.Key] = Json.Txt(env, kv.Key);
            // espera o jogo fechar: assim a Steam mostra "jogando" e conta as horas
            try { using (var p = Process.Start(psi)) { Log.Escrever("--jogar " + id + ": aberto pela Steam"); p.WaitForExit(); } }
            finally { if (xbox) ControleXbox.Desligar(id); }
            return true;
        }
        catch (Exception e) { Log.Escrever("ERRO --jogar " + id + ": " + e.Message); return false; }
    }

    // a prévia tem o navegador separado; na primeira vez leva as preferências da tela do Overbox normal (o tutorial já visto)
    static void CopiarPerfilPrevia()
    {
        string de = Path.Combine(Cfg.DADOS, "webview", "EBWebView", "Default", "Local Storage");
        string para = Path.Combine(Cfg.PastaWebView, "EBWebView", "Default", "Local Storage");
        if (!Directory.Exists(de) || Directory.Exists(para)) return;
        Thread.Sleep(1500);   // o navegador do Overbox normal pode estar terminando de fechar
        int ok = 0, falhou = 0;
        try
        {
            foreach (string f in Directory.GetFiles(de, "*", SearchOption.AllDirectories))
            {
                try
                {
                    string alvo = Path.Combine(para, f.Substring(de.Length).TrimStart('\\'));
                    Directory.CreateDirectory(Path.GetDirectoryName(alvo));
                    File.Copy(f, alvo, true); ok++;
                }
                catch { falhou++; }   // (o LOCK em uso, por exemplo: o navegador cria de novo)
            }
        }
        catch (Exception e) { Log.Escrever("nao copiei as preferencias da tela: " + e.Message); }
        Log.Escrever("preferencias da tela do Overbox normal copiadas pra previa: " + ok + " arquivos" + (falhou > 0 ? " (" + falhou + " em uso, pulados)" : ""));
    }

    [STAThread]   // (o WebView2 só abre com a janela em thread STA: sem isso dá RPC_E_CHANGED_MODE)
    static void Main(string[] args)
    {
        Cfg.Previa = args.Contains("--previa");
        Application.ThreadException += (o, e) => Falha("tela", e.Exception);
        AppDomain.CurrentDomain.UnhandledException += (o, e) => Falha("geral", e.ExceptionObject as Exception ?? new Exception(Convert.ToString(e.ExceptionObject)));
        Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
        Log.Escrever("---- Overbox " + Cfg.VERSAO + " abrindo | Windows " + Environment.OSVersion.Version + (Environment.Is64BitOperatingSystem ? " 64 bits" : " 32 bits") + " | pasta " + Cfg.RAIZ);

        // arquivos que o antivirus costuma apagar
        foreach (string f in new[] { "WebView2Loader.dll", "Microsoft.Web.WebView2.Core.dll", "Microsoft.Web.WebView2.WinForms.dll", Path.Combine("ui", "index.html") })
            if (!File.Exists(Path.Combine(Cfg.RAIZ, f)))
            {
                Log.Escrever("ERRO: arquivo faltando: " + f);
                MessageBox.Show("Está faltando um arquivo do Overbox (" + f + "). Normalmente é o antivírus que apaga.\n\nInstale de novo pelo Overbox-Setup e, se o antivírus reclamar, libere o Overbox nele.", "Overbox", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }

        // aberto pela versao anterior depois de se atualizar: espera ela fechar (ela ainda segura a janela unica)
        int ia = Array.IndexOf(args, "--atualizado");
        if (ia >= 0 && ia + 1 < args.Length)
        {
            try { int pid; if (int.TryParse(args[ia + 1], out pid)) Process.GetProcessById(pid).WaitForExit(15000); } catch { }
            Log.Escrever("aberto depois de atualizar");
        }
        Atualizador.Limpar();
        Janela.SemAtualizar = args.Contains("--sem-atualizar");
        Janela.ForcarWebViewProprio = args.Contains("--webview-proprio");

        int iv = Array.IndexOf(args, "--teste-vdf");
        if (iv >= 0 && iv + 1 < args.Length) { File.WriteAllText(args[iv + 1] + ".teste.txt", SteamAtalho.TesteIdaVolta(args[iv + 1]) ? "IGUAL" : "DIFERENTE"); return; }
        int ij = Array.IndexOf(args, "--jogar");
        if (ij >= 0 && ij + 1 < args.Length && JogarDireto(args[ij + 1], ij + 2 < args.Length ? args[ij + 2] : "")) return;

        bool novo;
        using (var m = new Mutex(true, Cfg.Marketing ? "OverboxMarketing.UmaJanelaSo" : "Overbox.UmaJanelaSo", out novo))
        {
            if (!novo)
            {
                // ja tem um Overbox: traz a janela dele pra frente; se ele travou sem janela, fecha e abre de novo
                var outros = Process.GetProcessesByName("Overbox").Where(p => p.Id != Process.GetCurrentProcess().Id).ToList();
                if (Cfg.Previa)
                {
                    // prévia: fecha o Overbox que estiver aberto (os dois usam os mesmos jogos e a mesma conta) e assume a janela
                    Log.Escrever("fechando o Overbox que estava aberto pra abrir a previa");
                    foreach (var p in outros) try { p.CloseMainWindow(); } catch { }
                    try { novo = m.WaitOne(15000); } catch (AbandonedMutexException) { novo = true; }
                    if (!novo) { MessageBox.Show("Feche o Overbox antes de abrir a prévia.", "Overbox (prévia)"); return; }
                }
                else
                {
                    var comJanela = outros.FirstOrDefault(p => p.MainWindowHandle != IntPtr.Zero);
                    if (comJanela != null) { ShowWindow(comJanela.MainWindowHandle, 9); SetForegroundWindow(comJanela.MainWindowHandle); Log.Escrever("ja estava aberto: trouxe a janela pra frente"); return; }
                    Log.Escrever("havia um Overbox travado sem janela: encerrando e abrindo de novo");
                    foreach (var p in outros) try { p.Kill(); p.WaitForExit(5000); } catch { }
                    try { novo = m.WaitOne(5000); } catch (AbandonedMutexException) { novo = true; }
                    if (!novo) { Log.Escrever("ERRO: nao consegui assumir a janela"); return; }
                }
            }
            if (Cfg.Previa) CopiarPerfilPrevia();
            Directory.CreateDirectory(Cfg.DADOS);
            Estado.Carregar(); Estado.Salvar();
            { string pj = Json.Txt(Estado.D, "pasta"); System.Threading.Tasks.Task.Run(() => PastaIcone.Aplicar(pj)); }   // ícone OB na pasta Overbox (PastaIcone.cs)
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            int ti = Array.IndexOf(args, "--teste-instalar");
            if (ti >= 0 && ti + 1 < args.Length) { Janela.TesteInstalar = args[ti + 1]; if (ti + 2 < args.Length) Janela.TestePasta = args[ti + 2]; }
            Application.Run(new Janela(args.Contains("--dev")));
            Log.Escrever("fechado");
        }
    }
}
