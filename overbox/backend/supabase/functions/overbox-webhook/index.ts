// Edge Function overbox-webhook: o GGCheckout avisa aqui quando alguem compra o Overbox.
// Pago -> cria/ativa a licenca (tabela overbox_licencas). Reembolso/chargeback -> deixa inativa.
// Tudo que chega fica em overbox_webhook_log, pra conferir se alguma venda nao liberou.
//
// URL pra colar no GGCheckout (webhook do produto Overbox Avancado):
//   https://tsqvltxgygkczstqohds.supabase.co/functions/v1/overbox-webhook?token=SEGREDO&plano=avancado
//   (plano mais barato: o mesmo link com &plano=basico)
// Secret: OVERBOX_WEBHOOK_TOKEN (o mesmo SEGREDO da URL). SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY ja vem no Edge.
// Deploy: supabase functions deploy overbox-webhook --project-ref tsqvltxgygkczstqohds --no-verify-jwt

import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const supa = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);

// procura um campo pelo nome em qualquer nivel do json (o formato exato do GGCheckout pode variar)
function achar(o: unknown, nomes: string[], fundo = 0): string {
  if (!o || typeof o !== "object" || fundo > 6) return "";
  for (const [k, v] of Object.entries(o as Record<string, unknown>)) {
    if (nomes.includes(k.toLowerCase()) && (typeof v === "string" || typeof v === "number")) return String(v);
  }
  for (const v of Object.values(o as Record<string, unknown>)) {
    const r = achar(v, nomes, fundo + 1);
    if (r) return r;
  }
  return "";
}
function todos(o: unknown, nomes: string[], fundo = 0, out: string[] = []): string[] {
  if (!o || typeof o !== "object" || fundo > 6) return out;
  for (const [k, v] of Object.entries(o as Record<string, unknown>)) {
    if (nomes.includes(k.toLowerCase()) && typeof v === "string") out.push(v);
    else if (v && typeof v === "object") todos(v, nomes, fundo + 1, out);
  }
  return out;
}

Deno.serve(async (req) => {
  if (new URL(req.url).searchParams.get("token") !== Deno.env.get("OVERBOX_WEBHOOK_TOKEN")) {
    return new Response("unauthorized", { status: 401 });
  }
  let corpo: unknown = null;
  try { corpo = await req.json(); } catch { corpo = { texto: await req.text().catch(() => "") }; }
  let resultado = "";
  try {
    const email = (achar(corpo, ["email", "customer_email", "buyer_email", "client_email"]) || "").trim().toLowerCase();
    const situacao = todos(corpo, ["status", "event", "type", "payment_status", "evento", "situacao"]).join(" ").toLowerCase();
    const pedido = achar(corpo, ["order_id", "transaction_id", "transaction", "id", "code"]);
    const desfeito = /refund|reembols|chargeback|estorn|cancel|dispute|contest/.test(situacao);
    const pago = !desfeito && /paid|approved|aprovad|pago|complete|conclu|success|captur/.test(situacao);

    if (!email) resultado = "sem email";
    else if (desfeito) {
      const { error } = await supa.from("overbox_licencas").update({ status: "inativa" }).eq("email", email);
      resultado = error ? "erro: " + error.message : "inativada " + email;
    } else if (pago) {
      // cada produto do checkout tem a sua URL com &plano=... (sem plano = avancado). Mantem o PC travado e nao rebaixa plano.
      const plano = new URL(req.url).searchParams.get("plano") || "avancado";
      const { data, error } = await supa.rpc("overbox_liberar", { p_email: email, p_plano: plano, p_order: pedido || null });
      resultado = error ? "erro: " + error.message : data + " " + email;
    } else resultado = "ignorado (" + situacao.slice(0, 80) + ")";
  } catch (e) {
    resultado = "erro: " + String(e);
  }
  await supa.from("overbox_webhook_log").insert({ corpo, resultado });
  // responde 200 mesmo com erro nosso, senao o checkout fica reenviando sem parar
  return new Response(resultado, { status: 200 });
});
