# Máquina de tráfego: bot 3 · Análise por plataforma

Relatório do projeto · 18/12/2026

> Nota de 22/12/2026: este relatório é de 18/12, quando o bot ainda fazia o papel de radar de concorrentes. Hoje essa função é do bot 2; o bot 3 pesquisa um produto no mercado inteiro, por plataforma.

## Resumo

O bot consegue ranquear os anúncios de concorrentes que estão rendendo mais, mas só por estimativa. Nenhuma plataforma divulga gasto, vendas ou retorno de anúncios de terceiros no Brasil.

A estimativa junta sinais públicos: tempo no ar, número de variações, presença em várias plataformas e, no Mercado Livre, a velocidade de vendas do produto anunciado. Os anúncios vencedores viram briefings e vídeos da Mormaii que copiam só a fórmula, nunca o conteúdo.

Próximo passo: um MVP só no Meta, com 5 a 10 concorrentes, calibrando o score com as campanhas da própria Mormaii.

## O que dá para coletar em cada plataforma

Só o Mercado Livre mostra um sinal de venda público. Nas outras, o bot vê o anúncio, mas nenhum número de desempenho.

| Plataforma | O que é público | Desempenho visível | Como coletar |
| --- | --- | --- | --- |
| Meta | A Biblioteca de Anúncios mostra os anúncios comerciais ativos. A API oficial, no Brasil, só devolve anúncios políticos e de causas sociais. | Nenhum: só texto, criativo, datas e posicionamentos | Raspagem da biblioteca ou serviço pago (Apify, SerpApi) |
| Google | Transparency Center, busca por anunciante | Nenhum | Serviço pago (SerpApi, Apify). A base pública no BigQuery tem acesso instável |
| TikTok | A biblioteca oficial cobre só UE, Suíça e Reino Unido. A API exige pedido aprovado | Alcance, só para anúncios europeus | Creative Center (anúncios em alta) como complemento |
| Mercado Livre | Página do produto: preço, posição na busca, faixa de vendidos, avaliações, selo de patrocinado | Faixa de vendidos do produto | Coleta diária. A API de Product Ads mostra só as suas campanhas |

As contas da própria Mormaii são a exceção: a Marketing API do Meta, a Google Ads API e o Product Ads do Mercado Livre dão métricas reais (CTR, CPA, ROAS, vendas).

Fontes: [Meta Ad Library API, campos e cobertura](https://www.shortsintel.com/guides/meta-ad-library-api) · [TikTok Commercial Content Library](https://support.tiktok.com/en/account-and-privacy/personalized-ads-and-data/commercial-content-library) · [Product Ads do Mercado Livre](https://developers.mercadolivre.com.br/pt-br/product-ads-leitura) · [Transparency Center no BigQuery](https://discuss.google.dev/t/querying-public-google-ads-transparency-center-table-doesnt-show-all-the-needed-data/177804)

## Como o bot funciona

1. **Coleta diária.** Busca nas bibliotecas de anúncios e no Mercado Livre tudo o que cada concorrente cadastrado está anunciando.
2. **Histórico no banco.** Guarda uma "foto" de cada anúncio por dia. Com 30 dias de fotos, dá para ver o que continua no ar, o que saiu e o que ganhou novas versões.
3. **Score de vencedor.** Nota de 0 a 100 para cada anúncio.
4. **Análise com IA.** Os anúncios com nota acima de 70 vão para a IA, que preenche uma ficha: gancho, oferta, formato, tipo de criativo e prova.
5. **Relatório e briefing.** Lista dos vencedores, padrões encontrados e versões prontas para a máquina de criativos.

Quando um criativo inspirado num concorrente vai ao ar, as métricas reais dele voltam para o bot e calibram o score.

## Como estimar quais anúncios rendem mais

Rendimento estimado = receita gerada pelo produto no período ÷ investimento estimado no anúncio.

- **Investimento estimado:** anúncio que fica muito tempo no ar e ganha várias versões está recebendo verba.
- **Receita estimada:** no Mercado Livre, a foto diária dos vendidos mostra a velocidade de venda.
- **Efeito do anúncio:** o bot liga cada anúncio ao produto e verifica se as vendas aceleraram depois que ele entrou no ar.

| Sinal | Pontos |
| --- | --- |
| No ar há mais de 30 dias (14 a 30: +20) | +40 |
| 3 ou mais variações (2: +10) | +25 |
| Mais de uma plataforma | +20 |
| Ainda ativo hoje | +15 |

Onde a estimativa é fraca: empresas que vendem só no próprio site, vários anúncios para o mesmo produto ao mesmo tempo e datas comemorativas.

## Geração de anúncios parecidos

Cada vencedor vira 3 versões Mormaii que reaproveitam a fórmula (gancho, estrutura, oferta, prova) e nada do conteúdo. Cada versão muda uma coisa só (gancho, oferta ou primeira cena), formando um teste A/B/C.

## Limites e riscos

- Raspar as bibliotecas de anúncios pode violar os termos das plataformas; para uso comercial, use os serviços pagos.
- APIs e páginas mudam sem aviso; os coletores precisam de manutenção.
- O TikTok não tem biblioteca pública de anúncios brasileiros.
- O ranking é uma estimativa; só a calibração com as campanhas da Mormaii diz o quanto confiar nele.

## Melhorias planejadas

1. Coletor rodando num servidor, todos os dias.
2. Site e bot no mesmo banco online.
3. Baixar a mídia de cada anúncio para análise de imagem e vídeo.
4. Variações detectadas por semelhança de imagem.
5. Score contínuo em vez de degraus.
6. Peso para escalada recente (novas variações na última semana).
7. Calibração com CTR e ROAS reais da Mormaii.
8. Análise semanal comparando os vencedores.
9. Versões gerando MP4 direto no motor de vídeo.
10. Checagem automática de cópia e de números inventados.
11. Filtros, alertas e miniaturas no site.
