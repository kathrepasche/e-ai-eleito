# Ilustrações

As ilustrações dão respiro e fazem o trabalho de uma frase: que cargo é este, por que está vazio, o que vem a seguir.

**Quando usar.** No título de cada cargo, em vazios, no aviso de silêncio, em "dados em breve" e em explicações de passo a passo. No máximo uma por bloco.

**Quando não usar.** Para representar um político ou um partido, ou para comentar um voto.

## Tipos

| Nome | Onde |
| --- | --- |
| `pref`, `ver`, `gov`, `est`, `dep`, `sen`, `pres` | Prédio de cada cargo |
| `olho`, `pautas`, `carta` | Como funciona; `carta` também no fim do cadastro |
| `espia` | Cargo sem ninguém no radar |
| `silencio` | Aviso de silêncio |
| `breve` | Dados em breve |
| `troca` | Modo eleição |

No Congresso, a cúpula amarela mostra a casa: voltada para baixo é o Senado; voltada para cima, a Câmara.

## Boas práticas

- Pessoas são silhuetas iguais, sem gênero, cor de pele ou roupa.
- Nada de cores de partido nem das teclas reais da urna.
- Só tokens (classes `il-*`), para acompanhar o tema escuro.
- Sempre `aria-hidden="true"`: o texto ao lado já diz tudo.

Use `ilustra('espia')`, de `site/visual.js`.
