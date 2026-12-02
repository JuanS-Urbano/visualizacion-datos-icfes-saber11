"""Compara los resultados de Python (outputs/resultados/python/) con los de R
(outputs/resultados/r/) y escribe outputs/resultados/comparacion_python_r.md.

Para cada archivo verifica que:
- tenga las mismas columnas y las mismas filas (por sus columnas llave);
- los conteos y los textos sean idénticos;
- los valores numéricos difieran en 0,01 o menos (en la práctica la diferencia
  es de redondeo de punto flotante).

Uso:
    python src/analisis/comparar_python_r.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
PYTHON = RAIZ / "outputs" / "resultados" / "python"
R = RAIZ / "outputs" / "resultados" / "r"
REPORTE = RAIZ / "outputs" / "resultados" / "comparacion_python_r.md"
TOLERANCIA = 0.01

LLAVES = {
    "p1_brecha_global": ["anio"],
    "p2_brecha_area": ["anio", "id_area"],
    "p3_niveles": ["anio", "id_area", "naturaleza", "id_nivel"],
    "p4_hogar": ["anio", "variable", "categoria"],
    "p4_mapa_calor": ["anio", "estrato", "educacion_madre"],
    "p5_departamento_zona": ["anio", "cod_depto", "zona"],
    "p5_zona_nacional": ["anio", "zona"],
    "p6_evolucion": ["anio", "id_area"],
    "p7_pobreza": ["anio", "cod_depto"],
    "p8_cobertura": ["anio", "cod_depto"],
    "p78_correlaciones": ["anio", "variable_x", "variable_y"],
    "p9_priorizacion": ["cod_depto", "id_area"],
}


def leer(carpeta, nombre):
    return pd.read_csv(carpeta / f"{nombre}.csv", dtype=str, keep_default_na=False)


def comparar(nombre, llaves):
    py, r = leer(PYTHON, nombre), leer(R, nombre)
    if set(py.columns) != set(r.columns):
        return False, f"columnas distintas: {sorted(set(py.columns) ^ set(r.columns))}"
    unido = py.merge(r, on=llaves, how="outer", suffixes=("_py", "_r"), indicator=True)
    if not (unido["_merge"] == "both").all() or len(py) != len(r):
        return False, f"filas distintas ({len(py)} en Python, {len(r)} en R)"

    diferencia_max = 0.0
    for columna in [c for c in py.columns if c not in llaves]:
        a, b = unido[f"{columna}_py"], unido[f"{columna}_r"]
        num_a, num_b = pd.to_numeric(a, errors="coerce"), pd.to_numeric(b, errors="coerce")
        es_numero = (num_a.notna() | (a == "")).all() and (num_b.notna() | (b == "")).all() and num_a.notna().any()
        if es_numero:
            if not ((num_a.isna()) == (num_b.isna())).all():
                return False, f"`{columna}`: vacíos en filas distintas"
            dif = (num_a - num_b).abs().max()
            if dif > TOLERANCIA:
                return False, f"`{columna}`: diferencia máxima {dif:.6g}"
            diferencia_max = max(diferencia_max, 0.0 if np.isnan(dif) else dif)
        elif not (a.str.lower() == b.str.lower()).all():
            return False, f"`{columna}`: textos distintos en {(a.str.lower() != b.str.lower()).sum()} filas"
    return True, f"{len(py)} filas, {len(py.columns)} columnas; diferencia numérica máxima {diferencia_max:.2e}"


filas = []
for nombre, llaves in LLAVES.items():
    coincide, detalle = comparar(nombre, llaves)
    filas.append((nombre, coincide, detalle))
    print(f"{'coincide   ' if coincide else 'NO COINCIDE'}  {nombre}: {detalle}")

lineas = [
    "# Comparación de resultados Python y R",
    "",
    "Generado por `src/analisis/comparar_python_r.py`. Cada archivo de `outputs/resultados/python/` se compara con su par en "
    f"`outputs/resultados/r/`: mismas columnas, mismas filas, conteos y textos idénticos y valores numéricos con diferencia ≤ {TOLERANCIA}.",
    "",
    "| Archivo | Resultado | Detalle |",
    "|---|---|---|",
    *[f"| `{n}.csv` | {'Coincide' if c else '**No coincide**'} | {d} |" for n, c, d in filas],
    "",
]
REPORTE.write_text("\n".join(lineas), encoding="utf-8")
print(f"\n{sum(c for _, c, _ in filas)} de {len(filas)} archivos coinciden. Reporte: {REPORTE}")
