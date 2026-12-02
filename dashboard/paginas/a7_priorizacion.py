import numpy as np
import plotly.graph_objects as go
import streamlit as st

import comun

d = comun.cargar()
f = comun.filtros()
st.title("A7 · Dónde actuar")
st.markdown("**P9.** ¿Dónde y en qué áreas conviene concentrar los programas de mejora?")
usados = ("anio", "deptos", "zonas", "estratos")
comun.describir_filtros(f, usados)
comun.aviso_brecha(f)

nombres = d["areas"].set_index("id_area")["nombre_area"]
deptos = d["departamentos"]
cubo = comun.filtrar(d["cubo_puntaje"][d["cubo_puntaje"]["id_area"] != comun.ID_GLOBAL], f, usados)
t = comun.resumen(cubo, ["cod_depto", "id_area"])
bajo = cubo.groupby(["cod_depto", "id_area"])[["n", "n_bajo"]].sum()
t["pct_bajo"] = t.set_index(["cod_depto", "id_area"]).index.map(100 * bajo["n_bajo"] / bajo["n"])
t = t.merge(deptos[["cod_depto", "nombre_oficial"]], on="cod_depto")
t["area"] = t["id_area"].map(nombres)

con_brecha = t["brecha"].notna()
if con_brecha.sum() < 3:
    st.warning("Hay muy pocas combinaciones con brecha calculable para estos filtros.")
    st.stop()
corte_b = np.quantile(t.loc[con_brecha, "brecha"], 2 / 3)
corte_p = np.quantile(t.loc[con_brecha, "pct_bajo"], 2 / 3)
altos = (t["brecha"] > corte_b).astype(int) + (t["pct_bajo"] > corte_p).astype(int)
t["semaforo"] = np.where(~con_brecha, "Sin dato", np.select([altos == 2, altos == 1], ["Rojo", "Amarillo"], "Verde"))

st.markdown(f"**Regla del semáforo** (terciles calculados con los filtros actuales): **rojo** si la brecha es mayor "
            f"que {corte_b:.1f} y el % en nivel bajo es mayor que {corte_p:.1f}% (ambos en el tercil superior); "
            "**amarillo** si solo uno de los dos lo está; **verde** si ninguno; gris si no hay brecha calculable.")
c1, c2, c3 = st.columns(3)
for col, color in zip((c1, c2, c3), ["Rojo", "Amarillo", "Verde"]):
    col.metric(f"Combinaciones en {color.lower()}", int((t["semaforo"] == color).sum()))

orden_deptos = sorted(t["nombre_oficial"].unique(), reverse=True)
orden_areas = [nombres[i] for i in sorted(t["id_area"].unique())]
codigo = {"Sin dato": 0, "Verde": 1, "Amarillo": 2, "Rojo": 3}
z = t.pivot(index="nombre_oficial", columns="area", values="semaforo").reindex(index=orden_deptos, columns=orden_areas)
texto = (t.assign(txt=t.apply(lambda r: "—" if np.isnan(r["brecha"]) else f"{r['brecha']:.1f} | {r['pct_bajo']:.0f}%", axis=1))
         .pivot(index="nombre_oficial", columns="area", values="txt").reindex(index=orden_deptos, columns=orden_areas))
escala = [[0, comun.SEMAFORO["Sin dato"]], [0.25, comun.SEMAFORO["Sin dato"]], [0.25, comun.SEMAFORO["Verde"]],
          [0.5, comun.SEMAFORO["Verde"]], [0.5, comun.SEMAFORO["Amarillo"]], [0.75, comun.SEMAFORO["Amarillo"]],
          [0.75, comun.SEMAFORO["Rojo"]], [1, comun.SEMAFORO["Rojo"]]]
fig = go.Figure(go.Heatmap(z=z.apply(lambda s: s.map(codigo)).values, x=orden_areas, y=orden_deptos, text=texto.values,
                           texttemplate="%{text}", colorscale=escala, zmin=-0.5, zmax=3.5, showscale=False,
                           xgap=3, ygap=3, hovertemplate="%{y} · %{x}<br>brecha | % nivel bajo: %{text}<extra></extra>"))
fig.update_layout(title="Celda: brecha | % de estudiantes en nivel bajo", height=max(400, 26 * len(orden_deptos)),
                  xaxis_side="top")
st.plotly_chart(fig, use_container_width=True)

st.subheader("Combinaciones en rojo, ordenadas por brecha")
rojas = t[t["semaforo"] == "Rojo"].sort_values("brecha", ascending=False)
st.dataframe(rojas[["nombre_oficial", "area", "brecha", "pct_bajo", "n_oficial", "n_no_oficial"]]
             .rename(columns={"nombre_oficial": "Departamento", "area": "Área", "pct_bajo": "% nivel bajo"}).round(1),
             use_container_width=True, hide_index=True)
st.caption(comun.FUENTE)
