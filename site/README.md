# Análise por plataforma (site do claude.ai)

`analise-por-plataforma.html` é o site do bot 3. A pessoa pesquisa um produto (ex.: kimono), abre a busca em cada
plataforma, envia prints e a IA lê os dados de cada anúncio. Cada plataforma tem o próprio ranking e mostra o tipo
de dado: venda real (Mercado Livre), dado parcial (TikTok) ou estimativa (Meta e Google). Também lê links:
pelo próprio endereço, pelo texto da página colado ou por busca na web (com fontes). O botão "Enviar fórmula
ao Criador" copia a fórmula para colar no bot 1.

A página usa os recursos do claude.ai (`claude.use("db")` para salvar e `claude.use("sample")` para a IA).
Aberta fora do claude.ai, ela funciona só em memória e sem IA.
