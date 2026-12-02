"""Genera los gráficos de los objetivos A1 a A7 con matplotlib, a partir de los
resultados de outputs/resultados/python/, y los guarda en outputs/figures/python/.

Requiere haber ejecutado antes src/analisis/python/01_resultados.py y
src/limpieza/07_geo_departamentos.py.

Uso:
    python src/analisis/python/02_graficos.py
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PatchCollection
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Polygon

RAIZ = Path(__file__).resolve().parents[3]
RESULTADOS = RAIZ / "outputs" / "resultados" / "python"
GEO = RAIZ / "data" / "processed" / "geo" / "departamentos.geojson"
SALIDA = RAIZ / "outputs" / "figures" / "python"
ANIO = 2022

COLOR = {"OFICIAL": "#2563a8", "NO OFICIAL": "#e07b24"}
COLOR_ANIO = {2019: "#9db4cf", 2020: "#5a86b8", 2022: "#1d3f73"}
SEMAFORO = {"Rojo": "#d64541", "Amarillo": "#f2c14e", "Verde": "#4caf6a", "": "#d9d9d9"}
ORDEN_ESTRATO = ["Estrato 1", "Estrato 2", "Estrato 3", "Estrato 4", "Estrato 5", "Estrato 6", "Sin Estrato", ""]
ORDEN_EDUCACION = ["Ninguno", "Primaria incompleta", "Primaria completa", "Secundaria (Bachillerato) incompleta",
                   "Secundaria (Bachillerato) completa", "Técnica o tecnológica incompleta",
                   "Técnica o tecnológica completa", "Educación profesional incompleta",
                   "Educación profesional completa", "Postgrado", "No sabe", "No Aplica", ""]
FUENTE = "Fuente: ICFES, Saber 11 (calendario A). Cálculos propios."

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 12, "figure.dpi": 150})


def leer(nombre):
    return pd.read_csv(RESULTADOS / f"{nombre}.csv", keep_default_na=False, na_values=[""],
                       dtype={"cod_depto": str, "categoria": str, "estrato": str, "educacion_madre": str, "semaforo": str})


def etiqueta(valor):
    """Solo para mostrar: los campos vacíos de la base se rotulan como '(sin dato)'."""
    return "(sin dato)" if valor == "" or pd.isna(valor) else valor


def guardar(fig, nombre, fuente=FUENTE):
    # La fuente va debajo de todo lo dibujado (incluidas las etiquetas inclinadas).
    fig.canvas.draw()
    bordes = [t.get_window_extent().y0 for ax in fig.axes if ax.axison
              for t in ax.get_xticklabels() + [ax.xaxis.label] if t.get_text()]
    bordes += [ax.get_legend().get_window_extent().y0 for ax in fig.axes if ax.get_legend()]
    y = 0.01 if not bordes else min(0.01, fig.transFigure.inverted().transform((0, min(bordes)))[1] - 0.02)
    fig.text(0.01, y, fuente, fontsize=7, color="#666666", va="top")
    fig.savefig(SALIDA / f"{nombre}.png", bbox_inches="tight")
    plt.close(fig)
    print(f"outputs/figures/python/{nombre}.png")


SALIDA.mkdir(parents=True, exist_ok=True)

# --- A1: brecha global --------------------------------------------------------
p1 = leer("p1_brecha_global")
fig, ax = plt.subplots(figsize=(7, 4))
x = np.arange(len(p1))
for i, (tipo, col) in enumerate([("OFICIAL", "prom_oficial"), ("NO OFICIAL", "prom_no_oficial")]):
    barras = ax.bar(x + (i - 0.5) * 0.38, p1[col], 0.38, color=COLOR[tipo], label=tipo.capitalize())
    ax.bar_label(barras, fmt="%.1f", fontsize=8)
for xi, (_, fila) in zip(x, p1.iterrows()):
    ax.text(xi, fila["prom_no_oficial"] + 14, f"Brecha: {fila['brecha']:.1f}", ha="center", fontweight="bold")
ax.set_xticks(x, p1["anio"].astype(str))
ax.set_ylim(0, p1["prom_no_oficial"].max() + 35)
ax.set_ylabel("Puntaje global promedio (0 a 500)")
ax.set_title("A1. Puntaje global promedio por tipo de colegio")
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2)
guardar(fig, "a1_brecha_global")

# --- A1: brecha por área ------------------------------------------------------
p2 = leer("p2_brecha_area")
areas = p2.drop_duplicates("id_area")["nombre_area"].tolist()
fig, ax = plt.subplots(figsize=(8, 4))
x = np.arange(len(areas))
anios = sorted(p2["anio"].unique())
for i, anio in enumerate(anios):
    datos = p2[p2["anio"] == anio].set_index("nombre_area").loc[areas]
    barras = ax.bar(x + (i - 1) * 0.27, datos["brecha"], 0.27, color=COLOR_ANIO[anio], label=str(anio))
    ax.bar_label(barras, fmt="%.1f", fontsize=7)
ax.set_xticks(x, [a.replace(" y ", " y\n") if " y " in a else a.replace(" ", "\n", 1) if len(a) > 12 else a for a in areas])
ax.set_ylabel("Brecha (puntos, escala 0 a 100)")
ax.set_title("A1. Brecha no oficial − oficial por área de la prueba")
ax.legend(frameon=False, title="Año")
guardar(fig, "a1_brecha_area")

# --- A2: niveles de desempeño (100 %) ----------------------------------------
p3 = leer("p3_niveles")
p3 = p3[p3["anio"] == ANIO]
fig, ax = plt.subplots(figsize=(9, 5))
filas, posiciones = [], []
for id_area in sorted(p3["id_area"].unique()):
    for tipo in ["OFICIAL", "NO OFICIAL"]:
        filas.append((id_area, tipo))
for y, (id_area, tipo) in enumerate(filas):
    datos = p3[(p3["id_area"] == id_area) & (p3["naturaleza"] == tipo)].sort_values("id_nivel")
    colores = plt.cm.RdYlGn(np.linspace(0.1, 0.9, len(datos)))
    izquierda = 0
    for (_, fila), color in zip(datos.iterrows(), colores):
        ax.barh(y, fila["pct"], left=izquierda, color=color, edgecolor="white", height=0.8)
        if fila["pct"] >= 6:
            ax.text(izquierda + fila["pct"] / 2, y, f"{fila['nivel']}\n{fila['pct']:.0f}%", ha="center", va="center", fontsize=6.5)
        izquierda += fila["pct"]
nombres = p3.drop_duplicates("id_area").set_index("id_area")["nombre_area"]
ax.set_yticks(range(len(filas)), [f"{nombres[a]} · {t.capitalize()}" for a, t in filas])
ax.invert_yaxis()
ax.set_xlim(0, 100)
ax.set_xlabel("% de estudiantes")
ax.set_title(f"A2. Distribución por nivel de desempeño, {ANIO} (rojo = nivel más bajo)")
guardar(fig, "a2_niveles")

# --- A3: estrato ---------------------------------------------------------------
p4 = leer("p4_hogar")
estrato = p4[(p4["variable"] == "estrato") & (p4["anio"] == ANIO)].copy()
estrato["categoria"] = estrato["categoria"].fillna("")
estrato = estrato.set_index("categoria").loc[ORDEN_ESTRATO].reset_index()
fig, ax = plt.subplots(figsize=(9, 4))
x = np.arange(len(estrato))
for i, (tipo, col) in enumerate([("OFICIAL", "prom_oficial"), ("NO OFICIAL", "prom_no_oficial")]):
    ax.bar(x + (i - 0.5) * 0.38, estrato[col], 0.38, color=COLOR[tipo], label=tipo.capitalize())
for xi, (_, fila) in zip(x, estrato.iterrows()):
    ax.text(xi, max(fila["prom_oficial"], fila["prom_no_oficial"]) + 4, f"{fila['brecha']:+.1f}", ha="center", fontsize=8)
ax.set_xticks(x, [etiqueta(c) for c in estrato["categoria"]])
ax.set_ylabel("Puntaje global promedio")
ax.set_title(f"A3. Puntaje global por estrato y tipo de colegio, {ANIO} (número = brecha)")
ax.set_ylim(0, estrato[["prom_oficial", "prom_no_oficial"]].max().max() + 50)
ax.legend(frameon=False, loc="upper left", ncol=2)
guardar(fig, "a3_estrato")

# --- A3: mapa de calor ---------------------------------------------------------
mapa = leer("p4_mapa_calor")
mapa = mapa[mapa["anio"] == ANIO].fillna({"estrato": "", "educacion_madre": ""})
tabla = mapa.pivot(index="estrato", columns="educacion_madre", values="prom").reindex(index=ORDEN_ESTRATO, columns=ORDEN_EDUCACION)
fig, ax = plt.subplots(figsize=(11, 5))
imagen = ax.imshow(tabla.values, cmap="viridis", aspect="auto")
for i in range(tabla.shape[0]):
    for j in range(tabla.shape[1]):
        valor = tabla.values[i, j]
        if not np.isnan(valor):
            ax.text(j, i, f"{valor:.0f}", ha="center", va="center", fontsize=7,
                    color="white" if valor < np.nanmean(tabla.values) else "black")
ax.set_yticks(range(len(tabla.index)), [etiqueta(v) for v in tabla.index])
ax.set_xticks(range(len(tabla.columns)), [etiqueta(v) for v in tabla.columns], rotation=40, ha="right", fontsize=8)
ax.set_xlabel("Educación de la madre")
ax.set_title(f"A3. Puntaje global promedio por estrato y educación de la madre, {ANIO}")
fig.colorbar(imagen, ax=ax, label="Puntaje global promedio")
guardar(fig, "a3_mapa_calor")

# --- A4: evolución ---------------------------------------------------------------
p6 = leer("p6_evolucion")
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.axvspan(2020.5, 2021.5, color="#eeeeee")
ax.text(2021, 5, "2021\nsin dato", ha="center", va="center", color="#666666", fontsize=9)
for id_area, datos in p6.groupby("id_area"):
    if id_area == 6:
        continue
    linea, = ax.plot(datos["anio"], datos["brecha"], marker="o", label=datos["nombre_area"].iloc[0])
ax.set_xticks([2019, 2020, 2021, 2022])
ax.set_ylim(bottom=0)
ax.set_ylabel("Brecha por área (puntos, 0 a 100)")
ax.set_title("A4. Evolución de la brecha por área (no se une 2020 con 2022)")
ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(1.01, 1))
glob = p6[p6["id_area"] == 6].dropna(subset=["brecha"])
ax.text(0.01, 0.97, "Brecha global (0 a 500): " + ", ".join(f"{int(a)}: {b:.1f}" for a, b in zip(glob["anio"], glob["brecha"])),
        transform=ax.transAxes, fontsize=8, va="top")
guardar(fig, "a4_evolucion")

# --- A5: mapa y ranking ----------------------------------------------------------
p5 = leer("p5_departamento_zona")
total = p5[(p5["anio"] == ANIO) & (p5["zona"] == "TOTAL")].set_index("cod_depto")
geo = json.loads(GEO.read_text(encoding="utf-8"))
# Escala divergente centrada en 0: rojo = no oficial por encima; azul = oficial por encima.
limite = total["brecha"].abs().max()
normal = TwoSlopeNorm(vmin=-limite, vcenter=0, vmax=limite)
fig, ax = plt.subplots(figsize=(7, 8))
for f in geo["features"]:
    cod = f["properties"]["cod_depto"]
    valor = total.loc[cod, "brecha"]
    color = "#d9d9d9" if pd.isna(valor) else plt.cm.RdBu_r(normal(valor))
    anillos = [f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"]
    ax.add_collection(PatchCollection([Polygon(np.array(p[0])) for p in anillos], facecolor=color, edgecolor="white", linewidth=0.5))
ax.autoscale_view()
ax.set_aspect("equal")
ax.axis("off")
barra = plt.cm.ScalarMappable(norm=normal, cmap="RdBu_r")
fig.colorbar(barra, ax=ax, shrink=0.6, label="Brecha en puntaje global (no oficial − oficial)")
ax.set_title(f"A5. Brecha en puntaje global por departamento, {ANIO}\n"
             "rojo: no oficial por encima · azul: oficial por encima · gris: sin colegios no oficiales", fontsize=10)
guardar(fig, "a5_mapa", FUENTE + " Límites: IGAC, vía Geovisor ANH.")

ranking = total.dropna(subset=["brecha"]).sort_values("brecha")
fig, ax = plt.subplots(figsize=(8, 8))
ax.barh(ranking["nombre_oficial"], ranking["brecha"], color=[plt.cm.RdBu_r(normal(v)) for v in ranking["brecha"]])
for y, (_, fila) in enumerate(ranking.iterrows()):
    ax.text(fila["brecha"] + 0.5, y, f"{fila['brecha']:.1f}  (n no oficial = {fila['n_no_oficial']:,})", va="center", fontsize=7)
ax.set_xlabel("Brecha en puntaje global")
ax.set_xlim(right=ranking["brecha"].max() + 20)
ax.set_title(f"A5. Ranking de la brecha por departamento, {ANIO}\n(con pocos estudiantes no oficiales, la brecha es poco estable)", fontsize=10)
guardar(fig, "a5_ranking")

# --- A6: dispersiones -----------------------------------------------------------
p7, p8, corr = leer("p7_pobreza"), leer("p8_cobertura"), leer("p78_correlaciones")
datos = p7[p7["anio"] == ANIO].merge(p8[p8["anio"] == ANIO][["cod_depto", "cobertura_neta_media", "desercion_media"]], on="cod_depto")
paneles = [("ipm_total", "brecha", "Pobreza multidimensional (%)", "Brecha"),
           ("pobreza_monetaria", "brecha", "Pobreza monetaria (%)", "Brecha"),
           ("cobertura_neta_media", "prom_total", "Cobertura neta en media (%)", "Puntaje global promedio"),
           ("desercion_media", "prom_total", "Deserción en media (%)", "Puntaje global promedio")]
fig, ejes = plt.subplots(2, 2, figsize=(10, 8))
for ax, (x, y, nombre_x, nombre_y) in zip(ejes.flat, paneles):
    par = datos[[x, y, "nombre_oficial"]].dropna()
    ax.scatter(par[x], par[y], color="#2563a8", alpha=0.8)
    r = corr[(corr["anio"] == ANIO) & (corr["variable_x"] == x) & (corr["variable_y"] == y)].iloc[0]
    ax.set_title(f"r de Pearson = {r['r_pearson']:.2f} (n = {r['n']})", fontsize=10)
    ax.set_xlabel(nombre_x)
    ax.set_ylabel(nombre_y)
fig.suptitle(f"A6. Departamentos: brecha y puntaje frente a pobreza, cobertura y deserción, {ANIO}", fontweight="bold")
fig.tight_layout()
guardar(fig, "a6_dispersion", FUENTE + " MEN y DANE.")

# --- A7: semáforo ------------------------------------------------------------------
p9 = leer("p9_priorizacion")
p9["semaforo"] = p9["semaforo"].fillna("")
deptos = p9.drop_duplicates("cod_depto").sort_values("nombre_oficial")["nombre_oficial"].tolist()
areas = p9.drop_duplicates("id_area").sort_values("id_area")["nombre_area"].tolist()
fig, ax = plt.subplots(figsize=(9, 12))
for i, depto in enumerate(deptos):
    for j, area in enumerate(areas):
        fila = p9[(p9["nombre_oficial"] == depto) & (p9["nombre_area"] == area)].iloc[0]
        ax.add_patch(plt.Rectangle((j, i), 0.95, 0.9, color=SEMAFORO[fila["semaforo"]]))
        texto = "—" if pd.isna(fila["brecha"]) else f"{fila['brecha']:.1f} | {fila['pct_bajo']:.0f}%"
        ax.text(j + 0.475, i + 0.45, texto, ha="center", va="center", fontsize=6.5)
ax.set_xlim(0, len(areas))
ax.set_ylim(len(deptos), 0)
ax.set_xticks(np.arange(len(areas)) + 0.475, areas, rotation=20)
ax.set_yticks(np.arange(len(deptos)) + 0.45, deptos, fontsize=8)
ax.tick_params(length=0)
for lado in ax.spines.values():
    lado.set_visible(False)
corte_b, corte_p = p9["corte_brecha"].iloc[0], p9["corte_pct_bajo"].iloc[0]
ax.set_title(f"A7. Priorización por departamento y área, {ANIO}\n"
             f"Celda: brecha | % en nivel bajo. Rojo: ambos en el tercil superior (brecha > {corte_b:.1f} y % bajo > {corte_p:.1f});\n"
             "amarillo: uno de los dos; verde: ninguno; gris: sin colegios no oficiales", fontsize=9)
guardar(fig, "a7_semaforo")
