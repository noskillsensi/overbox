// Leitura do controle direto pelo programa (o navegador do WebView2 não enxerga o DualSense por Bluetooth).
// - Xbox e compatíveis: XInput do Windows.
// - DualSense e DualShock 4 (Sony): lê os relatórios HID direto, por USB e Bluetooth.
// O estado vai pra tela no formato do "gamepad padrão" (botões 0..16 e analógico esquerdo); o controle.js junta
// com o que o navegador vê. Só manda enquanto a janela do Overbox está na frente (com jogo aberto, não manda).
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Threading;
using Microsoft.Win32.SafeHandles;

static class Controles
{
    // estado de um controle no formato padrão: 17 botões (0 A/✕, 1 B/○, 2 X/□, 3 Y/△, 4 LB, 5 RB, 6 LT, 7 RT,
    // 8 select, 9 start, 10 L3, 11 R3, 12 cima, 13 baixo, 14 esquerda, 15 direita, 16 home) e o analógico esquerdo
    public class Estado { public string Id = ""; public bool[] B = new bool[17]; public double X, Y; public long Visto; }

    static readonly object trava = new object();
    static readonly Dictionary<string, Estado> sony = new Dictionary<string, Estado>();   // caminho do HID -> estado
    static readonly HashSet<string> abertos = new HashSet<string>();
    static Action<Dictionary<string, object>> enviar;
    static IntPtr janela;
    // Select + Start juntos em qualquer controle lido aqui (XInput, Sony), até com o Overbox atrás de um jogo: abre o
    // menu do Overbox por cima dos jogos retrô (Pausa.cs)
    public static Action AoCombo;
    static bool comboAntes;
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    static bool naFrente() { return GetForegroundWindow() == janela; }
    static string ultimo = "";

    // ---------- quais controles estão ligados (a tela avisa quando liga e desliga, até com o Overbox atrás) ----------
    static string presenca = null;                       // a última lista mandada pra tela (null = mandar de novo)
    public static void Reenviar() { presenca = null; }   // a tela acabou de carregar
    static readonly Dictionary<string, string> idUsb = new Dictionary<string, string>();   // controle da Sony no cabo: caminho do HID -> id
    static volatile List<string> sonyBt = new List<string>();                                // controles da Sony conectados pelo Bluetooth (ids)

    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out Ret r);
    [DllImport("user32.dll")] static extern IntPtr MonitorFromWindow(IntPtr h, uint f);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern bool GetMonitorInfo(IntPtr m, ref InfoMonitor i);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr h, System.Text.StringBuilder s, int n);
    [StructLayout(LayoutKind.Sequential)] struct Ret { public int E, C, D, B; }
    [StructLayout(LayoutKind.Sequential)] struct InfoMonitor { public int Tam; public Ret Monitor, Trabalho; public uint Flags; }
    // outra janela em tela cheia na frente (jogo, vídeo): a tela não faz barulho nem mostra a faixa, só troca o ícone
    static bool outraTelaCheia()
    {
        IntPtr f = GetForegroundWindow();
        if (f == IntPtr.Zero || f == janela) return false;
        var cls = new System.Text.StringBuilder(64); GetClassName(f, cls, 64);
        string c = cls.ToString(); if (c == "Progman" || c == "WorkerW") return false;   // a área de trabalho
        Ret r; if (!GetWindowRect(f, out r)) return false;
        var mi = new InfoMonitor { Tam = Marshal.SizeOf(typeof(InfoMonitor)) };
        if (!GetMonitorInfo(MonitorFromWindow(f, 2), ref mi)) return false;
        return r.E <= mi.Monitor.E && r.C <= mi.Monitor.C && r.D >= mi.Monitor.D && r.B >= mi.Monitor.B;
    }

    [DllImport("setupapi.dll", CharSet = CharSet.Unicode, EntryPoint = "SetupDiGetClassDevsW")] static extern IntPtr ClassDevsEnum(IntPtr g, string enumerador, IntPtr h, int f);
    [DllImport("setupapi.dll")] static extern bool SetupDiEnumDeviceInfo(IntPtr s, int i, ref DevInfo d);
    [DllImport("setupapi.dll", CharSet = CharSet.Unicode)] static extern bool SetupDiGetDeviceInstanceIdW(IntPtr s, ref DevInfo d, System.Text.StringBuilder id, int tam, out int precisa);
    [DllImport("setupapi.dll", CharSet = CharSet.Unicode)] static extern bool SetupDiGetDevicePropertyW(IntPtr s, ref DevInfo d, ref ChaveProp k, out uint tipo, byte[] buf, int tam, out int precisa, int flags);
    [StructLayout(LayoutKind.Sequential)] struct DevInfo { public int Tam; public Guid Classe; public uint Inst; public IntPtr Res; }
    [StructLayout(LayoutKind.Sequential)] struct ChaveProp { public Guid Fmt; public uint Pid; }
    // controles da Sony conectados pelo Bluetooth agora. Desligado, o DualSense continua "presente" no Windows (e só para de
    // mandar relatório), então vale o "conectado" que o Windows guarda no aparelho Bluetooth (BTHENUM\DEV_<endereço>)
    static List<string> SonyBluetooth()
    {
        var porEndereco = new Dictionary<string, string>();   // endereço -> id
        var ligados = new HashSet<string>();
        IntPtr set = ClassDevsEnum(IntPtr.Zero, "BTHENUM", IntPtr.Zero, 0x6);   // todas as classes, só os presentes
        if (set == new IntPtr(-1)) return new List<string>();
        try
        {
            var chave = new ChaveProp { Fmt = new Guid("83DA6326-97A6-4088-9453-A1923F573B29"), Pid = 15 };   // Bluetooth: conectado
            var sb = new System.Text.StringBuilder(400); var buf = new byte[8];
            for (int i = 0; i < 1024; i++)
            {
                var d = new DevInfo { Tam = Marshal.SizeOf(typeof(DevInfo)) };
                if (!SetupDiEnumDeviceInfo(set, i, ref d)) break;
                int precisa;
                if (!SetupDiGetDeviceInstanceIdW(set, ref d, sb, sb.Capacity, out precisa)) continue;
                string inst = sb.ToString().ToLowerInvariant();
                var m = System.Text.RegularExpressions.Regex.Match(inst, @"_vid&0002054c_pid&([0-9a-f]{4})\\.*&([0-9a-f]{12})_c");
                if (m.Success)
                {
                    string pid = m.Groups[1].Value;
                    string nome = pid == "0ce6" || pid == "0df2" ? "DualSense Wireless Controller" : pid == "05c4" || pid == "09cc" || pid == "0ba0" ? "Wireless Controller" : null;
                    if (nome != null) porEndereco[m.Groups[2].Value] = nome + " (STANDARD GAMEPAD Vendor: 054c Product: " + pid + ")";
                    continue;
                }
                if (inst.StartsWith("bthenum\\dev_") && inst.Length >= 24)
                {
                    uint tipo;
                    if (SetupDiGetDevicePropertyW(set, ref d, ref chave, out tipo, buf, buf.Length, out precisa, 0) && tipo == 0x11 && buf[0] != 0)
                        ligados.Add(inst.Substring(12, 12));
                }
            }
        }
        finally { SetupDiDestroyDeviceInfoList(set); }
        return porEndereco.Where(kv => ligados.Contains(kv.Key)).Select(kv => kv.Value).ToList();
    }

    // tem DualSense ligado agora? (mandou relatório há pouco, ou está no cabo, ou conectado pelo Bluetooth)
    public static bool DualSenseLigado()
    {
        lock (trava)
        {
            if (sony.Values.Any(s => s.Id.StartsWith("DualSense") && Environment.TickCount - s.Visto < 3000)) return true;
            if (idUsb.Values.Any(s => s.StartsWith("DualSense"))) return true;
        }
        return sonyBt.Any(s => s.StartsWith("DualSense"));
    }

    public static void Iniciar(Action<Dictionary<string, object>> mandar, IntPtr janelaPrincipal)
    {
        enviar = mandar; janela = janelaPrincipal;
        var t = new Thread(Laco) { IsBackground = true, Name = "controles" }; t.Start();
        var p = new Thread(Procurar) { IsBackground = true, Name = "controles-hid" }; p.Start();
    }

    // ---------- XInput ----------
    [StructLayout(LayoutKind.Sequential)]
    struct XGamepad { public ushort Botoes; public byte LT, RT; public short LX, LY, RX, RY; }
    [StructLayout(LayoutKind.Sequential)]
    struct XState { public uint Pacote; public XGamepad Pad; }
    [DllImport("xinput1_4.dll", EntryPoint = "XInputGetState")] static extern int XInput14(int i, out XState s);
    [DllImport("xinput9_1_0.dll", EntryPoint = "XInputGetState")] static extern int XInput91(int i, out XState s);
    // a mesma leitura, mas que também traz o botão Xbox do meio (bit 0x0400): é ele que liga o modo TV. Função sem nome
    // no xinput1_4 (ordinal 100); sem ela, fica a leitura normal (só sem o botão do meio)
    [DllImport("xinput1_4.dll", EntryPoint = "#100")] static extern int XInput14Ex(int i, out XState s);
    static bool comBotaoXbox = true;
    static int xinputVersao = 14;
    static Estado LerXInput(int i)
    {
        XState s; int r = -1;
        if (xinputVersao == 14 && comBotaoXbox)
        {
            try { r = XInput14Ex(i, out s); if (r == 0) return DoXInput(s); }
            catch (Exception) { comBotaoXbox = false; }
        }
        try { r = xinputVersao == 14 ? XInput14(i, out s) : XInput91(i, out s); }
        catch (DllNotFoundException) { if (xinputVersao == 14) { xinputVersao = 91; return null; } return null; }
        catch (EntryPointNotFoundException) { return null; }
        if (r != 0) return null;
        return DoXInput(s);
    }
    static Estado DoXInput(XState s)
    {
        var e = new Estado { Id = "Xbox Controller (XInput STANDARD GAMEPAD)" };
        ushort b = s.Pad.Botoes;
        e.B[16] = (b & 0x0400) != 0;   // botão Xbox (só com a leitura que traz ele)
        e.B[0] = (b & 0x1000) != 0; e.B[1] = (b & 0x2000) != 0; e.B[2] = (b & 0x4000) != 0; e.B[3] = (b & 0x8000) != 0;
        e.B[4] = (b & 0x0100) != 0; e.B[5] = (b & 0x0200) != 0; e.B[6] = s.Pad.LT > 100; e.B[7] = s.Pad.RT > 100;
        e.B[8] = (b & 0x0020) != 0; e.B[9] = (b & 0x0010) != 0; e.B[10] = (b & 0x0040) != 0; e.B[11] = (b & 0x0080) != 0;
        e.B[12] = (b & 0x0001) != 0; e.B[13] = (b & 0x0002) != 0; e.B[14] = (b & 0x0004) != 0; e.B[15] = (b & 0x0008) != 0;
        e.X = s.Pad.LX / 32768.0; e.Y = -s.Pad.LY / 32768.0;   // no padrão do navegador, pra baixo é positivo
        return e;
    }

    // ---------- HID da Sony ----------
    [DllImport("hid.dll")] static extern void HidD_GetHidGuid(out Guid g);
    [DllImport("hid.dll")] static extern bool HidD_GetAttributes(SafeFileHandle h, ref HidAttr a);
    [StructLayout(LayoutKind.Sequential)] struct HidAttr { public int Size; public ushort Vendor, Produto, Versao; }
    [DllImport("setupapi.dll", CharSet = CharSet.Unicode)] static extern IntPtr SetupDiGetClassDevs(ref Guid g, IntPtr e, IntPtr h, int f);
    [DllImport("setupapi.dll", CharSet = CharSet.Unicode)] static extern bool SetupDiEnumDeviceInterfaces(IntPtr s, IntPtr d, ref Guid g, int i, ref Iface di);
    [DllImport("setupapi.dll", CharSet = CharSet.Unicode)] static extern bool SetupDiGetDeviceInterfaceDetail(IntPtr s, ref Iface di, IntPtr det, int tam, out int precisa, IntPtr dev);
    [DllImport("setupapi.dll")] static extern bool SetupDiDestroyDeviceInfoList(IntPtr s);
    [StructLayout(LayoutKind.Sequential)] struct Iface { public int Size; public Guid Classe; public int Flags; public IntPtr Res; }
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern SafeFileHandle CreateFile(string nome, uint acesso, uint compart, IntPtr sa, uint criacao, uint flags, IntPtr modelo);

    static List<string> CaminhosHid()
    {
        var l = new List<string>();
        Guid g; HidD_GetHidGuid(out g);
        IntPtr set = SetupDiGetClassDevs(ref g, IntPtr.Zero, IntPtr.Zero, 0x12);   // presentes + interface
        if (set == new IntPtr(-1)) return l;
        try
        {
            for (int i = 0; ; i++)
            {
                var di = new Iface { Size = Marshal.SizeOf(typeof(Iface)) };
                if (!SetupDiEnumDeviceInterfaces(set, IntPtr.Zero, ref g, i, ref di)) break;
                int precisa; SetupDiGetDeviceInterfaceDetail(set, ref di, IntPtr.Zero, 0, out precisa, IntPtr.Zero);
                IntPtr det = Marshal.AllocHGlobal(precisa);
                try
                {
                    Marshal.WriteInt32(det, IntPtr.Size == 8 ? 8 : 6);
                    if (SetupDiGetDeviceInterfaceDetail(set, ref di, det, precisa, out precisa, IntPtr.Zero))
                        l.Add(Marshal.PtrToStringUni(det + 4));
                }
                finally { Marshal.FreeHGlobal(det); }
            }
        }
        finally { SetupDiDestroyDeviceInfoList(set); }
        return l;
    }

    // a cada 3 s procura controle da Sony novo (ligou o Bluetooth, plugou o cabo)
    static void Procurar()
    {
        while (true)
        {
            try
            {
                foreach (string c in CaminhosHid())
                {
                    string cl = c.ToLowerInvariant();
                    if (!cl.Contains("054c")) continue;
                    lock (trava) { if (abertos.Contains(c)) continue; }
                    var h = CreateFile(c, 0x80000000, 3, IntPtr.Zero, 3, 0, IntPtr.Zero);   // leitura, compartilhado
                    if (h.IsInvalid) continue;
                    var a = new HidAttr { Size = Marshal.SizeOf(typeof(HidAttr)) };
                    if (!HidD_GetAttributes(h, ref a) || a.Vendor != 0x054C) { h.Dispose(); continue; }
                    string modelo = a.Produto == 0x0CE6 || a.Produto == 0x0DF2 ? "DualSense" : a.Produto == 0x05C4 || a.Produto == 0x09CC || a.Produto == 0x0BA0 ? "DualShock4" : null;
                    if (modelo == null) { h.Dispose(); continue; }
                    lock (trava) abertos.Add(c);
                    string id = (modelo == "DualSense" ? "DualSense Wireless Controller" : "Wireless Controller") + " (STANDARD GAMEPAD Vendor: 054c Product: " + a.Produto.ToString("x4") + ")";
                    bool bt = cl.Contains("{00001124") || cl.Contains("bth");
                    if (!bt) lock (trava) idUsb[c] = id;   // no cabo: ligado enquanto o HID estiver aberto (desplugar dá erro na leitura)
                    Log.Escrever("controle: " + modelo + " encontrado (" + (bt ? "Bluetooth" : "USB") + ")");
                    var leitor = new Thread(() => LerSony(c, h, modelo, id)) { IsBackground = true, Name = "controle-sony" };
                    leitor.Start();
                }
            }
            catch (Exception e) { Log.Escrever("controles: " + e.Message); }
            try { sonyBt = SonyBluetooth(); } catch (Exception e) { Log.Escrever("controles (bluetooth): " + e.Message); }
            Thread.Sleep(1500);
        }
    }

    static void LerSony(string caminho, SafeFileHandle h, string modelo, string id)
    {
        var buf = new byte[128];
        try
        {
            using (var fs = new FileStream(h, FileAccess.Read, 128, false))
            {
                while (true)
                {
                    int n = fs.Read(buf, 0, buf.Length);
                    if (n <= 0) break;
                    var e = Interpretar(buf, n, modelo); if (e == null) continue;
                    e.Id = id; e.Visto = Environment.TickCount;
                    lock (trava) sony[caminho] = e;
                }
            }
        }
        catch (Exception) { }
        finally
        {
            lock (trava) { sony.Remove(caminho); abertos.Remove(caminho); idUsb.Remove(caminho); }
            try { h.Dispose(); } catch { }
            Log.Escrever("controle: " + modelo + " desconectado");
        }
    }

    // relatórios: DualSense USB 0x01 (dados a partir do byte 1), BT 0x31 (byte 2), BT simples 0x01 (curto);
    // DualShock 4 USB 0x01 (byte 1), BT 0x11 (byte 3)
    static Estado Interpretar(byte[] r, int n, string modelo)
    {
        int o; int iBot;
        if (modelo == "DualSense")
        {
            if (r[0] == 0x31 && n >= 12) { o = 2; iBot = o + 7; }
            else if (r[0] == 0x01 && n >= 40) { o = 1; iBot = o + 7; }
            else if (r[0] == 0x01 && n >= 10) { o = 1; iBot = o + 4; }   // Bluetooth no modo simples
            else return null;
        }
        else
        {
            if (r[0] == 0x11 && n >= 12) o = 3; else if (r[0] == 0x01 && n >= 10) o = 1; else return null;
            iBot = o + 4;
        }
        var e = new Estado();
        e.X = (r[o] - 128) / 128.0; e.Y = (r[o + 1] - 128) / 128.0;
        byte b0 = r[iBot], b1 = r[iBot + 1], b2 = r[iBot + 2];
        int hat = b0 & 0x0F;
        e.B[2] = (b0 & 0x10) != 0; e.B[0] = (b0 & 0x20) != 0; e.B[1] = (b0 & 0x40) != 0; e.B[3] = (b0 & 0x80) != 0;
        e.B[4] = (b1 & 0x01) != 0; e.B[5] = (b1 & 0x02) != 0; e.B[6] = (b1 & 0x04) != 0; e.B[7] = (b1 & 0x08) != 0;
        e.B[8] = (b1 & 0x10) != 0; e.B[9] = (b1 & 0x20) != 0; e.B[10] = (b1 & 0x40) != 0; e.B[11] = (b1 & 0x80) != 0;
        e.B[16] = (b2 & 0x01) != 0;
        e.B[12] = hat == 0 || hat == 1 || hat == 7; e.B[15] = hat == 1 || hat == 2 || hat == 3;
        e.B[13] = hat == 3 || hat == 4 || hat == 5; e.B[14] = hat == 5 || hat == 6 || hat == 7;
        return e;
    }

    // ---------- junta tudo e manda pra tela ----------
    static void Laco()
    {
        while (true)
        {
            try
            {
                var lista = new List<Estado>();
                var ignorar = ControleXbox.Ignorar;   // o controle de Xbox virtual do DualSense não conta (seria o mesmo controle 2 vezes)
                for (int i = 0; i < 4; i++) { if (ignorar.Contains(i)) continue; var x = LerXInput(i); if (x != null) lista.Add(x); }
                // quem está ligado (XInput + Sony no cabo + Sony no Bluetooth): manda pra tela quando muda, até com o Overbox atrás
                var ligados = lista.Select(s => s.Id).ToList();
                lock (trava) { lista.AddRange(sony.Values.Where(s => Environment.TickCount - s.Visto < 2000)); ligados.AddRange(idUsb.Values); }
                ligados.AddRange(sonyBt);
                bool combo = lista.Any(s => s.B[8] && s.B[9]);
                if (combo && !comboAntes && AoCombo != null) { try { AoCombo(); } catch (Exception e) { Log.Escrever("controles (combo): " + e.Message); } }
                comboAntes = combo;
                string pres = string.Join("|", ligados);
                if (pres != presenca)
                {
                    presenca = pres;
                    var pm = new Dictionary<string, object>(); pm["tipo"] = "controles"; pm["ids"] = ligados; pm["quieto"] = outraTelaCheia();
                    enviar(pm);
                }
                string txt = "";
                if (lista.Count > 0 && naFrente())
                {
                    var m = new Dictionary<string, object>();
                    var ativo = lista.FirstOrDefault(s => s.B.Any(b => b) || Math.Abs(s.X) > 0.5 || Math.Abs(s.Y) > 0.5) ?? lista[0];
                    var bs = new List<int>();
                    for (int k = 0; k < 17; k++) if (lista.Any(s => s.B[k])) bs.Add(k);
                    double x = lista.Select(s => s.X).OrderByDescending(Math.Abs).First(), y = lista.Select(s => s.Y).OrderByDescending(Math.Abs).First();
                    if (Math.Abs(x) < 0.25) x = 0; if (Math.Abs(y) < 0.25) y = 0;
                    m["tipo"] = "pad"; m["id"] = ativo.Id; m["b"] = bs; m["x"] = Math.Round(x, 2); m["y"] = Math.Round(y, 2);
                    txt = ativo.Id + "|" + string.Join(",", bs) + "|" + m["x"] + "|" + m["y"];
                    if (txt != ultimo) enviar(m);
                }
                else if (ultimo != "") { var m = new Dictionary<string, object>(); m["tipo"] = "pad"; m["id"] = ""; m["b"] = new List<int>(); m["x"] = 0; m["y"] = 0; enviar(m); }
                ultimo = txt;
            }
            catch (Exception e) { Log.Escrever("controles (laco): " + e.Message); Thread.Sleep(1000); }
            Thread.Sleep(16);
        }
    }
}
