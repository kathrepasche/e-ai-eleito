# Decisões de produto

Documento completo de produto: https://claude.ai/artifact/YWqV3RJvghH5hV94gTSmV5
Identidade visual (canvas): https://claude.ai/artifact/Bn3hd8Rknhce1jXnygiqnp

## Marca
- Nome: **E aí, Eleito?** (nome curto no ícone: "Eleito").
- Conceito visual "Depois do FIM": tela da urna com FIM riscado e balão "E aí?".
- Área principal do app: **Tô de olho**. Botão de seguir: **Ficar de olho**; deixar de seguir: **Tirar o olho**.
- Paleta: azul-tinta #3B3486, amarelo marca-texto #F5C544, grafite #1B1B1F, cinza #5A5A66, papel #F7F5F0.
- Tipografia: Space Grotesk (títulos) e Inter (texto).
- Sem verde/vermelho para votos: mesma cor, formas diferentes.

## Votos
- Tudo que não é voto aparece como **"faltou"**: não compareceu, estava na sessão e não votou, ou ausência justificada (missão, licença). O motivo fica guardado nos dados (`falta_detalhe`), mas o app mostra "faltou" (decisão de 23/11/2026).

## Canais
- Primeira versão pública: só o site, com São Paulo e sem conta. O e-mail semanal vem em seguida (decisão de 01/01/2027).
- Site + e-mail semanal (Brevo). Lançar só com o site foi avaliado e descartado (24/11/2026). WhatsApp e SMS avaliados e descartados nesta fase.
- Acesso sem senha por link mágico; sessão longa; dados no servidor.

## Cargos
- Todos os cargos no MVP (decisão de 28/11/2026): vereador, prefeito, deputado estadual, governador, deputado federal, senador e presidente (presidente como sugestão).
- Executivos mostram decisões (sanções, vetos, decretos); legislativos mostram votos e presença, inclusive em audiências e comissões quando a fonte registrar.
- A cobertura local cresce por cidade e estado, conforme as fontes de dados; a interface avisa onde ainda não há dados.

## Modo eleição ("Fica ou troca?")
- Balanço do mandato, formulário com votações reais e comparativo de até 3 nomes.
- Respostas só no aparelho, nunca somadas, sem ranking nem recomendação.
- Parecer de advogado eleitoral antes de 2028.

## Pendências
- [ ] Busca de marca no INPI (classes 9, 38, 41, 42), domínio eaieleito.com.br e @eaieleito
- [x] Validar o coletor com uma semana real (23/11/2026)
- [ ] Teste de compreensão com 5 pessoas leigas
- [ ] Consulta jurídica (LGPD e direito eleitoral)
