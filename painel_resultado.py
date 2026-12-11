from decimal import Decimal, ROUND_HALF_UP
from html import escape

import altair as alt
import pandas as pd
import streamlit as st


ESTILO = """
<style>
.painel-obra {
  --surface:#131c2a; --border:#344256; --text:#f3f6fc; --muted:#bac7d9;
  --positive:#84e7b1; --negative:#ffadb5; --neutral:#a9cbff;
  color:var(--text); font-variant-numeric:tabular-nums;
}
.painel-obra * {box-sizing:border-box}
.painel-obra h3,.painel-obra p,.painel-obra dl,.painel-obra dd {margin:0;padding:0}
.painel-obra h3 {font-size:1.08rem;color:var(--text);line-height:1.3}
.painel-obra small {display:block;color:var(--muted);font-size:.84rem;line-height:1.4}
.obra-negativo {--accent:var(--negative);--tint:#301e2a}
.obra-positivo {--accent:var(--positive);--tint:#12322d}
.obra-neutro {--accent:var(--neutral);--tint:#1b2b42}
.obra-resumo {
  display:grid;grid-template-columns:repeat(2,minmax(0,1fr));align-items:center;gap:.85rem 2rem;
  padding:clamp(1rem,3vw,1.65rem);border:1px solid var(--accent);
  background:var(--tint);border-radius:14px;
}
.obra-resumo > div > b {display:block;color:var(--accent);margin-top:.25rem}
.obra-resumo-valor {
  display:block;margin:.25rem 0;
  color:var(--accent);font-size:clamp(1.7rem,4vw,2.85rem);line-height:1.15;
  white-space:nowrap;letter-spacing:-.025em;
}
.obra-resumo-base .obra-linha:last-child {border-bottom:0}
.obra-etapas {display:grid;grid-template-columns:minmax(0,1fr);gap:1.2rem}
.obra-etapa {
  display:flex;flex-direction:column;gap:1rem;background:var(--surface);
  border:1px solid var(--border);border-radius:14px;padding:clamp(.85rem,2.4vw,1.75rem);
  min-width:0;
}
.obra-etapa-cabecalho {display:flex;align-items:center;justify-content:space-between;gap:.55rem;flex-wrap:wrap}
.obra-etapa-titulo {display:flex;align-items:center;gap:.45rem}
.obra-numero {
  display:inline-grid;place-items:center;min-width:1.55rem;height:1.55rem;
  border-radius:6px;background:#253650;color:#d2e3ff;font-size:.85rem;font-weight:700;
}
.obra-status {
  color:var(--accent);background:var(--tint);border-radius:5px;
  padding:.16rem .45rem;font-size:.76rem;font-weight:700;
}
.obra-linha {
  display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:baseline;
  gap:.18rem .65rem;padding:.42rem 0;border-bottom:1px solid var(--border);
  font-size:.92rem;
}
.obra-linha dd {text-align:right;white-space:nowrap;font-weight:700}
.obra-linha small {grid-column:1/-1}
.obra-detalhes-titulo {
  margin:0 0 .35rem;padding:0;
  color:var(--neutral);font-size:.85rem;font-weight:700;line-height:1.4;
}
.obra-composicao {padding:.5rem 0;color:var(--muted);font-size:.92rem}
.obra-composicao:last-child {border-bottom:0}
.obra-proporcao {
  grid-column:1/-1;width:min(100%, 28rem);height:4px;border-radius:4px;background:#28364a;overflow:hidden;
}
.obra-proporcao span {display:block;height:100%;background:#83abdf;border-radius:4px}
.obra-equacao {
  display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr) auto minmax(0,1fr);
  align-items:stretch;gap:clamp(.45rem,1vw,1rem);
}
.obra-operador {align-self:center;color:var(--muted);font-size:1.35rem;font-weight:700}
.obra-parcela {
  display:flex;flex-direction:column;gap:.3rem;padding:clamp(.7rem,1.5vw,1.15rem);
  background:#0e1521;border:1px solid var(--border);border-radius:10px;min-width:0;
}
.obra-parcela b {color:var(--neutral);font-size:.76rem;text-transform:uppercase;letter-spacing:.06em}
.obra-parcela strong {margin-top:auto;font-size:clamp(1.05rem,2.2vw,1.9rem);white-space:nowrap}
.obra-parcela.obra-fecho {background:var(--tint);border-color:var(--accent)}
.obra-fecho b,.obra-fecho strong {color:var(--accent)}
.obra-conclusao {
  display:flex;gap:.65rem;padding:.85rem 1rem;border-radius:9px;border:1px solid var(--border);
  background:#172638;line-height:1.55;
}
.obra-icone {color:var(--neutral);font-size:1.12rem;font-weight:700}
@media(max-width:760px){
  .obra-equacao{grid-template-columns:1fr;gap:.5rem}
  .obra-operador{display:none}
}
@media(max-width:760px){.obra-resumo{grid-template-columns:1fr}}
</style>
"""


def centavos(valor):
    return Decimal(str(valor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def moeda(valor, sinal=False):
    valor = centavos(valor)
    prefixo = "− " if valor < 0 else "+ " if sinal and valor > 0 else ""
    numero = f"{abs(valor):,.2f}".translate(str.maketrans(",.", ".,"))
    return f"{prefixo}R$ {numero}"


def tom(valor):
    return "negativo" if valor < 0 else "positivo" if valor > 0 else "neutro"


def linha(rotulo, valor, classe="", apoio="", sinal=False, proporcao=None):
    detalhe = f"<small>{escape(apoio)}</small>" if apoio else ""
    barra = (
        f'<div class="obra-proporcao" aria-hidden="true"><span style="width:{proporcao:.2f}%"></span></div>'
        if proporcao is not None else ""
    )
    return (
        f'<div class="obra-linha {classe}"><dt>{escape(rotulo)}</dt>'
        f'<dd>{escape(moeda(valor, sinal))}</dd>{detalhe}{barra}</div>'
    )


def parcela(tipo, rotulo, valor, resultado=False):
    classe = " obra-fecho" if resultado else ""
    return (
        f'<div class="obra-parcela{classe}"><b>{escape(tipo)}</b>'
        f'<small>{escape(rotulo)}</small><strong>{escape(moeda(valor, sinal=resultado))}</strong></div>'
    )


def card(numero, titulo, periodo, entrada, custo, detalhes, resultado, rotulo_resultado, titulo_detalhes=""):
    status = "Faltou" if resultado < 0 else "Sobrou" if resultado > 0 else "Equilíbrio"
    if numero == 3:
        status = "Prejuízo" if resultado < 0 else "Sobra" if resultado > 0 else status
    tipo_entrada = {1: "Entrou", 2: "Vai entrar", 3: "Contrato"}[numero]
    tipo_custo = {1: "Saiu", 2: "Vai sair", 3: "Custo total"}[numero]
    bloco_custos = (
        f'<h4 class="obra-detalhes-titulo" id="obra-custos-{numero}">{escape(titulo_detalhes)}</h4>'
        f'<dl aria-labelledby="obra-custos-{numero}">{detalhes}</dl>'
        if titulo_detalhes else f'<dl>{detalhes}</dl>'
    )
    return (
        f'<article class="obra-etapa obra-{tom(resultado)}" aria-labelledby="obra-etapa-{numero}">'
        f'<div><div class="obra-etapa-cabecalho"><div class="obra-etapa-titulo"><span class="obra-numero">{numero}</span>'
        f'<h3 id="obra-etapa-{numero}">{escape(titulo)}</h3></div>'
        f'<span class="obra-status">{status}</span></div>'
        f'<small>{escape(periodo)}</small></div>'
        f'<div class="obra-equacao" role="group" aria-label="Entrada menos custos igual ao resultado">'
        f'{parcela(tipo_entrada, *entrada)}<span class="obra-operador" aria-hidden="true">−</span>'
        f'{parcela(tipo_custo, *custo)}<span class="obra-operador" aria-hidden="true">=</span>'
        f'{parcela("Resultado", rotulo_resultado, resultado, resultado=True)}</div>'
        f'<div>{bloco_custos}</div></article>'
    )


def grafico_cascata(historico, futuro, ajuste, final):
    etapas = [("Histórico", Decimal(0), historico), ("30 meses", historico, futuro)]
    parcial = historico + futuro
    if ajuste:
        etapas.append(("Ajuste", parcial, ajuste))
    etapas.append(("Final", Decimal(0), final))
    dados = [
        {
            "etapa": nome, "inicio": float(inicio), "fim": float(inicio + valor),
            "variacao": moeda(valor, sinal=True), "acumulado": moeda(inicio + valor, sinal=True),
            "rotulo": (
                f"{'−' if valor < 0 else '+' if valor > 0 else ''}"
                f"{abs(valor) / 1000:.1f}".replace(".", ",") + " mil"
                if abs(valor) >= 1000 else moeda(valor, sinal=True)
            ),
            "cor": "#91b4df" if nome == "Ajuste" else
                   "#de697a" if nome == "Final" and valor < 0 else
                   "#f18d9a" if valor < 0 else "#65d39b" if valor > 0 else "#91b4df",
        }
        for nome, inicio, valor in etapas
    ]
    ordem = [nome for nome, _, _ in etapas]
    eixo_etapas = alt.X("etapa:N", sort=ordem,
                       axis=alt.Axis(title=None, labelAngle=0, labelPadding=8))
    base = alt.Chart(pd.DataFrame(dados)).encode(
        x=eixo_etapas,
        tooltip=[
            alt.Tooltip("etapa:N", title="Etapa"),
            alt.Tooltip("variacao:N", title="Valor"),
            alt.Tooltip("acumulado:N", title="Saldo acumulado"),
        ],
    )
    barras = base.mark_bar(stroke="#e2eaf5", strokeWidth=0.8).encode(
        y=alt.Y("inicio:Q", title="R$ mil", axis=alt.Axis(
            tickCount=5,
            labelExpr="replace(format(datum.value / 1000, '.0f'), '-', '−')",
        )),
        y2="fim:Q",
        color=alt.Color("cor:N", scale=None, legend=None),
    )
    marcadores = base.transform_filter(
        (alt.datum.etapa == "Ajuste") | (alt.datum.inicio == alt.datum.fim)
    ).mark_point(shape="diamond", filled=True, color="#a9cbff", size=80).encode(y="fim:Q")
    conexoes = pd.DataFrame([
        {"etapa": anterior["etapa"], "proxima": seguinte["etapa"], "saldo": anterior["fim"]}
        for anterior, seguinte in zip(dados, dados[1:])
    ])
    ligacoes = alt.Chart(conexoes).mark_rule(color="#9fb0c8", strokeDash=[4, 3]).encode(
        x=eixo_etapas, x2="proxima:N", y="saldo:Q"
    )
    rotulos = base.mark_text(fontSize=10, fontWeight=600, dy=13).encode(
        y="fim:Q", text="rotulo:N"
    )
    st.altair_chart(
        (ligacoes + barras + marcadores + rotulos).properties(height=230, padding={"bottom": 12}),
        use_container_width=True, theme="streamlit",
    )


def mostrar_painel(contrato, recebido, saldo, folha, fgts, das_historico, das_futuro, custo_futuro, aliquota):
    contrato, recebido, saldo = map(centavos, (contrato, recebido, saldo))
    folha, fgts, das_historico, das_futuro, custo_futuro = map(
        centavos, (folha, fgts, das_historico, das_futuro, custo_futuro)
    )
    custo_historico = folha + fgts + das_historico
    custo_total = custo_historico + custo_futuro
    historico = recebido - custo_historico
    futuro = saldo - custo_futuro
    final = contrato - custo_total
    ajuste = contrato - recebido - saldo
    taxa = f"{aliquota:.2%}".rstrip("%").rstrip("0").rstrip(".").replace(".", ",") + "%"
    rotulo_final = "Prejuízo" if final < 0 else "Sobra" if final > 0 else "Equilíbrio"

    st.markdown(
        ESTILO + f'<div class="painel-obra"><div class="obra-resumo obra-{tom(final)}">'
        f'<div><b>Resultado final estimado da obra</b>'
        f'<strong class="obra-resumo-valor">{escape(moeda(final, sinal=True))}</strong>'
        f'<small>{rotulo_final} ao término da obra</small></div>'
        f'<dl class="obra-resumo-base">{linha("Valor do contrato", contrato)}'
        f'{linha("Custo total estimado", custo_total)}</dl></div></div>',
        unsafe_allow_html=True,
    )
    st.subheader("Entenda o resultado em três etapas", anchor=False)

    itens = [
        ("Folha bruta", folha, "Salários, extras, férias, benefícios e pró-labore"),
        ("FGTS", fgts, ""),
        ("DAS estimado", das_historico, f"{taxa} × {moeda(recebido)} recebidos"),
    ]
    historico_detalhes = "".join(
        linha(nome, valor, classe="obra-composicao", apoio=apoio,
              proporcao=float(100 * valor / custo_historico) if custo_historico else 0)
        for nome, valor, apoio in itens
    )
    futuro_detalhes = (
        linha("DAS estimado", das_futuro, classe="obra-composicao", apoio=f"{taxa} × {moeda(saldo)} a receber")
        # O restante usa os valores exibidos para que as duas parcelas fechem em centavos.
        + linha(
            "Custos projetado para executar a obra",
            custo_futuro - das_futuro,
            classe="obra-composicao",
            apoio="Salários, FGTS, INSS, férias, 13º, equipamentos de proteção e sindicato.",
        )
    )
    total_detalhes = (
        linha("Etapa 1 · Custos históricos", custo_historico, classe="obra-composicao")
        + linha("Etapa 2 · Custo estimado para terminar", custo_futuro, classe="obra-composicao")
    )
    cards = (
        card(1, "O que já aconteceu", "Abr/2024 a nov/2026",
             ("Valor recebido", recebido), ("Total de custos", custo_historico),
             historico_detalhes, historico, "Faltou para cobrir os custos" if historico < 0 else "Resultado do período",
             titulo_detalhes=f"O que compõe os {moeda(custo_historico)}")
        + card(2, "O que falta até o fim", "Jan/2027 a jun/2029 · sem reajuste",
               ("A receber", saldo), ("Custo estimado para terminar", custo_futuro),
               futuro_detalhes, futuro, "Sobra neste período" if futuro > 0 else "Resultado dos 30 meses",
               titulo_detalhes="Composição do Custo estimado para terminar")
        + card(3, "Como a obra termina", "Contrato inteiro · até 30/06/2029",
               ("Valor do contrato", contrato), ("Custo total estimado", custo_total),
               total_detalhes, final, f"{rotulo_final} ao término",
               titulo_detalhes="De onde vem o custo total")
    )
    st.markdown(f'<div class="painel-obra"><div class="obra-etapas">{cards}</div></div>', unsafe_allow_html=True)
    st.caption(f"DAS do Simples Nacional estimado a {taxa} sobre o valor recebido ou a receber, conforme o período.")

    st.subheader("Do resultado histórico ao total da obra", anchor=False)
    grafico_cascata(historico, futuro, ajuste, final)
    if ajuste:
        nota = (
            f"Ajuste de saldo de {moeda(ajuste, sinal=True)}. O saldo informado é {moeda(saldo)} "
            f"e o saldo calculado pelo contrato é {moeda(contrato - recebido)}."
        )
        st.caption(nota.replace("$", r"\$"))
    if historico < 0 < futuro and final < 0:
        st.markdown(
            f'<div class="painel-obra"><div class="obra-conclusao"><span class="obra-icone" aria-hidden="true">ⓘ</span>'
            f'<p>A sobra de <strong>{escape(moeda(futuro))}</strong> dos meses restantes cobre só uma parte dos '
            f'<strong>{escape(moeda(-historico))}</strong> que já faltavam. Por isso, a obra ainda termina com prejuízo.</p>'
            f'</div></div>',
            unsafe_allow_html=True,
        )
