import streamlit as st

import comun

d = comun.cargar()
f = comun.filtros()

st.title("Brechas en Saber 11: colegios oficiales y no oficiales")
st.markdown(
    "Este tablero compara los resultados de la prueba Saber 11 entre colegios **oficiales** y **no oficiales** "
    "en Colombia (calendario A de 2019, 2020 y 2022). Definimos la **brecha** como el puntaje promedio de los "
    "colegios no oficiales menos el de los oficiales. Use los filtros de la izquierda y las páginas del menú para "
    "ver la brecha por área, nivel de desempeño, condiciones del hogar, año, departamento y contexto territorial."
)

usados = ("anio", "deptos", "zonas", "estratos")
comun.describir_filtros(f, usados)
glob = comun.filtrar(d["cubo_puntaje"][d["cubo_puntaje"]["id_area"] == comun.ID_GLOBAL], f, usados)
r = comun.resumen(glob.assign(total=1), ["total"]).iloc[0]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Estudiantes", f"{int(r['n_oficial'] + r['n_no_oficial']):,}".replace(",", "."))
c2.metric("Promedio oficial", f"{r['prom_oficial']:.1f}")
c3.metric("Promedio no oficial", f"{r['prom_no_oficial']:.1f}")
c4.metric("Brecha (puntaje global)", f"{r['brecha']:.1f}")

st.subheader("Qué responde cada página")
st.markdown("""
| Página | Pregunta |
|---|---|
| A1 · Magnitud | ¿Qué tan grande es la brecha en el puntaje global y en qué área es mayor? (P1, P2) |
| A2 · Desempeños bajos | ¿En qué áreas hay más estudiantes en los niveles más bajos, según el tipo de colegio? (P3) |
| A3 · Condiciones del hogar | ¿Qué factores del hogar se asocian con el puntaje, y la brecha se mantiene en condiciones parecidas? (P4) |
| A4 · Evolución | ¿Cómo cambió la brecha antes, durante y después de la pandemia? (P6) |
| A5 · Territorio | ¿Cómo varía la brecha por departamento y zona? (P5) |
| A6 · Pobreza, cobertura y deserción | ¿Los departamentos más pobres o con menos cobertura tienen brechas o puntajes distintos? (P7, P8) |
| A7 · Priorización | ¿Dónde y en qué áreas conviene concentrar los programas de mejora? (P9) |
""")
st.warning("No hay resultados de calendario A para **2021**: el ICFES no los publica en sus datos abiertos. "
           "Ese año aparece como «sin dato» en la evolución.")
st.caption(comun.FUENTE)
