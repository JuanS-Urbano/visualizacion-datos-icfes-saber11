# Brechas en Saber 11: colegios oficiales y no oficiales

Análisis y visualización de las diferencias de desempeño en la prueba **Saber 11** entre estudiantes de colegios **oficiales (públicos)** y **no oficiales (privados)** en Colombia, y de los factores que las acompañan: estrato, educación de los padres, acceso a computador e internet, área de la prueba, zona, departamento, pobreza, cobertura y deserción escolar.

El proyecto integra **1.583.147 resultados** de Saber 11 (2019, 2020 y 2022) con indicadores del Ministerio de Educación y del DANE, en un modelo de datos dimensional, un **dashboard interactivo en Streamlit** y un **reporte ejecutivo en PDF**, pensados para apoyar decisiones en programas educativos.

> Proyecto del curso de Visualización de Datos de la Pontificia Universidad Javeriana, con el ICFES como organización de referencia.

![Dashboard: inicio](docs/capturas/dashboard_inicio.jpg)

## Contenido

- [Problema](#problema)
- [Preguntas y objetivos de visualización](#preguntas-y-objetivos-de-visualización)
- [Hallazgos principales](#hallazgos-principales)
- [Dashboard interactivo](#dashboard-interactivo)
- [Datos](#datos)
- [Metodología](#metodología)
- [Herramientas](#herramientas)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Cómo reproducir el análisis](#cómo-reproducir-el-análisis)
- [Limitaciones](#limitaciones)
- [Autores](#autores)

## Problema

Los informes sobre Saber 11 muestran año tras año que los estudiantes de colegios no oficiales obtienen mejores puntajes que los de colegios oficiales, pero lo hacen con promedios nacionales separados (por sector, por zona o por nivel socioeconómico). Quien diseña un programa educativo no puede ver en un solo lugar **de qué tamaño es la brecha, en qué áreas y territorios se concentra, cómo cambia con las condiciones del hogar y con qué indicadores del territorio se relaciona**. Este proyecto construye esa vista integrada.

Definimos la **brecha** como el puntaje promedio de los colegios no oficiales menos el de los oficiales.

## Preguntas y objetivos de visualización

| Objetivo | Pregunta | Visualización |
| --- | --- | --- |
| **A1** Magnitud | ¿Qué tan grande es la brecha en el puntaje global y en qué área de la prueba es mayor? | Indicadores y barras agrupadas |
| **A2** Desempeños bajos | ¿En qué áreas hay más estudiantes en los niveles de desempeño más bajos, según el tipo de colegio? | Barras apiladas al 100 % |
| **A3** Hogar | ¿Qué factores del hogar se asocian con el puntaje, y la brecha se mantiene entre estudiantes con condiciones parecidas? | Barras y mapa de calor |
| **A4** Evolución | ¿Cómo cambió la brecha antes, durante y después de la pandemia? | Líneas (2021 sin dato) |
| **A5** Territorio | ¿Cómo varía la brecha por departamento y por zona urbana o rural? | Mapa y ranking |
| **A6** Contexto | ¿Los departamentos con más pobreza, menos cobertura o más deserción tienen puntajes o brechas distintos? | Dispersiones con r de Pearson |
| **A7** Priorización | ¿Dónde y en qué áreas conviene concentrar los programas de mejora? | Tabla con semáforo |

## Hallazgos principales

**1. La brecha es de casi 29 puntos y no se ha cerrado.** En 2022 el puntaje global promedio fue de 243,6 en colegios oficiales y 272,5 en no oficiales (escala 0–500): una brecha de 29,0 puntos, frente a 22,6 en 2019 y 29,0 en 2020.

![Puntaje global por tipo de colegio](outputs/figures/python/a1_brecha_global.png)

**2. Inglés es el área crítica.** Tiene la mayor brecha en los tres años (9,49 puntos en 2022, escala 0–100), y el 52,6 % de los estudiantes de colegios oficiales quedó en su nivel más bajo (A-), frente al 28,7 % en los no oficiales.

![Brecha por área](outputs/figures/python/a1_brecha_area.png)

**3. La brecha cambia con las condiciones del hogar.** En 2022 fue de 4,5 puntos entre estudiantes de estrato 1 y de 91,4 en estrato 6 (donde hay pocos estudiantes de colegios oficiales). Entre quienes no tienen internet en el hogar fue de 2,5 puntos; entre quienes sí tienen, de 26,5.

![Puntaje por estrato](outputs/figures/python/a3_estrato.png)

**4. La brecha rural casi triplica la urbana** (66,6 frente a 23,1 puntos en 2022) y varía mucho entre departamentos: las mayores están en Amazonas, La Guajira, San Andrés, Quindío y Bolívar; en Putumayo, Guaviare y Vaupés los colegios oficiales superan a los no oficiales.

<img src="outputs/figures/python/a5_mapa.png" alt="Mapa de la brecha por departamento" width="480">

**5. La pobreza acompaña al nivel de los puntajes, no tanto a la brecha.** Entre departamentos, el puntaje promedio se asocia con la pobreza multidimensional (r = −0,77) y con la cobertura neta en media (r = 0,80), mientras que con la brecha la correlación es mucho más cercana a cero (r = −0,17 y 0,33). Son asociaciones, no relaciones de causa y efecto.

![Dispersiones](outputs/figures/python/a6_dispersion.png)

**6. Las prioridades son identificables.** Con un semáforo por terciles (brecha y porcentaje de estudiantes en nivel bajo), 26 combinaciones de departamento y área quedan en rojo en 2022; 14 son de inglés.

El detalle está en el [reporte ejecutivo (PDF)](outputs/reporte/reporte_ejecutivo.pdf). Todos los gráficos están en [`outputs/figures/`](outputs/figures/), en versión Python y R.

## Dashboard interactivo

Dashboard en **Streamlit + Plotly** con una pantalla por objetivo (A1–A7) y 7 filtros por categorías: año, región, departamento, tipo de colegio, zona, estrato y área de la prueba. Lee tablas agregadas de menos de 1 MB, así que funciona sin descargar los microdatos.

| | |
| --- | --- |
| ![A1](docs/capturas/dashboard_a1.jpg) | ![A2](docs/capturas/dashboard_a2.jpg) |
| ![A5](docs/capturas/dashboard_a5.jpg) | ![A7](docs/capturas/dashboard_a7.jpg) |

```bash
pip install -r requirements.txt
python -m streamlit run dashboard/app.py
```

Se abre en `http://localhost:8501`. La verificación automática de todas las páginas se ejecuta con `python dashboard/verificar_dashboard.py`.

## Datos

| Fuente | Entidad | Uso |
| --- | --- | --- |
| [Resultados únicos Saber 11](https://www.datos.gov.co/Educaci-n/Resultados-nicos-Saber-11/kgxf-xxbe) y Saber 11° 2020-2 | ICFES | Puntajes por estudiante y área, tipo de colegio, zona y condiciones del hogar |
| [Estadísticas de educación por departamento](https://www.datos.gov.co/Educaci-n/MEN_ESTADISTICAS_EN_EDUCACION_EN_PREESCOLAR-B-SICA/ji8i-4anb) | MEN | Cobertura, deserción, aprobación y reprobación |
| [Pobreza monetaria](https://www.dane.gov.co/index.php/estadisticas-por-tema/pobreza-y-condiciones-de-vida/pobreza-monetaria/pobreza-monetaria-2024) y [pobreza multidimensional](https://www.dane.gov.co/index.php/estadisticas-por-tema/pobreza-y-condiciones-de-vida/pobreza-multidimensional) | DANE | Contexto de pobreza por departamento |
| [Límites de entidades territoriales](https://geovisor.anh.gov.co/server/rest/services/GEOVISOR_v32/ANH_ENTIDADES_TERRIT/MapServer) | IGAC (vía Geovisor ANH) | Mapa por departamento |

Los microdatos del ICFES **no se incluyen** (pesan varios GB y tienen un registro por estudiante). En [`data/`](data/) están las fuentes pequeñas, los datos agregados y una **muestra de 2.000 estudiantes** sin columnas identificadoras. Ver [`data/README.md`](data/README.md) para descargar los datos completos.

## Metodología

1. **Limpieza** ([`src/limpieza/`](src/limpieza/)). Siete scripts en orden: eliminan los registros duplicados de la base del ICFES (todas las filas de 2019 y 2022 venían repetidas), unen los tres años, construyen una tabla de equivalencias de departamentos (cada entidad los escribe distinto; la unión se hace por código DANE) y extraen los indicadores del MEN y del DANE. Cada script verifica sus resultados antes de escribir.
2. **Modelo dimensional** ([`docs/modelo_de_datos.md`](docs/modelo_de_datos.md)). Dos hechos por estudiante (puntaje global y por área), un hecho territorial anual y una tabla agregada de brechas, unidos por las dimensiones de año y departamento.

   ![Modelo de datos](docs/modelo_logico_datos.png)

3. **Análisis** ([`src/analisis/`](src/analisis/)). Un resultado por pregunta, calculado **dos veces, en Python y en R, de forma independiente**. El script [`comparar_python_r.py`](src/analisis/comparar_python_r.py) confirma que los 12 archivos coinciden (diferencias menores a 10⁻¹²; ver [`outputs/resultados/comparacion_python_r.md`](outputs/resultados/comparacion_python_r.md)).
4. **Visualización.** Gráficos estáticos (matplotlib y ggplot2), dashboard (Streamlit + Plotly) y reporte ejecutivo generado desde los resultados ([`src/reporte/`](src/reporte/)).

**Decisiones de datos**
- Solo se usan variables y categorías tal como vienen en las fuentes, y definiciones acordadas antes del análisis; no se crearon variables ni agrupaciones nuevas.
- Estadísticas usadas: promedios, conteos, porcentajes, desviación estándar, mediana, correlación de Pearson y terciles.
- Los niveles de desempeño se asignan con los rangos de puntaje publicados por el ICFES y coinciden en el 100 % de los casos con los niveles oficiales.
- Los puntajes de inglés vacíos se excluyen de los cálculos de inglés (no se cuentan como cero).

## Herramientas

| Uso | Herramientas |
| --- | --- |
| Lenguajes | Python 3.13, R 4.6 |
| Datos | pandas, NumPy, PyArrow, openpyxl · readr, dplyr, tidyr, jsonlite |
| Visualización | matplotlib, ggplot2, Plotly |
| Dashboard | Streamlit |
| Diagrama del modelo | Mermaid |
| Reporte PDF | HTML + Microsoft Edge en modo headless |

## Estructura del repositorio

```
├── dashboard/          app Streamlit (app.py, paginas/, datos agregados en datos/)
├── data/
│   ├── raw/            fuentes originales pequeñas (MEN, DANE)
│   ├── processed/      datos limpios, límites geográficos y tablas pequeñas del modelo
│   └── sample/         muestra de 2.000 estudiantes
├── docs/               modelo de datos, diagrama y capturas del dashboard
├── outputs/
│   ├── figures/        gráficos (python/ y r/)
│   ├── reporte/        reporte ejecutivo (PDF y HTML)
│   └── resultados/     un CSV por pregunta (python/ y r/) y su comparación
├── src/
│   ├── limpieza/       scripts 01–08 de preparación de datos
│   ├── analisis/       resultados y gráficos en Python y R
│   └── reporte/        generador del reporte ejecutivo
├── requirements.txt
└── LICENSE
```

## Cómo reproducir el análisis

Requisitos: Python 3.13 (`pip install -r requirements.txt`) y, para la verificación en R, R 4.x con los paquetes listados en `requirements.txt`. Todos los comandos se ejecutan desde la raíz del repositorio.

**Sin descargar nada** (con los datos incluidos):

```bash
python -m streamlit run dashboard/app.py     # dashboard
python src/reporte/generar_reporte.py         # reporte ejecutivo (requiere Microsoft Edge)
```

**Desde los microdatos** (descárgalos primero en `data/raw/`, ver [`data/README.md`](data/README.md)):

```bash
python src/limpieza/01_filtrar_saber11.py
python src/limpieza/02_limpiar_saber11_2020.py
python src/limpieza/03_dim_departamento.py
python src/limpieza/04_contexto_departamental.py
python src/limpieza/05_unir_saber11.py
python src/limpieza/06_tablas_modelo.py
python src/limpieza/07_geo_departamentos.py
python src/limpieza/08_muestra.py
python src/analisis/python/01_resultados.py
python src/analisis/python/02_graficos.py
Rscript src/analisis/r/01_resultados.R
Rscript src/analisis/r/02_graficos.R
python src/analisis/comparar_python_r.py
python dashboard/preparar_datos.py
python dashboard/verificar_dashboard.py
python src/reporte/generar_reporte.py
```

## Limitaciones

- **2021 sin datos.** El ICFES no publica en datos abiertos los resultados de calendario A de 2021; la evolución se observa en 2019, 2020 y 2022.
- **Pobreza monetaria parcial.** El DANE la publica desde 2021 y para 23 departamentos y Bogotá; dentro del periodo solo coincide con 2022.
- **Muestras pequeñas.** En algunos departamentos y estratos hay pocos estudiantes de un tipo de colegio; el número de estudiantes se muestra junto a cada brecha.
- **Asociación, no causalidad.** Las relaciones entre pobreza, cobertura y puntajes son asociaciones entre departamentos.

## Autores

- **Juan Sebastián Urbano** ([@JuanS-Urbano](https://github.com/JuanS-Urbano)) — estudiante de Ingeniería de Sistemas, Pontificia Universidad Javeriana
- **Juan David Tellez** — colaborador
- **Diego Martínez** — colaborador

## Licencia

El código se publica bajo la [licencia MIT](LICENSE). Los datos pertenecen a sus fuentes oficiales (ICFES, MEN, DANE e IGAC) y se rigen por sus términos de uso.
