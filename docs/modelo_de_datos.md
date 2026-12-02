# Modelo lógico de datos

Este documento describe el modelo dimensional con el que se integran los resultados de Saber 11 (ICFES), los indicadores educativos del MEN y la pobreza del DANE. Las tablas se construyen con los scripts de [`src/limpieza/`](../src/limpieza/): `03_dim_departamento.py`, `04_contexto_departamental.py` y `06_tablas_modelo.py`. Los objetivos de visualización A1 a A7 se describen en el [README](../README.md#preguntas-y-objetivos-de-visualización).

## 1. Enfoque

Elegimos un **modelo dimensional** (una constelación de hechos que comparten dimensiones) en lugar de un modelo entidad–relación transaccional, porque el proyecto no registra operaciones: agrega, compara y filtra. Cada pregunta generadora se puede expresar como una medida (un puntaje, una brecha, una tasa) vista a través de una o varias dimensiones (año, departamento, tipo de colegio, zona, condiciones del hogar, área de la prueba), y esas dimensiones son exactamente los filtros del dashboard.

El modelo tiene tres hechos base y una tabla agregada:

- Dos hechos a nivel de estudiante, con distinto **grano**: uno para el puntaje global y otro para el puntaje en cada área.
- Un hecho territorial anual que reúne los indicadores del MEN y del DANE.
- Una tabla agregada de brechas, calculada a partir de los hechos de estudiante, que alimenta las vistas por departamento.

Los hechos de estudiante y el hecho territorial no se unen fila a fila, porque describen unidades distintas (estudiante y departamento). Se relacionan a través de dos **dimensiones conformadas**, `DIM_ANIO` y `DIM_DEPARTAMENTO`, que son la unidad común de análisis (año y departamento).

## 2. Diagrama

```mermaid
erDiagram
    DIM_ANIO ||--o{ FACT_RESULTADO_GLOBAL : "año"
    DIM_ANIO ||--o{ FACT_RESULTADO_AREA : "año"
    DIM_ANIO ||--o{ FACT_CONTEXTO_DEPARTAMENTAL : "año"
    DIM_ANIO ||--o{ AGG_BRECHA : "año"
    DIM_COLEGIO ||--o{ FACT_RESULTADO_GLOBAL : "colegio"
    DIM_COLEGIO ||--o{ FACT_RESULTADO_AREA : "colegio"
    DIM_HOGAR ||--o{ FACT_RESULTADO_GLOBAL : "hogar"
    DIM_HOGAR ||--o{ FACT_RESULTADO_AREA : "hogar"
    DIM_AREA ||--o{ FACT_RESULTADO_AREA : "área"
    DIM_AREA ||--o{ DIM_NIVEL_DESEMPENO : "define"
    DIM_NIVEL_DESEMPENO ||--o{ FACT_RESULTADO_AREA : "nivel"
    DIM_AREA ||--o{ AGG_BRECHA : "área"
    DIM_MUNICIPIO ||--o{ DIM_COLEGIO : "ubica"
    DIM_DEPARTAMENTO ||--o{ DIM_MUNICIPIO : "contiene"
    DIM_DEPARTAMENTO ||--o{ FACT_CONTEXTO_DEPARTAMENTAL : "departamento"
    DIM_DEPARTAMENTO ||--o{ AGG_BRECHA : "departamento"

    FACT_RESULTADO_GLOBAL {
        string estu_consecutivo PK "degenerada"
        int anio FK
        string id_colegio FK
        int id_hogar FK
        string periodo "ej. 20224"
        int puntaje_global "0 a 500"
    }
    FACT_RESULTADO_AREA {
        string estu_consecutivo PK "degenerada"
        int id_area PK, FK
        int anio FK
        string id_colegio FK
        int id_hogar FK
        int id_nivel FK "por rango de puntaje"
        int puntaje "0 a 100"
        bool es_nivel_bajo "según el nivel"
    }
    FACT_CONTEXTO_DEPARTAMENTAL {
        int anio PK, FK
        string cod_depto PK, FK
        decimal cobertura_neta_media "MEN"
        decimal cobertura_bruta_media "MEN"
        decimal desercion "MEN"
        decimal desercion_media "MEN"
        decimal aprobacion_media "MEN"
        decimal reprobacion_media "MEN"
        decimal pobreza_monetaria "DANE, desde 2021"
        decimal ipm_total "DANE"
        decimal ipm_cabeceras "DANE"
        decimal ipm_rural "DANE"
    }
    AGG_BRECHA {
        int anio PK, FK
        string cod_depto PK, FK
        string zona PK "URBANO, RURAL, TOTAL"
        int id_area PK, FK "incluye Global"
        int n_oficial
        int n_no_oficial
        decimal prom_oficial
        decimal prom_no_oficial
        decimal brecha "no oficial menos oficial"
        decimal pct_bajo_oficial
        decimal pct_bajo_no_oficial
    }
    DIM_ANIO {
        int anio PK
        bool es_pandemia
        bool tiene_pobreza_monetaria
    }
    DIM_COLEGIO {
        string id_colegio PK "año-código ICFES"
        int anio
        string codigo_icfes "COLE_CODIGO_ICFES"
        string cod_dane_sede
        string cod_dane_establecimiento
        string nombre_establecimiento
        string naturaleza "OFICIAL, NO OFICIAL"
        string zona "URBANO, RURAL"
        string calendario
        string caracter
        string jornada
        string bilingue
        string cod_mpio FK
    }
    DIM_MUNICIPIO {
        string cod_mpio PK "5 dígitos DANE"
        string nombre_municipio
        string cod_depto FK
    }
    DIM_DEPARTAMENTO {
        string cod_depto PK "2 dígitos DANE"
        string nombre_oficial
        string nombre_icfes
        string nombre_men
        string nombre_dane
        string region "regiones del DANE"
    }
    DIM_HOGAR {
        int id_hogar PK
        string estrato
        string educacion_madre
        string educacion_padre
        string tiene_computador
        string tiene_internet
    }
    DIM_AREA {
        int id_area PK
        string nombre_area
        string columna_origen "PUNT_*"
        int puntaje_maximo
    }
    DIM_NIVEL_DESEMPENO {
        int id_nivel PK
        int id_area FK
        string nivel "1 a 4, o A- a B+"
        int puntaje_min
        int puntaje_max
        bool es_nivel_bajo
    }
```

![Modelo dimensional del proyecto](modelo_logico_datos.png)

_Modelo dimensional del proyecto. PK: llave primaria; FK: llave foránea. El bloque Mermaid anterior es la fuente editable del diagrama; GitHub lo dibuja directamente._

## 3. Tablas de hechos

| **Tabla**                       | **Grano (una fila por…)**                                         | **Medidas principales**                                                           | **Fuente**                          |
| ------------------------------- | ----------------------------------------------------------------- | --------------------------------------------------------------------------------- | ----------------------------------- |
| **FACT_RESULTADO_GLOBAL**       | Estudiante que presentó la prueba en un periodo                   | Puntaje global (0 a 500)                                                          | ICFES                               |
| **FACT_RESULTADO_AREA**         | Estudiante × área de la prueba (cinco filas por estudiante)       | Puntaje del área (0 a 100), nivel de desempeño e indicador de nivel bajo | ICFES                               |
| **FACT_CONTEXTO_DEPARTAMENTAL** | Departamento × año                                                | Cobertura, deserción, aprobación y reprobación en media; pobreza monetaria e IPM  | MEN y DANE                          |
| **AGG_BRECHA**                  | Departamento × año × zona × área (incluye una fila para el global) | Promedios por tipo de colegio, brecha, número de estudiantes y porcentaje en nivel bajo | Calculada desde los hechos ICFES |

Separamos el puntaje global del puntaje por área porque tienen granos y escalas distintos: el global va de 0 a 500 y no es la suma simple de las áreas, mientras que cada área va de 0 a 100 y tiene sus propios niveles de desempeño. Al tener el área en filas (y no en cinco columnas), el filtro "área de la prueba" es simplemente una dimensión más.

`AGG_BRECHA` no agrega información nueva: precalcula la brecha para que las vistas por departamento (A5, A6 y A7) no tengan que recorrer millones de filas. Cuando un departamento tiene muy pocos estudiantes de un tipo de colegio, el conteo `n_oficial` o `n_no_oficial` sirve para marcar la brecha como poco confiable.

## 4. Dimensiones

| **Dimensión**             | **Llave**                     | **Para qué sirve**                                                                                                     |
| ------------------------- | ----------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| **DIM_ANIO**              | Año                           | Filtro de año y serie de tiempo (A4). Marca los años de pandemia y los años con pobreza monetaria disponible. Incluye 2021 porque el contexto departamental sí tiene ese año, aunque no haya resultados de Saber 11. |
| **DIM_COLEGIO**           | Año y código ICFES del colegio | Contiene el **tipo de colegio** (oficial o no oficial), que es el eje de la brecha, y la zona (urbana o rural).          |
| **DIM_MUNICIPIO**         | Código DANE de 5 dígitos      | Ubica al colegio y lo conecta con su departamento.                                                                     |
| **DIM_DEPARTAMENTO**      | Código DANE de 2 dígitos      | Dimensión conformada que une el ICFES con el MEN y el DANE. Guarda el nombre con que aparece en cada fuente y la región, según la clasificación del DANE en el anexo de pobreza multidimensional (San Andrés, que no está en ninguna, queda como "Insular"). |
| **DIM_HOGAR**             | Identificador sustituto       | Agrupa en una sola tabla las combinaciones de estrato, educación de la madre y del padre, computador e internet (A3).  |
| **DIM_AREA**              | Identificador sustituto       | Las cinco áreas de la prueba (A1, A2).                                                                                  |
| **DIM_NIVEL_DESEMPENO**   | Identificador sustituto       | Rangos de puntaje de cada nivel por área, para clasificar a cada estudiante y calcular los desempeños bajos (A2).        |

Algunas decisiones de diseño:

- El grano de `DIM_COLEGIO` es el código ICFES y no la sede del DANE, porque una misma sede tiene un código ICFES distinto por cada jornada (en 2022, 2.031 sedes tienen más de uno). Dentro de un mismo año, el tipo de colegio y la zona son únicos por sede; entre 2019 y 2022, cuatro sedes cambiaron de tipo de colegio y 66 de zona. Por eso `DIM_COLEGIO` tiene una fila por colegio y año (llave "año-código ICFES"), y cada estudiante queda con los datos que su colegio reportó ese año.
- `DIM_HOGAR` es una dimensión de combinaciones (_junk dimension_): reúne atributos de pocas categorías que se usan juntos, en lugar de crear una dimensión por cada uno. Solo contiene las combinaciones que aparecen en la base.
- No incluimos una dimensión de estudiante porque ninguna pregunta se responde con datos personales: el consecutivo del examen queda en el hecho como dimensión degenerada, solo para identificar la fila.

## 5. Relación con los objetivos de visualización

| **Objetivo** | **Tablas que usa**                                                       | **Cálculo principal**                                                                     |
| ------------ | ------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------- |
| **A1**       | FACT_RESULTADO_GLOBAL, FACT_RESULTADO_AREA, DIM_COLEGIO, DIM_AREA        | Promedio por tipo de colegio y diferencia entre ambos                                     |
| **A2**       | FACT_RESULTADO_AREA, DIM_NIVEL_DESEMPENO, DIM_COLEGIO                    | Porcentaje de estudiantes por nivel, por área y tipo de colegio                            |
| **A3**       | FACT_RESULTADO_GLOBAL, DIM_HOGAR, DIM_COLEGIO                            | Promedio por categoría del hogar y tipo de colegio; brecha dentro de cada categoría        |
| **A4**       | AGG_BRECHA, DIM_ANIO                                                     | Brecha nacional y por área en cada año                                                     |
| **A5**       | AGG_BRECHA, DIM_DEPARTAMENTO                                             | Brecha por departamento y por zona                                                         |
| **A6**       | AGG_BRECHA, FACT_CONTEXTO_DEPARTAMENTAL                                  | Unión por año y departamento; brecha frente a pobreza, cobertura y deserción              |
| **A7**       | AGG_BRECHA, DIM_DEPARTAMENTO, DIM_AREA                                   | Ordenar las combinaciones de departamento y área por brecha y porcentaje en nivel bajo     |

**Nota sobre el periodo de análisis.** La base de resultados únicos del ICFES no trae el calendario A de 2020 ni de 2021, así que los hechos de estudiante cubren 2019, 2020 y 2022. El periodo 20204 se tomó del conjunto Saber 11° 2020-2 y se carga en los mismos hechos que los otros dos años. El 20214 no está publicado, así que 2021 aparece en `DIM_ANIO` y en el contexto departamental, pero no tiene resultados de Saber 11 ni filas en `AGG_BRECHA`. El modelo no cambia, porque el año es una dimensión. En la serie de tiempo (A4), 2021 se muestra como un hueco, sin unir 2020 con 2022 como si fueran años seguidos.

## 6. Tamaño de las tablas

| **Tabla** | **Filas** | **Tabla** | **Filas** |
| --- | ---: | --- | ---: |
| FACT_RESULTADO_GLOBAL | 1.583.147 | DIM_COLEGIO | 40.440 |
| FACT_RESULTADO_AREA | 7.913.405 | DIM_HOGAR | 8.093 |
| FACT_CONTEXTO_DEPARTAMENTAL | 132 | DIM_MUNICIPIO | 1.114 |
| AGG_BRECHA | 1.782 | DIM_DEPARTAMENTO | 33 |
| DIM_ANIO | 4 | DIM_NIVEL_DESEMPENO | 21 |
| DIM_AREA | 6 | | |

`FACT_RESULTADO_AREA` tiene cinco filas por estudiante, menos los 2.330 puntajes de inglés vacíos, que no generan fila.
