// Retro: jogos de console antigo. O catalogo (retro.json, montado por retro\montar_catalogo.py) lista os consoles,
// o motor de cada um (RetroArch + nucleo) e os jogos. Nada e instalado antes: ao clicar em Jogar o Overbox baixa,
// so na primeira vez, o motor (RetroArch, ~100 MB) e o nucleo grande se o console precisar (ex: MAME), depois a ROM
// do jogo (alguns MB) e abre direto no jogo, em tela cheia. Saves ficam em %LOCALAPPDATA%\Overbox\retro.
// Pastas no PC: <pasta dos jogos>\Retro\_motores\<motor> e <pasta dos jogos>\Retro\<pasta do console>\<rom>
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

partial class Janela
{
    string retroTexto;                                     // retro.json como veio (vai direto pra tela)
    Dictionary<string, object> retro;
    readonly HashSet<string> retroOcupado = new HashSet<string>();
    static readonly HashSet<string> retroCancelar = new HashSet<string>();
    readonly object retroTrava = new object();

    static string RetroUrl()
    {
        string e = Environment.GetEnvironmentVariable("OVERBOX_RETRO");   // so pra testar com um catalogo local
        return string.IsNullOrEmpty(e) ? Cfg.RETRO : e;
    }

    static string PastaRetro() { return Path.Combine(Json.Txt(Estado.D, "pasta"), "Retro"); }
    static string DadosRetro() { return Path.Combine(Cfg.DADOS, "retro"); }

    static Dictionary<string, object> EstadoRetro()
    {
        var r = Json.Obj(Estado.D, "retro");
        if (r == null) { r = new Dictionary<string, object>(); Estado.D["retro"] = r; }
        if (Json.Obj(r, "motores") == null) r["motores"] = new Dictionary<string, object>();
        if (Json.Obj(r, "jogados") == null) r["jogados"] = new Dictionary<string, object>();
        if (Json.Obj(r, "opcoes") == null) r["opcoes"] = new Dictionary<string, object>();
        return r;
    }

    void LerRetro()
    {
        string cache = Path.Combine(Cfg.DADOS, "retro.json"), url = RetroUrl(), t = null;
        try
        {
            if (File.Exists(url)) t = File.ReadAllText(url, Encoding.UTF8);
            else
            {
                ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;
                using (var wc = new WebClient())
                {
                    wc.Encoding = Encoding.UTF8; wc.Headers["User-Agent"] = "Overbox"; wc.Proxy = WebRequest.GetSystemWebProxy();
                    t = wc.DownloadString(url + (url.Contains("?") ? "&" : "?") + "v=" + DateTime.UtcNow.Ticks);
                }
            }
            Directory.CreateDirectory(Cfg.DADOS); File.WriteAllText(cache, t, Encoding.UTF8);
        }
        catch (Exception e)
        {
            Log.Escrever("retro: catalogo online falhou, usando o salvo (" + e.Message + ")");
            try { t = File.ReadAllText(cache, Encoding.UTF8); } catch { t = null; }
        }
        if (t == null) return;
        retroTexto = t; retro = Json.Ler(t);
    }

    // jogos que ja estao no PC: "pasta/arquivo" de cada rom baixada
    static List<string> RetroBaixados()
    {
        var l = new List<string>();
        try
        {
            string raiz = PastaRetro();
            if (!Directory.Exists(raiz)) return l;
            foreach (string d in Directory.GetDirectories(raiz))
            {
                string p = Path.GetFileName(d);
                if (p.StartsWith("_")) continue;
                foreach (string f in Directory.GetFiles(d)) if (!f.EndsWith(".part")) l.Add(p + "/" + Path.GetFileName(f));
            }
        }
        catch { }
        return l;
    }


    Dictionary<string, object> JogoRetro(string id, out Dictionary<string, object> con)
    {
        con = null;
        if (retro == null) return null;
        foreach (Dictionary<string, object> c in (System.Collections.ArrayList)retro["consoles"])
            foreach (Dictionary<string, object> g in (System.Collections.ArrayList)c["jogos"])
                if (Json.Txt(g, "id") == id) { con = c; return g; }
        return null;
    }

    void RetroCancelar(string id) { lock (retroCancelar) retroCancelar.Add(id); }

    // apaga a rom (e o que vai junto: .bin do .cue, disco do arcade) do PC; o save fica
    void RetroApagar(string id)
    {
        Dictionary<string, object> con; var g = JogoRetro(id, out con); if (g == null) return;
        try
        {
            string dir = Path.Combine(PastaRetro(), Json.Txt(g, "p"));
            var arqs = new List<string> { Json.Txt(g, "a") };
            var x = g.ContainsKey("x") ? g["x"] as System.Collections.ArrayList : null;   // (outro tipo no catalogo: ignora, nao quebra)
            if (x != null) foreach (object o in x) arqs.Add(Convert.ToString(o));
            foreach (string a in arqs)
            {
                string f = Path.GetFullPath(Path.Combine(dir, a.Replace('/', '\\')));
                if (!f.StartsWith(Path.GetFullPath(dir), StringComparison.OrdinalIgnoreCase)) continue;
                if (File.Exists(f)) File.Delete(f);
                string sub = Path.GetDirectoryName(f);
                if (sub != dir && Directory.Exists(sub) && Directory.GetFileSystemEntries(sub).Length == 0) Directory.Delete(sub);
            }
            Log.Escrever("retro: apagado " + Json.Txt(g, "n"));
        }
        catch (Exception e) { Aviso("Não consegui apagar o jogo. Feche o jogo e tente de novo. (" + e.Message + ")"); }
        MandarRetroDisco();
    }

    // apaga todos os jogos retro e o emulador (os saves ficam em %LOCALAPPDATA%\Overbox\retro)
    void RetroApagarTudo()
    {
        Task.Run(() =>
        {
            try
            {
                if (Process.GetProcessesByName("retroarch").Length > 0) { Aviso("Feche o jogo antes de apagar."); return; }
                if (Directory.Exists(PastaRetro())) Directory.Delete(PastaRetro(), true);
                Json.Obj(EstadoRetro(), "motores").Clear(); Estado.Salvar();
                Log.Escrever("retro: tudo apagado");
                Aviso("Pronto: jogos retrô e emulador apagados. Seus saves continuam guardados.");
            }
            catch (Exception e) { Aviso("Não consegui apagar tudo: " + e.Message); }
            MandarRetroDisco();
        });
    }

    static long Tamanho(string p)
    {
        try { return Directory.Exists(p) ? new DirectoryInfo(p).EnumerateFiles("*", SearchOption.AllDirectories).Sum(f => f.Length) : 0; } catch { return 0; }
    }

    // o que esta no PC (jogos com tamanho de cada um) e quanto ocupa o emulador
    void MandarRetroDisco()
    {
        Task.Run(() =>
        {
            var m = new Dictionary<string, object>();
            m["tipo"] = "retroDisco"; m["baixados"] = RetroBaixados();
            m["motor"] = Tamanho(Path.Combine(PastaRetro(), "_motores"));
            m["total"] = Tamanho(PastaRetro());
            m["pasta"] = PastaRetro();
            Enviar(m);
        });
    }

    void MandarRetro()
    {
        Task.Run(() =>
        {
            if (retro == null) LerRetro();
            var m = new Dictionary<string, object>();
            m["tipo"] = "retro"; m["dados"] = retroTexto ?? ""; m["baixados"] = RetroBaixados();
            m["jogados"] = Json.Obj(EstadoRetro(), "jogados");
            m["opcoes"] = Json.Obj(EstadoRetro(), "opcoes");
            Enviar(m);
        });
    }

    void RetroAviso(string id, string fase, long baixado, long total, string erro, bool comMotor = false)
    {
        var m = new Dictionary<string, object>();
        m["tipo"] = "retroProg"; m["id"] = id; m["fase"] = fase; m["baixado"] = baixado; m["total"] = total; m["erro"] = erro ?? ""; m["motor"] = comMotor;
        Enviar(m);
    }

    void RetroJogar(string id, Dictionary<string, object> conf = null)
    {
        if (retro == null) return;
        Dictionary<string, object> con = null, jogo = null;
        foreach (Dictionary<string, object> c in (System.Collections.ArrayList)retro["consoles"])
        {
            foreach (Dictionary<string, object> g in (System.Collections.ArrayList)c["jogos"])
                if (Json.Txt(g, "id") == id) { con = c; jogo = g; break; }
            if (jogo != null) break;
        }
        if (jogo == null) return;
        if (!Licenca.Permite("retro", Json.Txt(con, "id"))) { ForaDoPlano(); return; }
        // já tem um jogo retrô aberto (ou o menu de pausa por cima dele): não abre outro por cima. Um Enter no painel de
        // pausa chegava na lista da aba Retrô por trás e abria um segundo RetroArch, que ficava sem pausa e recebendo o controle
        var aberto = retroAgora;
        if (aberto != null && aberto.Proc != null) { try { if (!aberto.Proc.HasExited) { Log.Escrever("retro: " + id + " não abriu (já tem um jogo retrô aberto)"); return; } } catch { } }
        lock (retroTrava) { if (retroOcupado.Contains(id)) return; retroOcupado.Add(id); }
        Task.Run(() =>
        {
            long baixado = 0, total = 0;
            Timer relogio = null;
            try
            {
                string motor = Json.Txt(con, "motor"), core = Json.Txt(con, "core"), pasta = Json.Txt(jogo, "p"), arq = Json.Txt(jogo, "a");
                var motores = Json.Obj(retro, "motores") ?? new Dictionary<string, object>();
                var est = Json.Obj(EstadoRetro(), "motores");
                // o que falta: motor (e o nucleo grande do console) e os arquivos do jogo
                var pacotes = new List<string>();
                if (motor == "retroarch") { pacotes.Add("retroarch"); if (motores.ContainsKey("nucleo_" + core)) pacotes.Add("nucleo_" + core); }
                else pacotes.Add(motor);
                foreach (string pk in pacotes) if (!motores.ContainsKey(pk)) throw new Exception("Este console ainda não está disponível.");
                // o estado diz "instalado", mas os arquivos podem ter sumido (limpeza de disco, antivírus, pasta apagada):
                // nesse caso baixa o pacote de novo em vez de travar em "emulador incompleto"
                if (motor == "retroarch")
                {
                    string pm = Path.Combine(PastaRetro(), "_motores", "retroarch");
                    bool semExe = !File.Exists(Path.Combine(pm, "retroarch.exe"));
                    bool semCore = !File.Exists(Path.Combine(pm, "cores", core + "_libretro.dll"));
                    if (semExe) est.Remove("retroarch");
                    if (semCore) est.Remove(pacotes.Contains("nucleo_" + core) ? "nucleo_" + core : "retroarch");
                    if (semExe || semCore) Log.Escrever("retro: arquivos do emulador sumiram da pasta (" + (semExe ? "retroarch.exe" : core) + "), baixando de novo");
                }
                var faltaPac = pacotes.Where(pk => Json.Txt(est, pk) != Json.Txt(Json.Obj(motores, pk), "sha256")).ToList();
                var arqs = new List<string> { arq };
                var x = jogo.ContainsKey("x") ? jogo["x"] as System.Collections.ArrayList : null;   // (outro tipo no catalogo: ignora, nao quebra)
                if (x != null) foreach (object o in x) arqs.Add(Convert.ToString(o));
                string dirJogo = Path.Combine(PastaRetro(), pasta);
                var faltaArq = arqs.Where(a => !File.Exists(Path.Combine(dirJogo, a.Replace('/', '\\')))).ToList();
                total = faltaPac.Sum(pk => Json.Num(Json.Obj(motores, pk), "bytes")) + (faltaArq.Contains(arq) ? Json.Num(jogo, "b") : 0);
                if (faltaPac.Count + faltaArq.Count > 0)
                {
                    long livre = new DriveInfo(Path.GetPathRoot(Path.GetFullPath(PastaRetro()))).AvailableFreeSpace;
                    if (livre < total * 3 + 200L * 1048576) throw new Exception("Falta espaço no disco para baixar o jogo.");
                    bool comMotor = faltaPac.Count > 0;                 // a tela avisa que a primeira vez demora mais
                    RetroAviso(id, "baixando", 0, total, null, comMotor);
                    relogio = new Timer(delegate { RetroAviso(id, "baixando", Interlocked.Read(ref baixado), total, null, comMotor); }, null, 400, 400);
                }
                foreach (string pk in faltaPac)
                {
                    var info = Json.Obj(motores, pk);
                    string destino = Path.Combine(PastaRetro(), "_motores", pk.StartsWith("nucleo_") ? "retroarch" : pk);
                    string zip = Path.Combine(PastaRetro(), "_motores", pk + ".zip.part");
                    Directory.CreateDirectory(Path.GetDirectoryName(zip));
                    RetroBaixar(Json.Txt(info, "url"), zip, ref baixado, id);
                    if (Sha(zip) != Json.Txt(info, "sha256")) { File.Delete(zip); throw new Exception("O download do emulador veio corrompido. Tente de novo."); }
                    Extrair(zip, destino);
                    File.Delete(zip);
                    est[pk] = Json.Txt(info, "sha256"); Estado.Salvar();
                    Log.Escrever("retro: motor " + pk + " instalado");
                }
                string baseRoms = Json.Txt(retro, "roms");
                // jogo com "u" (URL completa, ex: archive.org/download/<item>/<arquivo>): baixa direto de lá, em partes paralelas.
                // Com "z": true o arquivo baixado é um .zip que é extraído na pasta do console ("a" é o arquivo de dentro que abre)
                string urlDireta = Json.Txt(jogo, "u");
                if (urlDireta != "" && faltaArq.Count > 0)
                {
                    string zz = Json.Txt(jogo, "z").ToLowerInvariant();
                    bool extrair = zz == "true" || zz == "1";
                    Directory.CreateDirectory(dirJogo);
                    string parte = extrair ? Path.Combine(dirJogo, "_" + id + ".zip.part") : Path.Combine(dirJogo, arq.Replace('/', '\\')) + ".part";
                    Directory.CreateDirectory(Path.GetDirectoryName(parte));
                    RetroBaixarRapido(urlDireta, parte, Json.Num(jogo, "b"), ref baixado, id);
                    if (extrair)
                    {
                        Extrair(parte, dirJogo);
                        File.Delete(parte);
                        if (!File.Exists(Path.Combine(dirJogo, arq.Replace('/', '\\')))) throw new Exception("O jogo baixou, mas o arquivo dele não veio dentro do pacote. Avise o suporte.");
                    }
                    else
                    {
                        string destino = Path.Combine(dirJogo, arq.Replace('/', '\\'));
                        if (File.Exists(destino)) File.Delete(destino);
                        File.Move(parte, destino);
                    }
                    faltaArq.Clear();
                }
                foreach (string a in faltaArq)
                {
                    string destino = Path.Combine(dirJogo, a.Replace('/', '\\')), parte = destino + ".part";
                    Directory.CreateDirectory(Path.GetDirectoryName(destino));
                    string url = baseRoms.TrimEnd('/') + "/" + Uri.EscapeDataString(pasta) + "/" + string.Join("/", a.Split('/').Select(Uri.EscapeDataString));
                    RetroBaixar(url, parte, ref baixado, id);
                    if (File.Exists(destino)) File.Delete(destino);
                    File.Move(parte, destino);
                }
                if (relogio != null) relogio.Dispose(); relogio = null;
                RetroAbrir(con, jogo, Path.Combine(dirJogo, arq.Replace('/', '\\')), conf);
                var jog = Json.Obj(EstadoRetro(), "jogados");
                var r = Json.Obj(jog, id) ?? new Dictionary<string, object>();
                r["v"] = Json.Num(r, "v") + 1; r["u"] = (long)(DateTime.UtcNow - new DateTime(1970, 1, 1)).TotalSeconds;
                jog[id] = r; Estado.Salvar();
                RetroAviso(id, "aberto", total, total, null);
            }
            catch (OperationCanceledException)
            {
                Log.Escrever("retro: download de " + id + " cancelado");
                try { foreach (string f in Directory.GetFiles(PastaRetro(), "*.part", SearchOption.AllDirectories)) File.Delete(f); } catch { }
                RetroAviso(id, "cancelado", 0, 0, null);
            }
            catch (Exception e)
            {
                Log.Escrever("retro: " + id + " nao abriu: " + e);
                RetroAviso(id, "erro", 0, 0, e is WebException ? "A conexão falhou no meio do download. Tente de novo." : e.Message);
            }
            finally
            {
                if (relogio != null) relogio.Dispose();
                lock (retroTrava) retroOcupado.Remove(id);
                lock (retroCancelar) retroCancelar.Remove(id);
            }
        });
    }

    static string Sha(string arq)
    {
        using (SHA256 sha = SHA256.Create())
        using (FileStream f = new FileStream(arq, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20))
            return BitConverter.ToString(sha.ComputeHash(f)).Replace("-", "").ToLowerInvariant();
    }

    static void RetroBaixar(string url, string destino, ref long baixado, string id = null)
    {
        ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;
        for (int tentativa = 1; ; tentativa++)
        {
            long tinha = baixado;
            try
            {
                var req = (HttpWebRequest)WebRequest.Create(url);
                req.UserAgent = "Overbox"; req.Timeout = 30000; req.ReadWriteTimeout = 60000; req.Proxy = WebRequest.GetSystemWebProxy();
                using (var resp = (HttpWebResponse)req.GetResponse())
                using (Stream s = resp.GetResponseStream())
                using (var f = new FileStream(destino, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20))
                {
                    byte[] buf = new byte[1 << 18]; int n;
                    while ((n = s.Read(buf, 0, buf.Length)) > 0)
                    {
                        if (id != null) lock (retroCancelar) if (retroCancelar.Contains(id)) throw new OperationCanceledException();
                        f.Write(buf, 0, n); Interlocked.Add(ref baixado, n);
                    }
                }
                return;
            }
            catch (WebException e)
            {
                var r = e.Response as HttpWebResponse;
                if (r != null && r.StatusCode == HttpStatusCode.NotFound) throw new Exception("Não encontrei o arquivo do jogo no servidor. Avise o suporte.");
                Interlocked.Exchange(ref baixado, tinha);
                if (tentativa >= 3) throw;
                Thread.Sleep(1500 * tentativa);
            }
        }
    }

    // download em partes paralelas (HTTP Range), pros arquivos grandes de fora (archive.org). Cada parte tenta de novo
    // de onde parou. Se o servidor não aceitar Range, cai no download simples.
    static void RetroBaixarRapido(string url, string destino, long tam, ref long baixado, string id)
    {
        if (tam < (32L << 20)) { RetroBaixar(url, destino, ref baixado, id); return; }
        ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;
        if (ServicePointManager.DefaultConnectionLimit < 16) ServicePointManager.DefaultConnectionLimit = 16;
        int n = (int)Math.Max(2, Math.Min(6, tam / (16L << 20)));
        long tamParte = (tam + n - 1) / n;
        long[] feito = new long[n];
        bool[] parar = new bool[1];
        Exception[] erro = new Exception[1];
        bool[] semRange = new bool[1];
        using (var f = new FileStream(destino, FileMode.Create, FileAccess.Write, FileShare.ReadWrite)) f.SetLength(tam);
        var threads = new List<Thread>();
        for (int i = 0; i < n; i++)
        {
            int p = i;
            long ini0 = p * tamParte, fim = Math.Min(tam, (p + 1) * tamParte) - 1;
            var t = new Thread(() =>
            {
                for (int tentativa = 1; ; tentativa++)
                {
                    long ini = ini0 + Interlocked.Read(ref feito[p]);
                    if (ini > fim || parar[0]) return;
                    try
                    {
                        var req = (HttpWebRequest)WebRequest.Create(url);
                        req.UserAgent = "Overbox"; req.Timeout = 30000; req.ReadWriteTimeout = 60000; req.Proxy = WebRequest.GetSystemWebProxy();
                        req.AllowAutoRedirect = true; req.AddRange(ini, fim);
                        using (var resp = (HttpWebResponse)req.GetResponse())
                        {
                            if (resp.StatusCode != HttpStatusCode.PartialContent) { semRange[0] = true; parar[0] = true; return; }
                            using (Stream s = resp.GetResponseStream())
                            using (var fs = new FileStream(destino, FileMode.Open, FileAccess.Write, FileShare.ReadWrite, 1 << 20))
                            {
                                fs.Seek(ini, SeekOrigin.Begin);
                                byte[] buf = new byte[1 << 18]; int lidos;
                                while ((lidos = s.Read(buf, 0, buf.Length)) > 0)
                                {
                                    if (parar[0]) return;
                                    fs.Write(buf, 0, lidos); Interlocked.Add(ref feito[p], lidos);
                                }
                            }
                        }
                        if (ini0 + Interlocked.Read(ref feito[p]) > fim) return;
                    }
                    catch (WebException e)
                    {
                        var r = e.Response as HttpWebResponse;
                        if ((r != null && r.StatusCode == HttpStatusCode.NotFound) || tentativa >= 5) { lock (erro) if (erro[0] == null) erro[0] = e; parar[0] = true; return; }
                        Thread.Sleep(1500 * tentativa);
                    }
                    catch (Exception e) { lock (erro) if (erro[0] == null) erro[0] = e; parar[0] = true; return; }
                }
            });
            t.IsBackground = true; threads.Add(t); t.Start();
        }
        long contado = 0;
        while (threads.Any(t => t.IsAlive))
        {
            Thread.Sleep(300);
            long soma = 0; for (int i = 0; i < n; i++) soma += Interlocked.Read(ref feito[i]);
            Interlocked.Add(ref baixado, soma - contado); contado = soma;
            if (id != null) lock (retroCancelar) if (retroCancelar.Contains(id)) parar[0] = true;
        }
        if (id != null) lock (retroCancelar) if (retroCancelar.Contains(id)) throw new OperationCanceledException();
        if (semRange[0])
        {
            Log.Escrever("retro: servidor sem Range, baixando inteiro (" + url + ")");
            Interlocked.Add(ref baixado, -contado);
            RetroBaixar(url, destino, ref baixado, id); return;
        }
        if (erro[0] != null)
        {
            var r = (erro[0] is WebException) ? ((WebException)erro[0]).Response as HttpWebResponse : null;
            if (r != null && r.StatusCode == HttpStatusCode.NotFound) throw new Exception("Não encontrei o arquivo do jogo no servidor. Avise o suporte.");
            throw erro[0];
        }
        for (int i = 0; i < n; i++)
            if (Interlocked.Read(ref feito[i]) != Math.Min(tam, (i + 1) * tamParte) - i * tamParte) throw new Exception("O download do jogo veio incompleto. Tente de novo.");
    }

    static void Extrair(string zip, string destino)
    {
        string raiz = Path.GetFullPath(destino).TrimEnd('\\') + "\\";
        using (ZipArchive z = ZipFile.OpenRead(zip))
            foreach (ZipArchiveEntry e in z.Entries)
            {
                string alvo = Path.GetFullPath(Path.Combine(destino, e.FullName.Replace('/', '\\')));
                if (!alvo.StartsWith(raiz, StringComparison.OrdinalIgnoreCase)) continue;
                if (e.FullName.EndsWith("/")) { Directory.CreateDirectory(alvo); continue; }
                Directory.CreateDirectory(Path.GetDirectoryName(alvo));
                e.ExtractToFile(alvo, true);
            }
    }

    // linhas chave = "valor" pro cfg; "{pacote}" vira a pasta do emulador (caminho dos filtros de imagem)
    static string Linhas(Dictionary<string, object> d, string pm)
    {
        if (d == null) return "";
        var sb = new StringBuilder();
        foreach (var kv in d)
        {
            if (!System.Text.RegularExpressions.Regex.IsMatch(kv.Key, "^[a-z0-9_]+$")) continue;
            string v = Convert.ToString(kv.Value).Replace("{pacote}", pm).Replace("\"", "");
            sb.Append(kv.Key + " = \"" + v + "\"\r\n");
        }
        return sb.ToString();
    }

    void RetroSalvarOpcoes(string cid, Dictionary<string, object> valores)
    {
        if (string.IsNullOrEmpty(cid) || valores == null) return;
        Json.Obj(EstadoRetro(), "opcoes")[cid] = valores; Estado.Salvar();
        Aviso("Configurações salvas. Valem na próxima vez que você abrir um jogo desse console.");
    }

    void RetroAbrir(Dictionary<string, object> con, Dictionary<string, object> jogo, string rom, Dictionary<string, object> conf)
    {
        string motor = Json.Txt(con, "motor"), core = Json.Txt(con, "core"), cid = Json.Txt(con, "id");
        string pm = Path.Combine(PastaRetro(), "_motores", motor);
        if (motor != "retroarch") throw new Exception("Este console ainda não está disponível.");
        string exe = Path.Combine(pm, "retroarch.exe"), dll = Path.Combine(pm, "cores", core + "_libretro.dll");
        if (!File.Exists(exe) || !File.Exists(dll)) throw new Exception("O emulador está incompleto. Tente de novo.");
        // pastas de saves e da bios: vao num cfg a parte (--appendconfig), o retroarch.cfg do pacote fica intocado
        string dr = DadosRetro(), saves = Path.Combine(dr, "saves", cid), states = Path.Combine(dr, "estados", cid), prints = Path.Combine(dr, "prints");
        string cache = Path.Combine(dr, "temp");              // alguns nucleos (MSX) pedem a rom descompactada: o RetroArch extrai aqui
        Directory.CreateDirectory(saves); Directory.CreateDirectory(states); Directory.CreateDirectory(prints); Directory.CreateDirectory(cache);
        string cfg = Path.Combine(dr, "overbox.cfg");
        File.WriteAllText(cfg,
            "system_directory = \"" + Path.Combine(pm, "system") + "\"\r\n" +
            "savefile_directory = \"" + saves + "\"\r\n" +
            "savestate_directory = \"" + states + "\"\r\n" +
            "screenshot_directory = \"" + prints + "\"\r\n" +
            "cache_directory = \"" + cache + "\"\r\n" +
            "network_cmd_enable = \"true\"\r\nnetwork_cmd_port = \"" + PORTA_RETRO + "\"\r\n" +   // o menu do Overbox (Pausa.cs) manda pausar/salvar/carregar por aqui
            "savestate_thumbnail_enable = \"false\"\r\n" +   // o save não depende de foto da tela (suspeita de save que não saía com o painel por cima)
            "autosave_interval = \"10\"\r\n" +              // o save do próprio jogo (bateria) vai pro disco a cada 10 s, não só ao fechar
            Linhas(Json.Obj(conf, "ra"), pm), new UTF8Encoding(false));
        // opcoes do nucleo (resolucao interna, widescreen...): copia das opcoes do pacote com as escolhas por cima
        var nucleo = Json.Obj(conf, "nucleo");
        if (nucleo != null && nucleo.Count > 0)
        {
            string baseOp = Path.Combine(pm, "retroarch-core-options.cfg"), op = Path.Combine(dr, "opcoes_" + cid + ".cfg");
            var linhas = File.Exists(baseOp) ? File.ReadAllLines(baseOp).ToList() : new List<string>();
            foreach (var kv in nucleo)
            {
                string l = kv.Key + " = \"" + Convert.ToString(kv.Value) + "\"";
                int i = linhas.FindIndex(x => x.StartsWith(kv.Key + " = "));
                if (i >= 0) linhas[i] = l; else linhas.Add(l);
            }
            File.WriteAllLines(op, linhas, new UTF8Encoding(false));
            File.AppendAllText(cfg, "global_core_options = \"true\"\r\ncore_options_path = \"" + op + "\"\r\n", new UTF8Encoding(false));
        }
        // registro do RetroArch (o último jogo), pra diagnosticar problema de cliente
        // log do RetroArch pelo próprio cfg (log_to_file), sem o --verbose da linha de comando: com ele o RetroArch abria a
        // janela "Log Console" quando o Overbox (que não tem console) abria o jogo
        File.AppendAllText(cfg, "log_verbosity = \"true\"\r\nlog_to_file = \"true\"\r\nlog_to_file_timestamp = \"false\"\r\nlog_dir = \"" + dr + "\"\r\n", new UTF8Encoding(false));
        var psi = new ProcessStartInfo(exe, "-L \"" + dll + "\" \"" + rom + "\" --appendconfig \"" + cfg + "\"") { WorkingDirectory = pm, UseShellExecute = false, CreateNoWindow = true };
        var proc = Process.Start(psi);
        AcompanharJogo(proc, Json.Txt(jogo, "id"));   // (Jogo.cs)
        PausaComecar(proc, Json.Txt(jogo, "id"), cid, Json.Txt(jogo, "n"), Json.Txt(con, "nome"), states, rom);   // (Pausa.cs)
        Log.Escrever("retro: abrindo " + Json.Txt(jogo, "n") + " (" + cid + ", " + core + ")");
    }
}
