"""Coletores de anúncios.

Cada coletor recebe a configuração de um concorrente e devolve uma lista de dicionários
no formato padrão do bot:

{"id", "empresa", "plataforma", "descricao", "inicio", "variacoes", "plataformas",
 "link", "preco", "ativo", "midia_url", "vendidos"}

As fontes mudam o formato sem aviso. Se um coletor parar de trazer dados, rode com
--debug para ver a resposta bruta e ajuste a função normalizar() do arquivo.
"""
import hashlib


def id_estavel(*partes) -> str:
    return hashlib.sha1("|".join(str(p) for p in partes).encode()).hexdigest()[:16]


def primeiro(d: dict, *chaves, padrao=None):
    """Devolve o primeiro valor não vazio entre várias chaves possíveis (inclusive 'a.b')."""
    for chave in chaves:
        v = d
        for parte in chave.split("."):
            if isinstance(v, dict):
                v = v.get(parte)
            elif isinstance(v, list) and parte.isdigit():
                v = v[int(parte)] if int(parte) < len(v) else None
            else:
                v = None
        if v not in (None, "", []):
            return v
    return padrao
