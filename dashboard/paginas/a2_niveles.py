import plotly.graph_objects as go
import streamlit as st

import comun

d = comun.cargar()
f = comun.filtros()
st.title("A2 · Dónde se concentran los desempeños bajos")
st.markdown("**P3.** ¿En qué áreas hay mayor proporción de estudiantes en los niveles de desempeño más bajos, "
            "y cambia eso según el tipo de colegio?")
usados = ("anio", "deptos", "tipos", "zonas", "estratos")
comun.describir_filtros(f, usados)

niveles = d["niveles"]
nombres = d["areas"].set_index("id_area")["nombre_area"]
cubo = comun.filtrar(d["cubo_niveles"], f, usados)
t = cubo.groupby(["id_area", "naturaleza", "id_nivel"])["n"].sum().reset_index()
t["pct"] = 100 * t["n"] / t.groupby(["id_area", "naturaleza"])["n"].transform("sum")
t = t.merge(niveles[["id_nivel", "nivel", "es_nivel_bajo"]], on="id_nivel")
t["fila"] = t["id_area"].map(nombres) + " · " + t["naturaleza"].map(comun.NOMBRE_TIPO)
t["orden_nivel"] = t.groupby("id_area")["id_nivel"].rank(method="dense")

fig = go.Figure()
colores = ["#d73027", "#fc8d59", "#fee08b", "#91cf60", "#1a9850"]
for orden in sorted(t["orden_nivel"].unique()):
    parte = t[t["orden_nivel"] == orden]
    nombre = {1: "Nivel más bajo (1 o A-)", 5: "5.º nivel (B+, solo inglés)"}.get(int(orden), f"{int(orden)}.º nivel")
    fig.add_bar(y=parte["fila"], x=parte["pct"], orientation="h", name=nombre,
                marker_color=colores[int(orden) - 1], text=parte["nivel"] + " · " + parte["pct"].round(0).astype(int).astype(str) + "%",
                textposition="inside", hovertemplate="%{y}<br>%{text}<extra></extra>")
fig.update_layout(barmode="stack", title="Distribución por nivel de desempeño (100 %)", xaxis_title="% de estudiantes",
                  yaxis_autorange="reversed", height=560, legend_orientation="h")
st.plotly_chart(fig, use_container_width=True)

bajo = t[t["es_nivel_bajo"]].pivot(index="id_area", columns="naturaleza", values="pct").rename(columns=comun.NOMBRE_TIPO)
bajo.index = bajo.index.map(nombres).rename("Área")
bajo.columns.name = None
st.subheader("% de estudiantes en el nivel más bajo (nivel 1; A- en inglés)")
st.dataframe(bajo.round(1), use_container_width=True)
st.caption("Niveles según los rangos de puntaje publicados por el ICFES. " + comun.FUENTE)
