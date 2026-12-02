import numpy as np
import plotly.express as px
import streamlit as st

import comun

d = comun.cargar()
f = comun.filtros()
st.title("A6 · Pobreza, cobertura y deserción")
st.markdown("**P7.** ¿Los departamentos con mayor pobreza presentan brechas más grandes?  "
            "**P8.** ¿Los departamentos con menor cobertura o mayor deserción obtienen puntajes más bajos?")
INDICADORES = {"ipm_total": "Pobreza multidimensional (%)", "pobreza_monetaria": "Pobreza monetaria (%)",
               "cobertura_neta_media": "Cobertura neta en media (%)", "desercion_media": "Deserción en media (%)",
               "cobertura_bruta_media": "Cobertura bruta en media (%)", "aprobacion_media": "Aprobación en media (%)",
               "reprobacion_media": "Reprobación en media (%)"}
MEDIDAS = {"brecha": "Brecha (no oficial − oficial)", "prom_total": "Puntaje promedio (todos los estudiantes)"}
c1, c2 = st.columns(2)
x = c1.selectbox("Indicador del departamento (eje X)", list(INDICADORES), format_func=INDICADORES.get)
y = c2.selectbox("Medida de Saber 11 (eje Y)", list(MEDIDAS), format_func=MEDIDAS.get)
usados = ("anio", "deptos", "zonas", "estratos", "area")
comun.describir_filtros(f, usados)
if y == "brecha":
    comun.aviso_brecha(f)

cubo = comun.filtrar(d["cubo_puntaje"][d["cubo_puntaje"]["id_area"] == f["area"]], f, ("anio", "deptos", "zonas", "estratos"))
t = comun.resumen(cubo, ["cod_depto"])
total = cubo.groupby("cod_depto")[["n", "suma"]].sum()
t["prom_total"] = t["cod_depto"].map(total["suma"] / total["n"])
contexto = d["contexto"][d["contexto"]["anio"] == f["anio"]]
t = t.merge(contexto, on="cod_depto").merge(d["departamentos"][["cod_depto", "nombre_oficial", "region"]], on="cod_depto")
par = t.dropna(subset=[x, y])

if len(par) < 3:
    st.warning(f"No hay suficientes departamentos con dato de «{INDICADORES[x]}» en {f['anio']}. "
               "La pobreza monetaria del DANE solo existe desde 2021 (aquí, 2022) y para 23 departamentos y Bogotá.")
else:
    r = np.corrcoef(par[x], par[y])[0, 1]
    fig = px.scatter(par, x=x, y=y, color="region", hover_name="nombre_oficial", size="n_oficial", size_max=30,
                     labels={x: INDICADORES[x], y: MEDIDAS[y], "region": "Región", "n_oficial": "n oficial"})
    fig.update_layout(height=520, title=f"r de Pearson = {r:.2f} (n = {len(par)} departamentos)")
    st.plotly_chart(fig, use_container_width=True)
    st.markdown(f"La correlación lineal es **{'positiva' if r > 0 else 'negativa'}** (r = {r:.2f}; "
                "r va de −1 a 1, y 0 indica que no hay relación lineal). Es una asociación entre departamentos, "
                "no una relación de causa y efecto.")
    st.caption("El tamaño del punto es el número de estudiantes de colegios oficiales.")
st.caption("Fuentes de los indicadores: MEN (cobertura, deserción, aprobación) y DANE (pobreza). " + comun.FUENTE)
