"""Calcula, desde las tablas del modelo (data/processed/modelo/), los resultados
que responden las preguntas P1 a P9 y los guarda en outputs/resultados/python/.

Solo usa promedios, conteos, porcentajes, desviación estándar, mediana,
correlación de Pearson y terciles, sobre las variables tal como vienen en la base.
La brecha es el promedio de los colegios no oficiales menos el de los oficiales.
Los mismos resultados se calculan en R (src/analisis/r/01_resultados.R) para
compararlos con src/analisis/comparar_python_r.py.

Uso:
    python src/analisis/python/01_resultados.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[3]
MODELO = RAIZ / "data" / "processed" / "modelo"
SALIDA = RAIZ / "outputs" / "resultados" / "python"
ANIO_PRIORIZACION = 2022
ID_GLOBAL = 6
VARIABLES_HOGAR = ["estrato", "educacion_madre", "educacion_padre", "tiene_computador", "tiene_internet"]
INDICADORES = ["ipm_total", "pobreza_monetaria", "cobertura_neta_media", "desercion_media"]


def leer(nombre, **kwargs):
    return pd.read_csv(MODELO / f"{nombre}.csv", keep_default_na=False, na_values=[""], **kwargs)


def guardar(tabla, nombre):
    tabla.to_csv(SALIDA / f"{nombre}.csv", index=False, encoding="utf-8")
    print(f"{nombre:<26}{len(tabla):>8,} filas")


def resumen(datos, por, valor):
    """n, promedio, desviación estándar y mediana por tipo de colegio, y la brecha."""
    g = (datos.groupby([*por, "naturaleza"])[valor]
         .agg(n="size", prom="mean", desv="std", mediana="median")
         .unstack("naturaleza"))
    t = pd.DataFrame(index=g.index)
    for tipo, sufijo in [("OFICIAL", "oficial"), ("NO OFICIAL", "no_oficial")]:
        t[f"n_{sufijo}"] = g[("n", tipo)].fillna(0).astype(int)
        for medida in ["prom", "desv", "mediana"]:
            t[f"{medida}_{sufijo}"] = g[(medida, tipo)]
    t["brecha"] = t["prom_no_oficial"] - t["prom_oficial"]
    return t.reset_index()


SALIDA.mkdir(parents=True, exist_ok=True)

dim_departamento = leer("dim_departamento", dtype={"cod_depto": str})
dim_municipio = leer("dim_municipio", dtype=str)
dim_colegio = leer("dim_colegio", dtype=str, usecols=["id_colegio", "naturaleza", "zona", "cod_mpio"])
colegio = dim_colegio.merge(dim_municipio[["cod_mpio", "cod_depto"]], on="cod_mpio").drop(columns="cod_mpio")
dim_hogar = leer("dim_hogar", dtype=str).astype({"id_hogar": int})
dim_area = leer("dim_area")
dim_nivel = leer("dim_nivel_desempeno", dtype={"nivel": str})
contexto = leer("fact_contexto_departamental", dtype={"cod_depto": str})

glob = (leer("fact_resultado_global", usecols=["anio", "id_colegio", "id_hogar", "puntaje_global"])
        .merge(colegio, on="id_colegio"))
area = (leer("fact_resultado_area", usecols=["id_area", "anio", "id_colegio", "id_nivel", "puntaje", "es_nivel_bajo"])
        .merge(colegio, on="id_colegio"))
assert glob["naturaleza"].notna().all() and area["naturaleza"].notna().all()
nombre_area = dim_area.set_index("id_area")["nombre_area"]

# --- P1: brecha en el puntaje global, nacional --------------------------------
p1 = resumen(glob, ["anio"], "puntaje_global")
guardar(p1, "p1_brecha_global")

# --- P2: brecha por área, nacional --------------------------------------------
p2 = resumen(area, ["anio", "id_area"], "puntaje")
p2.insert(2, "nombre_area", p2["id_area"].map(nombre_area))
guardar(p2, "p2_brecha_area")

# --- P3: distribución por nivel de desempeño ----------------------------------
p3 = area.groupby(["anio", "id_area", "naturaleza", "id_nivel"]).size().rename("n").reset_index()
p3["pct"] = 100 * p3["n"] / p3.groupby(["anio", "id_area", "naturaleza"])["n"].transform("sum")
p3 = p3.merge(dim_nivel[["id_nivel", "nivel", "es_nivel_bajo"]], on="id_nivel")
p3.insert(2, "nombre_area", p3["id_area"].map(nombre_area))
p3 = p3[["anio", "id_area", "nombre_area", "naturaleza", "id_nivel", "nivel", "es_nivel_bajo", "n", "pct"]]
guardar(p3.sort_values(["anio", "id_area", "naturaleza", "id_nivel"]), "p3_niveles")

# --- P4: condiciones del hogar ------------------------------------------------
glob_hogar = glob.merge(dim_hogar, on="id_hogar")
partes = []
for variable in VARIABLES_HOGAR:
    datos = glob_hogar.assign(categoria=glob_hogar[variable].fillna(""))
    t = resumen(datos, ["anio", "categoria"], "puntaje_global")
    t.insert(1, "variable", variable)
    partes.append(t)
guardar(pd.concat(partes, ignore_index=True), "p4_hogar")

mapa = (glob_hogar.assign(estrato=glob_hogar["estrato"].fillna(""),
                          educacion_madre=glob_hogar["educacion_madre"].fillna(""))
        .groupby(["anio", "estrato", "educacion_madre"])["puntaje_global"]
        .agg(n="size", prom="mean").reset_index())
guardar(mapa, "p4_mapa_calor")

# --- P5: brecha por departamento y zona (puntaje global) ----------------------
por_zona = pd.concat([glob, glob.assign(zona="TOTAL")])
p5 = resumen(por_zona, ["anio", "cod_depto", "zona"], "puntaje_global")
total = por_zona.groupby(["anio", "cod_depto", "zona"])["puntaje_global"].agg(n_total="size", prom_total="mean").reset_index()
p5 = (p5.merge(total, on=["anio", "cod_depto", "zona"])
      .merge(dim_departamento[["cod_depto", "nombre_oficial", "region"]], on="cod_depto"))
guardar(p5.sort_values(["anio", "cod_depto", "zona"]), "p5_departamento_zona")
guardar(resumen(glob, ["anio", "zona"], "puntaje_global"), "p5_zona_nacional")

# --- P6: evolución (2021 sin dato) --------------------------------------------
evol = pd.concat([p1.assign(id_area=ID_GLOBAL), p2.drop(columns="nombre_area")], ignore_index=True)
evol = evol[["anio", "id_area", "prom_oficial", "prom_no_oficial", "brecha"]]
malla = pd.MultiIndex.from_product([[2019, 2020, 2021, 2022], dim_area["id_area"]], names=["anio", "id_area"]).to_frame(index=False)
p6 = malla.merge(evol, on=["anio", "id_area"], how="left")
p6.insert(2, "nombre_area", p6["id_area"].map(nombre_area))
guardar(p6, "p6_evolucion")

# --- P7 y P8: relación con pobreza, cobertura y deserción ---------------------
depto = p5[p5["zona"] == "TOTAL"][["anio", "cod_depto", "nombre_oficial", "n_oficial", "n_no_oficial", "prom_total", "brecha"]]
depto = depto.merge(contexto, on=["anio", "cod_depto"], how="left")
guardar(depto[["anio", "cod_depto", "nombre_oficial", "n_oficial", "n_no_oficial", "prom_total", "brecha",
               "ipm_total", "pobreza_monetaria"]], "p7_pobreza")
guardar(depto[["anio", "cod_depto", "nombre_oficial", "n_oficial", "n_no_oficial", "prom_total", "brecha",
               "cobertura_neta_media", "desercion_media"]], "p8_cobertura")

filas = []
for anio, datos in depto.groupby("anio"):
    for y in ["brecha", "prom_total"]:
        for x in INDICADORES:
            par = datos[[x, y]].dropna()
            if len(par) >= 3:
                filas.append({"anio": anio, "variable_x": x, "variable_y": y, "n": len(par),
                              "r_pearson": np.corrcoef(par[x], par[y])[0, 1]})
guardar(pd.DataFrame(filas), "p78_correlaciones")

# --- P9: priorización por departamento y área (2022) ---------------------------
a22 = area[area["anio"] == ANIO_PRIORIZACION]
p9 = resumen(a22, ["cod_depto", "id_area"], "puntaje")[["cod_depto", "id_area", "n_oficial", "n_no_oficial", "brecha"]]
bajo = a22.groupby(["cod_depto", "id_area"]).agg(n_total=("puntaje", "size"), pct_bajo=("es_nivel_bajo", "mean")).reset_index()
bajo["pct_bajo"] *= 100
p9 = p9.merge(bajo, on=["cod_depto", "id_area"]).merge(dim_departamento[["cod_depto", "nombre_oficial"]], on="cod_depto")
p9.insert(2, "nombre_area", p9["id_area"].map(nombre_area))

# Terciles sobre las combinaciones con brecha calculable; "tercil superior" = por encima del percentil 2/3.
con_brecha = p9["brecha"].notna()
corte_brecha = np.quantile(p9.loc[con_brecha, "brecha"], 2 / 3)
corte_bajo = np.quantile(p9.loc[con_brecha, "pct_bajo"], 2 / 3)
altos = (p9["brecha"] > corte_brecha).astype(int) + (p9["pct_bajo"] > corte_bajo).astype(int)
p9["semaforo"] = np.where(~con_brecha, "", np.select([altos == 2, altos == 1], ["Rojo", "Amarillo"], "Verde"))
p9["corte_brecha"] = corte_brecha
p9["corte_pct_bajo"] = corte_bajo
guardar(p9.sort_values(["cod_depto", "id_area"]), "p9_priorizacion")

# --- Verificación contra agg_brecha -------------------------------------------
agg = leer("agg_brecha", dtype={"cod_depto": str})
agg = agg[agg["id_area"] == ID_GLOBAL].merge(p5, on=["anio", "cod_depto", "zona"], suffixes=("_agg", ""))
diferencia = (agg["brecha_agg"] - agg["brecha"]).abs().max()
# agg_brecha redondea cada promedio a 2 decimales antes de restar, así que la brecha puede diferir hasta en 0,01.
assert len(agg) == len(p5) and diferencia <= 0.01, "P5 no coincide con agg_brecha"
print(f"\nP5 coincide con agg_brecha (diferencia máxima {diferencia:.4f}, por el redondeo de agg_brecha).")
print("Brecha global nacional:", ", ".join(f"{a}: {b:.2f}" for a, b in zip(p1["anio"], p1["brecha"])))
