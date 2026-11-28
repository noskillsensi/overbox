// DualSense nos jogos que só aceitam controle de Xbox (Mario Wonder, Mario Galaxy...). O catálogo marca o jogo com
// "so_xbox": true. Enquanto ele roda, o Overbox cria um controle de Xbox virtual (driver ViGEmBus) e repassa o DualSense
// pra ele, com o mesmo núcleo do OverPad (..\..\overpad\nucleo). Não liga se o OverPad, o DSX ou o DS4Windows já
// estiverem abertos (eles já fazem isso e os dois juntos dariam controle em dobro). Sem o driver, pergunta se instala.
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net;
using System.Security.Cryptography;
using System.Threading;
using OverPad.Nucleo;

static class ControleXbox
{
    const string DRIVER_URL = "https://github.com/nefarius/ViGEmBus/releases/download/v1.22.0/ViGEmBus_1.22.0_x64_x86_arm64.exe";
    const string DRIVER_SHA = "89220a7865076b342892f98865f3499fb7c4cfd673159e89d352c360fd014c6a";
    static readonly object trava = new object();
    static Gerenciador ger;
    static string jogo = "";
    public static volatile bool NaoPerguntar;                        // disse "agora não" pro driver nesta sessão
    public static volatile List<int> Ignorar = new List<int>();      // números do XInput do controle virtual (a tela do Overbox não conta)

    // o jogo só aceita controle de Xbox? (catálogo carregado ou o salvo no PC, pra quando abre pela Steam)
    public static bool Precisa(Dictionary<string, object> catJogo)
    {
        object v; return catJogo != null && catJogo.TryGetValue("so_xbox", out v) && v is bool && (bool)v;
    }
    // jogo da Nintendo que lê o controle de Xbox pela POSIÇÃO dos botões (como no Switch: A à direita, B embaixo).
    // Sem trocar, o ✕ do DualSense vira o B do jogo; com "layout_controle": "nintendo" no catálogo, ✕ vira A e ○ vira B
    public static bool LayoutNintendo(Dictionary<string, object> catJogo)
    {
        object v; return catJogo != null && catJogo.TryGetValue("layout_controle", out v) && Convert.ToString(v) == "nintendo";
    }

    public static Dictionary<string, object> JogoSalvo(string id)
    {
        try
        {
            var cat = Json.Ler(File.ReadAllText(Path.Combine(Cfg.DADOS, "catalogo.json"), System.Text.Encoding.UTF8));
            foreach (Dictionary<string, object> j in (System.Collections.ArrayList)cat["jogos"]) if (Json.Txt(j, "id") == id) return j;
        }
        catch { }
        return null;
    }

    public static bool OutroProgramaCuida()
    {
        foreach (string n in new[] { "OverPad", "DSX", "DS4Windows", "DualSenseX" })
            try { var ps = Process.GetProcessesByName(n); bool tem = ps.Length > 0; foreach (var p in ps) p.Dispose(); if (tem) return true; } catch { }
        return false;
    }

    public static bool DriverInstalado() { return ViGEm.Instalado(); }

    // liga antes de abrir o jogo (sem DualSense ligado, não cria nada: o núcleo só faz o controle virtual de quem manda dados)
    public static void Ligar(string id, bool nintendo)
    {
        lock (trava)
        {
            if (ger != null) { jogo = id; return; }
            if (OutroProgramaCuida()) { Log.Escrever("controle xbox: o OverPad/DSX já está aberto, deixo com ele"); return; }
            if (!ViGEm.Instalado()) { Log.Escrever("controle xbox: sem o driver ViGEmBus"); return; }
            Gerenciador.Registro = s => Log.Escrever("controle xbox: " + s);
            ger = new Gerenciador();
            ger.Perfil = PerfilDoJogo(nintendo);
            ger.Iniciar();
            jogo = id;
            Log.Escrever("controle xbox ligado pro " + id + (nintendo ? " (layout Nintendo: ✕ = A)" : ""));
            var g = ger;
            var t = new Thread(() => { while (ger == g) { try { Ignorar = g.IndicesXInput(); } catch { } Thread.Sleep(500); } }) { IsBackground = true, Name = "controle-xbox" };
            t.Start();
        }
    }

    // o perfil que o Overbox usa: controle de Xbox com a luz verde do Overbox; nos jogos da Nintendo, ✕ = A e ○ = B
    public static Perfil PerfilDoJogo(bool nintendo)
    {
        var p = new Perfil { Nome = "Overbox", Emulacao = "xbox", Cor = "#00FF41" };
        if (nintendo) { p.Mapa["Xis"] = "B"; p.Mapa["Bola"] = "A"; p.Mapa["Quadrado"] = "Y"; p.Mapa["Triangulo"] = "X"; }
        return p;
    }

    public static void Desligar(string id)
    {
        lock (trava)
        {
            if (ger == null || (id != null && jogo != id)) return;
            try { ger.Dispose(); } catch { }
            ger = null; jogo = ""; Ignorar = new List<int>();
            Log.Escrever("controle xbox desligado (" + id + " fechou)");
        }
    }

    // baixa (conferindo o SHA-256 do instalador oficial) e roda o instalador do ViGEmBus; o Windows pede permissão
    public static string InstalarDriver()
    {
        try
        {
            ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;
            string arq = Path.Combine(Cfg.DADOS, "ViGEmBus_1.22.0.exe");
            if (!File.Exists(arq) || Sha(arq) != DRIVER_SHA)
                using (var wc = new WebClient()) { wc.Headers["User-Agent"] = "Overbox"; wc.Proxy = WebRequest.GetSystemWebProxy(); wc.DownloadFile(DRIVER_URL, arq); }
            if (Sha(arq) != DRIVER_SHA) { try { File.Delete(arq); } catch { } return "o arquivo baixado não é o instalador oficial"; }
            using (var p = Process.Start(new ProcessStartInfo(arq) { UseShellExecute = true })) p.WaitForExit();
            for (int i = 0; i < 30 && !ViGEm.Instalado(); i++) Thread.Sleep(500);
            return ViGEm.Instalado() ? "" : "o driver não foi instalado";
        }
        catch (Win32Exception e) { return e.NativeErrorCode == 1223 ? "instalação cancelada" : e.Message; }
        catch (Exception e) { Log.Escrever("ERRO driver ViGEmBus: " + e); return e.Message; }
    }

    static string Sha(string arq)
    {
        using (var s = SHA256.Create()) using (var f = File.OpenRead(arq))
            return BitConverter.ToString(s.ComputeHash(f)).Replace("-", "").ToLowerInvariant();
    }
}
