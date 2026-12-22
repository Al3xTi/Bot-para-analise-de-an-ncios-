"""Site local para testar o bot.

Rode:  python app.py
Abra:  http://127.0.0.1:5000

Usa o mesmo banco (dados/bot.db), os mesmos coletores e a mesma IA dos comandos do main.py.
"""
import argparse
import json
import webbrowser
from datetime import date
from threading import Timer

import markdown
from flask import Flask, flash, redirect, render_template, request, url_for

import main as cli
from bot import db, ia, relatorio
from bot.score import dias_no_ar, nivel, partes, rendimento, score

app = Flask(__name__)
app.secret_key = "bot-anuncios-local"

PLATAFORMAS = ["Meta", "Google", "TikTok", "Mercado Livre"]


def con():
    return db.conectar()


def inteiro(v, padrao=1, minimo=0):
    """Converte o texto de um campo em número inteiro sem quebrar com valor inválido."""
    try:
        return max(minimo, int(float(str(v).replace(",", "."))))
    except (TypeError, ValueError):
        return padrao


def decimal(v, padrao=0.0):
    try:
        return max(0.0, float(str(v).replace(",", ".")))
    except (TypeError, ValueError):
        return padrao


def anuncio_ou_volta(c, id_):
    a = db.anuncio(c, id_)
    if not a:
        flash("Anúncio não encontrado.", "erro")
    return a


def erro_amigavel(e: BaseException) -> str:
    msg = str(e) or e.__class__.__name__
    if "ANTHROPIC_API_KEY" in msg or "Instale" in msg:
        return msg
    return f"Não deu certo: {msg[:300]}"


@app.template_filter("brl")
def brl(v):
    return relatorio.brl(v or 0)


@app.template_filter("data")
def data_br(s):
    return f"{s[8:10]}/{s[5:7]}/{s[:4]}" if s else ""


@app.route("/")
def inicio():
    c = con()
    lista = relatorio.ranking(c)
    filtro = request.args.get("plataforma", "")
    if filtro:
        lista = [a for a in lista if a["plataforma"] == filtro]
    for a in lista:
        a["dias"] = dias_no_ar(a)
        a["tem_ficha"] = db.ler_json(c, "fichas", a["id"]) is not None
        a["tem_versoes"] = db.ler_json(c, "versoes", a["id"]) is not None
    todos = db.anuncios(c)
    resumo = {
        "total": len(todos),
        "vencedores": sum(1 for a in todos if score(a) >= 70),
        "ativos": sum(1 for a in todos if a["ativo"]),
    }
    return render_template("index.html", lista=lista, resumo=resumo, filtro=filtro,
                           plataformas=PLATAFORMAS, hoje=date.today().isoformat(), form=request.args)


@app.post("/adicionar")
def adicionar():
    f = request.form
    if not f.get("empresa", "").strip() or not f.get("descricao", "").strip():
        flash("Preencha a empresa e a descrição do anúncio.", "erro")
        return redirect(url_for("inicio") + "#adicionar")
    c = con()
    id_ = "man-" + date.today().strftime("%Y%m%d") + "-" + str(len(db.anuncios(c)) + 1)
    variacoes = inteiro(f.get("variacoes"), 1, 1)
    db.salvar_anuncio(c, {
        "id": id_, "empresa": f["empresa"].strip(), "plataforma": f.get("plataforma", "Meta"),
        "descricao": f["descricao"].strip(), "inicio": f.get("inicio") or None, "variacoes": variacoes,
        "plataformas": inteiro(f.get("plataformas"), 1, 1), "preco": decimal(f.get("preco")),
        "link": f.get("link", "").strip(), "ativo": 1,
    })
    vend = f.get("vendidos")
    db.salvar_foto(c, id_, True, variacoes, inteiro(vend, None) if vend else None)
    flash("Anúncio adicionado.", "ok")
    return redirect(url_for("anuncio", id_=id_))


@app.post("/ler-print")
def ler_print():
    arq = request.files.get("print")
    if not arq or not arq.filename:
        flash("Escolha a imagem do anúncio.", "erro")
        return redirect(url_for("inicio") + "#adicionar")
    try:
        dados = ia.ler_print(arq.read(), arq.mimetype or "image/jpeg")
    except (Exception, SystemExit) as e:
        flash(erro_amigavel(e), "erro")
        return redirect(url_for("inicio") + "#adicionar")
    flash("A IA preencheu o formulário. Confira e complete a data e as variações.", "ok")
    params = {k: v for k, v in dados.items() if v not in (None, "")}
    return redirect(url_for("inicio", **params) + "#adicionar")


@app.post("/exemplo")
def exemplo():
    cli.cmd_exemplo(con(), None)
    flash("3 anúncios de exemplo carregados (Marca X, Y e Z, fictícios).", "ok")
    return redirect(url_for("inicio"))


@app.post("/coletar")
def coletar():
    try:
        cli.cmd_coletar(con(), argparse.Namespace(limite=int(request.form.get("limite") or 30), debug=False))
        flash("Coleta concluída. Veja o terminal para o detalhe de cada fonte.", "ok")
    except (Exception, SystemExit) as e:
        flash(erro_amigavel(e), "erro")
    return redirect(url_for("inicio"))


@app.route("/anuncio/<id_>")
def anuncio(id_):
    c = con()
    a = db.anuncio(c, id_)
    if not a:
        flash("Anúncio não encontrado.", "erro")
        return redirect(url_for("inicio"))
    fs = db.fotos(c, id_)
    s = score(a)
    return render_template("anuncio.html", a=a, s=s, nivel=nivel(s), partes=partes(a), dias=dias_no_ar(a),
                           rend=rendimento(a, fs), fotos=list(reversed(fs)),
                           ficha=db.ler_json(c, "fichas", id_), versoes=db.ler_json(c, "versoes", id_) or [],
                           hoje=date.today().isoformat())


@app.post("/anuncio/<id_>/registrar")
def registrar(id_):
    c = con()
    a = anuncio_ou_volta(c, id_)
    if not a:
        return redirect(url_for("inicio"))
    ativo = request.form.get("ativo") == "1"
    var = inteiro(request.form.get("variacoes"), a["variacoes"], 1)
    vend = request.form.get("vendidos")
    db.salvar_foto(c, id_, ativo, var, inteiro(vend, None) if vend else None)
    db.salvar_anuncio(c, {**a, "ativo": int(ativo), "variacoes": var, "fim": None if ativo else (a["fim"] or db.hoje())})
    flash("Registro de hoje salvo.", "ok")
    return redirect(url_for("anuncio", id_=id_))


@app.post("/anuncio/<id_>/analisar")
def analisar(id_):
    c = con()
    a = anuncio_ou_volta(c, id_)
    if not a:
        return redirect(url_for("inicio"))
    try:
        db.salvar_json(c, "fichas", id_, ia.analisar(a))
        flash("Análise pronta.", "ok")
    except (Exception, SystemExit) as e:
        flash(erro_amigavel(e), "erro")
    return redirect(url_for("anuncio", id_=id_) + "#analise")


@app.post("/anuncio/<id_>/gerar")
def gerar(id_):
    c = con()
    if not anuncio_ou_volta(c, id_):
        return redirect(url_for("inicio"))
    try:
        cli.cmd_gerar(c, argparse.Namespace(id=id_, top=1, minimo=0, refazer=True))
        flash("3 versões criadas. Os roteiros JSON estão na pasta saida/.", "ok")
    except (Exception, SystemExit) as e:
        flash(erro_amigavel(e), "erro")
    return redirect(url_for("anuncio", id_=id_) + "#versoes")


@app.post("/anuncio/<id_>/remover")
def remover(id_):
    c = con()
    if not anuncio_ou_volta(c, id_):
        return redirect(url_for("inicio"))
    db.remover(c, id_)
    flash("Anúncio removido.", "ok")
    return redirect(url_for("inicio"))


@app.route("/relatorio")
def ver_relatorio():
    caminho = relatorio.gerar(con())
    html = markdown.markdown(caminho.read_text(encoding="utf-8"), extensions=["tables"])
    return render_template("relatorio.html", html=html, arquivo=caminho.name)


@app.route("/produto", methods=["GET", "POST"])
def produto():
    arq = cli.RAIZ / "produto.json"
    if request.method == "POST":
        dados = {k: request.form.get(k, "").strip() for k in ("produto", "detalhes", "oferta")}
        arq.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        flash("Produto e oferta salvos.", "ok")
        return redirect(url_for("produto"))
    return render_template("produto.html", p=json.loads(arq.read_text(encoding="utf-8")))


if __name__ == "__main__":
    Timer(1.0, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    app.run(debug=False, port=5000)
