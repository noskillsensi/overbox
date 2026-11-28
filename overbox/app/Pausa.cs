// Menu do Overbox por cima dos jogos retrô (RetroArch). F1 no teclado ou Select + Start no controle pausam o jogo e o
// Overbox vira um painel na esquerda, por cima do jogo (que fica parado ao lado). A tela (ui/pausa.js) mostra Continuar,
// Salvar, Carregar, Reiniciar, Controles e Sair; o programa manda os comandos pro RetroArch pela porta de comandos dele
// (UDP, ligada no cfg de cada jogo em Retro.cs). Continuar devolve a janela do Overbox como estava e o jogo pra frente.
// O F1 só fica registrado enquanto o RetroArch está na frente (ou o painel aberto): fora disso, o F1 é dos outros programas.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

partial class Janela
{
    const int PORTA_RETRO = 55355;
    const int ATALHO_F1 = 0xB0F1;

    // o jogo retrô aberto agora (null = nenhum)
    class RetroAberto { public Process Proc; public string Id, Cid, Nome, Console, Estados, Base; }
    RetroAberto retroAgora;
    bool pausaAberta, f1Registrado;
    System.Windows.Forms.Timer pausaRelogio;
    // como a janela do Overbox estava antes de virar painel
    FormBorderStyle antesBorda; Rectangle antesLimites; FormWindowState antesEstado; Size antesMinimo; bool antesTopo;

    [DllImport("user32.dll")] static extern bool RegisterHotKey(IntPtr h, int id, uint mod, uint vk);
    [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr h, int id);
    [DllImport("user32.dll")] static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);

    // Retro.cs chama quando o RetroArch abre (numa thread de fundo)
    void PausaComecar(Process p, string id, string cid, string nome, string console, string estados, string rom)
    {
        if (p == null) return;
        var r = new RetroAberto { Proc = p, Id = id, Cid = cid, Nome = nome, Console = console, Estados = estados, Base = Path.GetFileNameWithoutExtension(rom) };
        try
        {
            BeginInvoke((MethodInvoker)delegate
            {
                retroAgora = r;
                if (pausaRelogio == null) { pausaRelogio = new System.Windows.Forms.Timer { Interval = 150 }; pausaRelogio.Tick += delegate { PausaVigiar(); }; }
                pausaRelogio.Start();
                Controles.AoCombo = PausaCombo;
            });
        }
        catch (Exception e) { Log.Escrever("pausa: " + e.Message); }
    }

    // a cada 150 ms: o jogo ainda está aberto? o F1 fica registrado só com o RetroArch na frente (ou o painel aberto)
    void PausaVigiar()
    {
        var r = retroAgora;
        bool vivo = false;
        try { vivo = r != null && !r.Proc.HasExited; } catch { }
        if (!vivo) { PausaFim(); return; }
        bool quer = pausaAberta || RetroNaFrente(r);
        if (quer && !f1Registrado) f1Registrado = RegisterHotKey(Handle, ATALHO_F1, 0x4000, 0x70);   // 0x4000: sem repetir segurando; 0x70: F1
        else if (!quer && f1Registrado) { UnregisterHotKey(Handle, ATALHO_F1); f1Registrado = false; }
    }

    static bool RetroNaFrente(RetroAberto r)
    {
        uint pid; GetWindowThreadProcessId(GetForegroundWindow(), out pid);
        try { return pid == (uint)r.Proc.Id; } catch { return false; }
    }

    static IntPtr JanelaRetro(RetroAberto r)
    {
        try { return JanelaDoJogo(new HashSet<int> { r.Proc.Id }); } catch { return IntPtr.Zero; }
    }

    protected override void WndProc(ref Message m)
    {
        if (m.Msg == 0x0312 && m.WParam.ToInt32() == ATALHO_F1)   // WM_HOTKEY
        {
            if (pausaAberta) PausaAcao("continuar"); else PausaAbrir();
            return;
        }
        base.WndProc(ref m);
    }

    // Select + Start (Controles.cs, thread do controle)
    void PausaCombo()
    {
        try
        {
            BeginInvoke((MethodInvoker)delegate
            {
                var r = retroAgora; if (r == null) return;
                if (pausaAberta) PausaAcao("continuar"); else if (RetroNaFrente(r)) PausaAbrir();
            });
        }
        catch { }
    }

    void PausaAbrir()
    {
        var r = retroAgora;
        if (r == null || pausaAberta) return;
        try { if (r.Proc.HasExited) return; } catch { return; }
        IntPtr jan = JanelaRetro(r);
        Retang rj;
        if (jan == IntPtr.Zero || !GetWindowRect(jan, out rj)) return;
        pausaAberta = true;
        Task.Run(() => { if (RetroStatus().Contains("PLAYING")) RetroCmd("PAUSE_TOGGLE"); });
        // a tela primeiro, pra o painel já aparecer pronto
        var msg = new Dictionary<string, object>();
        msg["tipo"] = "pausa"; msg["fase"] = "abrir"; msg["id"] = r.Id; msg["cid"] = r.Cid; msg["nome"] = r.Nome; msg["console"] = r.Console; msg["save"] = InfoSave(r);
        Enviar(msg);
        // a janela vira um painel na esquerda da tela do jogo (sem borda, por cima de tudo)
        antesEstado = WindowState; antesTopo = TopMost; antesMinimo = MinimumSize; antesBorda = FormBorderStyle;
        if (WindowState != FormWindowState.Normal) WindowState = FormWindowState.Normal;
        antesLimites = Bounds;
        int alt = rj.B - rj.C, larg = Math.Max(460, Math.Min(600, (int)((rj.D - rj.E) * 0.27)));   // ~520 px numa tela Full HD
        MinimumSize = Size.Empty; FormBorderStyle = FormBorderStyle.None;
        Bounds = new Rectangle(rj.E, rj.C, larg, alt);
        TopMost = true;
        Trazer();
        Log.Escrever("pausa: aberta (" + r.Id + ")");
    }

    // traz o Overbox pra frente mesmo quando quem pediu foi o controle (o Windows só deixa trazer quem mandou a última
    // tecla): uma tecla de mentira que nenhum programa usa (F24). O Alt, que é o truque comum, abre o menu da janela da frente.
    void Trazer()
    {
        keybd_event(0x87, 0, 0, UIntPtr.Zero); keybd_event(0x87, 0, 2, UIntPtr.Zero);
        Show(); Activate(); SetForegroundWindow(Handle);
        try { web.Focus(); } catch { }
    }

    void PausaAcao(string acao)
    {
        var r = retroAgora;
        if (r == null) { PausaFechar(false); return; }
        switch (acao)
        {
            case "continuar":   // (botão, F1 ou Select + Start) teclas trocadas no menu: reabre o jogo com elas
                if (teclasPendentes != null) { var cf = teclasPendentes; teclasPendentes = null; PausaAplicarTeclas(cf); }
                else PausaFechar(true);
                break;
            case "salvar":
                Task.Run(() =>
                {
                    bool ok = SalvarConferindo(r);
                    var m = new Dictionary<string, object>(); m["tipo"] = "pausa"; m["fase"] = "salvo"; m["ok"] = ok; m["save"] = InfoSave(r); Enviar(m);
                });
                break;
            case "carregar": RetroCmd("LOAD_STATE"); PausaFechar(true); Log.Escrever("pausa: save carregado (" + r.Id + ")"); break;
            case "reiniciar": RetroCmd("RESET"); PausaFechar(true); break;
            case "salvarSair": PausaFechar(false); Task.Run(() => { SalvarConferindo(r); RetroSair(r); }); break;
            case "sair": PausaFechar(false); Task.Run(() => RetroSair(r)); break;
            case "menuEmulador": PausaFechar(true); Task.Run(() => { Thread.Sleep(400); RetroCmd("MENU_TOGGLE"); }); break;
        }
    }

    // teclas/botões trocados no menu de pausa (pausa.js): o RetroArch só lê as teclas ao abrir, então salva o ponto do
    // jogo, fecha, abre de novo com a configuração nova, carrega esse ponto assim que o jogo começa (LOAD_STATE pela porta
    // de comandos; o --entryslot desta versão não aceita o espaço 0) e depois devolve o save que a pessoa tinha no espaço 0
    Dictionary<string, object> teclasPendentes;   // configuração nova mandada pela tela quando a pessoa troca uma tecla
    void PausaAplicarTeclas(Dictionary<string, object> conf)
    {
        var r = retroAgora;
        if (r == null) { PausaFechar(false); return; }
        PausaFechar(false);
        Log.Escrever("pausa: aplicando as teclas novas (" + r.Id + ")");
        Task.Run(() =>
        {
            string arq = Path.Combine(r.Estados, r.Base + ".state"), guarda = arq + ".overbox_antes";
            bool tinha = false;
            try { if (File.Exists(arq)) { File.Copy(arq, guarda, true); tinha = true; } } catch (Exception e) { Log.Escrever("pausa: não guardei o save: " + e.Message); }
            bool salvou = SalvarConferindo(r);
            // fecha rápido: o ponto já está salvo (o QUIT do PS2 demorava e o Overbox esperava 3 s antes de forçar)
            RetroCmd("QUIT");
            try { if (!r.Proc.WaitForExit(1200)) { r.Proc.Kill(); r.Proc.WaitForExit(2000); } } catch { }
            BeginInvoke((MethodInvoker)delegate { retroAgora = null; RetroJogar(r.Id, conf); });
            // o jogo novo começou: volta no ponto salvo agora há pouco
            bool tocando = false;
            for (int i = 0; i < 80 && !tocando; i++) { Thread.Sleep(250); tocando = RetroStatus().Contains("PLAYING"); }
            // o PS2 diz "PLAYING" antes de terminar de montar o jogo: espera mais um pouco antes de carregar o ponto
            if (tocando && salvou) { Thread.Sleep(r.Cid == "ps2" ? 2500 : 500); RetroCmd("LOAD_STATE"); }
            Thread.Sleep(1500);
            // devolve o save de antes (ou some com o ponto, se não tinha save)
            try
            {
                if (tinha) { File.Copy(guarda, arq, true); File.Delete(guarda); }
                else if (salvou && File.Exists(arq)) File.Delete(arq);
            }
            catch (Exception e) { Log.Escrever("pausa: não devolvi o save de antes: " + e.Message); }
            Log.Escrever("pausa: teclas novas aplicadas" + (salvou ? ", de volta no mesmo ponto" : " (sem voltar no ponto: o save falhou)"));
        });
    }

    void PausaFechar(bool voltarProJogo)
    {
        if (!pausaAberta) return;
        pausaAberta = false;
        var m = new Dictionary<string, object>(); m["tipo"] = "pausa"; m["fase"] = "fechar"; Enviar(m);
        TopMost = antesTopo; FormBorderStyle = antesBorda; MinimumSize = antesMinimo; Bounds = antesLimites;
        if (antesEstado == FormWindowState.Maximized) WindowState = FormWindowState.Maximized;
        var r = retroAgora;
        if (voltarProJogo && r != null)
        {
            IntPtr jan = JanelaRetro(r);
            if (jan != IntPtr.Zero) SetForegroundWindow(jan);
            // despausa um pouco depois: o botão que confirmou não chega apertado no jogo
            Task.Run(() => { Thread.Sleep(180); if (RetroStatus().Contains("PAUSED")) RetroCmd("PAUSE_TOGGLE"); });
        }
        Log.Escrever("pausa: fechada" + (voltarProJogo ? ", de volta pro jogo" : ""));
    }

    // o jogo fechou (pelo menu, pelo Esc ou caiu)
    void PausaFim()
    {
        if (pausaRelogio != null) pausaRelogio.Stop();
        if (f1Registrado) { UnregisterHotKey(Handle, ATALHO_F1); f1Registrado = false; }
        if (pausaAberta) PausaFechar(false);
        retroAgora = null; teclasPendentes = null;
    }

    // salva no espaço 0 e confere se o arquivo mudou de verdade. Num teste o RetroArch pausado não salvou (sem motivo
    // achado): aí despausa um instante, salva de novo e pausa de volta.
    static bool SalvarConferindo(RetroAberto r)
    {
        string arq = Path.Combine(r.Estados, r.Base + ".state");
        DateTime antes = DateTime.MinValue;
        try { if (File.Exists(arq)) antes = File.GetLastWriteTimeUtc(arq); } catch { }
        RetroCmd("SAVE_STATE");
        // o save do PS2 e afins tem dezenas de MB e demora alguns segundos: espera o arquivo parar de crescer
        if (EsperaMudar(arq, antes, r.Cid == "ps2" || r.Cid == "dreamcast" || r.Cid == "3ds" || r.Cid == "psx" ? 9000 : 2500)) { Log.Escrever("pausa: jogo salvo (" + r.Id + ")"); return true; }
        bool pausado = RetroStatus().Contains("PAUSED");
        if (pausado) RetroCmd("PAUSE_TOGGLE");
        Thread.Sleep(120);
        RetroCmd("SAVE_STATE");
        bool ok = EsperaMudar(arq, antes, 2500);
        if (pausado) RetroCmd("PAUSE_TOGGLE");
        Log.Escrever(ok ? "pausa: jogo salvo na 2a tentativa, com o jogo andando um instante (" + r.Id + ")" : "pausa: o RetroArch NAO salvou (" + r.Id + ")");
        return ok;
    }

    static bool EsperaMudar(string arq, DateTime antes, int ms)
    {
        int fim = Environment.TickCount + ms;
        while (Environment.TickCount - fim < 0)
        {
            Thread.Sleep(100);
            try
            {
                if (File.Exists(arq) && File.GetLastWriteTimeUtc(arq) > antes)
                {
                    // terminou de gravar: o tamanho parou de mudar por 300 ms
                    long t = -1;
                    for (int i = 0; i < 40; i++) { long n = new FileInfo(arq).Length; if (n == t && n > 0) return true; t = n; Thread.Sleep(300); }
                    return true;
                }
            }
            catch { }
        }
        return false;
    }

    static void RetroSair(RetroAberto r)
    {
        RetroCmd("QUIT");
        try { if (!r.Proc.WaitForExit(3000)) { r.Proc.Kill(); Log.Escrever("pausa: o RetroArch não fechou sozinho, fechei"); } } catch { }
    }

    // save do espaço 0 (o que o SAVE_STATE/LOAD_STATE usam): existe? de quando?
    static Dictionary<string, object> InfoSave(RetroAberto r)
    {
        var d = new Dictionary<string, object>(); d["existe"] = false;
        try
        {
            var f = new FileInfo(Path.Combine(r.Estados, r.Base + ".state"));
            if (f.Exists)
            {
                d["existe"] = true; d["quando"] = f.LastWriteTime.ToString("HH:mm");
                d["dia"] = f.LastWriteTime.Date == DateTime.Today ? "hoje" : f.LastWriteTime.Date == DateTime.Today.AddDays(-1) ? "ontem" : f.LastWriteTime.ToString("dd/MM");
            }
        }
        catch { }
        return d;
    }

    // ---------- porta de comandos do RetroArch (UDP) ----------
    static void RetroCmd(string c)
    {
        try { using (var u = new UdpClient()) { var b = Encoding.ASCII.GetBytes(c); u.Send(b, b.Length, "127.0.0.1", PORTA_RETRO); } }
        catch (Exception e) { Log.Escrever("pausa: comando " + c + " falhou: " + e.Message); }
    }

    static string RetroStatus()   // "GET_STATUS PLAYING ..." / "GET_STATUS PAUSED ..." (o menu do próprio RetroArch não muda isso)
    {
        try
        {
            using (var u = new UdpClient())
            {
                u.Client.ReceiveTimeout = 400;
                var b = Encoding.ASCII.GetBytes("GET_STATUS"); u.Send(b, b.Length, "127.0.0.1", PORTA_RETRO);
                var ep = new IPEndPoint(IPAddress.Any, 0);
                return Encoding.ASCII.GetString(u.Receive(ref ep));
            }
        }
        catch { return ""; }
    }
}
