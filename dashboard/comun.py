"""Funciones compartidas por las páginas del dashboard: carga de datos, filtros
de la barra lateral y cálculo de promedios y brechas a partir de los cubos
(suma de puntajes / número de estudiantes)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

DATOS = Path(__file__).resolve().parent / "datos"
ANIOS = [2019, 2020, 2022]
ID_GLOBAL = 6
COLOR = {"OFICIAL": "#2563a8", "NO OFICIAL": "#e07b24"}
NOMBRE_TIPO = {"OFICIAL": "Oficial", "NO OFICIAL": "No oficial"}
SEMAFORO = {"Rojo": "#d64541", "Amarillo": "#f2c14e", "Verde": "#4caf6a", "Sin dato": "#d9d9d9"}
ORDEN_ESTRATO = ["Estrato 1", "Estrato 2", "Estrato 3", "Estrato 4", "Estrato 5", "Estrato 6", "Sin Estrato", ""]
ORDEN_EDUCACION = ["Ninguno", "Primaria incompleta", "Primaria completa", "Secundaria (Bachillerato) incompleta",
                   "Secundaria (Bachillerato) completa", "Técnica o tecnológica incompleta",
                   "Técnica o tecnológica completa", "Educación profesional incompleta",
                   "Educación profesional completa", "Postgrado", "No sabe", "No Aplica", ""]
FUENTE = "Fuente: ICFES, Saber 11 calendario A (2019, 2020 y 2022); MEN; DANE. Cálculos propios."


def etiqueta(valor):
    """Solo para mostrar: los campos vacíos de la base se rotulan como '(sin dato)'."""
    return "(sin dato)" if valor == "" or pd.isna(valor) else valor


@st.cache_data
def cargar():
    leer = lambda nombre: pd.read_parquet(DATOS / f"{nombre}.parquet")
    datos = {nombre: leer(nombre) for nombre in ["cubo_puntaje", "cubo_niveles", "cubo_hogar", "cubo_mapa_calor",
                                                  "contexto", "departamentos", "areas", "niveles"]}
    datos["geo"] = json.loads((DATOS / "departamentos.geojson").read_text(encoding="utf-8"))
    return datos


def barra_filtros():
    """Dibuja los filtros en la barra lateral. Se llama una vez desde app.py, así
    que los valores se conservan al cambiar de página."""
    d = cargar()
    deptos = d["departamentos"].sort_values("nombre_oficial")
    st.sidebar.header("Filtros")
    st.sidebar.selectbox("Año", ANIOS[::-1], key="f_anio")
    st.sidebar.multiselect("Región", sorted(deptos["region"].unique()), key="f_regiones", placeholder="Todas")
    regiones = st.session_state.get("f_regiones") or list(deptos["region"].unique())
    opciones = deptos[deptos["region"].isin(regiones)]
    st.sidebar.multiselect("Departamento", opciones["cod_depto"], key="f_deptos", placeholder="Todos",
                           format_func=dict(zip(deptos["cod_depto"], deptos["nombre_oficial"])).get)
    st.sidebar.multiselect("Tipo de colegio", list(NOMBRE_TIPO), key="f_tipos", placeholder="Ambos",
                           format_func=NOMBRE_TIPO.get)
    st.sidebar.multiselect("Zona", ["URBANO", "RURAL"], key="f_zonas", placeholder="Ambas", format_func=str.capitalize)
    st.sidebar.multiselect("Estrato", ORDEN_ESTRATO, key="f_estratos", placeholder="Todos", format_func=etiqueta)
    areas = d["areas"].sort_values("id_area")
    st.sidebar.selectbox("Área de la prueba", areas["id_area"], key="f_area",
                         format_func=dict(zip(areas["id_area"], areas["nombre_area"])).get, index=len(areas) - 1)
    st.sidebar.caption("Un filtro vacío equivale a «todos». Cada página indica qué filtros usa.")


def filtros():
    """Valores actuales de los filtros. Las listas vacías significan «todos»."""
    d = cargar()
    deptos = d["departamentos"]
    regiones = st.session_state.get("f_regiones") or []
    seleccion = st.session_state.get("f_deptos") or []
    if not seleccion and regiones:
        seleccion = deptos.loc[deptos["region"].isin(regiones), "cod_depto"].tolist()
    return {"anio": st.session_state.get("f_anio", 2022), "deptos": seleccion,
            "tipos": st.session_state.get("f_tipos") or [], "zonas": st.session_state.get("f_zonas") or [],
            "estratos": st.session_state.get("f_estratos") or [], "area": st.session_state.get("f_area", ID_GLOBAL)}


def filtrar(tabla, f, usar=("anio", "deptos", "tipos", "zonas", "estratos")):
    columnas = {"anio": "anio", "deptos": "cod_depto", "tipos": "naturaleza", "zonas": "zona", "estratos": "estrato"}
    mascara = pd.Series(True, index=tabla.index)
    for clave in usar:
        valores = [f[clave]] if clave == "anio" else f[clave]
        if valores:
            mascara &= tabla[columnas[clave]].isin(valores)
    return tabla[mascara]


def resumen(tabla, por):
    """n y promedio por tipo de colegio, y brecha (no oficial − oficial)."""
    g = tabla.groupby([*por, "naturaleza"], observed=True)[["n", "suma"]].sum().reset_index()
    g["prom"] = g["suma"] / g["n"]
    ancho = g.pivot_table(index=por, columns="naturaleza", values=["n", "prom"], observed=True)
    t = pd.DataFrame(index=ancho.index)
    for tipo, sufijo in [("OFICIAL", "oficial"), ("NO OFICIAL", "no_oficial")]:
        t[f"n_{sufijo}"] = ancho["n"][tipo].fillna(0).astype(int) if tipo in ancho["n"] else 0
        t[f"prom_{sufijo}"] = ancho["prom"][tipo] if tipo in ancho["prom"] else np.nan
    t["brecha"] = t["prom_no_oficial"] - t["prom_oficial"]
    return t.reset_index()


def describir_filtros(f, usados):
    d = cargar()
    nombres = dict(zip(d["departamentos"]["cod_depto"], d["departamentos"]["nombre_oficial"]))
    partes = []
    if "anio" in usados:
        partes.append(f"Año {f['anio']}")
    if "deptos" in usados:
        partes.append("Departamentos: " + (", ".join(nombres[c] for c in f["deptos"]) if f["deptos"] else "todos"))
    if "tipos" in usados:
        partes.append("Tipo: " + (", ".join(NOMBRE_TIPO[t] for t in f["tipos"]) if f["tipos"] else "ambos"))
    if "zonas" in usados:
        partes.append("Zona: " + (", ".join(z.capitalize() for z in f["zonas"]) if f["zonas"] else "ambas"))
    if "estratos" in usados:
        partes.append("Estrato: " + (", ".join(etiqueta(e) for e in f["estratos"]) if f["estratos"] else "todos"))
    if "area" in usados:
        partes.append("Área: " + d["areas"].set_index("id_area").loc[f["area"], "nombre_area"])
    st.caption("Filtros aplicados — " + " · ".join(partes))


def aviso_brecha(f):
    if len(f["tipos"]) == 1:
        st.info("La brecha compara los dos tipos de colegio, así que en esta página se ignora el filtro «Tipo de colegio».")
