-- Santos Agape — mural de pedidos de oração
-- Rode este script uma vez no Supabase: SQL Editor → New query → colar → Run.

create table if not exists public.pedidos (
  id        bigint generated always as identity primary key,
  texto     text not null check (char_length(texto) between 3 and 500),
  nome      text not null default '' check (char_length(nome) <= 40),
  criado    timestamptz not null default now(),
  rezas     integer not null default 0,
  denuncias integer not null default 0,
  oculto    boolean not null default false
);

alter table public.pedidos enable row level security;

-- Qualquer pessoa vê os pedidos visíveis dos últimos 30 dias.
drop policy if exists "ler pedidos visiveis" on public.pedidos;
create policy "ler pedidos visiveis" on public.pedidos
  for select to anon
  using (not oculto and criado > now() - interval '30 days');

-- Qualquer pessoa publica, mas só texto e nome (contadores começam zerados).
drop policy if exists "publicar pedido" on public.pedidos;
create policy "publicar pedido" on public.pedidos
  for insert to anon
  with check (rezas = 0 and denuncias = 0 and oculto = false);

revoke all on public.pedidos from anon;
grant select (id, texto, nome, criado, rezas) on public.pedidos to anon;
grant insert (texto, nome) on public.pedidos to anon;

-- "Vou rezar": soma 1 sem permitir editar o pedido.
create or replace function public.rezar(pid bigint) returns void
language sql security definer set search_path = public as $$
  update pedidos set rezas = rezas + 1 where id = pid and not oculto;
$$;

-- "Denunciar": com 3 denúncias o pedido some até ser revisado.
create or replace function public.denunciar(pid bigint) returns void
language sql security definer set search_path = public as $$
  update pedidos set denuncias = denuncias + 1, oculto = (denuncias + 1 >= 3) where id = pid;
$$;

revoke all on function public.rezar(bigint) from public;
revoke all on function public.denunciar(bigint) from public;
grant execute on function public.rezar(bigint) to anon;
grant execute on function public.denunciar(bigint) to anon;

-- Apaga pedidos com mais de 30 dias, todo dia às 3h (UTC).
-- Se der erro aqui, ative a extensão pg_cron em Database → Extensions e rode só este trecho de novo.
create extension if not exists pg_cron;
select cron.schedule('apagar-pedidos-antigos', '0 3 * * *',
  $$delete from public.pedidos where criado < now() - interval '30 days'$$);

-- Moderação (rode quando precisar):
--   ver denunciados:   select * from pedidos where denuncias > 0 order by denuncias desc;
--   liberar um pedido: update pedidos set oculto = false, denuncias = 0 where id = 123;
--   apagar um pedido:  delete from pedidos where id = 123;
