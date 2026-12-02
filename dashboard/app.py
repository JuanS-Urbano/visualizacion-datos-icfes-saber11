"""Dashboard: brechas en Saber 11 entre colegios oficiales y no oficiales.

Uso (desde la raíz del proyecto):
    python dashboard/preparar_datos.py   # solo la primera vez o si cambian los datos
    streamlit run dashboard/app.py
"""
import streamlit as st

import comun

st.set_page_config(page_title="Brechas Saber 11", page_icon="📊", layout="wide")

paginas = [
    st.Page("paginas/inicio.py", title="Inicio", default=True),
    st.Page("paginas/a1_magnitud.py", title="A1 · Magnitud de la brecha"),
    st.Page("paginas/a2_niveles.py", title="A2 · Desempeños bajos"),
    st.Page("paginas/a3_hogar.py", title="A3 · Condiciones del hogar"),
    st.Page("paginas/a4_evolucion.py", title="A4 · Evolución"),
    st.Page("paginas/a5_territorio.py", title="A5 · Territorio"),
    st.Page("paginas/a6_contexto.py", title="A6 · Pobreza, cobertura y deserción"),
    st.Page("paginas/a7_priorizacion.py", title="A7 · Priorización"),
]
navegacion = st.navigation(paginas)
comun.barra_filtros()
navegacion.run()
