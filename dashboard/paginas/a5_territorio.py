import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import comun

d = comun.cargar()
f = comun.filtros()
st.title("A5 · La brecha en el territorio")
st.markdown("**P5.** ¿Cómo varía la brecha según el departamento y la zona del colegio (urbana o rural)?")
usados = ("anio", "deptos", "zonas", "estratos", "area")
comun.describir_filtros(f, usados)
comun.aviso_brecha(f)

deptos = d["departamentos"]
cubo = comun.filtrar(d["cubo_puntaje"][d["cubo_puntaje"]["id_area"] == f["area"]], f, ("anio", "deptos", "zonas", "estratos"))
t = comun.resumen(cubo, ["cod_depto"]).merge(deptos, on="cod_depto")
limite = t["brecha"].abs().max()

fig = px.choropleth(t, geojson=d["geo"], locations="cod_depto", featureidkey="properties.cod_depto", color="brecha",
                    color_continuous_scale="RdBu_r", range_color=(-limite, limite), hover_name="nombre_oficial",
                    hover_data={"cod_depto": False, "brecha": ":.1f", "n_oficial": ":,", "n_no_oficial": ":,"},
                    labels={"brecha": "Brecha", "n_oficial": "n oficial", "n_no_oficial": "n no oficial"})
fig.update_geos(fitbounds="locations", visible=False)
fig.update_layout(height=620, margin=dict(l=0, r=0, t=60, b=0),
                  title="Brecha por departamento<br><sup>rojo: no oficial por encima · azul: oficial por encima · "
                        "gris: sin brecha calculable</sup>")
c1, c2 = st.columns([1.1, 1])
c1.plotly_chart(fig, use_container_width=True)

orden = t.dropna(subset=["brecha"]).sort_values("brecha")
fig = go.Figure(go.Bar(y=orden["nombre_oficial"], x=orden["brecha"], orientation="h", marker_color="#7a4fa3",
                       text=orden.apply(lambda r: f"{r['brecha']:.1f} (n no oficial = {r['n_no_oficial']:,})", axis=1),
                       textposition="outside"))
fig.update_layout(title="Ranking de la brecha", height=620, xaxis_title="Brecha", margin=dict(t=60),
                  xaxis_range=[min(0, orden["brecha"].min()) * 1.15, orden["brecha"].max() * 1.9])
c2.plotly_chart(fig, use_container_width=True)
sin_brecha = t[t["brecha"].isna()]["nombre_oficial"].tolist()
if sin_brecha:
    st.caption("Sin brecha calculable (no hay estudiantes de uno de los dos tipos de colegio): " + ", ".join(sin_brecha) + ".")
st.warning("En departamentos con pocos estudiantes de colegios no oficiales (ver n), la brecha es poco estable.")

st.subheader("Brecha por zona")
por_zona = comun.resumen(comun.filtrar(d["cubo_puntaje"][d["cubo_puntaje"]["id_area"] == f["area"]], f,
                                       ("anio", "deptos", "estratos")), ["zona"])
st.dataframe(por_zona.assign(zona=por_zona["zona"].str.capitalize()).round(1), use_container_width=True, hide_index=True)
st.caption("La tabla por zona no usa el filtro «Zona». Límites departamentales: IGAC, vía Geovisor ANH. " + comun.FUENTE)
