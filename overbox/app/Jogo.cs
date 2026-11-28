// Jogo abrindo: a tela mostra a entrada (portal) e "Carregando" até o jogo aparecer de verdade. Quando a janela do jogo
// existe, o programa traz ela pra frente (o Overbox não fica por cima). O Overbox NÃO minimiza: minimizar passava o foco
// pra outra janela (o Explorer) e jogo que perde o foco enquanto abre fecha sozinho (Mario Wonder, Zelda, Bloodborne,
// 27/10/2026). Quando o jogo fecha, o Overbox volta pra frente.
// Acompanha a família toda do processo: tem jogo que abre outro programa e fecha o primeiro.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

partial class Janela
{
    void AcompanharJogo(Process p, string id)
    {
        if (p == null) return;
        int raiz;
        try { raiz = p.Id; } catch { return; }
        MandarJogo(id, "abrindo");
        Task.Run(() =>
        {
            bool viu = false; int ini = Environment.TickCount, tentativas = 0; IntPtr anotada = IntPtr.Zero;
            var familia = new HashSet<int> { raiz };
            try
            {
                while (true)
                {
                    var vivos = Familia(familia);
                    if (vivos.Count == 0) break;
                    if (!viu)
                    {
                        IntPtr j = JanelaDoJogo(vivos);
                        if (j != IntPtr.Zero)
                        {
                            if (j != anotada) { anotada = j; Log.Escrever("jogo " + id + ": janela " + Descrever(j)); }
                            // o jogo está na frente? (se não está, traz: o Overbox está na frente, então o Windows deixa)
                            uint fp; GetWindowThreadProcessId(GetForegroundWindow(), out fp);
                            bool naFrente = vivos.Contains((int)fp);
                            if (!naFrente && tentativas < 40) { tentativas++; if (IsIconic(j)) ShowWindow(j, 9); SetForegroundWindow(j); }
                            // jogo na frente e a animação de entrada já passou (uns 1,4 s): a tela tira o "Carregando"
                            if (naFrente && Environment.TickCount - ini > 1400)
                            {
                                viu = true; MandarJogo(id, "aberto");
                                Log.Escrever("jogo " + id + ": na frente");
                            }
                        }
                    }
                    Thread.Sleep(viu ? 1000 : 250);
                }
            }
            catch (Exception e) { Log.Escrever("jogo (acompanhar): " + e.Message); }
            ControleXbox.Desligar(id);   // (se o DualSense estava virando controle de Xbox pra esse jogo)
            MandarJogo(id, viu ? "fechou" : "fechouSemAbrir");
            Log.Escrever("jogo " + id + ": fechou" + (viu ? "" : " antes de aparecer na frente"));
            // o jogo fechou: o Overbox volta pra frente (como nos consoles)
            if (viu) BeginInvoke((MethodInvoker)delegate { if (WindowState == FormWindowState.Minimized) WindowState = FormWindowState.Normal; Activate(); });
        });
    }

    void MandarJogo(string id, string fase)
    {
        var m = new Dictionary<string, object>(); m["tipo"] = "jogo"; m["id"] = id; m["fase"] = fase; Enviar(m);
    }

    // ---------- família do processo (o jogo e o que ele abrir) ----------
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct EntradaProc
    {
        public uint Tam, Uso, Pid; public IntPtr Heap; public uint Modulo, Threads, Pai; public int Prioridade; public uint Flags;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string Exe;
    }
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr CreateToolhelp32Snapshot(uint f, uint pid);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern bool Process32FirstW(IntPtr s, ref EntradaProc e);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern bool Process32NextW(IntPtr s, ref EntradaProc e);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);

    // os da família que ainda estão abertos (e guarda os filhos novos que apareceram)
    static HashSet<int> Familia(HashSet<int> conhecidos)
    {
        var pais = new Dictionary<int, int>();
        IntPtr s = CreateToolhelp32Snapshot(2, 0);   // 2: lista de processos
        if (s == new IntPtr(-1)) return new HashSet<int>(conhecidos);
        try
        {
            var e = new EntradaProc { Tam = (uint)Marshal.SizeOf(typeof(EntradaProc)) };
            if (Process32FirstW(s, ref e)) do { pais[(int)e.Pid] = (int)e.Pai; } while (Process32NextW(s, ref e));
        }
        finally { CloseHandle(s); }
        bool mudou = true;
        while (mudou)
        {
            mudou = false;
            foreach (var kv in pais) if (!conhecidos.Contains(kv.Key) && conhecidos.Contains(kv.Value)) { conhecidos.Add(kv.Key); mudou = true; }
        }
        var vivos = new HashSet<int>();
        foreach (int pid in conhecidos) if (pais.ContainsKey(pid)) vivos.Add(pid);
        return vivos;
    }

    // ---------- a janela do jogo ----------
    // visível de verdade (não escondida pelo Windows, dentro da tela), com tamanho de jogo; não conta console, janela de
    // ferramenta nem aviso pequeno. Se tiver mais de uma, a maior.
    delegate bool CadaJanela(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] static extern bool EnumWindows(CadaJanela f, IntPtr l);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out Retang r);
    [DllImport("user32.dll")] static extern int GetWindowLong(IntPtr h, int i);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr h, System.Text.StringBuilder s, int n);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr h, System.Text.StringBuilder s, int n);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr h, int a, out int v, int tam);
    [StructLayout(LayoutKind.Sequential)] struct Retang { public int E, C, D, B; }

    static IntPtr JanelaDoJogo(HashSet<int> pids)
    {
        IntPtr melhor = IntPtr.Zero; long area = 0;
        var cls = new System.Text.StringBuilder(64);
        var tela = SystemInformation.VirtualScreen;
        EnumWindows((h, l) =>
        {
            uint pid; GetWindowThreadProcessId(h, out pid);
            if (!pids.Contains((int)pid) || !IsWindowVisible(h) || IsIconic(h)) return true;
            if ((GetWindowLong(h, -20) & 0x80) != 0) return true;                            // janela de ferramenta
            int oculta; if (DwmGetWindowAttribute(h, 14, out oculta, 4) == 0 && oculta != 0) return true;   // escondida pelo Windows
            cls.Clear(); GetClassName(h, cls, 64);
            if (cls.ToString() == "ConsoleWindowClass") return true;
            Retang r;
            if (!GetWindowRect(h, out r) || r.D - r.E < 480 || r.B - r.C < 300) return true;
            if (r.D <= tela.Left || r.E >= tela.Right || r.B <= tela.Top || r.C >= tela.Bottom) return true;    // fora da tela
            long a = (long)(r.D - r.E) * (r.B - r.C);
            if (a > area) { area = a; melhor = h; }
            return true;
        }, IntPtr.Zero);
        return melhor;
    }

    static string Descrever(IntPtr h)
    {
        var c = new System.Text.StringBuilder(64); GetClassName(h, c, 64);
        var t = new System.Text.StringBuilder(120); GetWindowText(h, t, 120);
        Retang r; GetWindowRect(h, out r);
        return "\"" + t + "\" (" + c + ", " + (r.D - r.E) + "x" + (r.B - r.C) + " em " + r.E + "," + r.C + ")";
    }
}
