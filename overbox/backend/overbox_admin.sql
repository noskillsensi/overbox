-- Overbox, parte 2: planos (com o que cada um libera) + painel de admin.
-- Rodar no SQL Editor do projeto overise-licencas DEPOIS do overbox_licencas.sql. Pode rodar de novo sem estragar nada.

create extension if not exists pgcrypto with schema extensions;

-- ---------- planos ----------
-- regras: o que o plano libera.
--   "nativos": "todos"  ou  lista de ids dos jogos nativos  (ex: ["botw","black"])
--   "retro":   "todos"  ou  lista de consoles               (ex: ["snes","nes","megadrive"])  ou  [] (nenhum)
create table if not exists public.overbox_planos (
  id       text primary key,
  nome     text not null,
  ordem    int  not null default 1,          -- maior = mais completo (o upgrade aponta pro proximo)
  ativo    boolean not null default true,    -- false = ainda nao e vendido (rascunho)
  regras   jsonb not null default '{"nativos":"todos","retro":"todos"}',
  checkout text                              -- link de compra (aparece no botao de upgrade)
);
alter table public.overbox_planos enable row level security;
insert into public.overbox_planos (id, nome, ordem, ativo, regras) values
  ('avancado', 'Overbox Avançado', 2, true,  '{"nativos":"todos","retro":"todos"}'),
  ('basico',   'Overbox Básico',   1, false, '{"nativos":[],"retro":"todos"}')
on conflict (id) do nothing;

alter table public.overbox_licencas add column if not exists nome      text;
alter table public.overbox_licencas add column if not exists obs       text;
alter table public.overbox_licencas add column if not exists expira_em timestamptz;   -- vazio = sem prazo
alter table public.overbox_licencas add column if not exists trocas_pc int not null default 0;

-- ---------- validacao do app (agora devolve tambem as regras do plano e o upgrade) ----------
create or replace function public.validar_overbox(p_email text, p_hwid text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  l public.overbox_licencas;
  p public.overbox_planos;
  up public.overbox_planos;
begin
  select * into l from public.overbox_licencas where email = lower(trim(p_email));
  if not found then return jsonb_build_object('ok', false, 'motivo', 'nao_encontrado'); end if;
  if l.status <> 'ativa' then return jsonb_build_object('ok', false, 'motivo', 'inativa'); end if;
  if l.expira_em is not null and l.expira_em < now() then return jsonb_build_object('ok', false, 'motivo', 'expirada'); end if;
  if coalesce(p_hwid, '') = '' then return jsonb_build_object('ok', false, 'motivo', 'sem_pc'); end if;
  if coalesce(l.hwid, '') = '' then
    update public.overbox_licencas set hwid = p_hwid, validada_em = now() where email = l.email;
  elsif l.hwid <> p_hwid then
    return jsonb_build_object('ok', false, 'motivo', 'outro_pc');
  else
    update public.overbox_licencas set validada_em = now() where email = l.email;
  end if;
  select * into p from public.overbox_planos where id = l.plano;
  select * into up from public.overbox_planos
    where ativo and ordem > coalesce(p.ordem, 0) and coalesce(checkout, '') <> '' order by ordem limit 1;
  return jsonb_build_object(
    'ok', true, 'plano', l.plano, 'plano_nome', coalesce(p.nome, l.plano),
    'regras', coalesce(p.regras, '{"nativos":"todos","retro":"todos"}'::jsonb),
    'expira_em', l.expira_em,
    'upgrade', case when up.id is null then null else jsonb_build_object('id', up.id, 'nome', up.nome, 'checkout', up.checkout) end);
end $$;
revoke all on function public.validar_overbox(text, text) from public;
grant execute on function public.validar_overbox(text, text) to anon, authenticated;

-- ---------- liberacao pela venda (o webhook chama; nao fica aberta pro publico) ----------
-- se a pessoa ja tem um plano mais completo, nao rebaixa
create or replace function public.overbox_liberar(p_email text, p_plano text, p_order text)
returns text language plpgsql security definer set search_path = public as $$
declare
  novo text := coalesce(nullif(p_plano, ''), 'avancado');
  atual public.overbox_licencas;
  o_novo int; o_atual int;
begin
  if not exists (select 1 from public.overbox_planos where id = novo) then novo := 'avancado'; end if;
  select * into atual from public.overbox_licencas where email = lower(trim(p_email));
  if not found then
    insert into public.overbox_licencas (email, plano, status, order_id) values (lower(trim(p_email)), novo, 'ativa', p_order);
    return 'liberada ' || novo;
  end if;
  select ordem into o_novo from public.overbox_planos where id = novo;
  select ordem into o_atual from public.overbox_planos where id = atual.plano;
  update public.overbox_licencas set status = 'ativa', order_id = coalesce(p_order, order_id),
    plano = case when atual.status = 'ativa' and coalesce(o_atual, 0) > coalesce(o_novo, 0) then atual.plano else novo end
    where email = atual.email;
  return 'reativada ' || novo;
end $$;
revoke all on function public.overbox_liberar(text, text, text) from public, anon, authenticated;

-- ---------- painel de admin ----------
-- senha guardada so como hash. Trocar no proprio painel.
create table if not exists public.overbox_admin (id int primary key default 1, senha_hash text not null);
alter table public.overbox_admin enable row level security;
insert into public.overbox_admin (id, senha_hash) values (1, extensions.crypt('yt6x-s8k4-ucjy-nt8p', extensions.gen_salt('bf')))
on conflict (id) do nothing;

create or replace function public.overbox_admin(p_senha text, p_acao text, p_dados jsonb default '{}')
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare
  h text; e text; r jsonb; busca text; lim int; pag int; lista text[]; qtd int; fs text; fp text;
begin
  select senha_hash into h from public.overbox_admin where id = 1;
  if h is null or extensions.crypt(coalesce(p_senha, ''), h) <> h then
    perform pg_sleep(1.5);   -- segura quem tenta adivinhar a senha
    return jsonb_build_object('ok', false, 'erro', 'senha');
  end if;
  e := lower(trim(coalesce(p_dados->>'email', '')));

  if p_acao = 'resumo' then
    select jsonb_build_object('ok', true,
      'total',  (select count(*) from overbox_licencas),
      'ativas', (select count(*) from overbox_licencas where status = 'ativa'),
      'semana', (select count(*) from overbox_licencas where criada_em > now() - interval '7 days'),
      'hoje',   (select count(*) from overbox_licencas where criada_em > date_trunc('day', now())),
      'usando', (select count(*) from overbox_licencas where validada_em > now() - interval '7 days'),
      'por_plano', coalesce((select jsonb_object_agg(plano, n) from (select plano, count(*) n from overbox_licencas where status = 'ativa' group by plano) x), '{}'),
      'dias', coalesce((select jsonb_agg(jsonb_build_object('dia', d, 'n', n) order by d) from (
                select to_char(date_trunc('day', criada_em), 'YYYY-MM-DD') d, count(*) n from overbox_licencas
                where criada_em > now() - interval '30 days' group by 1) x), '[]')) into r;
    return r;

  elsif p_acao = 'listar' then
    busca := '%' || lower(coalesce(p_dados->>'busca', '')) || '%';
    lim := least(coalesce((p_dados->>'limite')::int, 50), 200);
    pag := greatest(coalesce((p_dados->>'pagina')::int, 0), 0);
    fs := nullif(p_dados->>'status', ''); fp := nullif(p_dados->>'plano', '');
    select jsonb_build_object('ok', true,
      'total', (select count(*) from overbox_licencas
                where (email like busca or lower(coalesce(nome, '')) like busca or coalesce(order_id, '') like busca)
                  and (fs is null or status = fs) and (fp is null or plano = fp)),
      'itens', coalesce((select jsonb_agg(to_jsonb(x) - 'hwid' || jsonb_build_object('tem_pc', coalesce(x.hwid, '') <> '')) from (
          select * from overbox_licencas
          where (email like busca or lower(coalesce(nome, '')) like busca or coalesce(order_id, '') like busca)
            and (fs is null or status = fs) and (fp is null or plano = fp)
          order by criada_em desc limit lim offset pag * lim) x), '[]')) into r;
    return r;

  elsif p_acao = 'exportar' then
    select jsonb_build_object('ok', true, 'itens', coalesce((select jsonb_agg(to_jsonb(x) - 'hwid' || jsonb_build_object('tem_pc', coalesce(x.hwid, '') <> '') order by x.criada_em desc)
      from overbox_licencas x), '[]')) into r;
    return r;

  elsif p_acao = 'liberar_massa' then
    -- lista de emails (um por linha, virgula ou espaco); ja existentes sao reativados no plano escolhido
    select array_agg(distinct lower(trim(x))) into lista
      from jsonb_array_elements_text(coalesce(p_dados->'emails', '[]')) x where position('@' in x) > 1;
    if lista is null then return jsonb_build_object('ok', false, 'erro', 'vazio'); end if;
    insert into overbox_licencas (email, plano, status, obs)
      select x, coalesce(nullif(p_dados->>'plano', ''), 'avancado'), 'ativa', nullif(p_dados->>'obs', '') from unnest(lista) x
    on conflict (email) do update set status = 'ativa', plano = excluded.plano;
    return jsonb_build_object('ok', true, 'n', array_length(lista, 1));

  elsif p_acao = 'massa' then
    -- acao em varios clientes marcados: bloquear, ativar, remover, resetar_pc, plano
    select array_agg(lower(trim(x))) into lista from jsonb_array_elements_text(coalesce(p_dados->'emails', '[]')) x;
    if lista is null then return jsonb_build_object('ok', false, 'erro', 'vazio'); end if;
    if p_dados->>'op' = 'bloquear' then update overbox_licencas set status = 'inativa' where email = any(lista);
    elsif p_dados->>'op' = 'ativar' then update overbox_licencas set status = 'ativa' where email = any(lista);
    elsif p_dados->>'op' = 'remover' then delete from overbox_licencas where email = any(lista);
    elsif p_dados->>'op' = 'resetar_pc' then update overbox_licencas set hwid = null, trocas_pc = trocas_pc + 1 where email = any(lista) and coalesce(hwid, '') <> '';
    elsif p_dados->>'op' = 'plano' and exists (select 1 from overbox_planos where id = p_dados->>'plano') then
      update overbox_licencas set plano = p_dados->>'plano' where email = any(lista);
    else return jsonb_build_object('ok', false, 'erro', 'op'); end if;
    get diagnostics qtd = row_count;
    return jsonb_build_object('ok', true, 'n', qtd);

  elsif p_acao = 'salvar' then
    if e = '' or position('@' in e) < 2 then return jsonb_build_object('ok', false, 'erro', 'email'); end if;
    insert into overbox_licencas (email, plano, status, nome, obs, expira_em)
    values (e, coalesce(nullif(p_dados->>'plano', ''), 'avancado'), coalesce(nullif(p_dados->>'status', ''), 'ativa'),
            nullif(p_dados->>'nome', ''), nullif(p_dados->>'obs', ''), nullif(p_dados->>'expira_em', '')::timestamptz)
    on conflict (email) do update set
      plano = excluded.plano, status = excluded.status, nome = excluded.nome, obs = excluded.obs, expira_em = excluded.expira_em;
    return jsonb_build_object('ok', true);

  elsif p_acao = 'resetar_pc' then
    update overbox_licencas set hwid = null, trocas_pc = trocas_pc + 1 where email = e;
    return jsonb_build_object('ok', found);

  elsif p_acao = 'apagar' then
    delete from overbox_licencas where email = e;
    return jsonb_build_object('ok', found);

  elsif p_acao = 'log' then
    select jsonb_build_object('ok', true, 'itens', coalesce((select jsonb_agg(to_jsonb(x) order by x.id desc) from (
      select * from overbox_webhook_log order by id desc limit 100) x), '[]')) into r;
    return r;

  elsif p_acao = 'planos' then
    select jsonb_build_object('ok', true, 'itens', coalesce((select jsonb_agg(to_jsonb(p) order by p.ordem desc) from overbox_planos p), '[]')) into r;
    return r;

  elsif p_acao = 'salvar_plano' then
    if coalesce(p_dados->>'id', '') !~ '^[a-z0-9_]+$' then return jsonb_build_object('ok', false, 'erro', 'id'); end if;
    insert into overbox_planos (id, nome, ordem, ativo, regras, checkout)
    values (p_dados->>'id', coalesce(nullif(p_dados->>'nome', ''), p_dados->>'id'), coalesce((p_dados->>'ordem')::int, 1),
            coalesce((p_dados->>'ativo')::boolean, false), coalesce(p_dados->'regras', '{"nativos":"todos","retro":"todos"}'),
            nullif(p_dados->>'checkout', ''))
    on conflict (id) do update set nome = excluded.nome, ordem = excluded.ordem, ativo = excluded.ativo,
      regras = excluded.regras, checkout = excluded.checkout;
    return jsonb_build_object('ok', true);

  elsif p_acao = 'trocar_senha' then
    if length(coalesce(p_dados->>'nova', '')) < 8 then return jsonb_build_object('ok', false, 'erro', 'curta'); end if;
    update overbox_admin set senha_hash = extensions.crypt(p_dados->>'nova', extensions.gen_salt('bf')) where id = 1;
    return jsonb_build_object('ok', true);
  end if;
  return jsonb_build_object('ok', false, 'erro', 'acao');
end $$;
revoke all on function public.overbox_admin(text, text, jsonb) from public;
grant execute on function public.overbox_admin(text, text, jsonb) to anon, authenticated;
