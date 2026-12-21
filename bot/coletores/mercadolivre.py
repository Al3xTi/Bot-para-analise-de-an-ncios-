"""Mercado Livre: preço e vendidos dos produtos dos concorrentes.

Na configuração do concorrente, informe "ml_itens": a lista de IDs de anúncio
(ex.: "MLB1234567890", aparece no link do produto).

O coletor consulta a API pública de itens. O Mercado Livre vem restringindo campos e
pedindo autenticação; se a resposta vier sem "sold_quantity" ou com erro 403, defina
ML_ACCESS_TOKEN no .env (token de um app seu em developers.mercadolivre.com.br) ou registre
os vendidos à mão com:  python main.py registrar <id> --vendidos 1200
"""
import os

import requests

from . import primeiro


def coletar(concorrente: dict, limite: int = 50, debug: bool = False) -> list[dict]:
    itens = concorrente.get("ml_itens") or []
    if not itens:
        return []
    headers = {}
    if os.getenv("ML_ACCESS_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["ML_ACCESS_TOKEN"]
    ads = []
    for item_id in itens[:limite]:
        try:
            r = requests.get(f"https://api.mercadolibre.com/items/{item_id}", headers=headers, timeout=30)
            if r.status_code in (401, 403):
                print(f"  [mercadolivre] {item_id}: acesso negado. Defina ML_ACCESS_TOKEN ou registre à mão.")
                continue
            r.raise_for_status()
            d = r.json()
        except requests.RequestException as e:
            print(f"  [mercadolivre] {item_id}: {e}")
            continue
        if debug:
            print("  [mercadolivre] exemplo bruto:", str(d)[:1500])
        vendidos = primeiro(d, "sold_quantity")
        ads.append({
            "id": "ml-" + item_id,
            "empresa": concorrente["nome"],
            "plataforma": "Mercado Livre",
            "descricao": f"Produto: {d.get('title', item_id)}",
            "inicio": str(d.get("date_created", ""))[:10] or None,
            "ativo": d.get("status", "active") == "active",
            "plataformas": 1,
            "variacoes": len(d.get("variations") or []) or 1,
            "link": d.get("permalink", ""),
            "midia_url": primeiro(d, "thumbnail", padrao="") or "",
            "preco": float(d.get("price") or 0),
            "vendidos": int(vendidos) if vendidos is not None else None,
        })
    return ads
