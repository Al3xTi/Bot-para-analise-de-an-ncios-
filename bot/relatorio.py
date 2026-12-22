"""Relatório semanal em Markdown: ranking, fórmulas e versões geradas."""
from datetime import date
from pathlib import Path

from . import db
from .score import dias_no_ar, nivel, rendimento, score

SAIDA = Path(__file__).resolve().parent.parent / "saida"


def brl(v: float) -> str:
    return "R$ " + f"{v:,.0f}".replace(",", ".")


def ranking(con) -> list[dict]:
    lista = []
    for ad in db.anuncios(con):
        ad["score"] = score(ad)
        ad["rend"] = rendimento(ad, db.fotos(con, ad["id"]))
        lista.append(ad)
    return sorted(lista, key=lambda a: (a["score"], (a["rend"] or {}).get("receita", 0)), reverse=True)


def gerar(con) -> Path:
    SAIDA.mkdir(exist_ok=True)
    lista = ranking(con)
    L = [f"# Relatório · Análise por plataforma (bot 3) · {date.today().strftime('%d/%m/%Y')}", ""]
    vencedores = [a for a in lista if a["score"] >= 70]
    L.append(f"{len(lista)} anúncios monitorados; {len(vencedores)} com score de 70 ou mais.")
    L += ["", "## Ranking", "", "| # | Score | Empresa | Plataforma | Dias no ar | Variações | Receita estimada | Anúncio |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for i, a in enumerate(lista, 1):
        r = a["rend"]
        rec = f"{brl(r['receita'])} em {r['dias']} dias" if r and r["receita"] else "–"
        desc = a["descricao"].replace("|", "/")[:90]
        ex = " (exemplo)" if a.get("exemplo") else ""
        L.append(f"| {i} | {a['score']} | {a['empresa']}{ex} | {a['plataforma']} | {dias_no_ar(a)} | {a['variacoes']} | {rec} | {desc} |")

    for a in lista[:5]:
        ficha = db.ler_json(con, "fichas", a["id"])
        versoes = db.ler_json(con, "versoes", a["id"])
        if not ficha and not versoes:
            continue
        L += ["", f"## {a['empresa']} · {a['plataforma']} · score {a['score']} ({nivel(a['score'])})", "", a["descricao"], ""]
        if ficha:
            L += [f"- **Tipo:** {ficha.get('tipo')}. {ficha.get('tipo_nome', '')}",
                  f"- **Gancho:** {ficha.get('gancho')}", f"- **Estrutura:** {ficha.get('estrutura')}",
                  f"- **Oferta:** {ficha.get('oferta')}", f"- **Prova:** {ficha.get('prova')}",
                  f"- **Por que funciona:** {ficha.get('porque')}"]
        for v in versoes or []:
            L += ["", f"### {v.get('rotulo')}", f"_{v.get('muda', '')}_", "",
                  f"**Headline:** {' / '.join(v.get('headline', []))}  ", f"**Gancho:** {v.get('gancho')}", ""]
            for c in v.get("roteiro", []):
                L.append(f"1. {c.get('trecho', '')} · {c.get('cena', '')}: {c.get('texto', '')}")
            cf = v.get("card_final") or {}
            L += ["", f"**Card final:** {cf.get('oferta', '')} · {cf.get('cta', '')}  ", f"**Legenda:** {v.get('legenda', '')}"]

    caminho = SAIDA / f"relatorio_{date.today().isoformat()}.md"
    caminho.write_text("\n".join(L) + "\n", encoding="utf-8")
    return caminho
