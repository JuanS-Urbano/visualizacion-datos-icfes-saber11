import plotly.graph_objects as go
import streamlit as st

import comun

d = comun.cargar()
f = comun.filtros()
st.title("A4 · Evolución de la brecha")
st.markdown("**P6.** ¿Cómo cambió la brecha antes, durante y después de la pandemia (2019, 2020 y 2022)?")
usados = ("deptos", "zonas", "estratos")
comun.describir_filtros(f, usados)
st.caption("Esta página muestra todos los años, así que no usa el filtro «Año».")
comun.aviso_brecha(f)

nombres = d["areas"].set_index("id_area")["nombre_area"]
t = comun.resumen(comun.filtrar(d["cubo_puntaje"], f, usados), ["anio", "id_area"])
anios = [2019, 2020, 2021, 2022]


def serie(id_area, columna):
    valores = t[t["id_area"] == id_area].set_index("anio")[columna]
    return [valores.get(a) for a in anios]  # 2021 queda vacío: la línea no une 2020 con 2022


glob = t[t["id_area"] == comun.ID_GLOBAL].set_index("anio")
c = st.columns(len(glob))
for col, (anio, fila) in zip(c, glob.iterrows()):
    col.metric(f"Brecha global {anio}", f"{fila['brecha']:.1f}")

fig = go.Figure()
for id_area in [1, 2, 3, 4, 5]:
    fig.add_scatter(x=anios, y=serie(id_area, "brecha"), mode="lines+markers", name=nombres[id_area], connectgaps=False)
fig.add_vrect(x0=2020.5, x1=2021.5, fillcolor="#eeeeee", line_width=0, annotation_text="2021 sin dato",
              annotation_position="top")
fig.update_layout(title="Brecha por área (escala 0 a 100)", xaxis=dict(tickvals=anios), yaxis_title="Brecha (puntos)",
                  height=430, legend_orientation="h")
st.plotly_chart(fig, use_container_width=True)

fig = go.Figure()
for tipo, col in [("OFICIAL", "prom_oficial"), ("NO OFICIAL", "prom_no_oficial")]:
    fig.add_scatter(x=anios, y=serie(comun.ID_GLOBAL, col), mode="lines+markers", name=comun.NOMBRE_TIPO[tipo],
                    line_color=comun.COLOR[tipo], connectgaps=False)
fig.add_vrect(x0=2020.5, x1=2021.5, fillcolor="#eeeeee", line_width=0)
fig.update_layout(title="Puntaje global promedio por tipo de colegio (0 a 500)", xaxis=dict(tickvals=anios),
                  height=380, legend_orientation="h")
st.plotly_chart(fig, use_container_width=True)
st.info("2020 fue año de pandemia y 2021 no tiene datos de calendario A. Los cambios entre años no se atribuyen "
        "solo al tipo de colegio. Como referencia externa, el LEE (2025) reporta una brecha de 32,0 puntos en 2021.")
st.caption(comun.FUENTE)
