"""Bot 3 · Análise por plataforma (Máquina de Tráfego · Mormaii).

Ainda coleta por marca (concorrentes.json). A busca por produto, com ranking por plataforma,
está no site (site/analise-por-plataforma.html) e chega a este código na próxima etapa.

Uso rápido:
    python main.py exemplo          # carrega 3 anúncios fictícios para testar
    python main.py ranking          # mostra o ranking por score
    python main.py analisar --top 3 # IA analisa os vencedores (precisa de ANTHROPIC_API_KEY)
    python main.py gerar --top 1    # IA cria 3 versões Mormaii do melhor anúncio
    python main.py relatorio        # gera saida/relatorio_AAAA-MM-DD.md
    python main.py diario           # coleta + análise + versões + relatório (para agendar)

Veja todos os comandos com:  python main.py -h
"""
import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv

from bot import db, ia, relatorio
from bot.score import dias_no_ar, nivel, partes, rendimento, score

RAIZ = Path(__file__).resolve().parent
load_dotenv(RAIZ / ".env")


def ler_config(nome: str):
    caminho = RAIZ / nome
    if not caminho.exists():
        sys.exit(f"Arquivo {nome} não encontrado.")
    return json.loads(caminho.read_text(encoding="utf-8"))


def achar(con, prefixo: str) -> dict:
    achados = [a for a in db.anuncios(con) if a["id"].startswith(prefixo)]
    if len(achados) != 1:
        sys.exit(f"Nenhum anúncio com id '{prefixo}'." if not achados else f"Mais de um anúncio começa com '{prefixo}'. Use mais letras.")
    return achados[0]


def alvo(con, args) -> list[dict]:
    if args.id:
        return [achar(con, args.id)]
    return [a for a in relatorio.ranking(con) if a["score"] >= args.minimo][: args.top]


# ---------- comandos ----------

def cmd_exemplo(con, args):
    h = date.today()
    d = lambda n: (h - timedelta(days=n)).isoformat()
    exemplos = [
        ({"id": "ex-marca-x", "empresa": "Marca X", "plataforma": "Meta", "inicio": d(52), "variacoes": 4, "plataformas": 2, "preco": 400, "ativo": 1,
          "descricao": "Vídeo 9:16 de 15 s. Faixa preta falando para o celular na academia: treina todo dia e o kimono não rasgou. "
                       "Close no tecido, cena de treino, card final com 10x sem juros e frete grátis. Botão Compre agora."},
         [(d(21), 1, 2, 500), (d(0), 1, 4, 1000)]),
        ({"id": "ex-marca-y", "empresa": "Marca Y", "plataforma": "Mercado Livre", "inicio": d(40), "variacoes": 2, "plataformas": 1, "preco": 349, "ativo": 1,
          "descricao": "Produto patrocinado: kimono trançado A1 a A4, foto em fundo branco, 15% off e frete Full."},
         [(d(21), 1, 2, 1200), (d(0), 1, 2, 1260)]),
        ({"id": "ex-marca-z", "empresa": "Marca Z", "plataforma": "Meta", "inicio": d(12), "fim": d(6), "variacoes": 1, "plataformas": 1, "preco": 0, "ativo": 0,
          "descricao": "Vídeo de 20 s mostrando a fábrica e as costureiras, texto 'Feito aqui', sem oferta."},
         [(d(6), 0, 1, None)]),
    ]
    for ad, fs in exemplos:
        db.salvar_anuncio(con, {**ad, "exemplo": 1})
        for data, ativo, var, vend in fs:
            db.salvar_foto(con, ad["id"], ativo, var, vend, data)
    print("3 anúncios de exemplo carregados (Marca X, Y e Z, fictícios). Rode: python main.py ranking")


def cmd_coletar(con, args):
    from bot.coletores import google, meta, mercadolivre
    fontes = {"Meta": meta.coletar, "Google": google.coletar, "Mercado Livre": mercadolivre.coletar}
    total = 0
    for c in ler_config("concorrentes.json"):
        print(f"→ {c['nome']}")
        for plat, coletar in fontes.items():
            try:
                ads = coletar(c, limite=args.limite, debug=args.debug)
            except Exception as e:  # uma fonte com problema não derruba as outras
                print(f"  [{plat}] erro: {e}")
                continue
            vistos = set()
            for ad in ads:
                db.salvar_anuncio(con, ad)
                db.salvar_foto(con, ad["id"], ad.get("ativo", True), ad.get("variacoes", 1), ad.get("vendidos"))
                vistos.add(ad["id"])
            # Anúncio que estava ativo e sumiu da coleta foi pausado.
            # Só vale quando a coleta veio completa: se bateu no limite, quem ficou de fora pode estar no ar.
            if ads and len(ads) < args.limite:
                for antigo in db.anuncios(con):
                    if antigo["empresa"] == c["nome"] and antigo["plataforma"] == plat and antigo["ativo"] and antigo["id"] not in vistos and not antigo["exemplo"]:
                        db.salvar_anuncio(con, {**antigo, "ativo": 0, "fim": db.hoje()})
                        db.salvar_foto(con, antigo["id"], False, antigo["variacoes"])
            if ads:
                print(f"  [{plat}] {len(ads)} anúncios")
            total += len(ads)
    print(f"Coleta concluída: {total} anúncios lidos.")


def cmd_adicionar(con, args):
    ad = {
        "id": "man-" + db.hoje().replace("-", "") + "-" + str(len(db.anuncios(con)) + 1),
        "empresa": args.empresa, "plataforma": args.plataforma, "descricao": args.descricao,
        "inicio": args.inicio, "variacoes": args.variacoes, "plataformas": args.plataformas,
        "preco": args.preco, "link": args.link or "", "ativo": 1,
    }
    db.salvar_anuncio(con, ad)
    db.salvar_foto(con, ad["id"], True, args.variacoes, args.vendidos)
    print(f"Adicionado: {ad['id']} (score {score(db.anuncio(con, ad['id']))})")


def cmd_registrar(con, args):
    a = achar(con, args.id)
    ativo = not args.pausado
    var = args.variacoes or a["variacoes"]
    db.salvar_foto(con, a["id"], ativo, var, args.vendidos)
    db.salvar_anuncio(con, {**a, "ativo": int(ativo), "variacoes": var, "fim": None if ativo else (a["fim"] or db.hoje())})
    print(f"Registro de hoje salvo para {a['id']}.")


def cmd_ranking(con, args):
    lista = relatorio.ranking(con)
    if not lista:
        print("Nenhum anúncio ainda. Rode 'python main.py exemplo' ou 'python main.py coletar'.")
        return
    print(f"{'#':>2}  {'score':>5}  {'id':<18} {'empresa':<14} {'plataforma':<13} {'dias':>4} {'var':>3}  receita estimada")
    for i, a in enumerate(lista[: args.top], 1):
        r = a["rend"]
        rec = f"{relatorio.brl(r['receita'])} em {r['dias']} d" if r and r["receita"] else "–"
        print(f"{i:>2}  {a['score']:>5}  {a['id'][:18]:<18} {a['empresa'][:14]:<14} {a['plataforma']:<13} {dias_no_ar(a):>4} {a['variacoes']:>3}  {rec}")


def cmd_ver(con, args):
    a = achar(con, args.id)
    s = score(a)
    print(f"{a['empresa']} · {a['plataforma']} · {a['id']}\nScore {s} ({nivel(s)})\n\n{a['descricao']}\n")
    for nome, ganho, maximo in partes(a):
        print(f"  {nome:<24} +{ganho:<3} de {maximo}")
    r = rendimento(a, db.fotos(con, a["id"]))
    if r and r["receita"]:
        print(f"\nVendas subiram {r['unidades']} unidades em {r['dias']} dias: receita estimada {relatorio.brl(r['receita'])}.")
    print("\nHistórico:")
    for f in db.fotos(con, a["id"]):
        print(f"  {f['data']}  ativo={'sim' if f['ativo'] else 'não'}  variações={f['variacoes']}  vendidos={f['vendidos'] if f['vendidos'] is not None else '–'}")
    ficha = db.ler_json(con, "fichas", a["id"])
    if ficha:
        print("\nAnálise da IA:\n" + json.dumps(ficha, ensure_ascii=False, indent=2))


def cmd_analisar(con, args):
    for a in alvo(con, args):
        if not args.id and not args.refazer and db.ler_json(con, "fichas", a["id"]):
            continue
        print(f"Analisando {a['id']} ({a['empresa']})…")
        ficha = ia.analisar(a)
        db.salvar_json(con, "fichas", a["id"], ficha)
        print(f"  tipo {ficha['tipo']}. {ficha['tipo_nome']} · gancho: {ficha.get('gancho')}")


def cmd_gerar(con, args):
    produto = ler_config("produto.json")
    relatorio.SAIDA.mkdir(exist_ok=True)
    for a in alvo(con, args):
        if not args.id and not args.refazer and db.ler_json(con, "versoes", a["id"]):
            continue
        ficha = db.ler_json(con, "fichas", a["id"])
        if not ficha:
            print(f"Analisando {a['id']} antes de gerar…")
            ficha = ia.analisar(a)
            db.salvar_json(con, "fichas", a["id"], ficha)
        print(f"Gerando versões a partir de {a['id']} ({a['empresa']})…")
        versoes = ia.gerar_versoes(a, ficha, produto)
        db.salvar_json(con, "versoes", a["id"], versoes)
        # Um roteiro JSON por versão, no formato do motor de vídeo
        for i, v in enumerate(versoes):
            roteiro = {"referencia": {"anuncio": a["id"], "empresa": a["empresa"], "score": score(a)},
                       "formato": "1080x1920", "cenas": v.get("roteiro", []), "card_final": v.get("card_final", {}),
                       "headline": v.get("headline", []), "legenda": v.get("legenda", "")}
            arq = relatorio.SAIDA / f"roteiro_{a['id']}_{'ABC'[i]}.json"
            arq.write_text(json.dumps(roteiro, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"  {v.get('rotulo')} → {arq.name}")


def cmd_relatorio(con, args):
    print("Relatório salvo em", relatorio.gerar(con))


def cmd_diario(con, args):
    cmd_coletar(con, args)
    args.id, args.refazer = None, False
    cmd_analisar(con, args)
    cmd_gerar(con, argparse.Namespace(**{**vars(args), "top": 1}))
    cmd_relatorio(con, args)


def cmd_remover(con, args):
    a = achar(con, args.id)
    db.remover(con, a["id"])
    print(f"Removido: {a['id']}")


def main():
    p = argparse.ArgumentParser(description="Bot 3 · Análise por plataforma")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("exemplo", help="carrega 3 anúncios fictícios para testar")

    s = sub.add_parser("coletar", help="coleta anúncios dos concorrentes em concorrentes.json")
    s.add_argument("--limite", type=int, default=50)
    s.add_argument("--debug", action="store_true", help="mostra a resposta bruta de cada fonte")

    s = sub.add_parser("adicionar", help="cadastra um anúncio à mão")
    s.add_argument("--empresa", required=True)
    s.add_argument("--plataforma", required=True, choices=["Meta", "Google", "TikTok", "Mercado Livre"])
    s.add_argument("--descricao", required=True)
    s.add_argument("--inicio", help="AAAA-MM-DD (padrão: hoje)")
    s.add_argument("--variacoes", type=int, default=1)
    s.add_argument("--plataformas", type=int, default=1)
    s.add_argument("--preco", type=float, default=0)
    s.add_argument("--vendidos", type=int)
    s.add_argument("--link")

    s = sub.add_parser("registrar", help="registra os sinais de hoje de um anúncio")
    s.add_argument("id")
    s.add_argument("--pausado", action="store_true")
    s.add_argument("--variacoes", type=int)
    s.add_argument("--vendidos", type=int)

    s = sub.add_parser("ranking", help="mostra o ranking")
    s.add_argument("--top", type=int, default=30)

    s = sub.add_parser("ver", help="detalhes de um anúncio")
    s.add_argument("id")

    for nome, ajuda in (("analisar", "IA analisa os anúncios vencedores"), ("gerar", "IA cria 3 versões Mormaii")):
        s = sub.add_parser(nome, help=ajuda)
        s.add_argument("id", nargs="?")
        s.add_argument("--top", type=int, default=3)
        s.add_argument("--minimo", type=int, default=70, help="score mínimo (padrão 70)")
        s.add_argument("--refazer", action="store_true")

    sub.add_parser("relatorio", help="gera o relatório em Markdown")

    s = sub.add_parser("diario", help="coleta + análise + versões + relatório")
    s.add_argument("--limite", type=int, default=50)
    s.add_argument("--debug", action="store_true")
    s.add_argument("--top", type=int, default=3)
    s.add_argument("--minimo", type=int, default=70)

    s = sub.add_parser("remover", help="remove um anúncio e o histórico dele")
    s.add_argument("id")

    args = p.parse_args()
    con = db.conectar()
    globals()["cmd_" + args.cmd](con, args)


if __name__ == "__main__":
    main()
