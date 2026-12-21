"""Análise de anúncios e geração de versões Mormaii com a API do Claude."""
import json
import os

from .score import dias_no_ar, score

TIPOS = [
    'Lifestyle "Mar e tatame"', "Oferta sazonal", "Raio X do produto", "Escolha a cor",
    "Origem e fábrica", "Narrativa de atleta", "UGC / depoimento", "Motion simples",
]

REGRAS_MARCA = """Regras da marca Mormaii Jiu-Jitsu:
- Headline em 2 linhas curtas paralelas (2 a 4 palavras cada), caixa alta.
- Vídeo 9:16 de 10 a 18 s: gancho forte em 0-2 s, 1 ideia por cena, uma prova, card final de 2-4 s com oferta e CTA.
- Texto na tela de até 5 palavras por cena; funciona sem som.
- Cenas disponíveis no catálogo: surf, treino, atleta, modelo, close do tecido, fábrica, produto 3D, infantil, UGC, card final.
- Nunca invente números, prêmios ou depoimentos de pessoas reais. Em UGC use [nome].
- O que mais rendeu na Mormaii (dez/2026): faixa preta falando para a câmera ("Tô aqui testando o kimono Surf Pro"),
  ficha falada (tecido 420 g, calça ripstop, gola trançada, modelagem certa, dentro das regras da federação) e oferta no fim.
- Território da marca: o jiu-jitsu que vem do mar (surf, natureza, Garopaba, desde 1979). Nenhum concorrente usa isso."""


def _cliente():
    try:
        import anthropic
    except ImportError as e:
        raise SystemExit("Instale as dependências: pip install -r requirements.txt") from e
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise SystemExit("Defina ANTHROPIC_API_KEY no arquivo .env para usar a IA.")
    return anthropic.Anthropic()


def _perguntar(prompt: str, max_tokens: int = 2000) -> dict:
    cliente = _cliente()
    resp = cliente.messages.create(
        model=os.getenv("MODELO", "claude-sonnet-5-5"),
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    texto = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    a, b = texto.find("{"), texto.rfind("}")
    if a < 0 or b < a:
        raise ValueError("A IA não devolveu JSON: " + texto[:200])
    return json.loads(texto[a:b + 1])


def ler_print(imagem: bytes, tipo_midia: str = "image/jpeg") -> dict:
    """Lê o print de um anúncio e devolve os campos para cadastro."""
    import base64
    cliente = _cliente()
    resp = cliente.messages.create(
        model=os.getenv("MODELO", "claude-sonnet-5-5"),
        max_tokens=800,
        messages=[{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": tipo_midia,
                                         "data": base64.b64encode(imagem).decode()}},
            {"type": "text", "text": 'Esta imagem é um anúncio de um concorrente de uma marca de kimonos de jiu-jitsu. '
             'Responda só JSON: {"empresa": "marca anunciante ou vazio", "plataforma": "Meta, Google, TikTok ou Mercado Livre", '
             '"descricao": "formato, o que aparece, texto principal, oferta e botão, em 1 a 3 frases", "preco": número ou null}'},
        ]}],
    )
    texto = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    a, b = texto.find("{"), texto.rfind("}")
    if a < 0 or b < a:
        raise ValueError("A IA não devolveu JSON.")
    return json.loads(texto[a:b + 1])


def analisar(ad: dict) -> dict:
    lista = "; ".join(f"{i + 1}. {t}" for i, t in enumerate(TIPOS))
    prompt = f"""Você analisa anúncios de concorrentes para a Mormaii Jiu-Jitsu (kimonos).
Anúncio: empresa {ad['empresa']}, plataforma {ad['plataforma']}, {dias_no_ar(ad)} dias no ar,
{ad.get('variacoes')} variações, em {ad.get('plataformas')} plataformas.
Descrição: {ad['descricao']}

Classifique num destes tipos: {lista}.
Extraia a fórmula de forma genérica, sem copiar frases da marca.
Responda só JSON:
{{"tipo": 1-8, "gancho": "como prende nos primeiros segundos", "estrutura": "ordem das partes",
"oferta": "como a oferta aparece", "prova": "que prova usa", "porque": "1 frase: por que tende a funcionar"}}"""
    j = _perguntar(prompt, 1200)
    j["tipo"] = min(8, max(1, int(j.get("tipo") or 1)))
    j["tipo_nome"] = TIPOS[j["tipo"] - 1]
    return j


def gerar_versoes(ad: dict, ficha: dict | None, produto: dict) -> list[dict]:
    formula = (f"Fórmula: gancho {ficha['gancho']}; estrutura {ficha['estrutura']}; "
               f"oferta {ficha['oferta']}; prova {ficha['prova']}.") if ficha else \
        "Extraia a fórmula (gancho, estrutura, oferta, prova) antes de criar."
    prompt = f"""Você é o diretor de criação da Mormaii Jiu-Jitsu. Um anúncio de concorrente está rendendo bem
(score {score(ad)}/100).
Anúncio: {ad['descricao']}
{formula}

Crie exatamente 3 anúncios de vídeo 9:16 da Mormaii com a MESMA fórmula e conteúdo 100% Mormaii:
não copie frases, slogans, pessoas, imagens nem a marca do concorrente.
Cada versão muda uma coisa só (A: gancho, B: oferta, C: primeira cena).

Produto: {produto['produto']}
Detalhes e provas: {produto['detalhes']}
Oferta vigente: {produto['oferta']}
Use só essas provas e essa oferta.

{REGRAS_MARCA}

Responda só JSON:
{{"versoes": [{{"rotulo": "Versão A · ...", "muda": "o que muda", "gancho": "texto dos 0-2 s",
"headline": ["LINHA 1", "LINHA 2"],
"roteiro": [{{"cena": "categoria do catálogo", "trecho": "0-2s", "duracao": 2, "texto": "TEXTO NA TELA", "destaque": "palavra ou null"}}],
"card_final": {{"duracao": 3, "oferta": "...", "cta": "..."}},
"legenda": "1 a 2 frases"}}]}}"""
    return _perguntar(prompt, 3000).get("versoes", [])[:3]
