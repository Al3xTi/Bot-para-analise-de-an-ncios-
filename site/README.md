# Radar de anúncios Mormaii (site do claude.ai)

`bancada.html` é a página usada para testar o bot no claude.ai: coleta manual, por print ou busca na web
com IA; registro diário de sinais; ranking por score e receita estimada; análise e 3 versões Mormaii com IA.

A página usa os recursos do claude.ai (`claude.use("db")` para salvar e `claude.use("sample")` para a IA).
Aberta fora do claude.ai, ela funciona só em memória (os dados somem ao fechar) e sem IA.
Para uma versão independente, troque essas duas chamadas por uma API própria (por exemplo, um servidor
que leia o mesmo banco do bot em Python).
