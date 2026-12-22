"""Score de vencedor e receita estimada.

Regra inicial (ajuste os pesos em PESOS conforme calibrar com as campanhas da Mormaii):
- mais de 30 dias no ar: +40 (14 a 30 dias: +20)
- 3 ou mais variações: +25 (2 variações: +10)
- mais de uma plataforma: +20
- ainda ativo hoje: +15
"""
from datetime import date

PESOS = {
    "dias_longo": 40, "dias_medio": 20,
    "var_muitas": 25, "var_duas": 10,
    "multi_plataforma": 20,
    "ativo": 15,
}


def _dias(a: str, b: str) -> int:
    """Dias entre duas datas AAAA-MM-DD. Data inválida (formato diferente vindo de uma fonte) conta como 0."""
    try:
        return max(0, (date.fromisoformat(str(b)[:10]) - date.fromisoformat(str(a)[:10])).days)
    except ValueError:
        return 0


def dias_no_ar(ad: dict) -> int:
    if not ad.get("inicio"):
        return 0
    fim = ad["fim"] if not ad.get("ativo") and ad.get("fim") else date.today().isoformat()
    return _dias(ad["inicio"], fim)


def partes(ad: dict) -> list[tuple[str, int, int]]:
    """Lista de (sinal, pontos ganhos, pontos possíveis)."""
    d, v, p = dias_no_ar(ad), int(ad.get("variacoes") or 0), int(ad.get("plataformas") or 0)
    return [
        (f"Dias no ar ({d})", PESOS["dias_longo"] if d > 30 else PESOS["dias_medio"] if d >= 14 else 0, PESOS["dias_longo"]),
        (f"Variações ({v})", PESOS["var_muitas"] if v >= 3 else PESOS["var_duas"] if v == 2 else 0, PESOS["var_muitas"]),
        ("Mais de 1 plataforma", PESOS["multi_plataforma"] if p > 1 else 0, PESOS["multi_plataforma"]),
        ("Ainda ativo", PESOS["ativo"] if ad.get("ativo") else 0, PESOS["ativo"]),
    ]


def score(ad: dict) -> int:
    return sum(p[1] for p in partes(ad))


def nivel(s: int) -> str:
    if s >= 70:
        return "vencedor provável"
    if s >= 40:
        return "rendimento médio ou em teste"
    return "provável teste que não deu certo"


def rendimento(ad: dict, fotos: list[dict]) -> dict | None:
    """Receita estimada a partir da subida de vendidos entre a primeira e a última foto."""
    fs = [f for f in fotos if f.get("vendidos") is not None]
    if len(fs) < 2 or not ad.get("preco"):
        return None
    dv = fs[-1]["vendidos"] - fs[0]["vendidos"]
    n = _dias(fs[0]["data"], fs[-1]["data"])
    if dv <= 0 or n == 0:
        return {"unidades": dv, "dias": n, "receita": 0.0, "por_dia": 0.0}
    receita = dv * float(ad["preco"])
    return {"unidades": dv, "dias": n, "receita": receita, "por_dia": receita / n}
