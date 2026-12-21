# Máquina de criativos: base de referências (Mormaii)

## Fonte

62 criativos da Mormaii Jiu-Jitsu (pastas Geral, Rayron, Surf Pro): 33 estáticos de feed (os stories são as mesmas artes em 9:16) e 29 vídeos 9:16 de 5 a 32 s.

## 8 tipos de criativo

1. Lifestyle "Mar e tatame": marca, CTA suave
2. Oferta sazonal: "Ano novo. Kimono novo." + 10x sem juros / 10% Pix / frete grátis
3. Raio X do produto: callouts técnicos, linha neon, montagem peça a peça
4. Escolha a cor: "Azul? Branco? Preto?" + card com as 3 cores
5. Origem e fábrica: fio → corte → costura → tatame
6. Narrativa de atleta
7. UGC / depoimento: faixa preta falando para o celular, legenda palavra a palavra
8. Motion simples: foto + caixa turquesa ("Sinta o jiu-jitsu")

## Regras

- Headline com 2 frases curtas paralelas, em fonte condensada itálica caixa alta; destaque em turquesa sobre azul-marinho
- Vídeo: gancho (0–2 s) → 1 ideia por corte → prova → card final de oferta (2–4 s)
- Provas: trançado 420 g/m², 100% algodão, gola em EVA, calça ripstop, bordado nos ombros, reforços, feito no Brasil
- Campos do briefing: tipo, referência, formato, produto/cor, gancho, headline, roteiro, prova, oferta, CTA, legenda, prompt visual, variações A/B

## Motor de vídeo

O motor gera vídeos novos remontando cenas dos vídeos prontos.

- Os 29 vídeos foram cortados em 195 cenas; 130 entram no catálogo (surf, treino, atleta, modelo, close, fábrica, produto 3D, infantil, UGC, cards finais).
- O renderizador transforma um roteiro JSON (cena, trecho, duração, texto, destaque, card final) num MP4 1080x1920, com texto novo em Barlow Condensed itálico e card final com oferta e CTA.
- O comando `python main.py gerar` deste repositório grava roteiros nesse formato em `saida/roteiro_<id>_A.json` (e B, C).

## Gerar a partir de concorrente

A partir de um anúncio vencedor de concorrente, o bot extrai a fórmula (gancho, estrutura, oferta, prova) e gera 3 versões Mormaii como teste A/B/C. Copia só a estrutura, nunca texto, imagem, pessoas ou marca do concorrente.

## Pendências

O áudio dos vídeos não foi transcrito. Falta confirmar o produto e a oferta vigente, e não há métricas de performance por criativo.
