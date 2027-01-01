# Ícones de assunto

Os ícones de assunto dizem do que se trata uma votação antes da leitura: saúde, educação, transporte.

**Quando usar.** À esquerda de cada voto, nos filtros por pauta, na escolha de pautas do cadastro e na lista do que cada cargo faz.

**Quando não usar.** Para dizer como a pessoa votou (use `.ee-voto`). Nunca sozinhos, sem rótulo.

## Como usar

Os desenhos estão em `site/visual.js`: `I('saude')` devolve o ícone; `assunto('saude')`, o ícone no quadrado; `icoPauta('Saúde')`, o nome do ícone da pauta. Votação sem pauta usa o martelo (`geral`).

São Material Symbols Outlined, peso 400 (licença Apache 2.0), embutidos em SVG.

## Boas práticas

- Uma cor só para todas as pautas: nenhuma pauta vale mais que outra.
- O mesmo ícone sempre para a mesma pauta, em todas as telas e no e-mail.
- `aria-hidden="true"` no ícone; quem lê a tela ouve o rótulo.

## Tokens

`t-brand-subtle`, `t-brand`, `r-md`, `c-h-md`, `icon-lg`.
