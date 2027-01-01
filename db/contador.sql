-- "Já enviei meu pedido": contador de pedidos por órgão (ideia da Kathleen, 01/01/2027).
-- Rodar uma vez no SQL Editor do Supabase. Não depende de schema.sql.
-- Guarda só o total de cada órgão. Para ninguém inflar o número, um código embaralhado da conexão
-- fica guardado até o dia seguinte; o segredo que embaralha muda todo dia e é apagado junto.
create schema if not exists privado;
revoke all on schema privado from public, anon, authenticated;

create table if not exists privado.pedidos (orgao text primary key, total integer not null default 0);
create table if not exists privado.segredos (dia date primary key, segredo text not null);
create table if not exists privado.freio (dia date, quem text, orgao text, vezes integer not null default 1, primary key (dia, quem, orgao));
alter table privado.pedidos enable row level security;
alter table privado.segredos enable row level security;
alter table privado.freio enable row level security;

-- Órgão: sc-ver-florianopolis, sc-pref-florianopolis, sc-est, sc-gov (o mesmo formato do endereço #exigir-...).
create or replace function privado.orgao_ok(o text) returns boolean language sql immutable set search_path = '' as $$
  select o ~ '^(ac|al|ap|am|ba|ce|df|es|go|ma|mt|ms|mg|pa|pb|pr|pe|pi|rj|rn|rs|ro|rr|sc|sp|se|to)-(est|gov|(ver|pref)-[a-z][a-z-]{1,39})$'
$$;

create or replace function public.pedidos_total(p_orgao text) returns integer
language sql stable security definer set search_path = '' as $$
  select coalesce((select total from privado.pedidos where orgao = p_orgao), 0)
$$;

-- Soma 1 e devolve o total. Por conexão e por dia: até 3 no mesmo órgão (uma casa ou um celular dividem a conexão) e até 10 ao todo.
create or replace function public.ja_pedi(p_orgao text) returns integer
language plpgsql volatile security definer set search_path = '' as $$
declare
  hoje date := (now() at time zone 'America/Sao_Paulo')::date;
  cab json := nullif(current_setting('request.headers', true), '')::json;
  ip text := cab->>'cf-connecting-ip';
  sg text; q text; n integer;
begin
  if p_orgao is null or not privado.orgao_ok(p_orgao) then raise exception 'orgao invalido'; end if;
  if ip is null then return public.pedidos_total(p_orgao); end if;
  delete from privado.freio where dia < hoje;
  delete from privado.segredos where dia < hoje;
  insert into privado.segredos values (hoje, gen_random_uuid()::text || gen_random_uuid()::text) on conflict do nothing;
  select segredo into sg from privado.segredos where dia = hoje;
  q := encode(sha256(convert_to(sg || ip, 'UTF8')), 'hex');
  perform pg_advisory_xact_lock(hashtext(q));
  if (select coalesce(sum(vezes), 0) from privado.freio where dia = hoje and quem = q) >= 10 then return public.pedidos_total(p_orgao); end if;
  insert into privado.freio as f values (hoje, q, p_orgao, 1)
    on conflict (dia, quem, orgao) do update set vezes = f.vezes + 1 where f.vezes < 3;
  get diagnostics n = row_count;
  if n = 1 then
    insert into privado.pedidos as p values (p_orgao, 1) on conflict (orgao) do update set total = p.total + 1;
  end if;
  return public.pedidos_total(p_orgao);
end $$;

revoke all on function public.ja_pedi(text), public.pedidos_total(text) from public;
grant execute on function public.ja_pedi(text), public.pedidos_total(text) to anon, authenticated;
