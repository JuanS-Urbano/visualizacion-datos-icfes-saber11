import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import comun

d = comun.cargar()
f = comun.filtros()
st.title("A3 · Condiciones del hogar y puntaje")
st.markdown("**P4.** ¿Qué factores del hogar se asocian más con el puntaje, y la brecha se mantiene entre "
            "estudiantes con condiciones parecidas?")
VARIABLES = {"estrato": "Estrato", "educacion_madre": "Educación de la madre", "educacion_padre": "Educación del padre",
             "tiene_computador": "Computador en el hogar", "tiene_internet": "Internet en el hogar"}
ORDEN = {"estrato": comun.ORDEN_ESTRATO, "educacion_madre": comun.ORDEN_EDUCACION,
         "educacion_padre": comun.ORDEN_EDUCACION, "tiene_computador": ["Si", "No", ""], "tiene_internet": ["Si", "No", ""]}
variable = st.radio("Variable del hogar", list(VARIABLES), format_func=VARIABLES.get, horizontal=True)
usados = ("anio", "deptos", "zonas", "estratos")
comun.describir_filtros(f, usados)
comun.aviso_brecha(f)

cubo = comun.filtrar(d["cubo_hogar"][d["cubo_hogar"]["variable"] == variable], f, usados)
t = comun.resumen(cubo, ["categoria"])
t["orden"] = t["categoria"].map({c: i for i, c in enumerate(ORDEN[variable])})
t = t.sort_values("orden")
t["etiqueta"] = t["categoria"].map(comun.etiqueta)

fig = go.Figure()
for tipo, col in [("OFICIAL", "prom_oficial"), ("NO OFICIAL", "prom_no_oficial")]:
    fig.add_bar(x=t["etiqueta"], y=t[col], name=comun.NOMBRE_TIPO[tipo], marker_color=comun.COLOR[tipo])
fig.add_scatter(x=t["etiqueta"], y=t[["prom_oficial", "prom_no_oficial"]].max(axis=1) + 12, mode="text",
                text=t["brecha"].map(lambda v: f"{v:+.1f}"), showlegend=False, hoverinfo="skip")
fig.update_layout(barmode="group", title=f"Puntaje global promedio por {VARIABLES[variable].lower()} "
                  "(número = brecha dentro de la categoría)", yaxis_title="Puntaje global promedio",
                  legend_orientation="h", height=460)
st.plotly_chart(fig, use_container_width=True)

with st.expander("Ver tabla"):
    st.dataframe(t[["etiqueta", "n_oficial", "prom_oficial", "n_no_oficial", "prom_no_oficial", "brecha"]]
                 .rename(columns={"etiqueta": VARIABLES[variable]}).round(1), use_container_width=True, hide_index=True)

st.subheader("Mapa de calor: estrato × educación de la madre (ambos tipos de colegio)")
mapa = comun.filtrar(d["cubo_mapa_calor"], f, ("anio", "deptos", "tipos", "zonas", "estratos"))
mapa = mapa.groupby(["estrato", "educacion_madre"])[["n", "suma"]].sum().reset_index()
mapa["prom"] = mapa["suma"] / mapa["n"]
tabla = (mapa.pivot(index="estrato", columns="educacion_madre", values="prom")
         .reindex(index=[e for e in comun.ORDEN_ESTRATO if e in mapa["estrato"].values],
                  columns=[e for e in comun.ORDEN_EDUCACION if e in mapa["educacion_madre"].values]))
fig = px.imshow(tabla.values, x=[comun.etiqueta(c) for c in tabla.columns], y=[comun.etiqueta(i) for i in tabla.index],
                color_continuous_scale="Viridis", text_auto=".0f", aspect="auto",
                labels={"color": "Puntaje global", "x": "Educación de la madre", "y": "Estrato"})
fig.update_layout(height=480)
st.plotly_chart(fig, use_container_width=True)
st.caption("Este mapa de calor sí usa el filtro «Tipo de colegio». " + comun.FUENTE)
