"""Genera el reporte ejecutivo (outputs/reporte/reporte_ejecutivo.html y .pdf).

Todas las cifras se leen de outputs/resultados/python/ y los gráficos de
outputs/figures/python/; ningún número se escribe a mano. El PDF se imprime con
Microsoft Edge en modo headless.

Requiere haber ejecutado antes src/analisis/python/01_resultados.py y 02_graficos.py.

Uso:
    python src/reporte/generar_reporte.py
"""
import base64
import subprocess
from datetime import date
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
RESULTADOS = RAIZ / "outputs" / "resultados" / "python"
GRAFICOS = RAIZ / "outputs" / "figures" / "python"
HTML = RAIZ / "outputs" / "reporte" / "reporte_ejecutivo.html"
PDF = RAIZ / "outputs" / "reporte" / "reporte_ejecutivo.pdf"
EDGE = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
ANIO = 2022


def leer(nombre):
    return pd.read_csv(RESULTADOS / f"{nombre}.csv", keep_default_na=False, na_values=[""],
                       dtype={"cod_depto": str, "categoria": str, "semaforo": str})


def num(valor, decimales=1):
    """Formato colombiano: punto de miles y coma decimal."""
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "§").replace(".", ",").replace("§", ".")


def imagen(nombre):
    datos = base64.b64encode((GRAFICOS / f"{nombre}.png").read_bytes()).decode()
    return f'<img src="data:image/png;base64,{datos}" alt="{nombre}">'


p1, p2, p3 = leer("p1_brecha_global"), leer("p2_brecha_area"), leer("p3_niveles")
p4, zona = leer("p4_hogar"), leer("p5_zona_nacional")
p5, corr, p9 = leer("p5_departamento_zona"), leer("p78_correlaciones"), leer("p9_priorizacion")
p9["semaforo"] = p9["semaforo"].fillna("")

g = p1.set_index("anio")
g22, g19 = g.loc[ANIO], g.loc[2019]
areas22 = p2[p2["anio"] == ANIO].sort_values("brecha", ascending=False)
mayor_area = areas22.iloc[0]
menor_area = areas22.iloc[-1]
ingles_anios = p2[p2["id_area"] == 5].set_index("anio")["brecha"]
mayor_cada_anio = p2.loc[p2.groupby("anio")["brecha"].idxmax()]
z = zona[zona["anio"] == ANIO].set_index("zona")
bajo = p3[(p3["anio"] == ANIO) & p3["es_nivel_bajo"]].pivot(index="nombre_area", columns="naturaleza", values="pct")
estr = p4[(p4["variable"] == "estrato") & (p4["anio"] == ANIO)].set_index("categoria")
internet = p4[(p4["variable"] == "tiene_internet") & (p4["anio"] == ANIO)].set_index("categoria")
deptos = p5[(p5["anio"] == ANIO) & (p5["zona"] == "TOTAL")].dropna(subset=["brecha"]).sort_values("brecha", ascending=False)
negativos = deptos[deptos["brecha"] < 0]
sin_brecha = p5[(p5["anio"] == ANIO) & (p5["zona"] == "TOTAL") & p5["brecha"].isna()]["nombre_oficial"].tolist()
c22 = corr[corr["anio"] == ANIO].set_index(["variable_x", "variable_y"])
r = lambda x, y: c22.loc[(x, y), "r_pearson"]
rojos = p9[p9["semaforo"] == "Rojo"]
con_brecha = p9[p9["semaforo"] != ""]
rojos_area = rojos.groupby("nombre_area").size().sort_values(ascending=False)
rojos_depto = rojos.groupby("nombre_oficial").size().sort_values(ascending=False)
deptos_3mas = rojos_depto[rojos_depto >= 3]
n_total = int(p1["n_oficial"].sum() + p1["n_no_oficial"].sum())

kpis = [
    (f"Brecha en puntaje global, {ANIO}", num(g22["brecha"]), f"2019: {num(g19['brecha'])} · 2020: {num(g.loc[2020, 'brecha'])}"),
    (f"Promedio global {ANIO}", f"{num(g22['prom_oficial'])} / {num(g22['prom_no_oficial'])}", "oficial / no oficial (escala 0 a 500)"),
    (f"Área con mayor brecha, {ANIO}", mayor_area["nombre_area"], f"{num(mayor_area['brecha'], 2)} puntos (escala 0 a 100)"),
    (f"Brecha rural vs. urbana, {ANIO}", f"{num(z.loc['RURAL', 'brecha'])} / {num(z.loc['URBANO', 'brecha'])}", "puntos en el puntaje global"),
    (f"Inglés en nivel A-, {ANIO}", f"{num(bajo.loc['Inglés', 'OFICIAL'], 0)}% / {num(bajo.loc['Inglés', 'NO OFICIAL'], 0)}%",
     "oficial / no oficial"),
    (f"Combinaciones en rojo, {ANIO}", f"{len(rojos)}", f"de {len(con_brecha)} combinaciones departamento × área"),
]

hallazgos = [
    ("La brecha creció entre 2019 y 2020 y se mantuvo en 2022.",
     f"Los colegios no oficiales superaron a los oficiales por {num(g19['brecha'])} puntos en 2019, "
     f"{num(g.loc[2020, 'brecha'])} en 2020 y {num(g22['brecha'])} en {ANIO} (puntaje global de 0 a 500). "
     "No hay datos de calendario A para 2021."),
    ("Inglés es el área con la mayor brecha en los tres años.",
     f"En {ANIO} la brecha en inglés fue de {num(mayor_area['brecha'], 2)} puntos, frente a {num(menor_area['brecha'], 2)} en "
     f"{menor_area['nombre_area'].lower()}, la menor. En inglés pasó de {num(ingles_anios[2019], 2)} (2019) a "
     f"{num(ingles_anios[2022], 2)} ({ANIO}). El {num(bajo.loc['Inglés', 'OFICIAL'], 1)}% de los estudiantes de colegios "
     f"oficiales quedó en el nivel más bajo de inglés (A-), frente al {num(bajo.loc['Inglés', 'NO OFICIAL'], 1)}% en los no oficiales."),
    ("La brecha es mucho mayor en la zona rural.",
     f"En {ANIO}, en los colegios rurales la diferencia fue de {num(z.loc['RURAL', 'brecha'])} puntos y en los urbanos de "
     f"{num(z.loc['URBANO', 'brecha'])}. Los colegios rurales no oficiales son pocos ({num(z.loc['RURAL', 'n_no_oficial'], 0)} "
     f"estudiantes, frente a {num(z.loc['RURAL', 'n_oficial'], 0)} en oficiales rurales)."),
    ("Entre estudiantes de estrato 1 la brecha casi desaparece; crece con el estrato.",
     f"En {ANIO} la brecha fue de {num(estr.loc['Estrato 1', 'brecha'])} puntos en estrato 1, "
     f"{num(estr.loc['Estrato 2', 'brecha'])} en estrato 2, {num(estr.loc['Estrato 3', 'brecha'])} en estrato 3 y "
     f"{num(estr.loc['Estrato 6', 'brecha'])} en estrato 6 (aquí los estudiantes oficiales son pocos: "
     f"{num(estr.loc['Estrato 6', 'n_oficial'], 0)}). Entre quienes no tienen internet en el hogar fue de "
     f"{num(internet.loc['No', 'brecha'])} puntos; entre quienes sí tienen, de {num(internet.loc['Si', 'brecha'])}. "
     "Entre estudiantes con condiciones del hogar parecidas, la brecha no es la misma."),
    ("La brecha cambia mucho entre departamentos.",
     f"Las mayores en {ANIO} están en {', '.join(f'{d} ({num(b)})' for d, b in zip(deptos['nombre_oficial'][:5], deptos['brecha'][:5]))}. "
     f"En {len(negativos)} departamentos los oficiales superan a los no oficiales "
     f"({', '.join(negativos['nombre_oficial'])}), y en {len(sin_brecha)} no hay colegios no oficiales "
     f"({', '.join(sin_brecha)}). Donde hay pocos estudiantes no oficiales, la cifra es poco estable."),
    ("La pobreza y la cobertura se asocian con el puntaje, no tanto con la brecha.",
     f"Entre departamentos, en {ANIO} el puntaje promedio se asocia con la pobreza multidimensional (r = {num(r('ipm_total', 'prom_total'), 2)}) "
     f"y con la cobertura neta en media (r = {num(r('cobertura_neta_media', 'prom_total'), 2)}), mientras que con la brecha "
     f"la correlación es mucho más cercana a cero (r = {num(r('ipm_total', 'brecha'), 2)} y {num(r('cobertura_neta_media', 'brecha'), 2)}). "
     "Son asociaciones, no relaciones de causa y efecto."),
    ("Las prioridades se concentran en inglés y en pocos departamentos.",
     f"De las {len(rojos)} combinaciones en rojo en {ANIO} (brecha y % en nivel bajo en el tercil superior), "
     + ", ".join(f"{n} son de {a.lower()}" for a, n in rojos_area.items())
     + f". Los departamentos con tres o más áreas en rojo son {', '.join(f'{d} ({n})' for d, n in deptos_3mas.items())}."),
]

recomendaciones = [
    f"<b>Priorizar inglés.</b> Es el área con la mayor brecha en los tres años y con más estudiantes oficiales en el nivel más bajo "
    f"({num(bajo.loc['Inglés', 'OFICIAL'], 0)}% en A-).",
    f"<b>Focalizar la zona rural.</b> La brecha rural ({num(z.loc['RURAL', 'brecha'])} puntos) es cerca de "
    f"{num(z.loc['RURAL', 'brecha'] / z.loc['URBANO', 'brecha'], 1)} veces la urbana.",
    f"<b>Empezar por los departamentos con más áreas en rojo</b> ({', '.join(deptos_3mas.index)}), "
    "verificando el número de estudiantes de cada tipo de colegio antes de comparar.",
    "<b>Combinar programas generales y específicos.</b> El puntaje promedio departamental sigue de cerca a la pobreza y a la cobertura, "
    "pero la brecha no; reducir la brecha requiere acciones propias de los colegios oficiales, además de mejorar las condiciones del territorio.",
    "<b>Completar y depurar los datos abiertos.</b> Publicar los resultados de calendario A de 2021 y corregir los registros duplicados "
    "de 2019 y 2022 en la base de resultados únicos permitiría hacer seguimiento continuo a la brecha.",
]

estadisticas = p1.assign(n_total=p1["n_oficial"] + p1["n_no_oficial"])
filas_est = "".join(
    f"<tr><td>{a}</td><td>{num(f['n_oficial'], 0)}</td><td>{num(f['prom_oficial'])}</td><td>{num(f['desv_oficial'])}</td>"
    f"<td>{num(f['mediana_oficial'], 0)}</td><td>{num(f['n_no_oficial'], 0)}</td><td>{num(f['prom_no_oficial'])}</td>"
    f"<td>{num(f['desv_no_oficial'])}</td><td>{num(f['mediana_no_oficial'], 0)}</td><td><b>{num(f['brecha'], 2)}</b></td></tr>"
    for a, f in g.iterrows())
filas_area = "".join(
    f"<tr><td>{f['nombre_area']}</td>" + "".join(
        f"<td>{num(p2[(p2['anio'] == a) & (p2['id_area'] == f['id_area'])]['brecha'].iloc[0], 2)}</td>" for a in [2019, 2020, 2022])
    + f"<td>{num(bajo.loc[f['nombre_area'], 'OFICIAL'], 1)}%</td><td>{num(bajo.loc[f['nombre_area'], 'NO OFICIAL'], 1)}%</td></tr>"
    for _, f in p2[p2["anio"] == ANIO].sort_values("id_area").iterrows())
filas_corr = "".join(
    f"<tr><td>{nx}</td><td>{num(r(x, 'prom_total'), 2)}</td><td>{num(r(x, 'brecha'), 2)}</td><td>{int(c22.loc[(x, 'brecha'), 'n'])}</td></tr>"
    for x, nx in [("ipm_total", "Pobreza multidimensional"), ("pobreza_monetaria", "Pobreza monetaria"),
                  ("cobertura_neta_media", "Cobertura neta en media"), ("desercion_media", "Deserción en media")])

html = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>Reporte ejecutivo · Brechas Saber 11</title>
<style>
@page {{ size: A4; margin: 14mm 14mm 16mm; }}
body {{ font-family: "Segoe UI", Arial, sans-serif; color: #1f2933; font-size: 10pt; line-height: 1.4; margin: 0; }}
h1 {{ font-size: 19pt; margin: 0 0 2px; color: #1d3f73; }}
h2 {{ font-size: 12.5pt; color: #1d3f73; border-bottom: 2px solid #e07b24; padding-bottom: 2px; margin: 16px 0 8px; }}
.sub {{ color: #52606d; margin: 0 0 10px; }}
.kpis {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }}
.kpi {{ border: 1px solid #d9e2ec; border-left: 4px solid #2563a8; border-radius: 4px; padding: 7px 9px; }}
.kpi .t {{ font-size: 8pt; color: #52606d; text-transform: uppercase; letter-spacing: .02em; }}
.kpi .v {{ font-size: 17pt; font-weight: 700; color: #1d3f73; }}
.kpi .d {{ font-size: 8pt; color: #52606d; }}
ol.hall li {{ margin-bottom: 5px; }}
ol.hall b {{ color: #1d3f73; }}
.fila {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; align-items: start; }}
img {{ width: 100%; }}
.salto {{ break-before: page; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.5pt; margin: 4px 0 8px; }}
th, td {{ border-bottom: 1px solid #d9e2ec; padding: 3px 5px; text-align: right; }}
th:first-child, td:first-child {{ text-align: left; }}
th {{ background: #f0f4f8; }}
.nota {{ font-size: 8pt; color: #52606d; }}
ul.rec li {{ margin-bottom: 5px; }}
</style></head><body>
<h1>Brechas en Saber 11 entre colegios oficiales y no oficiales</h1>
<p class="sub">Reporte ejecutivo · Organización: ICFES · Calendario A de 2019, 2020 y {ANIO} ·
{num(n_total, 0)} resultados analizados · Generado el {date.today():%d/%m/%Y}</p>

<h2>Indicadores clave</h2>
<div class="kpis">{''.join(f'<div class="kpi"><div class="t">{t}</div><div class="v">{v}</div><div class="d">{d}</div></div>' for t, v, d in kpis)}</div>
<p class="nota">Brecha = puntaje promedio de los colegios no oficiales menos el de los oficiales. Puntaje global de 0 a 500; áreas de 0 a 100.</p>

<h2>Hallazgos principales</h2>
<ol class="hall">{''.join(f'<li><b>{t}</b> {d}</li>' for t, d in hallazgos)}</ol>

<div class="salto"></div>
<h2>Magnitud de la brecha</h2>
<div class="fila">{imagen('a1_brecha_global')}{imagen('a1_brecha_area')}</div>
<h2>Estadísticas principales del puntaje global</h2>
<table><tr><th>Año</th><th>n oficial</th><th>Promedio</th><th>Desv. est.</th><th>Mediana</th>
<th>n no oficial</th><th>Promedio</th><th>Desv. est.</th><th>Mediana</th><th>Brecha</th></tr>{filas_est}</table>
<table><tr><th>Área</th><th>Brecha 2019</th><th>Brecha 2020</th><th>Brecha {ANIO}</th>
<th>% nivel bajo oficial {ANIO}</th><th>% nivel bajo no oficial {ANIO}</th></tr>{filas_area}</table>
<h2>Hogar y territorio</h2>
<div class="fila">{imagen('a3_estrato')}{imagen('a5_mapa')}</div>

<div class="salto"></div>
<h2>Contexto departamental (r de Pearson, {ANIO})</h2>
<table><tr><th>Indicador del departamento</th><th>con el puntaje promedio</th><th>con la brecha</th><th>Departamentos con brecha</th></tr>{filas_corr}</table>
<p class="nota">r va de −1 a 1; 0 indica que no hay relación lineal. Asociación entre departamentos, no causalidad.
Pobreza monetaria: solo 23 departamentos y Bogotá. Departamentos sin colegios no oficiales no tienen brecha.</p>
<h2>Priorización por departamento y área ({ANIO})</h2>
<div class="fila">{imagen('a7_semaforo')}<div>
<p>Rojo: brecha y % de estudiantes en nivel bajo, ambos en el tercil superior. Amarillo: uno de los dos. Verde: ninguno.</p>
<table><tr><th>Área</th><th>Combinaciones en rojo</th></tr>{''.join(f'<tr><td>{a}</td><td>{n}</td></tr>' for a, n in rojos_area.items())}</table>
<h2>Recomendaciones</h2>
<ul class="rec">{''.join(f'<li>{t}</li>' for t in recomendaciones)}</ul>
</div></div>
<p class="nota">Fuentes: ICFES (Resultados únicos Saber 11 y Saber 11° 2020-2), MEN (estadísticas por departamento), DANE (pobreza
monetaria y multidimensional), IGAC (límites). Cálculos propios, verificados de forma independiente en Python y R.
2021 no tiene datos de calendario A publicados.</p>
</body></html>"""

HTML.write_text(html, encoding="utf-8")
subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={PDF}", HTML.as_uri()], check=True, capture_output=True, timeout=120)
print(f"Reporte: {HTML}\nPDF: {PDF} ({PDF.stat().st_size / 1e3:,.0f} KB)")
