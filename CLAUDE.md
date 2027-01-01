# Contexto do projeto para o Claude Code

Este arquivo resume a conversa de produto e design em que o projeto nasceu (claude.ai, 23/11/2026). Leia antes de mexer em qualquer coisa.

## Quem é a dona do projeto
Kathleen, Group Product Designer, no Brasil. Fala português; responda em português. Ela decide produto e design; prefere ver as coisas funcionando e iterar rápido.

## O produto
**E aí, Eleito?** — plataforma cívica, apartidária, para o eleitor "ficar de olho" nos políticos que escolheu. Toda segunda, um e-mail personalizado em linguagem simples conta o que eles fizeram e o que deixaram de fazer nas pautas da pessoa. No site, a área **Tô de olho** é atualizada no mesmo dia e guarda o histórico completo de cada um.

Frase de lançamento: "Na urna aparece FIM. Pra gente, é só o começo."
Público: qualquer eleitor, inclusive leigos em política (teste de clareza: alguém de 60+ ou com pouca escolaridade precisa entender).

## Evidência (pesquisa com 24 eleitores, out–nov/2025)
- 83% dizem que histórico de atuação é o critério nº 1 de voto.
- 71% já votaram com pouca confiança por falta de informação.
- 71% apontam excesso de informação e fake news como maior dificuldade.
- 58% só acompanham eleitos "quando aparece na mídia" → o app precisa ir até a pessoa.
- Amostra enviesada (16 de SC, 20 com superior completo). Falta testar disposição a pagar.

## Decisões já tomadas (não reabrir sem a Kathleen)
- **Canais do MVP:** site + e-mail semanal (Brevo). A ideia de lançar só com o site foi avaliada e descartada em 24/11/2026: o e-mail vai até a pessoa (58% só acompanham "quando aparece na mídia"). WhatsApp e SMS foram descartados nesta fase (custo; política da Meta proíbe entidades que oferecem serviços relacionados à política).
- **Ordem do lançamento (Kathleen, 01/01/2027): primeiro o site, e-mail em seguida.** A primeira versão pública traz São Paulo com dados reais, sem conta, sem e-mail e sem modo eleição; as escolhas ficam só no aparelho. Login, Supabase e Brevo são a segunda etapa. No código, é o que aparece quando `R` existe (dados reais); sem `R`, o protótipo completo continua. Para publicar, gere os dados com `--so-revisados`.
- **Só resumo personalizado**, nunca resumo geral.
- **Acesso sem senha** por link mágico; sessão longa; dados no servidor (Supabase sugerido).
- **Cargos (mudou em 28/11/2026, prioridade urgente): todos os cargos entram no MVP**: vereador, prefeito, deputado estadual, governador, deputado federal, senador e presidente. Motivo: a cobrança mais visível no dia a dia é local (ex.: 39 vereadores de Manaus faltaram à audiência sobre as queimadas). Presidente continua como **sugestão** ("Ficar de olho" ou "Agora não, ocultar cargo"). Executivos (prefeito, governador, presidente) mostram decisões (sanções, vetos, decretos), não votos.
  - **Limite dos dados:** não existe fonte nacional para os 5.570 municípios e 27 assembleias. Muitas câmaras usam o SAPL (Interlegis), que tem API própria por câmara (ex.: Manaus em sapl.cmm.am.gov.br, ainda não testada); outras só publicam PDF. Prefeituras: diários oficiais via Querido Diário (cerca de 350 cidades em 2024). Por isso a cobertura local cresce por cidade/estado, e a interface diz com clareza onde ainda não temos dados.
  - Presença em audiência pública e em comissão também conta como atuação (não só votação em plenário), quando a fonte registrar.
- **Presidente:** em vez de votos, sanções, vetos e medidas provisórias, ligados às votações que os políticos seguidos fizeram. Decretos numa segunda fase.
- **Pautas:** 3 a 5, ou "Todas as pautas".
- **Tô de olho (mudou em 01/01/2027, pedido da Kathleen):** um cargo por vez, com abas fixas no alto (`trocaAba`); a aba soma as faltas em votações; o card repete os números de faltas e o “Como votou” do perfil (`panoReal`), com todo o período, e depois as votações da semana; no computador o card é horizontal, um por linha (faltas e votos à esquerda, a semana à direita), e no celular é vertical (`.card__corpo`; classes `so-cel` e `so-desk` para o que muda entre os dois); cargo vazio tem texto bem-humorado; as ações do político ("Histórico", "Cobrar", "O que faz", "Tirar o olho") ficam num botão de três pontinhos ao lado do nome (`menuCard`); "+ Ficar de olho em mais um" abre busca dentro da seção.
- **Perfil do político:** panorama, "Como votou" (a favor, contra, absteve-se, faltou, com número e lista de quais votações), histórico completo filtrável por pauta, silêncio por pauta, área "E aí, [nome]? Cobre direto" com e-mail, telefone, redes e mensagem pronta editável.
- **Modo eleição "Fica ou troca?":** balanço do mandato; formulário com perguntas tiradas de votações reais (Sim/Não/Tanto faz, "Importante pra mim", botão "Entender a proposta" com o que muda + argumento a favor + argumento contra, mesmo tamanho); comparativo de até 3 nomes em ordem alfabética, tema por tema, "concordou com você em X de Y". Respostas só no aparelho, nunca somadas, sem ranking nem recomendação (TSE proíbe enquetes na campanha). Parecer de advogado eleitoral antes de 2028.

## Marca e design
- Nome curto no ícone: "Eleito". Conceito visual "Depois do FIM": tela da urna com FIM riscado + balão amarelo "E aí?" (versão simplificada abaixo de 96 px troca "E aí?" por "?").
- Cores: azul-tinta #3B3486, amarelo marca-texto #F5C544 (só grifo/balão, nunca texto), grafite #1B1B1F, cinza #5A5A66, papel #F7F5F0.
- Tipos: Space Grotesk (títulos), Inter (texto, mínimo 16 px).
- **Votos sem verde/vermelho:** mesma cor, formas diferentes (sim = círculo cheio com check; não = círculo com X; abstenção = traço; falta = círculo tracejado).
- No tema escuro, texto claro sobre o grifo amarelo leva contorno preto (`--contorno`).
- Tom de voz: conversa direta e bem-humorada; o humor recai sobre o comportamento ("faltou", "sumiu"), nunca sobre a pessoa. Fatos, não adjetivos. Usar "ficar de olho" em vez de "seguir". "Tô de olho" é nome de área interna, não marca (existe um TCC "Tô De Olho" no mesmo nicho).


## Design system (obrigatório na interface)
O design system **E aí, Eleito?** está em `design-system/` (cópia do publicado no claude.ai em 24/11/2026). Leia `design-system/README.md` antes de qualquer tela.
- Carregue `design-system/tokens.css` e `design-system/components/bundle.css`.
- Componentes genéricos: classes `.tr-*` (kit do Trama). Componentes cívicos: `.ee-*` (grifo, ícones de voto, card do político, aviso de silêncio, barra de cargos, chip de pauta, placar, explicação da proposta, cobrar).
- Cada componente tem guia em `design-system/components/<Nome>/README.md` e exemplo em `preview.html`.
- Use só tokens alias (`t-*`, `sp-*`, `r-*`, `e-*`, `c-*`), nunca os globais `g-*` nem cores soltas.
- Regras da marca e decisões EE1 a EE8: `design-system/11-marca-e-neutralidade.md`.
- O protótipo `site/index.html` usa o design system desde 24/11/2026 (carrega `../design-system/tokens.css` e `components/bundle.css`; o `<style>` da página só tem layout com tokens alias). Prévia privada: https://claude.ai/artifact/B67zivKrNubXZpR65M4Siq (para publicar, copie a página com os caminhos sem `../`). O e-mail (`email/`) ainda não foi migrado.

## O que existe no repositório
- `site/index.html` — protótipo completo, HTML único, dados fictícios (Partido A–G, nomes inventados). Desde 10/12/2026 tem todos os cargos (prefeito, vereadores, governador, deputados estaduais, senadores, deputados federais, presidente), com o aviso "dados em breve" nos cargos locais e estaduais (`LOCAL`, `avisoDados`). O fluxo novo das telas está no canvas https://claude.ai/artifact/QATS1EmemUB7r85DHZyNuP (16 telas, ainda não passado para o código). Rotas por hash: #inicio, #cadastro, #semana (Tô de olho), #perfil-<id>, #cargos, #eleicao, #preferencias, #entrar.
  - **Dados reais do piloto de São Paulo (31/12/2026):** **no ar desde 01/01/2027, com o sim da Kathleen** (GitHub Pages, branch `main`). `site/index.html` abre com `site/dados/sp.js` (constante `R` no código); `?exemplo` abre o protótipo completo com dados fictícios. Gere o arquivo com `coletor/exporta_site.py --so-revisados`: o que chega à `main` vai ao ar, e nada vai ao ar sem revisão. O Zoinho está escondido no site público (`ZOINHO` em `index.html`) até ela revisar as respostas. Com `--textos linguagem/saida/textos-*.json`, mostra também a frase simples, "Entender a votação" (com o texto oficial dentro) e o filtro por pauta; o que tem `revisado: false` leva o selo "Aguardando revisão". Votação com `informacao_suficiente: false` sai sem os argumentos. Ainda sem discursos e sem o modo eleição. Prefeito, governador e presidente aparecem com nome e partido (pedido da Kathleen, 01/01/2027; `EXECUTIVO` em `exporta_site.py`, reconferir a cada troca), ainda com "dados em breve". Contato: e-mail só de deputados federais e senadores; os outros levam à página oficial.
- `site/visual.js` — ícones (pautas, cargos, interface) e ilustrações, usados por `site/index.html` (desde 01/01/2027, pedido da Kathleen: leitura melhor e menos densa). Regras que valem nas telas: cada voto começa pelo ícone do assunto; as faltas aparecem primeiro e em número grande, no mesmo formato para todos, inclusive "0 faltas" (a dor que originou o app é falta sem responsabilização); o card mostra 2 linhas e o resto abre em "Ver mais"; detalhes ficam em "Entender a votação"; no celular o menu é uma barra fixa embaixo; a escolha de políticos é em etapas, um cargo por tela, do prefeito ao presidente (`ETAPAS`; uma linha só de etapas numeradas, 1 a 7 para os cargos e 8 para as pautas, e não pílulas; dá para pular ou ir direto a uma etapa); nas listas de nomes, quem a pessoa já escolheu fica fixo no topo do cargo, cada cargo tem sua busca e o resto abre de 10 em 10 (pedidos da Kathleen, 01/01/2027; `verLote`). Guias: `design-system/components/IconesDeAssunto` e `Ilustracoes`.
- `site/duvidas.js` — perguntas e respostas do **Zoinho**, o mascote (nome aprovado pela Kathleen em 01/01/2027), da página Cargos ("De quem é a responsabilidade?", ideia da Kathleen, 01/01/2027): a pessoa escolhe o lugar ou digita o problema, e o mascote diz qual governo responde, quem fiscaliza, para onde ligar e em que lei isso está. Sem IA e sem enviar nada do que a pessoa digita. 28 situações, com base lida em `legis.senado.leg.br` (o endereço do Planalto é bloqueado no ambiente); **falta revisão humana** (a Kathleen revisa, em https://claude.ai/artifact/Df6LERPLk3k5Mz5NCg4YYo; aplique aqui o que ela mudar lá). Antes das perguntas, a pessoa escolhe estado e cidade (pedido da Kathleen, 01/01/2027; `site/cidades.js`, 5.571 municípios do IBGE), e a resposta muda com o lugar (`noLugar` em `index.html`; campos `uf`, `cid`, `outros` e `ux` em `duvidas.js`). Dá para continuar sem escolher. **Distrito Federal e Fernando de Noronha não têm prefeitura**: ali quem responde é o governo do DF ou de Pernambuco. O metrô do Recife é federal, mas deve passar para o estado em 2027: reconferir. O mascote é o balão amarelo da marca com olhos (`mascote(pose)` em `visual.js`), e não uma urna: o TSE tem o mascote oficial Pilili, uma urna, desde maio/2026.
- **O lugar vem primeiro (pedido da Kathleen, 01/01/2027):** em `#cadastro`, a etapa 1 é estado e cidade (`S.passo===0`, `fLugar`), depois os cargos (`etapasDe()`) e as pautas. Só aparecem políticos do lugar escolhido (`doLugar`); onde não há dados, o botão "Exigir os dados" ocupa o lugar dos eleitos, no cadastro e no Tô de olho (`semDados`), e abre o pedido já preenchido. Distrito Federal e Fernando de Noronha não têm as etapas de prefeito e vereadores. Mudar de lugar não apaga quem a pessoa já escolheu.
- `site/dados/brasil.js` — deputados federais e senadores dos outros 26 estados (com o DF), nas mesmas votações revisadas de `sp.js`. Gere com `coletor/exporta_brasil.py`, sempre depois de `exporta_site.py` e com o mesmo JSON: ele para se algum voto de SP não bater.
- `site/exigir.js` — **"Exigir os dados"** (ideia da Kathleen, 01/01/2027; rota `#exigir`): onde não temos dados, a pessoa escolhe estado, cargo e cidade e recebe um pedido pronto pela Lei de Acesso à Informação. Ela mesma copia e envia; o site não guarda nem vê nada. Dois textos (`PEDIDO`): câmara/assembleia (votos, presença, comissões, audiências) e prefeitura/governo (sanções, vetos, decretos, agenda). `CANAIS` tem o endereço que o site oficial de cada órgão indica, conferido na página inicial em 01/01/2027 (24 câmaras de capitais, 25 assembleias, 7 governos e a prefeitura de Manaus); nos outros lugares a tela ensina a procurar. **Nunca dizer que um órgão não publica os dados** sem ter conferido: o texto diz que nós ainda não temos. São Paulo não gera pedido nos cargos que já cobrimos. DF e Fernando de Noronha têm tratamento próprio. Contador de pedidos fica para a segunda etapa (precisa do banco).
- `email/email-sua-semana.html` — modelo do e-mail semanal (sintaxe de variáveis do Brevo). Ainda não usa o design system.
- `coletor/coletor.py` — busca votações da Câmara (API v2) e do Senado (API legada) e salva JSON. Validado contra as APIs reais em 23/11/2026 (semana 16–22/11 e outubro/2026). O que aprendemos:
  - A Câmara devolve no máximo 100 itens por página; o coletor segue o link `next`.
  - Muitas votações da Câmara são simbólicas (sem voto individual) e alguns registros ("Alteração do Regime de Tramitação") dão 404 no detalhe; ambos saem com `nominal: false`.
  - O Senado usa votos como `P-NRV` (presente, não votou) e `Presidente (art. 51 RISF)`; votações secretas não têm voto individual.
  - Um dia cheio da Câmara passa de 900 registros (16/12/2026). O coletor usa 4 conexões reaproveitadas: 1 a 18/12/2026 levou 2min25.
  - Na Câmara o `dataFim` é exclusivo; o coletor soma um dia.
  - **"Faltou":** a Câmara só lista quem votou. O coletor completa os 513 cruzando com os deputados em exercício na data e com a presença na sessão. No Senado vêm os 81.
  - **Decisão (Kathleen, 23/11/2026): tudo que não é voto aparece como "faltou"** (`voto = "falta"`). O detalhe fica em `falta_detalhe`, só para transparência: `nao_compareceu` (Câmara: sem presença na sessão; Senado: `NCom`), `nao_votou` (estava na sessão e não votou; Senado: `P-NRV`) e `ausencia_justificada` (Senado: `MIS`, `AP`, `LS`, `LP`…, código em `voto_oficial`). A API da Câmara não informa ausência justificada.
  - **Decisão (Kathleen, 31/12/2026): obstrução aparece separada de "faltou"** ("Entrou em obstrução", com a explicação ao lado). É exceção à regra acima e vale para todas as casas.
- `coletor/camara_sp.py` — **primeiro coletor municipal**: vereadores da Câmara Municipal de São Paulo (casa `cmsp`). Lê os XML diários `VOTACOES_DD_MM_AAAA.xml` e `PRESENCAS_DD_MM_AAAA.xml` em `splegispdarmazenamento.blob.core.windows.net/containersip` (dia sem sessão = 404). Validado em 10/12/2026 (1 a 9/12/2026: os 55 vereadores fecham em toda votação nominal). Presença: "Presente", em branco (ausente) ou "Licença" (ausência justificada). A maioria das votações é simbólica; nelas a Câmara às vezes lista quem pediu voto contrário (`votos_contrarios_declarados`). `coletor.py --casas camara,senado,cmsp,alesp` junta tudo.
- `coletor/comissoes_sp.py` — **presença dos vereadores de SP em audiências públicas e comissões** (lista `presencas` do JSON). A presença vem das páginas do SPLegis (`splegisconsulta.saopaulo.sp.leg.br/ReuniaoComissaoVotacao/ReuniaoPresenca`); o tema, do serviço `splegisws.saopaulo.sp.leg.br/ws/ws2.asmx`, que não informa quem foi. Validado em 31/12/2026 com o ano de 2026. **Só constam os integrantes de cada comissão**: a interface deve dizer "da comissão", e nunca contar falta de quem não é integrante. Célula vazia = não era integrante na data.
- `coletor/alesp.py` — **deputados estaduais de SP** (casa `alesp`): votos nominais e presença em plenário. A API `legis-api-portal-prd.al.sp.gov.br` lista as votações; o voto individual está num PDF de texto, lido sem IA e conferido com os totais do próprio PDF (`conferencia_ok`). Validado em 31/12/2026: as 19 votações nominais de 2026 fecham com 94 deputados. A presença do mês pode demorar (em 31/12, dezembro ainda não tinha saído): até lá a falta sai sem `falta_detalhe`, e é preciso recoletar. Votação sem quórum sai com `aprovada: null`. A API não é documentada e pode mudar.
- **Outras fontes locais testadas em 10/12/2026:** Câmara de Manaus (SAPL) e Querido Diário falham na conexão segura pelo proxy da sessão; o portal antigo de dados abertos da ALESP segue fora do ar (503), mas a API usada pelo site novo funciona (ver `alesp.py`); ALMG responde, votações ainda não localizadas; Câmara de BH, Florianópolis, ALESC e ALEAM sem dados abertos estruturados encontrados.
- `linguagem/` — pipeline de linguagem simples (passo 2). `simplificar.py` lê o JSON do coletor, busca a ementa oficial (Câmara `/proposicoes`, Senado `/materia`) e chama a API do Claude (`claude-sonnet-5-5`, saída em JSON estruturado, fallback de recusa ligado; ainda uma chamada por votação, falta passar para a Batch API). Gera `saida/revisao-*.md` para revisão humana e `saida/textos-*.json` com `revisado: false`. As regras de escrita ficam em `prompt_sistema.md` (é a metodologia pública: mudanças ali são decisão de produto). O script alerta quando os argumentos a favor e contra diferem mais de 20% em tamanho. Precisa de `ANTHROPIC_API_KEY` (variável de ambiente; segredos de rede não funcionam para hosts da Anthropic). **Ainda não foi rodado pela API**: só o contexto (`--sem-ia`) foi validado. **Decisão (Kathleen, 31/12/2026):** por enquanto sem chave de API; o Claude escreve os textos na conversa, no mesmo formato, com `pauta` e `resultado` a mais. Os 79 de 1 a 18/12/2026 foram escritos assim e aprovados pela Kathleen em 31/12/2026 (ficam fora do git). Depois da aprovação, a conferência nas fontes oficiais mudou 21 deles, aprovados por ela em 1º/1/2027 (todos com `revisado: true`); os 2 que faltavam (emendas do PLP 321/2026) foram completados em 1º/1/2027 com o texto das emendas e aprovados por ela no mesmo dia. Os 79 estão revisados. **Onde conferir:** o que era um "Requerimento" está em `/proposicoes/{id}/tramitacoes` da Câmara (o `simplificar.py` já busca, campo `pedido`); o texto integral dos projetos federais que passaram pelo Senado, em `legis.senado.leg.br/dadosabertos/processo/documento?idProcesso=`; projetos e leis de São Paulo, em `www.saopaulo.sp.leg.br/iah/fulltext/` (ex.: `projeto/PLO0001-2023.pdf`); os itens da pauta, em `ws2.asmx/PautaEstendidaSessaoPlenariaJSON?Chave=`; notícias oficiais da Câmara Municipal, em `www.saopaulo.sp.leg.br/wp-json/wp/v2/posts`. O texto das emendas da Câmara está em www.camara.leg.br (liberado no ambiente em 1º/1/2027): pegue `urlInteiroTeor` em `/proposicoes/{id da emenda}` e leia o PDF com `pdftotext`. Confira também o parecer às emendas e a redação final, porque o relator pode já ter incluído uma emenda que depois aparece como rejeitada (foi o caso da nº 3, de aviação). **Decisão (Kathleen, 31/12/2026):** toda explicação diz como era a regra antes (`como_era_antes`) e só então o que muda, inclusive nas votações de procedimento. Cuidados aprendidos: a ementa oficial pode estar desatualizada em relação ao texto votado (ex.: PEC 1/2025); a Câmara registra a votação na proposta principal mesmo quando vota uma apensada (`APENSADAS_VOTADAS`: PEC 26/2026 aparecia como PEC 287/2016); "Aprovado/Rejeitado o Requerimento" não diz qual era o pedido.
- `db/schema.sql` — esquema Supabase com RLS; guarda o mínimo; apagar o usuário apaga tudo.
- `docs/decisoes.md` — resumo das decisões.

## Como a atualização funciona (pipeline)
1. **Coleta (todo dia, de madrugada):** GitHub Actions agendado roda `coletor/coletor.py` e grava votações e votos novos no Supabase. Sem IA. Rodar diariamente também evita a pausa do Supabase gratuito (pausa após 1 semana sem atividade).
2. **Explicação (uma vez por votação, não por usuário):** para cada votação nova, a IA gera `frase_simples`, `o_que_muda`, `a_favor_diz`, `contra_diz` e `pauta`. Usar a Batch API (50% de desconto), pois nada precisa ser instantâneo.
   - Texto: **Claude Sonnet 5.5** (`claude-sonnet-5-5`) — qualidade e neutralidade importam.
   - Classificação de pauta: **Claude Haiku 5.5** (`claude-haiku-5-5`).
   - Instruções do prompt: linguagem para leigos, sem adjetivos, argumentos a favor e contra com o mesmo tamanho, nunca opinar.
3. **Revisão humana:** nada aparece no site sem `revisado = true`.
4. **Página Tô de olho e e-mail semanal:** montados por código (sem IA), cruzando quem a pessoa segue com as votações revisadas. Toda segunda a página é atualizada e o e-mail sai pelo Brevo.

## Custos estimados (piloto)
- Claude API: ~US$ 1–5/mês (cresce com o número de votações, não de usuários).
- Supabase, Vercel, GitHub Actions: plano gratuito.
- Domínio .com.br: ~R$ 40/ano.
- Maior custo real: tempo de revisão humana semanal.

## Próximos passos (em ordem)
1. Rodar o coletor com uma semana real e corrigir o que quebrar.
2. Pipeline de linguagem simples: IA gera frase, "o que muda", argumento a favor e contra; uma pessoa revisa (`revisado = true`) antes de publicar.
3. Classificar cada votação em uma pauta (metodologia pública).
4. Criar o projeto Supabase, rodar o schema, ligar o login por link mágico.
5. Transformar o protótipo em app real conectado ao banco, mantendo design e textos.
6. Job semanal (segunda, 8h) que atualiza a página Tô de olho e envia o e-mail de cada pessoa pelo Brevo; medir abertura do e-mail e retorno ao site.
7. Lista de espera e lançamento antes de 1º/2/2027 (posse do novo Congresso).

## Pendências fora do código
- Busca no INPI (classes 9, 38, 41, 42), domínio eaieleito.com.br, @eaieleito.
- Teste de compreensão com 5 pessoas leigas.
- Consulta jurídica: LGPD e direito eleitoral.
- Definir quem revisa os resumos toda semana.

## Regras inegociáveis
Apartidário; mesmo formato e peso visual para todos; toda informação com link para a fonte oficial; nunca guardar em quem a pessoa votou; nada de dinheiro de partido/candidato, anúncio político ou venda de dados.
