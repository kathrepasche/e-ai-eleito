-- E aí, Eleito? — esquema inicial (Supabase / Postgres)
-- Princípio: guardar o mínimo. Nunca registrar em quem a pessoa votou.
-- O login é feito pelo Supabase Auth (link mágico); auth.users guarda o e-mail.

create table if not exists perfis (
  id uuid primary key references auth.users(id) on delete cascade,
  nome text,
  uf char(2),
  todas_pautas boolean not null default false,
  recebe_email boolean not null default true,
  criado_em timestamptz not null default now()
);

create table if not exists politicos (
  id text primary key,            -- ex.: dep-204554, sen-5672, pres
  nome text not null,
  -- dep: deputado federal · sen: senador · pres: presidente
  -- ver: vereador · pref: prefeito · depest: deputado estadual · gov: governador
  cargo text not null check (cargo in ('dep', 'sen', 'pres', 'ver', 'pref', 'depest', 'gov')),
  municipio text,                 -- só para vereador e prefeito
  partido text,
  uf char(2),
  email text,
  telefone text,
  redes jsonb default '{}'::jsonb,
  atualizado_em timestamptz not null default now()
);

create table if not exists seguidos (
  usuario_id uuid references perfis(id) on delete cascade,
  politico_id text references politicos(id),
  desde timestamptz not null default now(),
  primary key (usuario_id, politico_id)
);

create table if not exists pautas_usuario (
  usuario_id uuid references perfis(id) on delete cascade,
  pauta text not null,
  primary key (usuario_id, pauta)
);

create table if not exists cargos_ocultos (
  usuario_id uuid references perfis(id) on delete cascade,
  cargo text not null,
  primary key (usuario_id, cargo)
);

-- Conteúdo público (o mesmo para todos)
create table if not exists votacoes (
  id text primary key,            -- ex.: camara-2440000-12
  -- camara/senado: Congresso · cmsp: Câmara Municipal de São Paulo · alesp: Assembleia Legislativa de SP (outras câmaras e assembleias entram aqui)
  casa text not null check (casa in ('camara', 'senado', 'cmsp', 'alesp')),
  data date not null,
  descricao_oficial text,
  frase_simples text,             -- escrita com IA e conferida na fonte oficial
  como_era_antes text,
  o_que_muda text,
  a_favor_diz text,
  contra_diz text,
  pauta text,
  resultado text,
  nominal boolean not null default true,
  fonte text not null,
  revisado boolean not null default false
);

create table if not exists votos (
  votacao_id text references votacoes(id) on delete cascade,
  politico_id text references politicos(id),
  voto text not null check (voto in ('sim', 'nao', 'abst', 'falta', 'obstrucao', 'art17', 'presidente')),
  -- O app mostra tudo como "faltou"; o detalhe fica guardado para transparência.
  falta_detalhe text check (falta_detalhe in ('nao_compareceu', 'nao_votou', 'ausencia_justificada')),
  voto_oficial text,              -- texto original da Casa (ex.: "MIS", "P-NRV")
  primary key (votacao_id, politico_id)
);

-- Presença em audiências públicas, comissões e sessões (não depende de votação).
create table if not exists eventos_presenca (
  id text primary key,            -- ex.: cmsp-com58-AP-3-2026-2026-04-29
  casa text not null check (casa in ('cmsp', 'alesp')),
  tipo text not null check (tipo in ('audiencia_publica', 'comissao', 'plenario')),
  comissao text,
  titulo text not null,
  tema text,                      -- texto oficial
  data date not null,
  fonte text not null,
  fonte_pagina text
);

create table if not exists presencas (
  evento_id text references eventos_presenca(id) on delete cascade,
  politico_id text references politicos(id),
  situacao text not null check (situacao in ('presente', 'ausente', 'ausencia_justificada', 'desconhecida')),
  situacao_oficial text,          -- texto original da Casa
  primary key (evento_id, politico_id)
);

create table if not exists decisoes_presidente (
  id text primary key,
  data date not null,
  tipo text not null check (tipo in ('sancao', 'veto', 'mp', 'decreto')),
  frase_simples text,
  pauta text,
  votacao_id text references votacoes(id),
  fonte text not null
);

-- Segurança: cada pessoa só lê e altera os próprios dados.
alter table perfis enable row level security;
alter table seguidos enable row level security;
alter table pautas_usuario enable row level security;
alter table cargos_ocultos enable row level security;

create policy "dono_perfil" on perfis for all using (auth.uid() = id) with check (auth.uid() = id);
create policy "dono_seguidos" on seguidos for all using (auth.uid() = usuario_id) with check (auth.uid() = usuario_id);
create policy "dono_pautas" on pautas_usuario for all using (auth.uid() = usuario_id) with check (auth.uid() = usuario_id);
create policy "dono_ocultos" on cargos_ocultos for all using (auth.uid() = usuario_id) with check (auth.uid() = usuario_id);

-- Conteúdo público: leitura aberta; escrita só pelo coletor (chave de serviço).
alter table politicos enable row level security;
alter table votacoes enable row level security;
alter table votos enable row level security;
alter table decisoes_presidente enable row level security;
alter table eventos_presenca enable row level security;
alter table presencas enable row level security;
create policy "leitura_publica" on politicos for select using (true);
create policy "leitura_publica" on votacoes for select using (revisado);
create policy "leitura_publica" on votos for select using (true);
create policy "leitura_publica" on decisoes_presidente for select using (true);
create policy "leitura_publica" on eventos_presenca for select using (true);
create policy "leitura_publica" on presencas for select using (true);

-- Apagar a conta (LGPD): apagar o usuário em auth.users remove tudo em cascata.
