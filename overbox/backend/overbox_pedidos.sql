-- Overbox, parte 3: lista de pedidos do Overbox Selecionados.
-- A pessoa deixa o email na pagina publica (fica "pendente"); so a dona libera, pelo painel de admin (aba Pedidos).
-- Rodar no SQL Editor do projeto overise-licencas DEPOIS do overbox_admin.sql. Pode rodar de novo sem estragar nada.

create table if not exists public.overbox_pedidos (
  email     text primary key,                    -- sempre minusculo
  nome      text,
  contato   text,                                -- WhatsApp
  status    text not null default 'pendente',    -- pendente | liberado | recusado
  criado_em timestamptz not null default now(),
  visto_em  timestamptz                          -- quando foi liberado ou recusado
);
alter table public.overbox_pedidos enable row level security;   -- sem policy: so pelas funcoes abaixo

-- pagina publica: grava o pedido. Nao libera nada.
-- respostas: {ok:true, ja_liberado:bool} | {ok:false, erro:'email'|'cheio'}
create or replace function public.overbox_pedir(p_email text, p_nome text, p_contato text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare e text := lower(trim(coalesce(p_email, '')));
begin
  if length(e) > 120 or e !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then return jsonb_build_object('ok', false, 'erro', 'email'); end if;
  if exists (select 1 from overbox_licencas where email = e and status = 'ativa') then
    return jsonb_build_object('ok', true, 'ja_liberado', true);
  end if;
  if (select count(*) from overbox_pedidos where status = 'pendente') >= 3000 then
    return jsonb_build_object('ok', false, 'erro', 'cheio');
  end if;
  insert into overbox_pedidos (email, nome, contato)
  values (e, left(nullif(trim(p_nome), ''), 80), left(nullif(trim(p_contato), ''), 40))
  on conflict (email) do update set
    nome = coalesce(excluded.nome, overbox_pedidos.nome),
    contato = coalesce(excluded.contato, overbox_pedidos.contato),
    status = case when overbox_pedidos.status = 'liberado' then 'liberado' else 'pendente' end;
  return jsonb_build_object('ok', true, 'ja_liberado', false);
end $$;
revoke all on function public.overbox_pedir(text, text, text) from public;
grant execute on function public.overbox_pedir(text, text, text) to anon, authenticated;

-- painel de admin (mesma senha do painel)
create or replace function public.overbox_admin_pedidos(p_senha text, p_acao text, p_dados jsonb default '{}')
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare h text; r jsonb; lista text[]; qtd int; pl text;
begin
  select senha_hash into h from public.overbox_admin where id = 1;
  if h is null or extensions.crypt(coalesce(p_senha, ''), h) <> h then
    perform pg_sleep(1.5);
    return jsonb_build_object('ok', false, 'erro', 'senha');
  end if;

  if p_acao = 'listar' then
    select jsonb_build_object('ok', true,
      'pendentes', (select count(*) from overbox_pedidos where status = 'pendente'),
      'itens', coalesce((select jsonb_agg(to_jsonb(x) order by (x.status = 'pendente') desc, x.criado_em desc) from (
          select * from overbox_pedidos
          where (coalesce(p_dados->>'status', '') = '' or status = p_dados->>'status')
          order by criado_em desc limit 1000) x), '[]')) into r;
    return r;
  end if;

  select array_agg(lower(trim(x))) into lista from jsonb_array_elements_text(coalesce(p_dados->'emails', '[]')) x;
  if p_acao = 'liberar_pendentes' then
    select array_agg(email) into lista from overbox_pedidos where status = 'pendente';
  end if;
  if lista is null then return jsonb_build_object('ok', false, 'erro', 'vazio'); end if;

  if p_acao in ('liberar', 'liberar_pendentes') then
    pl := coalesce(nullif(p_dados->>'plano', ''), 'selecionados');
    if not exists (select 1 from overbox_planos where id = pl) then pl := 'avancado'; end if;
    insert into overbox_licencas (email, plano, status, nome, obs)
      select p.email, pl, 'ativa', p.nome, 'Selecionados' || coalesce(' · ' || p.contato, '')
      from overbox_pedidos p where p.email = any(lista)
    on conflict (email) do update set status = 'ativa', plano = excluded.plano,
      nome = coalesce(overbox_licencas.nome, excluded.nome);
    get diagnostics qtd = row_count;
    update overbox_pedidos set status = 'liberado', visto_em = now() where email = any(lista);
    return jsonb_build_object('ok', true, 'n', qtd);
  elsif p_acao = 'recusar' then
    update overbox_pedidos set status = 'recusado', visto_em = now() where email = any(lista);
    get diagnostics qtd = row_count;
    return jsonb_build_object('ok', true, 'n', qtd);
  elsif p_acao = 'apagar' then
    delete from overbox_pedidos where email = any(lista);
    get diagnostics qtd = row_count;
    return jsonb_build_object('ok', true, 'n', qtd);
  end if;
  return jsonb_build_object('ok', false, 'erro', 'acao');
end $$;
revoke all on function public.overbox_admin_pedidos(text, text, jsonb) from public;
grant execute on function public.overbox_admin_pedidos(text, text, jsonb) to anon, authenticated;
