import io
import base64
from datetime import date
from pathlib import Path
import altair as alt
import pandas as pd
import streamlit as st

from painel_resultado import mostrar_painel

st.set_page_config(page_title="Viabilidade da obra", page_icon="📊", layout="wide", initial_sidebar_state="collapsed")
st.markdown("""
<style>
.block-container{max-width:none;padding:1.4rem clamp(1rem,4vw,4rem) 3rem}.hero{display:flex;align-items:center;gap:24px;padding:22px 28px;border-radius:18px;color:white;margin-bottom:18px;background:linear-gradient(135deg,#102a43,#126e82)}
.hero-logo{width:118px;height:118px;object-fit:contain;flex:0 0 auto;filter:drop-shadow(0 5px 10px rgba(0,0,0,.24))}.hero-copy{min-width:0}.hero h1{font-size:clamp(1.65rem,4vw,2.5rem);margin:0 0 8px}.hero p{margin:0;opacity:.9}
[data-testid="stMetric"]{background:var(--secondary-background-color);border:1px solid rgba(128,128,128,.28);padding:15px;border-radius:14px}
[data-testid="stMetricLabel"],[data-testid="stMetricValue"]{color:var(--text-color)!important}
.box{padding:16px;border-radius:9px;margin:8px 0 18px;color:#172033!important}.box *{color:inherit!important}
.box.neutral{color:var(--text-color, inherit)!important}
.reading{padding:15px 18px;margin:12px 0 18px;border-radius:10px;background:var(--secondary-background-color);border-left:5px solid #126e82;color:var(--text-color);font-size:1.05rem;line-height:1.65}.reading strong{font-weight:700}
.calc-wrap{width:100%;overflow-x:auto;border:1px solid rgba(128,128,128,.3);border-radius:12px}.calc-table{width:100%;border-collapse:collapse;font-size:.98rem}.calc-table th{background:var(--secondary-background-color);color:var(--text-color);text-align:left;padding:13px 15px;font-weight:700}.calc-table td{padding:12px 15px;border-top:1px solid rgba(128,128,128,.25);color:var(--text-color)}.calc-table td.money{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}.calc-table tfoot td{font-weight:800;background:var(--secondary-background-color);border-top:2px solid #126e82}.calc-table tbody tr:hover{background:rgba(18,110,130,.08)}
.ok{background:#e9f8ef;border-left:5px solid #16803c}.bad{background:#fff0f0;border-left:5px solid #c62828}.note{background:#fff8e6;border-left:5px solid #e3a008}
@media(prefers-color-scheme:dark){
 .ok{background:#112d20;color:#d9fbe6!important;border-color:#35a661}.bad{background:#35191b;color:#ffe0e0!important;border-color:#e25555}.note{background:#332b17;color:#fff0bd!important;border-color:#e3a008}
 [data-testid="stMetric"]{box-shadow:none}
}
@media(max-width:640px){.block-container{padding:1rem .75rem 2rem}.hero{padding:16px;gap:14px}.hero-logo{width:76px;height:76px}.hero h1{font-size:1.45rem}.hero p{font-size:.86rem}[data-testid="stMetric"]{padding:11px}h2{font-size:1.35rem!important}.calc-wrap{border:0;overflow:visible}.calc-table thead{display:none}.calc-table,.calc-table tbody,.calc-table tfoot,.calc-table tr,.calc-table td{display:block;width:100%}.calc-table tr{margin-bottom:10px;border:1px solid rgba(128,128,128,.3);border-radius:10px;padding:8px 12px;background:var(--secondary-background-color)}.calc-table td{display:flex;justify-content:space-between;gap:14px;padding:6px 0;border:0}.calc-table td:first-child{font-weight:700;padding-bottom:8px;margin-bottom:3px;border-bottom:1px solid rgba(128,128,128,.25)}.calc-table td.money{text-align:right}.calc-table td.money:before{content:attr(data-label);font-weight:400;opacity:.72;text-align:left}.calc-table tfoot td{background:transparent}.calc-table tfoot td:first-child{color:#39a9bd}}
@media print{[data-testid="stSidebar"],header,footer,.stDownloadButton{display:none!important}.block-container{max-width:100%;padding:0}}
</style>""", unsafe_allow_html=True)

def brl(v): return "R$ "+f"{v:,.2f}".replace(",","_").replace(".",",").replace("_",".")
def brl_html(v): return brl(v).replace("$","&#36;")
def pct(v): return f"{v:.1%}".replace(".",",")

CONTRATO, RECEBIDO, SALDO, MESES = 1_835_359.08, 435_704.07, 1_399_655.04, 30
ALIQUOTA_DAS = 0.15
DAS_MENSAL = "DAS estimado (15%)"
DAS_FUTURO = "DAS estimado (15% do saldo)"
logo_b64=base64.b64encode((Path(__file__).parent/"assets/eletro-cascavel-logo.png").read_bytes()).decode()
# Folha bruta + FGTS informativo por competência, extraídos de “Resumo Mensal.xls”.
HISTORICO_FOLHA=[
 ("2024-04",26222.16),("2024-05",27621.93),("2024-06",30928.62),("2024-07",28417.64),
 ("2024-08",28224.14),("2024-09",32234.86),("2024-10",38103.66),("2024-11",35444.72),
 ("2024-12",30866.59),("2025-01",31217.99),("2025-02",34722.36),("2025-03",32810.99),
 ("2025-04",29605.75),("2025-05",33833.59),("2025-06",20687.72),("2025-07",38684.98),
 ("2025-08",40793.66),("2025-09",26185.57),("2025-10",26908.14),("2025-11",27460.01),
 ("2025-12",30599.01),("2026-01",30276.80),("2026-02",30806.97),("2026-03",37833.35),
 ("2026-04",31526.61),("2026-05",36848.36),("2026-06",30527.51),("2026-07",37966.02),
 ("2026-08",47131.52),("2026-09",45513.29),("2026-10",41959.65),("2026-11",28643.78),
]
historico_df=pd.DataFrame(HISTORICO_FOLHA,columns=["Competência","Folha e FGTS"])
historico_df["Competência"]=pd.to_datetime(historico_df["Competência"]+"-01")
folha_historica=historico_df["Folha e FGTS"].sum()
# Total de FGTS conferido nas 32 competências do Resumo Mensal.xls.
fgts_historico = 61_733.84
proventos_historicos = folha_historica - fgts_historico
das_historico = RECEBIDO * ALIQUOTA_DAS
das_futuro = SALDO * ALIQUOTA_DAS
despesa_historica_confirmada=folha_historica+das_historico
resultado_historico_confirmado=RECEBIDO-despesa_historica_confirmada
equipe = pd.DataFrame({
 "Funcionário":["Paulo Sérgio","Moisés","Paulo Gonçalves","Wellington","Esequiel","Rodrigo","Marinho","Andrei"],
 "Salário mensal":[3700.,3600.,2700.,4000.,3720.,3720.,4300.,3350.],
 "Férias e 13º":[True,True,True,True,True,True,False,False]})

with st.sidebar:
 st.header("Premissas do cenário")
 st.caption("Ajuste para refletir a realidade da obra.")
 ultimos=st.checkbox("Férias e 13º para Marinho e Andrei")
 cobertura=st.checkbox("Cobertura de funcionários nas férias")
 extras=st.number_input("Outras despesas mensais",0.,value=0.,step=500.,help="Transporte, alimentação, materiais, aluguel, seguros, administração etc.")
 reajuste=st.slider("Reajuste anual dos custos",0.,20.,0.,.5)/100
 st.divider()
 tem_hist=st.checkbox("Adicionar outras despesas históricas")
 hist=st.number_input("Outras despesas históricas acumuladas",0.,value=0.,step=1000.,disabled=not tem_hist,help="Materiais, EPI, sindicato, transporte e outros pagamentos que não constam na folha fornecida.")

equipe.loc[6:,"Férias e 13º"]=ultimos
folha=equipe["Salário mensal"].sum(); eleg=equipe.loc[equipe["Férias e 13º"],"Salário mensal"].sum()
receita=SALDO/MESES
custos={"Folha salarial":folha,"FGTS":2400.,"INSS":2700.,"EPI":400.,"Sindicato":400.,"Provisão de 13º":eleg/12,"Adicional de 1/3 de férias":eleg/36,"Cobertura de férias":eleg/12 if cobertura else 0.,"Outras despesas":extras}
datas=pd.date_range("2027-01-01",periods=MESES,freq="MS"); linhas=[]
for i,d in enumerate(datas):
 operacional=sum(custos.values())*(1+reajuste)**(i//12); imposto=receita * ALIQUOTA_DAS; despesa=operacional+imposto
 linhas.append({"Mês":d,"Receita":receita,"Custos operacionais":operacional,DAS_MENSAL:imposto,"Despesas":despesa,"Resultado":receita-despesa})
fluxo=pd.DataFrame(linhas)
for col in ["Receita","Despesas","Resultado"]: fluxo[col+" acumulado"]=fluxo[col].cumsum()
despesas=fluxo["Despesas"].sum(); resultado=SALDO-despesas; media=fluxo["Despesas"].mean(); limite=max(0.,receita-media)

# Projeção documental: somente valores fornecidos, sem reajuste, cobertura ou custos presumidos.
eleg_base=equipe.iloc[:6]["Salário mensal"].sum()
base_oficial={
 "Salários (8 funcionários)":folha*MESES,
 "FGTS":2400.*MESES,
 "INSS":2700.*MESES,
 "EPI":400.*MESES,
 "Sindicato":400.*MESES,
 "13º informado (6 funcionários)":eleg_base/12*MESES,
 "Adicional de 1/3 de férias (6 funcionários)":eleg_base/36*MESES,
 DAS_FUTURO: das_futuro,
}
despesa_base=sum(base_oficial.values())
resultado_base=SALDO-despesa_base
custo_total_projeto=despesa_historica_confirmada+despesa_base
resultado_total_projeto=CONTRATO-custo_total_projeto
aditivo_total_equilibrio=max(0.,abs(resultado_total_projeto) / (1 - ALIQUOTA_DAS)) if resultado_total_projeto<0 else 0.

st.markdown(f'<div class="hero"><img class="hero-logo" src="data:image/png;base64,{logo_b64}" alt="Logo Eletro Cascavel"><div class="hero-copy"><h1>Viabilidade financeira da obra</h1><p>Relatório executivo • Janeiro/2027 a junho/2029</p></div></div>',unsafe_allow_html=True)
mostrar_painel(
 contrato=CONTRATO, recebido=RECEBIDO, saldo=SALDO,
 folha=proventos_historicos, fgts=fgts_historico,
 das_historico=das_historico, das_futuro=das_futuro,
 custo_futuro=despesa_base, aliquota=ALIQUOTA_DAS,
)
st.caption("Histórico com a folha da equipe dedicada à obra. Abril/2024 inclui o mês inteiro e a folha de dezembro/2026 está fora da conta.")

with st.expander("Ver memória de cálculo e cenários"):
 if resultado_total_projeto < 0:
  st.metric("Aditivo para zerar o prejuízo estimado", brl(aditivo_total_equilibrio),
            help="Considera o DAS estimado sobre a receita adicional.")
 with st.expander("Ver evolução histórica da folha"):
  h1,h2,h3=st.columns(3)
  h1.metric("Folha bruta e FGTS",brl(folha_historica)); h2.metric("DAS estimado sobre o recebido",brl(das_historico)); h3.metric("Déficit histórico apurado",brl(abs(resultado_historico_confirmado)))
  st.line_chart(historico_df.set_index("Competência")["Folha e FGTS"],color="#c62828",use_container_width=True)
  st.caption("Fonte: Resumo Mensal.xls. Base mensal: total de proventos mais total informativo de FGTS.")

 st.subheader("Só os 30 meses restantes")
 st.caption("Janeiro/2027 a junho/2029, sem reajuste. Para ver o resultado com os gastos anteriores, consulte a etapa 3 do resumo acima.")

 p1,p2,p3,p4=st.columns(4)
 p1.metric("Saldo a receber",brl(SALDO))
 p2.metric("Despesas para terminar",brl(despesa_base))
 p3.metric("Resultado dos 30 meses",brl(resultado_base),
           help="Saldo a receber menos as despesas projetadas de janeiro/2027 a junho/2029.")
 p4.metric("Saldo consumido",pct(despesa_base/SALDO))

 detalhe_base=pd.DataFrame({"Despesa":list(base_oficial),"Total em 30 meses":list(base_oficial.values())})
 detalhe_base["Média mensal"]=detalhe_base["Total em 30 meses"]/MESES
 st.markdown("**Composição das despesas conhecidas**")
 grafico_base=detalhe_base.sort_values("Total em 30 meses",ascending=False).copy()
 grafico_base["Valor formatado"]=grafico_base["Total em 30 meses"].map(brl)
 barras=(
  alt.Chart(grafico_base)
  .mark_bar(color="#c62828",cornerRadiusEnd=5,size=24)
  .encode(
   y=alt.Y("Despesa:N",sort=alt.SortField(field="Total em 30 meses",order="descending"),title=None,axis=alt.Axis(labelLimit=360,labelPadding=8)),
   x=alt.X("Total em 30 meses:Q",title="Total projetado em 30 meses (R$)",axis=alt.Axis(format="~s",grid=True)),
   tooltip=[alt.Tooltip("Despesa:N",title="Despesa"),alt.Tooltip("Valor formatado:N",title="Total")],
  )
  .properties(height=340)
  .configure_view(strokeOpacity=0)
 )
 st.altair_chart(barras,use_container_width=True,theme="streamlit")

 st.markdown("**Memória de cálculo**")
 linhas_tabela="".join(
  f'<tr><td>{nome}</td><td class="money" data-label="30 meses">{brl_html(total)}</td>'
  f'<td class="money" data-label="Por mês">{brl_html(total/MESES)}</td></tr>'
  for nome,total in base_oficial.items()
 )
 st.markdown(
  f'<div class="calc-wrap"><table class="calc-table"><thead><tr><th>Despesa</th><th style="text-align:right">Total em 30 meses</th>'
  f'<th style="text-align:right">Média mensal</th></tr></thead><tbody>{linhas_tabela}</tbody>'
  f'<tfoot><tr><td>Total das despesas</td><td class="money" data-label="30 meses">{brl_html(despesa_base)}</td>'
  f'<td class="money" data-label="Por mês">{brl_html(despesa_base/MESES)}</td></tr></tfoot></table></div>',
  unsafe_allow_html=True,
 )

 st.markdown(
  f'<div class="reading"><strong>Média mensal dos 30 meses restantes.</strong> O saldo a receber equivale a '
  f'{brl_html(receita)} por mês. As despesas projetadas equivalem a {brl_html(despesa_base/MESES)} por mês.</div>',
  unsafe_allow_html=True,
 )

 st.subheader("Conclusão do cenário selecionado")
 if resultado<0:
  st.markdown(f'<div class="box bad"><b>O saldo é insuficiente.</b><br>As despesas projetadas superam o saldo em <b>{brl(abs(resultado))}</b>. Este é o aditivo mínimo estimado, sem margem de segurança.</div>',unsafe_allow_html=True)
 else:
  st.markdown(f'<div class="box ok"><b>Com apenas os custos declarados, não há déficit matemático.</b><br>A margem é {brl(resultado)} ({pct(resultado/SALDO)} do saldo). Custos ainda não informados acima de aproximadamente <b>{brl(limite)} por mês</b> eliminam essa margem.</div>',unsafe_allow_html=True)
 a,b,c,d=st.columns(4)
 a.metric("Entrada mensal",brl(receita)); b.metric("Despesa mensal média",brl(media)); c.metric("Despesas futuras",brl(despesas)); d.metric("Déficit / margem",brl(resultado),"déficit" if resultado<0 else "margem")

 t1,t2,t3,t4=st.tabs(["Visão financeira","Custos","Cenários","Histórico e método"])
 with t1:
  st.subheader("Receitas e despesas acumuladas")
  st.line_chart(fluxo.set_index("Mês")[["Receita acumulado","Despesas acumulado"]],color=["#126e82","#c62828"],use_container_width=True)
  x,y=st.columns([2,1])
  with x:
   st.subheader("Resultado mensal"); st.bar_chart(fluxo.set_index("Mês")["Resultado"],color="#126e82",use_container_width=True)
  with y:
   st.subheader("Indicadores"); st.metric("Saldo comprometido",pct(despesas/SALDO)); st.metric("Folha mensal",brl(folha)); st.metric("DAS total estimado",brl(fluxo[DAS_MENSAL].sum())); st.metric("Resultado médio",brl(fluxo["Resultado"].mean()))
 with t2:
  comp=pd.DataFrame({"Categoria":list(custos),"Mensal inicial":list(custos.values())}); comp=comp[comp["Mensal inicial"]>0]
  comp=pd.concat([comp,pd.DataFrame([{"Categoria":DAS_MENSAL,"Mensal inicial":receita * ALIQUOTA_DAS}])],ignore_index=True); comp["30 meses sem reajuste"]=comp["Mensal inicial"]*MESES
  st.subheader("Composição dos custos"); st.bar_chart(comp.set_index("Categoria")["Mensal inicial"],color="#126e82",use_container_width=True)
  st.dataframe(comp,hide_index=True,use_container_width=True,column_config={"Mensal inicial":st.column_config.NumberColumn(format="R$ %.2f"),"30 meses sem reajuste":st.column_config.NumberColumn(format="R$ %.2f")})
  st.subheader("Equipe"); st.dataframe(equipe,hide_index=True,use_container_width=True,column_config={"Salário mensal":st.column_config.NumberColumn(format="R$ %.2f")})
 with t3:
  st.subheader("Sensibilidade a despesas não informadas")
  base=sum(custos.values())-extras+receita * ALIQUOTA_DAS; cen=[]
  for extra in [0,2000,4000,6000,8000,10000,15000]:
   res=SALDO-(base+extra)*MESES; cen.append({"Outras despesas mensais":extra,"Resultado final":res,"Situação":"Margem" if res>=0 else "Déficit"})
  cen=pd.DataFrame(cen); st.dataframe(cen,hide_index=True,use_container_width=True,column_config={"Outras despesas mensais":st.column_config.NumberColumn(format="R$ %.2f"),"Resultado final":st.column_config.NumberColumn(format="R$ %.2f")})
  st.caption("Mantém as demais opções selecionadas, sem aplicar reajuste anual.")
  st.subheader("Ponto de equilíbrio")
  receita_eq=(media-receita * ALIQUOTA_DAS) / (1 - ALIQUOTA_DAS); saldo_eq=receita_eq*MESES; aditivo=max(0.,saldo_eq-SALDO)
  a,b,c=st.columns(3); a.metric("Receita mensal necessária",brl(receita_eq)); b.metric("Saldo necessário",brl(saldo_eq)); c.metric("Aditivo mínimo",brl(aditivo))
  st.caption("Considera 15% de DAS também sobre eventual receita adicional.")
 with t4:
  a,b,c=st.columns(3); a.metric("Início da obra","29/04/2024"); b.metric("Término previsto","30/06/2029"); c.metric("Recebido",brl(RECEBIDO))
  historico_cenario=resultado_historico_confirmado-(hist if tem_hist else 0)
  total_cenario=historico_cenario+resultado
  a,b,c=st.columns(3); a.metric("Despesas históricas apuradas",brl(despesa_historica_confirmada+(hist if tem_hist else 0))); b.metric("Resultado histórico",brl(historico_cenario)); c.metric("Resultado total estimado",brl(total_cenario))
  st.caption("As despesas históricas apuradas incluem folha bruta, FGTS e DAS estimado. Outros custos entram somente quando informados nas premissas.")
  st.markdown("""**Critérios usados**

 - O saldo é distribuído igualmente pelos 30 meses restantes.
 - O DAS foi estimado a 15% do valor recebido no histórico e do saldo a receber na projeção.
 - O 13º foi provisionado em 1/12 dos salários elegíveis.
 - O salário do mês de férias já consta na folha; provisiona-se o adicional de 1/3 em 1/36.
 - Cobertura, reajustes e despesas adicionais entram somente quando selecionados.
 - Custos não informados não foram incluídos.""")

resumo=pd.DataFrame({"Indicador":["Contrato","Recebido","Saldo","Folha e FGTS históricos","DAS histórico estimado","Despesas futuras sem reajuste","Custo total da obra","Prejuízo total projetado","Aditivo de equilíbrio"],"Valor":[CONTRATO,RECEBIDO,SALDO,folha_historica,das_historico,despesa_base,custo_total_projeto,abs(resultado_total_projeto),aditivo_total_equilibrio]})
buf=io.BytesIO()
with pd.ExcelWriter(buf,engine="openpyxl") as writer:
 resumo.to_excel(writer,sheet_name="Resumo",index=False); historico_df.to_excel(writer,sheet_name="Histórico da folha",index=False); detalhe_base.to_excel(writer,sheet_name="Projeção sem reajuste",index=False); fluxo.to_excel(writer,sheet_name="Fluxo mensal",index=False); comp.to_excel(writer,sheet_name="Custos",index=False); equipe.to_excel(writer,sheet_name="Equipe",index=False); cen.to_excel(writer,sheet_name="Cenários",index=False)
st.divider(); a,b=st.columns(2)
with a: st.download_button("Baixar memória de cálculo em Excel",buf.getvalue(),"relatorio_viabilidade_obra.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",use_container_width=True)
with b: st.info("Para gerar PDF, use Imprimir no navegador e selecione Salvar como PDF.")
st.caption("Relatório gerencial baseado nas informações fornecidas. Recomenda-se validação contábil antes da apresentação formal.")
