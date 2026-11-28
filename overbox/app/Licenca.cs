// Licenca do Overbox: login pelo email da compra, travado em 1 PC (igual a Overise).
// Valida no Supabase das licencas (funcao validar_overbox). Sem internet, vale o ultimo login bom por 7 dias.
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading.Tasks;
using Microsoft.Win32;

static class Licenca
{
    const string URL = "https://tsqvltxgygkczstqohds.supabase.co/rest/v1/rpc/validar_overbox";
    const string CHAVE = "sb_publishable_vyrtLl6D9LfUN0iI1HtQeQ_-Gi2Il_t";   // chave publica (so chama a funcao)
    const int DIAS_OFFLINE = 7;
    static readonly string ARQ = Path.Combine(Cfg.DADOS, "licenca.json");

    public static volatile bool Ok;
    public static string Email = "", Plano = "", PlanoNome = "";
    static Dictionary<string, object> Regras, Upgrade;   // o que o plano libera / o proximo plano (com link de compra)

    // o plano libera esse jogo? tipo "nativos" (id do jogo) ou "retro" (id do console)
    public static bool Permite(string tipo, string id)
    {
        if (!Ok) return false;
        if (Regras == null) return true;
        object v; if (!Regras.TryGetValue(tipo, out v) || v == null) return true;
        if (v is string) return (string)v == "todos";
        var l = v as System.Collections.ArrayList; if (l == null) return true;
        foreach (var x in l) if (Convert.ToString(x) == id) return true;
        return false;
    }
    static void LerPlano(Dictionary<string, object> r)
    {
        Plano = Json.Txt(r, "plano"); PlanoNome = Json.Txt(r, "plano_nome");
        Regras = Json.Obj(r, "regras"); Upgrade = Json.Obj(r, "upgrade");
    }

    public static string Hwid()
    {
        try
        {
            using (var k = RegistryKey.OpenBaseKey(RegistryHive.LocalMachine, RegistryView.Registry64).OpenSubKey(@"SOFTWARE\Microsoft\Cryptography"))
            { var g = k == null ? null : k.GetValue("MachineGuid") as string; if (!string.IsNullOrEmpty(g)) return g; }
        }
        catch { }
        return Environment.MachineName + "-" + Environment.UserName;
    }

    static Dictionary<string, object> Perguntar(string email)
    {
        ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;
        using (var wc = new WebClient())
        {
            wc.Encoding = Encoding.UTF8;
            wc.Headers["apikey"] = CHAVE; wc.Headers["Authorization"] = "Bearer " + CHAVE;
            wc.Headers["Content-Type"] = "application/json"; wc.Headers["User-Agent"] = "Overbox";
            var corpo = new Dictionary<string, object> { { "p_email", email }, { "p_hwid", Hwid() } };
            return Json.Ler(wc.UploadString(URL, "POST", Json.De(corpo)));
        }
    }

    static Dictionary<string, object> Salvo()
    {
        try { return File.Exists(ARQ) ? Json.Ler(File.ReadAllText(ARQ)) : null; } catch { return null; }
    }

    // resposta pra tela: {tipo:"licenca", ok, email, plano, motivo, offline}
    static Dictionary<string, object> Resposta(bool ok, string motivo, bool offline)
    {
        Ok = ok;
        var m = new Dictionary<string, object>();
        m["tipo"] = "licenca"; m["ok"] = ok; m["email"] = Email; m["plano"] = Plano; m["plano_nome"] = PlanoNome; m["regras"] = Regras; m["upgrade"] = Upgrade; m["motivo"] = motivo; m["offline"] = offline;
        return m;
    }

    // email novo digitado na tela
    public static Dictionary<string, object> Entrar(string email)
    {
        email = (email ?? "").Trim().ToLowerInvariant();
        if (email.IndexOf('@') < 1) return Resposta(false, "email_invalido", false);
        Email = email;
        try
        {
            var r = Perguntar(email);
            if (r != null && r.ContainsKey("ok") && Convert.ToBoolean(r["ok"]))
            {
                LerPlano(r);
                Guardar();
                return Resposta(true, "", false);
            }
            return Resposta(false, Json.Txt(r, "motivo"), false);
        }
        catch (Exception ex) { Log.Escrever("licenca: " + ex.Message); return Resposta(false, "rede", false); }
    }

    // ao abrir o app: confere o email salvo
    public static Dictionary<string, object> Checar()
    {
        // versão de marketing (marketing.txt ao lado do exe): entra direto, plano Avançado, sem email nem internet
        if (Cfg.Marketing) { Email = "jogador@overbox.com.br"; Plano = "avancado"; PlanoNome = "Overbox Avançado"; Regras = null; Upgrade = null; return Resposta(true, "", false); }
        var s = Salvo();
        if (s == null || Json.Txt(s, "email") == "") return Resposta(false, "", false);
        Email = Json.Txt(s, "email"); LerPlano(s);
        try
        {
            var r = Perguntar(Email);
            if (r != null && r.ContainsKey("ok") && Convert.ToBoolean(r["ok"])) { LerPlano(r); Guardar(); return Resposta(true, "", false); }
            return Resposta(false, Json.Txt(r, "motivo"), false);
        }
        catch (Exception ex)
        {
            // sem internet: libera se o ultimo login bom foi ha pouco tempo
            Log.Escrever("licenca (offline): " + ex.Message);
            long quando = Json.Num(s, "ok_em");
            bool recente = quando > 0 && DateTimeOffset.UtcNow.ToUnixTimeSeconds() - quando < DIAS_OFFLINE * 86400L;
            return Resposta(recente, recente ? "" : "rede", true);
        }
    }

    public static void Sair()
    {
        try { File.Delete(ARQ); } catch { }
        Ok = false; Email = ""; Plano = ""; PlanoNome = ""; Regras = null; Upgrade = null;
    }

    static void Guardar()
    {
        try
        {
            Directory.CreateDirectory(Cfg.DADOS);
            var d = new Dictionary<string, object> { { "email", Email }, { "plano", Plano }, { "plano_nome", PlanoNome }, { "regras", Regras }, { "upgrade", Upgrade }, { "ok_em", DateTimeOffset.UtcNow.ToUnixTimeSeconds() } };
            File.WriteAllText(ARQ, Json.De(d));
        }
        catch { }
    }
}
