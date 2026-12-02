"""Construye DIM_DEPARTAMENTO: la tabla de equivalencias entre el código DANE de
2 dígitos y el nombre con que cada fuente escribe el departamento.

Los códigos y nombres del MEN y del ICFES vienen en sus archivos. Los anexos del
DANE solo traen nombres, así que se emparejan comparando los nombres
normalizados (sin tildes, mayúsculas, sin puntuación) más unos pocos alias.
La región es la que usa el DANE en el anexo de pobreza multidimensional; San
Andrés no pertenece a ninguna de esas regiones y queda como "Insular".

Uso:
    python src/limpieza/03_dim_departamento.py
"""
import re
import unicodedata
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
MEN = RAIZ / "data" / "raw" / "MEN_ESTADISTICAS_EN_EDUCACION_EN_PREESCOLAR,_BÁSICA_Y_MEDIA_POR_DEPARTAMENTO_20261013.csv"
SABER = RAIZ / "data" / "processed" / "saber11_resultados_unicos_2019_2022.csv"
IPM = RAIZ / "data" / "raw" / "anex-PMultidimensional-Departamental-2025.xlsx"
SALIDA = RAIZ / "data" / "processed" / "modelo" / "dim_departamento.csv"

# Nombres normalizados que no coinciden entre fuentes, llevados a una forma común.
ALIAS = {
    "VALLE": "VALLE DEL CAUCA",
    "NORTE SANTANDER": "NORTE DE SANTANDER",
    "BOGOTA D C": "BOGOTA",
    "ARCHIPIELAGO DE SAN ANDRES PROVIDENCIA Y SANTA CATALINA": "SAN ANDRES",
}

REGIONES = {
    "Caribe": ["08", "13", "20", "23", "70", "47", "44"],
    "Oriental": ["54", "68", "15", "25", "50"],
    "Central": ["17", "66", "63", "73", "41", "18", "05"],
    "Pacífica": ["27", "19", "52", "76"],
    "Bogotá": ["11"],
    "Orinoquía-Amazonía": ["81", "85", "86", "91", "94", "95", "97", "99"],
    "Insular": ["88"],
}


SALIDA.parent.mkdir(exist_ok=True)


def normalizar(nombre):
    sin_tildes = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    limpio = re.sub(r"[^A-Z ]", " ", sin_tildes.upper())
    limpio = re.sub(r"\s+", " ", limpio).strip()
    return ALIAS.get(limpio, limpio)


# El MEN escribe Bogotá como "Bogotá, D.C." o "Bogotá, D,C," según el año; se toma el más frecuente.
men = (pd.read_csv(MEN, dtype=str, usecols=["CÓDIGO_DEPARTAMENTO", "DEPARTAMENTO"])
       .value_counts().reset_index().drop_duplicates("CÓDIGO_DEPARTAMENTO"))
men["cod_depto"] = men["CÓDIGO_DEPARTAMENTO"].str.zfill(2)
dim = men.rename(columns={"DEPARTAMENTO": "nombre_men"})[["cod_depto", "nombre_men"]]
assert dim["cod_depto"].is_unique and len(dim) == 33

# El ICFES escribe Bogotá con y sin tilde según el año; se toma el más frecuente.
saber = pd.read_csv(SABER, dtype=str, usecols=["COLE_COD_DEPTO_UBICACION", "COLE_DEPTO_UBICACION"]).dropna()
icfes = (saber.value_counts().reset_index()
         .drop_duplicates("COLE_COD_DEPTO_UBICACION")
         .rename(columns={"COLE_COD_DEPTO_UBICACION": "cod_depto", "COLE_DEPTO_UBICACION": "nombre_icfes"}))
dim = dim.merge(icfes[["cod_depto", "nombre_icfes"]], on="cod_depto", how="left")

ipm = pd.read_excel(IPM, sheet_name="IPM_Departamentos", header=None)
nombres_dane = ipm.iloc[13:, 0].dropna()
nombres_dane = nombres_dane[~nombres_dane.str.startswith(("Fuente", "Datos", "Nota", "Actualizado"))]
dane = pd.DataFrame({"nombre_dane": nombres_dane.str.strip()})
dane["clave"] = dane["nombre_dane"].map(normalizar)

dim["clave"] = dim["nombre_men"].map(normalizar)
dim = dim.merge(dane, on="clave", how="left")

claves_icfes = dim["nombre_icfes"].map(normalizar)
assert (claves_icfes == dim["clave"]).all(), dim[claves_icfes != dim["clave"]]
assert dim["nombre_dane"].notna().all(), dim[dim["nombre_dane"].isna()]
assert len(dane) == 33 and dane["clave"].isin(dim["clave"]).all()

region = {cod: nombre for nombre, cods in REGIONES.items() for cod in cods}
dim["region"] = dim["cod_depto"].map(region)
assert dim["region"].notna().all()

dim["nombre_oficial"] = dim["nombre_dane"]
dim = dim[["cod_depto", "nombre_oficial", "nombre_icfes", "nombre_men", "nombre_dane", "region"]].sort_values("cod_depto")
dim.to_csv(SALIDA, index=False, encoding="utf-8")
print(dim.to_string(index=False))
print(f"\nArchivo: {SALIDA}")
