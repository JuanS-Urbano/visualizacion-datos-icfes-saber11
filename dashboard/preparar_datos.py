"""Prepara los datos del dashboard a partir de las tablas del modelo
(data/processed/modelo/) y los guarda en dashboard/datos/.

Para que la app no cargue los casi 8 millones de filas de los hechos, se guardan
conteos y sumas de puntaje por combinación de filtros. Los promedios del
dashboard se calculan como suma / conteo, así que son exactos frente a los hechos.

- cubo_puntaje.parquet: año × departamento × tipo de colegio × zona × estrato ×
  área (1 a 5 y 6 = global): n, suma del puntaje y n en nivel bajo.
- cubo_niveles.parquet: lo mismo, por nivel de desempeño (áreas 1 a 5).
- cubo_hogar.parquet: puntaje global por variable del hogar y su categoría.
- cubo_mapa_calor.parquet: puntaje global por estrato × educación de la madre.
- contexto.parquet, departamentos.parquet, areas.parquet, niveles.parquet y
  departamentos.geojson: tablas de apoyo.

Uso:
    python dashboard/preparar_datos.py
"""
import json
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
MODELO = RAIZ / "data" / "processed" / "modelo"
SALIDA = RAIZ / "dashboard" / "datos"
ID_GLOBAL = 6
VARIABLES_HOGAR = ["estrato", "educacion_madre", "educacion_padre", "tiene_computador", "tiene_internet"]
FILTROS = ["anio", "cod_depto", "naturaleza", "zona", "estrato"]


def leer(nombre, **kwargs):
    return pd.read_csv(MODELO / f"{nombre}.csv", keep_default_na=False, **kwargs)


def guardar(tabla, nombre):
    tabla.to_parquet(SALIDA / f"{nombre}.parquet", index=False)
    print(f"{nombre:<20}{len(tabla):>10,} filas")


SALIDA.mkdir(parents=True, exist_ok=True)

colegio = (leer("dim_colegio", dtype=str, usecols=["id_colegio", "naturaleza", "zona", "cod_mpio"])
           .merge(leer("dim_municipio", dtype=str)[["cod_mpio", "cod_depto"]], on="cod_mpio").drop(columns="cod_mpio"))
hogar = leer("dim_hogar", dtype=str).astype({"id_hogar": int})

glob = (leer("fact_resultado_global", usecols=["anio", "id_colegio", "id_hogar", "puntaje_global"], dtype={"id_colegio": str})
        .merge(colegio, on="id_colegio").merge(hogar, on="id_hogar"))
area = (leer("fact_resultado_area", usecols=["id_area", "anio", "id_colegio", "id_hogar", "id_nivel", "puntaje", "es_nivel_bajo"],
             dtype={"id_colegio": str, "es_nivel_bajo": str})
        .merge(colegio, on="id_colegio").merge(hogar[["id_hogar", "estrato"]], on="id_hogar"))
area["es_nivel_bajo"] = area["es_nivel_bajo"] == "True"

# --- Puntaje por área y global -------------------------------------------------
por_area = (area.groupby([*FILTROS, "id_area"])
            .agg(n=("puntaje", "size"), suma=("puntaje", "sum"), n_bajo=("es_nivel_bajo", "sum")).reset_index())
por_global = (glob.groupby(FILTROS).agg(n=("puntaje_global", "size"), suma=("puntaje_global", "sum")).reset_index()
              .assign(id_area=ID_GLOBAL, n_bajo=0))
guardar(pd.concat([por_area, por_global], ignore_index=True), "cubo_puntaje")

# --- Niveles -------------------------------------------------------------------
guardar(area.groupby([*FILTROS, "id_area", "id_nivel"]).size().rename("n").reset_index(), "cubo_niveles")

# --- Hogar ----------------------------------------------------------------------
partes = []
for variable in VARIABLES_HOGAR:
    t = (glob.assign(categoria=glob[variable]).groupby([*FILTROS, "categoria"])
         .agg(n=("puntaje_global", "size"), suma=("puntaje_global", "sum")).reset_index())
    t.insert(5, "variable", variable)
    partes.append(t)
guardar(pd.concat(partes, ignore_index=True), "cubo_hogar")

guardar(glob.groupby([*FILTROS, "educacion_madre"]).agg(n=("puntaje_global", "size"), suma=("puntaje_global", "sum")).reset_index(),
        "cubo_mapa_calor")

# --- Tablas de apoyo ---------------------------------------------------------------
guardar(leer("fact_contexto_departamental", dtype={"cod_depto": str}, na_values=[""]), "contexto")
guardar(leer("dim_departamento", dtype=str), "departamentos")
guardar(leer("dim_area"), "areas")
guardar(leer("dim_nivel_desempeno", dtype={"nivel": str, "es_nivel_bajo": str})
        .assign(es_nivel_bajo=lambda t: t["es_nivel_bajo"] == "True"), "niveles")
# Plotly dibuja los mapas con d3-geo, que espera los anillos en sentido horario; el GeoJSON
# (estándar RFC 7946) los trae en sentido antihorario. Se invierte el orden de los vértices
# en la copia del dashboard; el archivo original no cambia.
geo = json.loads((RAIZ / "data" / "processed" / "geo" / "departamentos.geojson").read_text(encoding="utf-8"))
for f in geo["features"]:
    poligonos = [f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"]
    for poligono in poligonos:
        for anillo in poligono:
            anillo.reverse()
(SALIDA / "departamentos.geojson").write_text(json.dumps(geo, ensure_ascii=False), encoding="utf-8")
print("departamentos.geojson copiado (anillos en sentido horario para Plotly)")
