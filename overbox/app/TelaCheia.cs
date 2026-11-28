// F11: o Overbox ocupa a tela inteira, sem borda e sem barra de título (por cima da barra de tarefas). F11 de novo volta
// pra janela do jeito que estava. A escolha fica guardada (telacheia.txt na pasta de dados) e vale na próxima abertura.
// A tela também pode pedir com o comando "telaCheia".
using System;
using System.Drawing;
using System.IO;
using System.Windows.Forms;

partial class Janela
{
    bool telaCheia;
    FormWindowState tcEstado; Rectangle tcLimites; Size tcMinimo;
    static string ArqTelaCheia { get { return Path.Combine(Cfg.DADOS, "telacheia.txt"); } }

    DateTime tcUltima;

    // o WebView2 entrega o F11 pra página (não pro programa): um script em toda página manda o comando "telaCheia".
    // Chamar logo depois do WebView2 abrir, antes de navegar.
    void PrepararTelaCheia()
    {
        try
        {
            web.CoreWebView2.AddScriptToExecuteOnDocumentCreatedAsync(
                "addEventListener('keydown',function(e){if(e.key==='F11'&&!e.repeat){e.preventDefault();e.stopImmediatePropagation();" +
                "try{chrome.webview.postMessage({cmd:'telaCheia'})}catch(x){}}},true);");
        }
        catch (Exception e) { Log.Escrever("tela cheia: script do F11 falhou: " + e.Message); }
    }

    // (se o F11 vier pelo teclado do próprio programa, também vale)
    protected override bool ProcessCmdKey(ref Message msg, Keys keyData)
    {
        if (keyData == Keys.F11) { AlternarTelaCheia(!telaCheia, true); return true; }
        return base.ProcessCmdKey(ref msg, keyData);
    }

    protected override void OnShown(EventArgs e)
    {
        base.OnShown(e);
        try { if (File.Exists(ArqTelaCheia) && File.ReadAllText(ArqTelaCheia).Trim() == "1") AlternarTelaCheia(true, false); } catch { }
    }

    public void AlternarTelaCheia(bool ligar, bool guardar)
    {
        if (ligar == telaCheia) return;
        if (TopMost) return;   // (o menu de pausa por cima do retrô está usando a janela)
        if (guardar && (DateTime.Now - tcUltima).TotalMilliseconds < 400) return;   // (o mesmo F11 chegando pelos dois caminhos)
        tcUltima = DateTime.Now;
        SuspendLayout();
        if (ligar)
        {
            tcEstado = WindowState == FormWindowState.Minimized ? FormWindowState.Normal : WindowState;
            tcLimites = WindowState == FormWindowState.Normal ? Bounds : RestoreBounds;
            tcMinimo = MinimumSize;
            Rectangle tela = Screen.FromHandle(Handle).Bounds;
            if (WindowState != FormWindowState.Normal) WindowState = FormWindowState.Normal;
            MinimumSize = Size.Empty;
            FormBorderStyle = FormBorderStyle.None;
            Bounds = tela;
        }
        else
        {
            FormBorderStyle = FormBorderStyle.Sizable;
            MinimumSize = tcMinimo;
            Bounds = tcLimites;
            if (tcEstado == FormWindowState.Maximized) WindowState = FormWindowState.Maximized;
        }
        ResumeLayout();
        telaCheia = ligar;
        Log.Escrever("tela cheia: " + (ligar ? "ligada" : "desligada"));
        if (guardar) try { Directory.CreateDirectory(Cfg.DADOS); File.WriteAllText(ArqTelaCheia, ligar ? "1" : "0"); } catch { }
        try { web.Focus(); } catch { }
    }
}
