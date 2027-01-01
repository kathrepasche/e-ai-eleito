# Card do político

O card do político resume, na página Tô de olho, o que um político fez na semana nas pautas da pessoa.

**Quando usar.** Um card por político acompanhado, dentro da seção do cargo dele.

**Quando não usar.** Para o histórico completo, use o perfil do político. Para comparar políticos, use a tabela comparativa (`.tr-table`).

## Anatomia

1. **Topo**: avatar com iniciais (`.tr-avatar`), nome em `t-font-display`, cargo, partido e UF em `t-fg-3`, botão de três pontinhos com o menu de opções (`.tr-menu`).
2. **Resumo**: uma frase com o número que importa em negrito.
3. **Itens**: ícone de voto, data e pauta, e a frase em linguagem simples.
4. **Aviso de silêncio** (`.ee-silencio`), quando houver.
5. **Menu de opções**: "Histórico", "Cobrar", "O que faz" e, depois de um separador, "Tirar o olho". Fica fechado até a pessoa tocar nos três pontinhos.

## Celular e computador

No celular, o card é vertical. No computador (acima de 900 px), há um card por linha, em duas colunas: faltas e "Como votou" à esquerda, "Nessa semana" à direita. A frase com o total de votações e as bolinhas só aparecem no celular.

## Boas práticas

**Todos os cards têm o mesmo formato e o mesmo peso visual**, de qualquer partido ou cargo.

**Escreva o fato, não o julgamento.** "Faltou à votação", nunca "deputada faltosa".

**Mostre só as pautas que a pessoa escolheu.** Sem votações nas pautas dela, diga isso: "Nenhuma votação das suas pautas nesta semana".

## Conteúdo

Itens do menu: "Histórico", "Cobrar", "O que faz", "Tirar o olho". Para o presidente, "Todas as decisões" no lugar de "Histórico".

## Acessibilidade

O botão de três pontinhos leva `aria-label="Opções de [nome]"`, `aria-haspopup="menu"` e `aria-expanded`. O menu abre com Enter, espaço ou setas, e fecha com Esc, Tab ou clique fora. O card é um `<article>` com o nome como título.

## Tokens

`t-surface-raised`, `t-border-subtle`, `r-lg`, `sp-500`, `t-font-display`, `t-fg-3`.
