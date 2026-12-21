"""Meta (Facebook/Instagram) via Apify.

A API oficial da Biblioteca de Anúncios, no Brasil, só devolve anúncios políticos e de causas
sociais. Para anúncios comerciais, este coletor usa o ator "apify/facebook-ads-scraper",
que lê a Biblioteca de Anúncios pública. Precisa de APIFY_TOKEN no .env (plano pago da Apify).

Na configuração do concorrente, informe "meta_url": o link da Biblioteca de Anúncios já
filtrado pela página do concorrente, por exemplo:
https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=BR&view_all_page_id=123456
"""
import os
from collections import Counter
from datetime import datetime, timezone

import requests

from . import id_estavel, primeiro

ATOR = os.getenv("APIFY_ATOR_META", "apify~facebook-ads-scraper")


def _data(v):
    if not v:
        return None
    if isinstance(v, (int, float)):
        return datetime.fromtimestamp(v, tz=timezone.utc).date().isoformat()
    return str(v)[:10]


def normalizar(item: dict, empresa: str) -> dict:
    snap = item.get("snapshot") or {}
    corpo = primeiro(snap, "body.text", "body") or primeiro(item, "adCreativeBody", "ad_creative_bodies", "text", padrao="")
    if isinstance(corpo, list):
        corpo = corpo[0] if corpo else ""
    titulo = primeiro(snap, "title", "link_title") or ""
    cta = primeiro(snap, "cta_text") or ""
    formato = primeiro(snap, "display_format") or ""
    descricao = " · ".join(x for x in (formato, titulo, str(corpo)[:400], f"Botão: {cta}" if cta else "") if x)
    plataformas = primeiro(item, "publisherPlatform", "publisher_platform", "publisher_platforms", padrao=[])
    ad_id = str(primeiro(item, "adArchiveID", "ad_archive_id", "id", padrao="")) or id_estavel(empresa, descricao)
    midia = primeiro(snap, "videos.0.video_sd_url", "images.0.original_image_url") or ""
    return {
        "id": "meta-" + ad_id,
        "empresa": empresa,
        "plataforma": "Meta",
        "descricao": descricao or "(sem texto)",
        "inicio": _data(primeiro(item, "startDate", "start_date", "ad_delivery_start_time")),
        "ativo": bool(primeiro(item, "isActive", "is_active", padrao=True)),
        "plataformas": len(plataformas) if isinstance(plataformas, list) else 1,
        "variacoes": int(primeiro(item, "collationCount", "collation_count", padrao=1) or 1),
        "link": primeiro(snap, "link_url", padrao="") or "",
        "midia_url": midia,
        "preco": 0,
        "vendidos": None,
    }


def coletar(concorrente: dict, limite: int = 50, debug: bool = False) -> list[dict]:
    url = concorrente.get("meta_url")
    if not url:
        return []
    token = os.getenv("APIFY_TOKEN")
    if not token:
        print("  [meta] APIFY_TOKEN não definido: pulando.")
        return []
    resp = requests.post(
        f"https://api.apify.com/v2/acts/{ATOR}/run-sync-get-dataset-items",
        params={"token": token},
        json={"startUrls": [{"url": url}], "resultsLimit": limite},
        timeout=600,
    )
    resp.raise_for_status()
    itens = resp.json()
    if debug and itens:
        print("  [meta] exemplo bruto:", str(itens[0])[:1500])
    ads = [normalizar(i, concorrente["nome"]) for i in itens]
    # Anúncios com o mesmo texto contam como variações uns dos outros
    contagem = Counter(a["descricao"] for a in ads)
    for a in ads:
        a["variacoes"] = max(a["variacoes"], contagem[a["descricao"]])
    return ads
