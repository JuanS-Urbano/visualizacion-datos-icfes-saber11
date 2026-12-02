import plotly.graph_objects as go
import streamlit as st

import comun

d = comun.cargar()
f = comun.filtros()
st.title("A1 · Magnitud de la brecha, global y por área")
st.markdown("**P1.** ¿Qué tan grande es la brecha en el puntaje global?  **P2.** ¿En cuál de las cinco áreas es mayor?")
usados = ("anio", "deptos", "zonas", "estratos")
comun.describir_filtros(f, usados)
comun.aviso_brecha(f)

cubo = comun.filtrar(d["cubo_puntaje"], f, usados)
nombres = d["areas"].set_index("id_area")["nombre_area"]
t = comun.resumen(cubo, ["id_area"])
t["area"] = t["id_area"].map(nombres)
glob = t[t["id_area"] == comun.ID_GLOBAL].iloc[0]

c1, c2, c3 = st.columns(3)
c1.metric("Promedio global oficial", f"{glob['prom_oficial']:.1f}", help=f"{glob['n_oficial']:,} estudiantes")
c2.metric("Promedio global no oficial", f"{glob['prom_no_oficial']:.1f}", help=f"{glob['n_no_oficial']:,} estudiantes")
c3.metric("Brecha en puntaje global (0 a 500)", f"{glob['brecha']:.1f}")

areas = t[t["id_area"] != comun.ID_GLOBAL].sort_values("id_area")
fig = go.Figure()
for tipo, col in [("OFICIAL", "prom_oficial"), ("NO OFICIAL", "prom_no_oficial")]:
    fig.add_bar(x=areas["area"], y=areas[col], name=comun.NOMBRE_TIPO[tipo], marker_color=comun.COLOR[tipo],
                text=areas[col].round(1), textposition="outside")
fig.update_layout(barmode="group", title="Puntaje promedio por área (escala 0 a 100)", yaxis_title="Puntaje promedio",
                  legend_orientation="h", height=420)
st.plotly_chart(fig, use_container_width=True)

orden = areas.sort_values("brecha", ascending=False)
fig = go.Figure(go.Bar(x=orden["area"], y=orden["brecha"], marker_color="#7a4fa3", text=orden["brecha"].round(2),
                       textposition="outside"))
fig.update_layout(title="Brecha por área (no oficial − oficial), de mayor a menor", yaxis_title="Puntos", height=380)
st.plotly_chart(fig, use_container_width=True)
mayor = orden.iloc[0]
st.markdown(f"Con estos filtros, la mayor brecha está en **{mayor['area']}** ({mayor['brecha']:.2f} puntos).")
st.caption("En inglés se excluyen los estudiantes sin puntaje (no se cuentan como cero). " + comun.FUENTE)
