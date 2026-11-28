// "Adicionar à Steam": põe um jogo instalado do Overbox na biblioteca da Steam (atalho de jogo não-Steam),
// com capa, fundo e logo. O atalho abre pelo Overbox (Overbox.exe --jogar <id>), então as configurações do jogo
// e a licença continuam valendo. A Steam só lê o shortcuts.vdf ao abrir: se estiver aberta, fecha e abre de novo.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;
using System.Threading;
using Microsoft.Win32;

static class SteamAtalho
{
    // ---------- shortcuts.vdf (VDF binário) ----------
    // nó: lista ordenada de (tipo, chave, valor). tipo 0 = mapa, 1 = texto, 2 = inteiro 32 bits
    class No { public List<Item> Itens = new List<Item>(); }
    class Item { public byte Tipo; public string Chave; public object Valor; }

    static string LerTexto(BinaryReader r)
    {
        var b = new List<byte>(); byte c;
        while ((c = r.ReadByte()) != 0) b.Add(c);
        return Encoding.UTF8.GetString(b.ToArray());
    }
    static No LerNo(BinaryReader r)
    {
        var n = new No();
        while (true)
        {
            byte t = r.ReadByte();
            if (t == 8) return n;
            string k = LerTexto(r);
            if (t == 0) n.Itens.Add(new Item { Tipo = 0, Chave = k, Valor = LerNo(r) });
            else if (t == 1) n.Itens.Add(new Item { Tipo = 1, Chave = k, Valor = LerTexto(r) });
            else if (t == 2) n.Itens.Add(new Item { Tipo = 2, Chave = k, Valor = r.ReadInt32() });
            else throw new InvalidDataException("tipo desconhecido no shortcuts.vdf: " + t);
        }
    }
    static void EscreverTexto(BinaryWriter w, string s) { w.Write(Encoding.UTF8.GetBytes(s ?? "")); w.Write((byte)0); }
    static void EscreverNo(BinaryWriter w, No n)
    {
        foreach (var i in n.Itens)
        {
            w.Write(i.Tipo); EscreverTexto(w, i.Chave);
            if (i.Tipo == 0) EscreverNo(w, (No)i.Valor);
            else if (i.Tipo == 1) EscreverTexto(w, (string)i.Valor);
            else w.Write((int)i.Valor);
        }
        w.Write((byte)8);
    }
    static object Pegar(No n, string k) { var i = n.Itens.FirstOrDefault(x => string.Equals(x.Chave, k, StringComparison.OrdinalIgnoreCase)); return i == null ? null : i.Valor; }
    static void Por(No n, byte tipo, string k, object v)
    {
        var i = n.Itens.FirstOrDefault(x => string.Equals(x.Chave, k, StringComparison.OrdinalIgnoreCase));
        if (i == null) n.Itens.Add(new Item { Tipo = tipo, Chave = k, Valor = v }); else { i.Tipo = tipo; i.Valor = v; }
    }

    // ---------- onde a Steam está ----------
    public static string Pasta()
    {
        foreach (var raiz in new[] { Registry.CurrentUser })
            try { using (var k = raiz.OpenSubKey(@"Software\Valve\Steam")) { var p = k == null ? null : k.GetValue("SteamPath") as string; if (!string.IsNullOrEmpty(p) && Directory.Exists(p)) return p.Replace('/', '\\'); } } catch { }
        foreach (var p in new[] { @"C:\Program Files (x86)\Steam", @"C:\Program Files\Steam" }) if (Directory.Exists(p)) return p;
        return null;
    }
    // contas da Steam nesse PC (a que está logada primeiro)
    static List<string> Contas(string steam)
    {
        var l = new List<string>();
        string ativa = null;
        try { using (var k = Registry.CurrentUser.OpenSubKey(@"Software\Valve\Steam\ActiveProcess")) { var v = k == null ? null : k.GetValue("ActiveUser"); if (v != null && Convert.ToInt64(v) > 0) ativa = Convert.ToString(v); } } catch { }
        string ud = Path.Combine(steam, "userdata");
        if (!Directory.Exists(ud)) return l;
        if (ativa != null && Directory.Exists(Path.Combine(ud, ativa))) l.Add(ativa);
        foreach (var d in Directory.GetDirectories(ud).OrderByDescending(Directory.GetLastWriteTime))
        {
            string n = Path.GetFileName(d);
            if (n != "0" && n != "anonymous" && n.All(char.IsDigit) && !l.Contains(n)) l.Add(n);
        }
        return l;
    }

    static uint Crc32(byte[] b)
    {
        uint c = 0xFFFFFFFF;
        foreach (byte x in b) { c ^= x; for (int k = 0; k < 8; k++) c = (c & 1) != 0 ? (c >> 1) ^ 0xEDB88320 : c >> 1; }
        return ~c;
    }

    static bool SteamAberta() { return Process.GetProcessesByName("steam").Length > 0; }
    static void FecharSteam(string steam)
    {
        if (!SteamAberta()) return;
        try { Process.Start(new ProcessStartInfo(Path.Combine(steam, "steam.exe"), "-shutdown") { UseShellExecute = false }); } catch { }
        for (int i = 0; i < 60 && SteamAberta(); i++) Thread.Sleep(500);
        foreach (var p in Process.GetProcessesByName("steam")) try { p.Kill(); p.WaitForExit(5000); } catch { }
        Thread.Sleep(1000);
    }

    static void Baixar(string url, string arq)
    {
        if (string.IsNullOrEmpty(url)) return;
        try
        {
            ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;
            using (var wc = new WebClient()) { wc.Headers["User-Agent"] = "Overbox"; wc.DownloadFile(url, arq); }
        }
        catch (Exception e) { Log.Escrever("steam: nao baixou a arte " + url + ": " + e.Message); }
    }

    // teste: lê e regrava o shortcuts.vdf em memória; true se sair igual byte a byte
    public static bool TesteIdaVolta(string vdf)
    {
        byte[] orig = File.ReadAllBytes(vdf);
        No raiz; using (var r = new BinaryReader(new MemoryStream(orig))) raiz = LerNo(r);
        var ms = new MemoryStream(); using (var w = new BinaryWriter(ms)) EscreverNo(w, raiz);
        return orig.SequenceEqual(ms.ToArray());
    }

    // Adiciona (ou atualiza) o jogo na Steam. Devolve uma mensagem pra pessoa.
    public static string Adicionar(string id, string nome, string pastaJogo, string exeJogo, string capa, string fundo, bool reabrirSteam)
    {
        string steam = Pasta();
        if (steam == null) return "erro:Não encontrei a Steam neste PC. Instale a Steam e entre na sua conta primeiro.";
        var contas = Contas(steam);
        if (contas.Count == 0) return "erro:Não encontrei nenhuma conta na Steam. Abra a Steam e entre na sua conta uma vez.";

        string overbox = Process.GetCurrentProcess().MainModule.FileName;
        string exe = "\"" + overbox + "\"";
        uint appid = Crc32(Encoding.UTF8.GetBytes(exe + nome)) | 0x80000000;
        bool estavaAberta = SteamAberta();
        FecharSteam(steam);

        foreach (var conta in contas)
        {
            string cfg = Path.Combine(steam, "userdata", conta, "config");
            Directory.CreateDirectory(cfg);
            string vdf = Path.Combine(cfg, "shortcuts.vdf");
            No raiz;
            if (File.Exists(vdf) && new FileInfo(vdf).Length > 0)
            {
                File.Copy(vdf, vdf + ".overbox-backup", true);
                using (var r = new BinaryReader(File.OpenRead(vdf))) raiz = LerNo(r);
            }
            else raiz = new No();
            var lista = Pegar(raiz, "shortcuts") as No;
            if (lista == null) { lista = new No(); Por(raiz, 0, "shortcuts", lista); }

            // já tem esse jogo (mesmo --jogar)? atualiza; senão cria no fim
            string opcoes = "--jogar " + id;
            No item = lista.Itens.Select(x => x.Valor as No).FirstOrDefault(x => x != null && (Pegar(x, "LaunchOptions") as string) == opcoes && ((Pegar(x, "Exe") as string) ?? "").IndexOf("Overbox", StringComparison.OrdinalIgnoreCase) >= 0);
            if (item == null)
            {
                item = new No();
                int idx = 0; while (lista.Itens.Any(x => x.Chave == idx.ToString())) idx++;
                lista.Itens.Add(new Item { Tipo = 0, Chave = idx.ToString(), Valor = item });
            }
            Por(item, 2, "appid", unchecked((int)appid));
            Por(item, 1, "AppName", nome);
            Por(item, 1, "Exe", exe);
            Por(item, 1, "StartDir", "\"" + Path.GetDirectoryName(overbox) + "\\\"");
            Por(item, 1, "icon", File.Exists(exeJogo) ? exeJogo : overbox);
            Por(item, 1, "ShortcutPath", "");
            Por(item, 1, "LaunchOptions", opcoes);
            Por(item, 2, "IsHidden", 0);
            Por(item, 2, "AllowDesktopConfig", 1);
            Por(item, 2, "AllowOverlay", 1);
            Por(item, 2, "OpenVR", 0);
            Por(item, 2, "Devkit", 0);
            Por(item, 1, "DevkitGameID", "");
            Por(item, 2, "DevkitOverrideAppID", 0);
            if (Pegar(item, "LastPlayTime") == null) Por(item, 2, "LastPlayTime", 0);
            Por(item, 1, "FlatpakAppID", "");
            var tags = Pegar(item, "tags") as No; if (tags == null) { tags = new No(); Por(item, 0, "tags", tags); }
            if (!tags.Itens.Any(x => (x.Valor as string) == "Overbox")) tags.Itens.Add(new Item { Tipo = 1, Chave = tags.Itens.Count.ToString(), Valor = "Overbox" });

            string tmp = vdf + ".novo";
            using (var w = new BinaryWriter(File.Create(tmp))) { EscreverNo(w, raiz); }
            File.Copy(tmp, vdf, true); File.Delete(tmp);

            // artes: capa em pé (p), fundo grande (hero) e a capa deitada da lista
            string grid = Path.Combine(cfg, "grid"); Directory.CreateDirectory(grid);
            Baixar(capa, Path.Combine(grid, appid + "p.jpg"));
            Baixar(fundo, Path.Combine(grid, appid + "_hero.jpg"));
            Baixar(fundo ?? capa, Path.Combine(grid, appid + ".jpg"));
        }
        Log.Escrever("steam: " + nome + " adicionado (appid " + appid + ", contas " + string.Join(",", contas) + ")");
        if (estavaAberta && reabrirSteam) try { Process.Start(Path.Combine(steam, "steam.exe")); } catch { }
        return "ok:" + nome + " está na sua biblioteca da Steam" + (estavaAberta ? ". A Steam foi reaberta pra mostrar o jogo." : ". Ele aparece quando você abrir a Steam.");
    }
}
