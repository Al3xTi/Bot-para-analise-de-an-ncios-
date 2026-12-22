# Bot 3 · Análise por plataforma · Máquina de Tráfego

Um dos três bots do projeto, cada um com uma função só:

| Bot | Função | Repositório |
| --- | --- | --- |
| 1. Criador de anúncios | cria os anúncios | Bot-criador-de-an-ncios- |
| 2. Radar de concorrentes | acompanha as marcas escolhidas | Bot-de-analise-de-an-ncios- |
| **3. Análise por plataforma** | **pesquisa um produto no mercado inteiro (Meta, Google, Mercado Livre, TikTok) e manda a fórmula dos destaques ao bot 1** | **este** |

O site deste bot é [`site/analise-por-plataforma.html`](site/analise-por-plataforma.html), que roda no claude.ai.
O código em Python abaixo ainda segue a lógica antiga (coleta por marca, de `concorrentes.json`) e será ajustado
para a busca por produto numa próxima etapa.

Coleta anúncios de concorrentes (Meta, Google, Mercado Livre), guarda uma foto diária de cada um,
ranqueia por um score de sinais públicos, estima a receita quando há vendidos, pede à IA a fórmula
dos vencedores e gera 3 versões Mormaii com roteiro no formato do motor de vídeo.

Também neste repositório:
- [`docs/relatorio.md`](docs/relatorio.md): relatório do projeto (fontes de dados, score, limites, melhorias planejadas)
- [`docs/maquina-de-criativos.md`](docs/maquina-de-criativos.md): os 8 tipos de criativo, regras da marca e motor de vídeo
- [`docs/referencias.md`](docs/referencias.md): anúncios da Mormaii no ar, vídeos que mais renderam, pastas de criativos e concorrentes
- [`site/`](site/): o site do bot 3, usado no claude.ai

## 1. Instalar (Windows, no terminal do VS Code)

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Abra o `.env` e preencha pelo menos `ANTHROPIC_API_KEY` para usar a IA.
No Mac ou Linux: `source .venv/bin/activate` e `cp .env.example .env`.

## 2. Testar sem nenhuma chave

```
python main.py exemplo
python main.py ranking
python main.py ver ex-marca-x
python main.py relatorio
```

O relatório sai em `saida/relatorio_AAAA-MM-DD.md` (abra no VS Code com Ctrl+Shift+V para ver formatado).
No VS Code, a aba "Executar e depurar" (Ctrl+Shift+D) já tem cada passo pronto para clicar.

## Site local para testar

```
python app.py
```

O navegador abre em http://127.0.0.1:5000 (no Windows, também dá para clicar duas vezes em `abrir_site.bat`,
ou escolher "Site local" na aba "Executar e depurar" do VS Code). No site você:

- vê o ranking com filtro por plataforma e a receita estimada;
- carrega os anúncios de exemplo, coleta os concorrentes ou adiciona um anúncio à mão ou por print (a IA preenche);
- abre um anúncio para ver o score por sinal, registrar os sinais do dia e o histórico;
- pede a análise da IA e as 3 versões Mormaii (os roteiros JSON vão para `saida/`);
- gera o relatório e edita o produto e a oferta usados na geração.

O site usa o mesmo banco dos comandos abaixo: o que você fizer num aparece no outro.
Para parar o site, aperte Ctrl+C no terminal.

## 3. Testar a IA

```
python main.py analisar --top 3
python main.py gerar --top 1
```

`gerar` cria um arquivo `saida/roteiro_<id>_A.json` (e B, C) por versão, no formato que o motor de vídeo lê.

## 4. Coletar concorrentes de verdade

1. Edite `concorrentes.json`:
   - `meta_url`: link da Biblioteca de Anúncios filtrado pela página do concorrente, país BR.
   - `google_advertiser_id`: o código `AR...` da URL do Google Ads Transparency Center.
   - `ml_itens`: IDs `MLB...` dos produtos dele no Mercado Livre.
2. Preencha no `.env` as chaves das fontes que for usar (`APIFY_TOKEN`, `SERPAPI_KEY`, `ML_ACCESS_TOKEN`).
3. Rode `python main.py coletar --debug --limite 10` e confira se os campos vieram certos.

Cada fonte muda o formato sem aviso. Se uma delas parar de trazer dados, o `--debug` mostra a resposta
bruta e a função `normalizar()` do arquivo em `bot/coletores/` é o lugar para ajustar.

## 5. Rodar todo dia

`python main.py diario` faz coleta, análise dos novos vencedores, versões do melhor e relatório.
No Windows, agende o `rodar_diario.bat` no Agendador de Tarefas (diariamente, às 6h por exemplo).
O histórico só fica bom depois de algumas semanas de coleta: é ele que mostra tempo no ar e variações.

## Comandos

| Comando | O que faz |
| --- | --- |
| `exemplo` | carrega 3 anúncios fictícios |
| `coletar [--debug] [--limite N]` | coleta os concorrentes de `concorrentes.json` |
| `adicionar --empresa ... --plataforma ... --descricao ...` | cadastra um anúncio à mão |
| `registrar <id> [--pausado] [--variacoes N] [--vendidos N]` | registra os sinais de hoje |
| `ranking [--top N]` | ranking por score |
| `ver <id>` | detalhe, score por sinal, histórico e análise |
| `analisar [<id>] [--top N] [--minimo 70] [--refazer]` | IA tira a fórmula |
| `gerar [<id>] [--top N] [--refazer]` | IA cria 3 versões Mormaii |
| `relatorio` | relatório em Markdown |
| `diario` | rotina completa |
| `remover <id>` | apaga o anúncio e o histórico |

O `<id>` pode ser só o começo do id (ex.: `ex-marca-x` ou `meta-1234`).

## Score

| Sinal | Pontos |
| --- | --- |
| No ar há mais de 30 dias (14 a 30: +20) | +40 |
| 3 ou mais variações (2: +10) | +25 |
| Mais de uma plataforma | +20 |
| Ainda ativo | +15 |

Os pesos ficam em `bot/score.py`. Calibre comparando com as campanhas da Mormaii, onde o resultado real é conhecido.

## Limites

- Nenhuma plataforma mostra gasto ou vendas de anúncios de terceiros no Brasil: o ranking é uma estimativa.
- Raspar bibliotecas de anúncios pode violar os termos das plataformas; por isso os coletores usam serviços pagos.
- O TikTok não tem biblioteca pública de anúncios brasileiros: cadastre à mão o que achar no Creative Center.
- A geração copia só a estrutura dos vencedores, nunca texto, imagem, pessoas ou marca do concorrente.

## Estrutura

```
main.py                 comandos
app.py                  site local (Flask), com templates/ e static/
bot/db.py               banco SQLite em dados/bot.db
bot/score.py            score e receita estimada
bot/ia.py               análise e geração com a API do Claude
bot/relatorio.py        relatório em Markdown
bot/coletores/          meta.py (Apify), google.py (SerpApi), mercadolivre.py
concorrentes.json       quem monitorar
produto.json            produto e oferta Mormaii usados na geração
```
