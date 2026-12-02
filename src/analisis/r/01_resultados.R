# Calcula en R, desde las tablas del modelo (data/processed/modelo/), los mismos
# resultados que src/analisis/python/01_resultados.py y los guarda en outputs/resultados/r/
# con los mismos nombres de archivo y columnas, para compararlos con
# src/analisis/comparar_python_r.py.
#
# Uso (desde la raíz del proyecto):
#   "C:/Program Files/R/R-4.6.2/bin/Rscript.exe" src/analisis/r/01_resultados.R

suppressPackageStartupMessages({
  library(readr)
  library(dplyr)
  library(tidyr)
})

MODELO <- "data/processed/modelo"
SALIDA <- "outputs/resultados/r"
ANIO_PRIORIZACION <- 2022
ID_GLOBAL <- 6
VARIABLES_HOGAR <- c("estrato", "educacion_madre", "educacion_padre", "tiene_computador", "tiene_internet")
INDICADORES <- c("ipm_total", "pobreza_monetaria", "cobertura_neta_media", "desercion_media")

dir.create(SALIDA, recursive = TRUE, showWarnings = FALSE)

leer <- function(nombre, ...) {
  read_csv(file.path(MODELO, paste0(nombre, ".csv")), na = "", show_col_types = FALSE, progress = FALSE, ...)
}

guardar <- function(tabla, nombre) {
  write_csv(tabla, file.path(SALIDA, paste0(nombre, ".csv")), na = "")
  cat(sprintf("%-26s%8s filas\n", nombre, format(nrow(tabla), big.mark = ",")))
}

# n, promedio, desviación estándar y mediana por tipo de colegio, y la brecha.
resumen <- function(datos, por, valor) {
  datos |>
    group_by(across(all_of(c(por, "naturaleza")))) |>
    summarise(n = n(), prom = mean(.data[[valor]]), desv = sd(.data[[valor]]),
              mediana = median(.data[[valor]]), .groups = "drop") |>
    mutate(naturaleza = if_else(naturaleza == "OFICIAL", "oficial", "no_oficial")) |>
    pivot_wider(names_from = naturaleza, values_from = c(n, prom, desv, mediana)) |>
    mutate(n_oficial = coalesce(n_oficial, 0L), n_no_oficial = coalesce(n_no_oficial, 0L),
           brecha = prom_no_oficial - prom_oficial)
}

dim_departamento <- leer("dim_departamento", col_types = cols(.default = "c"))
dim_municipio <- leer("dim_municipio", col_types = cols(.default = "c"))
colegio <- leer("dim_colegio", col_types = cols(.default = "c"),
                col_select = c(id_colegio, naturaleza, zona, cod_mpio)) |>
  inner_join(select(dim_municipio, cod_mpio, cod_depto), by = "cod_mpio") |>
  select(-cod_mpio)
dim_hogar <- leer("dim_hogar", col_types = cols(.default = "c", id_hogar = "i"))
dim_area <- leer("dim_area")
dim_nivel <- leer("dim_nivel_desempeno", col_types = cols(nivel = "c", es_nivel_bajo = "c"))
contexto <- leer("fact_contexto_departamental", col_types = cols(cod_depto = "c"))

glob <- leer("fact_resultado_global", col_select = c(anio, id_colegio, id_hogar, puntaje_global),
             col_types = cols(id_colegio = "c")) |>
  inner_join(colegio, by = "id_colegio")
area <- leer("fact_resultado_area", col_select = c(id_area, anio, id_colegio, id_nivel, puntaje, es_nivel_bajo),
             col_types = cols(id_colegio = "c", es_nivel_bajo = "c")) |>
  mutate(es_nivel_bajo = es_nivel_bajo == "True") |>
  inner_join(colegio, by = "id_colegio")
nombre_area <- setNames(dim_area$nombre_area, dim_area$id_area)

# --- P1 ----------------------------------------------------------------------
p1 <- resumen(glob, "anio", "puntaje_global")
guardar(p1, "p1_brecha_global")

# --- P2 ----------------------------------------------------------------------
p2 <- resumen(area, c("anio", "id_area"), "puntaje") |>
  mutate(nombre_area = nombre_area[as.character(id_area)], .after = id_area)
guardar(p2, "p2_brecha_area")

# --- P3 ----------------------------------------------------------------------
p3 <- area |>
  count(anio, id_area, naturaleza, id_nivel) |>
  group_by(anio, id_area, naturaleza) |>
  mutate(pct = 100 * n / sum(n)) |>
  ungroup() |>
  inner_join(select(dim_nivel, id_nivel, nivel, es_nivel_bajo), by = "id_nivel") |>
  mutate(nombre_area = nombre_area[as.character(id_area)]) |>
  select(anio, id_area, nombre_area, naturaleza, id_nivel, nivel, es_nivel_bajo, n, pct) |>
  arrange(anio, id_area, naturaleza, id_nivel)
guardar(p3, "p3_niveles")

# --- P4 ----------------------------------------------------------------------
glob_hogar <- inner_join(glob, dim_hogar, by = "id_hogar")
p4 <- bind_rows(lapply(VARIABLES_HOGAR, function(variable) {
  glob_hogar |>
    mutate(categoria = coalesce(.data[[variable]], "")) |>
    resumen(c("anio", "categoria"), "puntaje_global") |>
    mutate(variable = variable, .after = anio)
}))
guardar(p4, "p4_hogar")

mapa <- glob_hogar |>
  mutate(estrato = coalesce(estrato, ""), educacion_madre = coalesce(educacion_madre, "")) |>
  group_by(anio, estrato, educacion_madre) |>
  summarise(n = n(), prom = mean(puntaje_global), .groups = "drop")
guardar(mapa, "p4_mapa_calor")

# --- P5 ----------------------------------------------------------------------
por_zona <- bind_rows(glob, mutate(glob, zona = "TOTAL"))
total <- por_zona |>
  group_by(anio, cod_depto, zona) |>
  summarise(n_total = n(), prom_total = mean(puntaje_global), .groups = "drop")
p5 <- resumen(por_zona, c("anio", "cod_depto", "zona"), "puntaje_global") |>
  inner_join(total, by = c("anio", "cod_depto", "zona")) |>
  inner_join(select(dim_departamento, cod_depto, nombre_oficial, region), by = "cod_depto") |>
  arrange(anio, cod_depto, zona)
guardar(p5, "p5_departamento_zona")
guardar(resumen(glob, c("anio", "zona"), "puntaje_global"), "p5_zona_nacional")

# --- P6 ----------------------------------------------------------------------
evol <- bind_rows(mutate(p1, id_area = ID_GLOBAL), select(p2, -nombre_area)) |>
  select(anio, id_area, prom_oficial, prom_no_oficial, brecha)
p6 <- expand_grid(anio = c(2019, 2020, 2021, 2022), id_area = dim_area$id_area) |>
  left_join(evol, by = c("anio", "id_area")) |>
  mutate(nombre_area = nombre_area[as.character(id_area)], .after = id_area)
guardar(p6, "p6_evolucion")

# --- P7 y P8 -----------------------------------------------------------------
depto <- p5 |>
  filter(zona == "TOTAL") |>
  select(anio, cod_depto, nombre_oficial, n_oficial, n_no_oficial, prom_total, brecha) |>
  left_join(contexto, by = c("anio", "cod_depto"))
guardar(select(depto, anio, cod_depto, nombre_oficial, n_oficial, n_no_oficial, prom_total, brecha,
               ipm_total, pobreza_monetaria), "p7_pobreza")
guardar(select(depto, anio, cod_depto, nombre_oficial, n_oficial, n_no_oficial, prom_total, brecha,
               cobertura_neta_media, desercion_media), "p8_cobertura")

filas <- list()
for (a in sort(unique(depto$anio))) {
  datos <- filter(depto, anio == a)
  for (y in c("brecha", "prom_total")) {
    for (x in INDICADORES) {
      par <- na.omit(datos[, c(x, y)])
      if (nrow(par) >= 3) {
        filas[[length(filas) + 1]] <- tibble(anio = a, variable_x = x, variable_y = y, n = nrow(par),
                                             r_pearson = cor(par[[x]], par[[y]]))
      }
    }
  }
}
guardar(bind_rows(filas), "p78_correlaciones")

# --- P9 ----------------------------------------------------------------------
a22 <- filter(area, anio == ANIO_PRIORIZACION)
bajo <- a22 |>
  group_by(cod_depto, id_area) |>
  summarise(n_total = n(), pct_bajo = 100 * mean(es_nivel_bajo), .groups = "drop")
p9 <- resumen(a22, c("cod_depto", "id_area"), "puntaje") |>
  select(cod_depto, id_area, n_oficial, n_no_oficial, brecha) |>
  inner_join(bajo, by = c("cod_depto", "id_area")) |>
  inner_join(select(dim_departamento, cod_depto, nombre_oficial), by = "cod_depto") |>
  mutate(nombre_area = nombre_area[as.character(id_area)], .after = id_area)

# Terciles sobre las combinaciones con brecha calculable (quantile tipo 7, el mismo método que numpy).
con_brecha <- !is.na(p9$brecha)
corte_brecha <- unname(quantile(p9$brecha[con_brecha], 2 / 3, type = 7))
corte_bajo <- unname(quantile(p9$pct_bajo[con_brecha], 2 / 3, type = 7))
altos <- coalesce(as.integer(p9$brecha > corte_brecha), 0L) + as.integer(p9$pct_bajo > corte_bajo)
p9 <- p9 |>
  mutate(semaforo = case_when(!con_brecha ~ "", altos == 2 ~ "Rojo", altos == 1 ~ "Amarillo", TRUE ~ "Verde"),
         corte_brecha = corte_brecha, corte_pct_bajo = corte_bajo) |>
  arrange(cod_depto, id_area)
guardar(p9, "p9_priorizacion")

cat("\nBrecha global nacional:", paste(sprintf("%d: %.2f", p1$anio, p1$brecha), collapse = ", "), "\n")
