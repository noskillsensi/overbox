-- Licencas do Overbox: no mesmo Supabase das licencas da Overise (tsqvltxgygkczstqohds), mas em tabela propria.
-- Rodar uma vez no SQL Editor do Supabase. Pode rodar de novo sem estragar nada.

create table if not exists public.overbox_licencas (
  email       text primary key,                 -- sempre minusculo
  plano       text not null default 'avancado', -- por enquanto so existe o avancado
  status      text not null default 'ativa',    -- 'ativa' ou 'inativa' (reembolso/chargeback)
  hwid        text,                             -- PC travado (preenche no primeiro login)
  order_id    text,
  criada_em   timestamptz not null default now(),
  validada_em timestamptz
);
alter table public.overbox_licencas enable row level security;   -- sem policy: ninguem le direto, so pela funcao abaixo

-- tudo que o checkout manda fica guardado aqui (pra conferir se uma venda nao liberou)
create table if not exists public.overbox_webhook_log (
  id          bigserial primary key,
  recebido_em timestamptz not null default now(),
  corpo       jsonb,
  resultado   text
);
alter table public.overbox_webhook_log enable row level security;

-- O app chama essa funcao com o email e o id do PC. Respostas:
--   {ok:true, plano}  |  {ok:false, motivo: 'nao_encontrado' | 'inativa' | 'outro_pc' | 'sem_pc'}
create or replace function public.validar_overbox(p_email text, p_hwid text)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
  l public.overbox_licencas;
begin
  select * into l from public.overbox_licencas where email = lower(trim(p_email));
  if not found then return jsonb_build_object('ok', false, 'motivo', 'nao_encontrado'); end if;
  if l.status <> 'ativa' then return jsonb_build_object('ok', false, 'motivo', 'inativa'); end if;
  if coalesce(p_hwid, '') = '' then return jsonb_build_object('ok', false, 'motivo', 'sem_pc'); end if;
  if coalesce(l.hwid, '') = '' then
    update public.overbox_licencas set hwid = p_hwid, validada_em = now() where email = l.email;
  elsif l.hwid <> p_hwid then
    return jsonb_build_object('ok', false, 'motivo', 'outro_pc');
  else
    update public.overbox_licencas set validada_em = now() where email = l.email;
  end if;
  return jsonb_build_object('ok', true, 'plano', l.plano);
end $$;

revoke all on function public.validar_overbox(text, text) from public;
grant execute on function public.validar_overbox(text, text) to anon, authenticated;

-- Suporte (rodar na mao quando precisar):
--   liberar troca de PC:   update overbox_licencas set hwid = null where email = 'cliente@email.com';
--   liberar na mao:        insert into overbox_licencas (email) values ('cliente@email.com') on conflict (email) do update set status = 'ativa';
--   bloquear:              update overbox_licencas set status = 'inativa' where email = 'cliente@email.com';
