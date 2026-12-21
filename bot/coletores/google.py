"""Google via Transparency Center, usando o SerpApi (engine google_ads_transparency_center).

Precisa de SERPAPI_KEY no .env. Na configuração do concorrente, informe "google_advertiser_id"
(o código que começa com AR..., visível na URL do Transparency Center:
https://adstransparency.google.com/advertiser/AR0123...).
"""
import os

import requests

from . import id_estavel, primeiro


def _data(v):
    if not v:
        return None
    if isinstance(v, (int, float)):
        from datetime import datetime, timezone
        return datetime.fromtimestamp(v, tz=timezone.utc).date().isoformat()
    return str(v)[:10]


def normalizar(item: dict, empresa: str) -> dict:
    formato = primeiro(item, "format", padrao="")
    titulo = primeiro(item, "title", "headline", padrao="")
    texto = primeiro(item, "snippet", "description", "text", padrao="")
    descricao = " · ".join(x for x in (formato, titulo, texto) if x) or "(criativo sem texto)"
    cid = str(primeiro(item, "ad_creative_id", "creative_id", "id", padrao="")) or id_estavel(empresa, descricao)
    fim = _data(primeiro(item, "last_shown", "last_shown_datetime"))
    return {
        "id": "google-" + cid,
        "empresa": empresa,
        "plataforma": "Google",
        "descricao": descricao,
        "inicio": _data(primeiro(item, "first_shown", "first_shown_datetime")),
        "fim": fim,
        "ativo": True,
        "plataformas": 1,
        "variacoes": 1,
        "link": primeiro(item, "details_link", "link", padrao="") or "",
        "midia_url": primeiro(item, "image", "thumbnail", padrao="") or "",
        "preco": 0,
        "vendidos": None,
    }


def coletar(concorrente: dict, limite: int = 50, debug: bool = False) -> list[dict]:
    adv = concorrente.get("google_advertiser_id")
    if not adv:
        return []
    chave = os.getenv("SERPAPI_KEY")
    if not chave:
        print("  [google] SERPAPI_KEY não definida: pulando.")
        return []
    resp = requests.get("https://serpapi.com/search", params={
        "engine": "google_ads_transparency_center", "advertiser_id": adv,
        "region": "2076",  # Brasil
        "num": min(limite, 100), "api_key": chave,
    }, timeout=120)
    resp.raise_for_status()
    dados = resp.json()
    itens = dados.get("ad_creatives") or dados.get("ads") or []
    if debug and itens:
        print("  [google] exemplo bruto:", str(itens[0])[:1500])
    return [normalizar(i, concorrente["nome"]) for i in itens[:limite]]
