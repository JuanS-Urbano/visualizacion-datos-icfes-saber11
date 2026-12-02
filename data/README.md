# Datos

Los microdatos del ICFES pesan varios GB y contienen un registro por estudiante, así que **no se incluyen en el repositorio**. Aquí están las fuentes pequeñas, los datos agregados y una muestra de ejemplo; el resto se descarga de las fuentes oficiales y se regenera con los scripts de [`src/limpieza/`](../src/limpieza/).

## Fuentes oficiales

| Fuente | Entidad | Archivo esperado en `data/raw/` | ¿Incluido? |
| --- | --- | --- | --- |
| [Resultados únicos Saber 11](https://www.datos.gov.co/Educaci-n/Resultados-nicos-Saber-11/kgxf-xxbe) (datos abiertos, 2010–2022) | ICFES | `Resultados_únicos_Saber_11_<fecha>.csv` (3,7 GB) | No |
| Saber 11° 2020-2 (datos abiertos; buscarlo por ese nombre en [datos.gov.co](https://www.datos.gov.co/browse?q=Saber%2011)) | ICFES | `Saber_11°_2020-2_<fecha>.csv` (450 MB) | No |
| [Estadísticas en educación preescolar, básica y media por departamento](https://www.datos.gov.co/Educaci-n/MEN_ESTADISTICAS_EN_EDUCACION_EN_PREESCOLAR-B-SICA/ji8i-4anb) | MEN | `MEN_ESTADISTICAS_..._POR_DEPARTAMENTO_<fecha>.csv` | Sí |
| [Pobreza monetaria por departamento](https://www.dane.gov.co/index.php/estadisticas-por-tema/pobreza-y-condiciones-de-vida/pobreza-monetaria/pobreza-monetaria-2024) (anexo departamental 2024) | DANE | `anex-PMDepartamental-2024.xlsx` | Sí |
| [Pobreza multidimensional por departamento](https://www.dane.gov.co/index.php/estadisticas-por-tema/pobreza-y-condiciones-de-vida/pobreza-multidimensional) (anexo departamental 2025) | DANE | `anex-PMultidimensional-Departamental-2025.xlsx` | Sí |
| [Límites de entidades territoriales](https://geovisor.anh.gov.co/server/rest/services/GEOVISOR_v32/ANH_ENTIDADES_TERRIT/MapServer) (servicio del Geovisor de la ANH) | IGAC | Se descarga con `src/limpieza/07_geo_departamentos.py` | Sí (`processed/geo/`) |

Los nombres de los archivos del ICFES y del MEN incluyen la fecha de descarga; si la tuya es distinta, ajusta el nombre en el script correspondiente.

## Contenido de cada carpeta

| Carpeta | Contenido |
| --- | --- |
| `raw/` | Fuentes originales del MEN y del DANE. Los microdatos del ICFES se colocan aquí después de descargarlos. |
| `processed/` | Indicadores del MEN y del DANE limpios (`men_departamento_2019_2022.csv`, `dane_*.csv`). Los archivos intermedios de Saber 11 (`saber11_*.csv`) se generan al correr la limpieza y no se suben. |
| `processed/geo/` | Límites de los 33 departamentos en GeoJSON, con el código DANE de 2 dígitos. |
| `processed/modelo/` | Tablas del [modelo de datos](../docs/modelo_de_datos.md). Se suben las pequeñas (dimensiones de año, área, nivel, municipio y departamento; contexto departamental; brecha agregada). Las que tienen una fila por estudiante, colegio u hogar se regeneran con `06_tablas_modelo.py`. |
| `sample/` | `saber11_muestra.csv`: 2.000 estudiantes elegidos al azar de la base unida (2019, 2020 y 2022), sin las columnas que identifican al estudiante o al colegio. Sirve para explorar la estructura de los datos; los resultados del proyecto se calculan con la base completa. La genera `src/limpieza/08_muestra.py`. |

## Notas sobre los datos

- **Periodo.** Se usan los resultados de calendario A de 2019, 2020 y 2022. El ICFES no publica en datos abiertos el calendario A de 2021, así que ese año aparece como «sin dato».
- **Duplicados.** En la descarga original de «Resultados únicos Saber 11», todas las filas de 2019 y 2022 venían repetidas dos veces; la limpieza las elimina.
- **Valores originales.** Los datos conservan las categorías tal como las publica cada entidad (por ejemplo, `OFICIAL`, `URBANO`, `Estrato 2`); no se crearon variables ni agrupaciones nuevas.
