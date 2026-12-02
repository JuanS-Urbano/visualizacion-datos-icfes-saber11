"""Verifica el dashboard sin abrir el navegador:
1. Ejecuta cada página con streamlit.testing (sin filtros y con filtros) y
   comprueba que no haya errores.
2. Comprueba que, sin filtros, los cubos dan los mismos resultados que
   outputs/resultados/python/ (P1, P2, P5 y P9).

Uso:
    python dashboard/verificar_dashboard.py
"""
import sys
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

DASHBOARD = Path(__file__).resolve().parent
RESULTADOS = DASHBOARD.parent / "outputs" / "resultados" / "python"
sys.path.insert(0, str(DASHBOARD))
import comun  # noqa: E402

PAGINAS = sorted((DASHBOARD / "paginas").glob("*.py"))
ESCENARIOS = {
    "sin filtros": {},
    "con filtros": {"f_anio": 2019, "f_regiones": ["Caribe"], "f_zonas": ["RURAL"], "f_estratos": ["Estrato 1", "Estrato 2"],
                    "f_area": 5},
    "un solo tipo": {"f_anio": 2020, "f_tipos": ["OFICIAL"], "f_deptos": ["05", "11"], "f_area": 2},
}

errores = 0
for pagina in PAGINAS:
    for nombre, estado in ESCENARIOS.items():
        prueba = AppTest.from_file(str(DASHBOARD / "app.py"), default_timeout=120)
        for clave, valor in estado.items():
            prueba.session_state[clave] = valor
        prueba.switch_page(str(pagina.relative_to(DASHBOARD)))
        prueba.run()
        if prueba.exception:
            errores += 1
            print(f"ERROR  {pagina.name} ({nombre}): {prueba.exception[0].message}")
        else:
            print(f"ok     {pagina.name} ({nombre})")

# --- Sin filtros, los cubos reproducen outputs/resultados/python ------------------------------
d = comun.cargar.__wrapped__()
todos = {"anio": None, "deptos": [], "tipos": [], "zonas": [], "estratos": [], "area": 6}
cubo = d["cubo_puntaje"]
comprobaciones = []

p2 = pd.read_csv(RESULTADOS / "p2_brecha_area.csv")
p1 = pd.read_csv(RESULTADOS / "p1_brecha_global.csv").assign(id_area=6)
esperado = pd.concat([p1, p2])[["anio", "id_area", "brecha"]]
calculado = comun.resumen(cubo, ["anio", "id_area"])[["anio", "id_area", "brecha"]]
union = esperado.merge(calculado, on=["anio", "id_area"], suffixes=("_res", "_cubo"))
comprobaciones.append(("P1 y P2 (brecha nacional por año y área)", len(union) == len(esperado),
                       (union["brecha_res"] - union["brecha_cubo"]).abs().max()))

p5 = pd.read_csv(RESULTADOS / "p5_departamento_zona.csv", dtype={"cod_depto": str})
p5 = p5[p5["zona"] != "TOTAL"][["anio", "cod_depto", "zona", "brecha"]]
calculado = comun.resumen(cubo[cubo["id_area"] == 6], ["anio", "cod_depto", "zona"])[["anio", "cod_depto", "zona", "brecha"]]
union = p5.merge(calculado, on=["anio", "cod_depto", "zona"], suffixes=("_res", "_cubo"))
comprobaciones.append(("P5 (brecha por departamento y zona)", len(union) == len(p5),
                       (union["brecha_res"] - union["brecha_cubo"]).abs().max()))

p9 = pd.read_csv(RESULTADOS / "p9_priorizacion.csv", dtype={"cod_depto": str})
c22 = cubo[(cubo["anio"] == 2022) & (cubo["id_area"] != 6)]
bajo = c22.groupby(["cod_depto", "id_area"])[["n", "n_bajo"]].sum()
bajo = (100 * bajo["n_bajo"] / bajo["n"]).rename("pct_cubo").reset_index()
union = p9.merge(bajo, on=["cod_depto", "id_area"])
comprobaciones.append(("P9 (% en nivel bajo, 2022)", len(union) == len(p9), (union["pct_bajo"] - union["pct_cubo"]).abs().max()))

print()
for nombre, filas_ok, diferencia in comprobaciones:
    estado = "ok   " if filas_ok and diferencia < 1e-9 else "ERROR"
    errores += estado == "ERROR"
    print(f"{estado}  {nombre}: diferencia máxima {diferencia:.2e}")
print(f"\n{'Sin errores.' if errores == 0 else f'{errores} errores.'}")
sys.exit(1 if errores else 0)
