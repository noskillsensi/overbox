-- Overbox, parte 4: lista de pre-venda (quem quer comprar quando abrir as vendas).
-- A pagina de vendas grava nome, email, WhatsApp, plano de interesse e de onde a pessoa veio (UTMs).
-- Rodar no SQL Editor do projeto overise-licencas. Pode rodar de novo sem estragar nada.

create table if not exists public.overbox_prevenda (
  email         text primary key,          -- sempre minusculo
  nome          text,
  whatsapp      text,                      -- so numeros, com DDD
  plano         text,                      -- basico | avancado | combo | (vazio = nao escolheu)
  origem        jsonb,                     -- utm_source, utm_campaign... do anuncio
  criado_em     timestamptz not null default now(),
  atualizado_em timestamptz not null default now()
);
alter table public.overbox_prevenda enable row level security;   -- sem policy: so pelas funcoes abaixo
create index if not exists overbox_prevenda_criado on public.overbox_prevenda (criado_em desc);

-- pagina publica: entra (ou atualiza) na lista. Respostas: {ok:true, novo:bool} | {ok:false, erro:'email'|'whatsapp'|'cheio'}
create or replace function public.overbox_prevenda_entrar(p_email text, p_nome text, p_whatsapp text, p_plano text, p_origem jsonb default '{}')
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  e text := lower(trim(coalesce(p_email, '')));
  w text := regexp_replace(coalesce(p_whatsapp, ''), '\D', '', 'g');
  pl text := case when p_plano in ('basico', 'avancado', 'combo') then p_plano else null end;
  existia boolean;
begin
  if length(e) > 120 or e !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then return jsonb_build_object('ok', false, 'erro', 'email'); end if;
  if length(w) < 10 or length(w) > 13 then return jsonb_build_object('ok', false, 'erro', 'whatsapp'); end if;
  existia := exists (select 1 from overbox_prevenda where email = e);
  if not existia and (select count(*) from overbox_prevenda) >= 200000 then
    return jsonb_build_object('ok', false, 'erro', 'cheio');
  end if;
  insert into overbox_prevenda (email, nome, whatsapp, plano, origem)
  values (e, left(nullif(trim(p_nome), ''), 80), w, pl, coalesce(p_origem, '{}'::jsonb))
  on conflict (email) do update set
    nome = coalesce(excluded.nome, overbox_prevenda.nome),
    whatsapp = excluded.whatsapp,
    plano = coalesce(excluded.plano, overbox_prevenda.plano),
    atualizado_em = now();
  return jsonb_build_object('ok', true, 'novo', not existia);
end $$;
revoke all on function public.overbox_prevenda_entrar(text, text, text, text, jsonb) from public;
grant execute on function public.overbox_prevenda_entrar(text, text, text, text, jsonb) to anon, authenticated;

-- quantas pessoas ja estao na lista (a pagina mostra como prova social)
create or replace function public.overbox_prevenda_total()
returns int language sql security definer set search_path = public as $$
  select count(*)::int from overbox_prevenda;
$$;
revoke all on function public.overbox_prevenda_total() from public;
grant execute on function public.overbox_prevenda_total() to anon, authenticated;

-- painel de admin (mesma senha do painel)
create or replace function public.overbox_admin_prevenda(p_senha text, p_acao text, p_dados jsonb default '{}')
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare h text; r jsonb; busca text; fp text; lista text[]; qtd int;
begin
  select senha_hash into h from public.overbox_admin where id = 1;
  if h is null or extensions.crypt(coalesce(p_senha, ''), h) <> h then
    perform pg_sleep(1.5);
    return jsonb_build_object('ok', false, 'erro', 'senha');
  end if;

  if p_acao = 'resumo' then
    select jsonb_build_object('ok', true,
      'total', (select count(*) from overbox_prevenda),
      'hoje', (select count(*) from overbox_prevenda where criado_em > date_trunc('day', now() at time zone 'America/Sao_Paulo') at time zone 'America/Sao_Paulo'),
      'semana', (select count(*) from overbox_prevenda where criado_em > now() - interval '7 days'),
      'por_plano', coalesce((select jsonb_object_agg(coalesce(plano, 'sem'), n) from (select plano, count(*) n from overbox_prevenda group by plano) x), '{}'),
      'por_origem', coalesce((select jsonb_object_agg(o, n) from (
          select coalesce(nullif(origem->>'utm_source', ''), 'direto') o, count(*) n from overbox_prevenda group by 1 order by 2 desc limit 8) x), '{}')) into r;
    return r;

  elsif p_acao = 'listar' or p_acao = 'exportar' then
    busca := '%' || lower(coalesce(p_dados->>'busca', '')) || '%';
    fp := nullif(p_dados->>'plano', '');
    select jsonb_build_object('ok', true, 'itens', coalesce((select jsonb_agg(to_jsonb(x) order by x.criado_em desc) from (
        select * from overbox_prevenda
        where (email like busca or lower(coalesce(nome, '')) like busca or whatsapp like busca)
          and (fp is null or coalesce(plano, 'sem') = fp)
        order by criado_em desc
        limit case when p_acao = 'exportar' then 200000 else 500 end) x), '[]')) into r;
    return r;

  elsif p_acao = 'apagar' then
    select array_agg(lower(trim(x))) into lista from jsonb_array_elements_text(coalesce(p_dados->'emails', '[]')) x;
    if lista is null then return jsonb_build_object('ok', false, 'erro', 'vazio'); end if;
    delete from overbox_prevenda where email = any(lista);
    get diagnostics qtd = row_count;
    return jsonb_build_object('ok', true, 'n', qtd);
  end if;
  return jsonb_build_object('ok', false, 'erro', 'acao');
end $$;
revoke all on function public.overbox_admin_prevenda(text, text, jsonb) from public;
grant execute on function public.overbox_admin_prevenda(text, text, jsonb) to anon, authenticated;

notify pgrst, 'reload schema';
