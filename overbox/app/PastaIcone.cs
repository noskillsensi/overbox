// Ícone do Overbox na pasta dos jogos: a pasta "Overbox" (a de cima de ...\Overbox\Jogos, a pasta padrão) ganha o ícone
// de pasta preta com o "OB" em vez da pasta amarela do Windows. Como o Windows faz: overbox.ico (oculto) + desktop.ini
// (oculto e de sistema) dentro da pasta, a pasta com o atributo "somente leitura" (é o sinal pro Explorer ler o
// desktop.ini; não impede gravar nela) e um aviso pro Explorer redesenhar. O ícone vem ao lado do Overbox.exe (pasta.ico).
// Chamado ao abrir o Overbox e quando um download começa. Não faz nada se a pasta de jogos não fica numa pasta "Overbox".
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;

static class PastaIcone
{
    [DllImport("shell32.dll", CharSet = CharSet.Unicode)]
    static extern void SHChangeNotify(int evento, uint flags, string item1, IntPtr item2);

    const string INI = "[.ShellClassInfo]\r\nIconResource=overbox.ico,0\r\n";

    public static void Aplicar(string pastaJogos)
    {
        try
        {
            if (string.IsNullOrEmpty(pastaJogos)) return;
            string pasta = Path.GetDirectoryName(Path.GetFullPath(pastaJogos).TrimEnd('\\'));
            if (pasta == null || !string.Equals(Path.GetFileName(pasta), "Overbox", StringComparison.OrdinalIgnoreCase) || !Directory.Exists(pasta)) return;
            string fonte = Path.Combine(Cfg.RAIZ, "pasta.ico");
            if (!File.Exists(fonte)) return;
            string ico = Path.Combine(pasta, "overbox.ico"), ini = Path.Combine(pasta, "desktop.ini");
            bool mudou = false;
            if (!File.Exists(ico) || new FileInfo(ico).Length != new FileInfo(fonte).Length)
            {
                if (File.Exists(ico)) File.SetAttributes(ico, FileAttributes.Normal);
                File.Copy(fonte, ico, true); File.SetAttributes(ico, FileAttributes.Hidden); mudou = true;
            }
            string atual = File.Exists(ini) ? File.ReadAllText(ini) : "";
            if (atual.IndexOf("IconResource=overbox.ico", StringComparison.OrdinalIgnoreCase) < 0)
            {
                if (File.Exists(ini)) File.SetAttributes(ini, FileAttributes.Normal);
                File.WriteAllText(ini, INI, Encoding.Unicode);
                File.SetAttributes(ini, FileAttributes.Hidden | FileAttributes.System); mudou = true;
            }
            var a = File.GetAttributes(pasta);
            if ((a & FileAttributes.ReadOnly) == 0) { File.SetAttributes(pasta, a | FileAttributes.ReadOnly); mudou = true; }
            if (mudou)
            {
                SHChangeNotify(0x00001000, 0x0005, pasta, IntPtr.Zero);   // SHCNE_UPDATEDIR, SHCNF_PATHW
                Log.Escrever("pasta com o ícone do Overbox: " + pasta);
            }
        }
        catch (Exception e) { Log.Escrever("ícone da pasta não aplicado: " + e.Message); }
    }
}
