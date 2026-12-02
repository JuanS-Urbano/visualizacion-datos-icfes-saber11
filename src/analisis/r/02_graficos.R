# Genera en R (ggplot2; jsonlite para leer los límites) los mismos gráficos de los objetivos A1 a A7 que
# src/analisis/python/02_graficos.py, a partir de outputs/resultados/r/, y los guarda en
# outputs/figures/r/.
#
# Uso (desde la raíz del proyecto):
#   "C:/Program Files/R/R-4.6.2/bin/Rscript.exe" src/analisis/r/02_graficos.R

suppressPackageStartupMessages({
  library(readr)
  library(dplyr)
  library(tidyr)
  library(ggplot2)
  library(jsonlite)
})

RESULTADOS <- "outputs/resultados/r"
SALIDA <- "outputs/figures/r"
GEO <- "data/processed/geo/departamentos.geojson"
ANIO <- 2022
COLOR <- c("OFICIAL" = "#2563a8", "NO OFICIAL" = "#e07b24")
COLOR_ANIO <- c("2019" = "#9db4cf", "2020" = "#5a86b8", "2022" = "#1d3f73")
SEMAFORO <- c("Rojo" = "#d64541", "Amarillo" = "#f2c14e", "Verde" = "#4caf6a", "Sin dato" = "#d9d9d9")
ORDEN_ESTRATO <- c("Estrato 1", "Estrato 2", "Estrato 3", "Estrato 4", "Estrato 5", "Estrato 6", "Sin Estrato", "")
ORDEN_EDUCACION <- c("Ninguno", "Primaria incompleta", "Primaria completa", "Secundaria (Bachillerato) incompleta",
                     "Secundaria (Bachillerato) completa", "Técnica o tecnológica incompleta",
                     "Técnica o tecnológica completa", "Educación profesional incompleta",
                     "Educación profesional completa", "Postgrado", "No sabe", "No Aplica", "")
FUENTE <- "Fuente: ICFES, Saber 11 (calendario A). Cálculos propios (R)."

dir.create(SALIDA, recursive = TRUE, showWarnings = FALSE)
theme_set(theme_minimal(base_size = 10) +
            theme(plot.title = element_text(face = "bold"), panel.grid.minor = element_blank(),
                  plot.caption = element_text(color = "#666666", size = 7, hjust = 0)))

# Las columnas de códigos y categorías se leen como texto (por ejemplo, "05" o "A-").
leer <- function(nombre) {
  archivo <- file.path(RESULTADOS, paste0(nombre, ".csv"))
  texto <- intersect(c("cod_depto", "categoria", "estrato", "educacion_madre", "semaforo", "nivel"),
                     names(read_csv(archivo, n_max = 0, show_col_types = FALSE)))
  tipos <- do.call(cols, c(setNames(rep(list("c"), length(texto)), texto), list(.default = col_guess())))
  read_csv(archivo, na = "", show_col_types = FALSE, col_types = tipos)
}

# Solo para mostrar: los campos vacíos de la base se rotulan como "(sin dato)".
etiqueta <- function(x) if_else(is.na(x) | x == "", "(sin dato)", x)

guardar <- function(grafico, nombre, ancho, alto) {
  ggsave(file.path(SALIDA, paste0(nombre, ".png")), grafico, width = ancho, height = alto, dpi = 150, bg = "white")
  cat(sprintf("outputs/figures/r/%s.png\n", nombre))
}

tipo_largo <- function(datos, columnas) {
  datos |>
    pivot_longer(all_of(columnas), names_to = "naturaleza", values_to = "prom") |>
    mutate(naturaleza = factor(if_else(naturaleza == columnas[1], "OFICIAL", "NO OFICIAL"),
                               levels = c("OFICIAL", "NO OFICIAL")))
}

# --- A1: brecha global ----------------------------------------------------------
p1 <- leer("p1_brecha_global")
g <- tipo_largo(p1, c("prom_oficial", "prom_no_oficial")) |>
  ggplot(aes(factor(anio), prom, fill = naturaleza)) +
  geom_col(position = position_dodge(0.8), width = 0.75) +
  geom_text(aes(label = sprintf("%.1f", prom)), position = position_dodge(0.8), vjust = -0.4, size = 2.8) +
  geom_text(data = p1, aes(factor(anio), prom_no_oficial + 20, label = sprintf("Brecha: %.1f", brecha)),
            inherit.aes = FALSE, fontface = "bold", size = 3.5) +
  scale_fill_manual(values = COLOR, labels = c("Oficial", "No oficial"), name = NULL) +
  labs(title = "A1. Puntaje global promedio por tipo de colegio", x = NULL,
       y = "Puntaje global promedio (0 a 500)", caption = FUENTE) +
  theme(legend.position = "bottom")
guardar(g, "a1_brecha_global", 7, 4.5)

# --- A1: brecha por área --------------------------------------------------------
p2 <- leer("p2_brecha_area") |> mutate(nombre_area = reorder(nombre_area, id_area))
g <- ggplot(p2, aes(nombre_area, brecha, fill = factor(anio))) +
  geom_col(position = position_dodge(0.85), width = 0.8) +
  geom_text(aes(label = sprintf("%.1f", brecha)), position = position_dodge(0.85), vjust = -0.4, size = 2.4) +
  scale_fill_manual(values = COLOR_ANIO, name = "Año") +
  labs(title = "A1. Brecha no oficial − oficial por área de la prueba", x = NULL,
       y = "Brecha (puntos, escala 0 a 100)", caption = FUENTE)
guardar(g, "a1_brecha_area", 8, 4)

# --- A2: niveles de desempeño (100 %) ------------------------------------------
p3 <- leer("p3_niveles") |>
  filter(anio == ANIO) |>
  group_by(id_area) |>
  mutate(posicion = (id_nivel - min(id_nivel)) / (max(id_nivel) - min(id_nivel))) |>
  ungroup() |>
  mutate(fila = factor(paste(nombre_area, "·", if_else(naturaleza == "OFICIAL", "Oficial", "No oficial"))),
         orden = id_area * 10 + if_else(naturaleza == "OFICIAL", 0, 1),
         fila = reorder(fila, -orden))
g <- ggplot(p3, aes(pct, fila, fill = posicion, group = -id_nivel)) +
  geom_col(color = "white", width = 0.8) +
  geom_text(aes(label = if_else(pct >= 6, sprintf("%s\n%.0f%%", nivel, pct), "")),
            position = position_stack(vjust = 0.5), size = 2.2, lineheight = 0.85) +
  scale_fill_distiller(palette = "RdYlGn", direction = 1, guide = "none") +
  labs(title = sprintf("A2. Distribución por nivel de desempeño, %d (rojo = nivel más bajo)", ANIO),
       x = "% de estudiantes", y = NULL, caption = FUENTE)
guardar(g, "a2_niveles", 9, 5)

# --- A3: estrato ----------------------------------------------------------------
estrato <- leer("p4_hogar") |>
  filter(variable == "estrato", anio == ANIO) |>
  mutate(categoria = coalesce(categoria, ""),
         categoria = factor(categoria, levels = ORDEN_ESTRATO, labels = etiqueta(ORDEN_ESTRATO)))
g <- tipo_largo(estrato, c("prom_oficial", "prom_no_oficial")) |>
  ggplot(aes(categoria, prom, fill = naturaleza)) +
  geom_col(position = position_dodge(0.8), width = 0.75) +
  geom_text(data = estrato, aes(categoria, pmax(prom_oficial, prom_no_oficial) + 8, label = sprintf("%+.1f", brecha)),
            inherit.aes = FALSE, size = 2.8) +
  scale_fill_manual(values = COLOR, labels = c("Oficial", "No oficial"), name = NULL) +
  labs(title = sprintf("A3. Puntaje global por estrato y tipo de colegio, %d (número = brecha)", ANIO),
       x = NULL, y = "Puntaje global promedio", caption = FUENTE) +
  theme(legend.position = "top")
guardar(g, "a3_estrato", 9, 4.5)

# --- A3: mapa de calor ------------------------------------------------------------
mapa <- leer("p4_mapa_calor") |>
  filter(anio == ANIO) |>
  mutate(estrato = factor(coalesce(estrato, ""), levels = rev(ORDEN_ESTRATO), labels = etiqueta(rev(ORDEN_ESTRATO))),
         educacion_madre = factor(coalesce(educacion_madre, ""), levels = ORDEN_EDUCACION, labels = etiqueta(ORDEN_EDUCACION)))
g <- ggplot(mapa, aes(educacion_madre, estrato, fill = prom)) +
  geom_tile() +
  geom_text(aes(label = sprintf("%.0f", prom), color = prom < mean(prom)), size = 2.4, show.legend = FALSE) +
  scale_color_manual(values = c("TRUE" = "white", "FALSE" = "black")) +
  scale_fill_viridis_c(name = "Puntaje global\npromedio") +
  labs(title = sprintf("A3. Puntaje global promedio por estrato y educación de la madre, %d", ANIO),
       x = "Educación de la madre", y = NULL, caption = FUENTE) +
  theme(axis.text.x = element_text(angle = 40, hjust = 1, size = 7), panel.grid = element_blank())
guardar(g, "a3_mapa_calor", 11, 5.5)

# --- A4: evolución ------------------------------------------------------------------
p6 <- leer("p6_evolucion")
global <- filter(p6, id_area == 6, !is.na(brecha))
g <- p6 |>
  filter(id_area != 6) |>
  mutate(nombre_area = reorder(nombre_area, id_area)) |>
  ggplot(aes(anio, brecha, color = nombre_area)) +
  annotate("rect", xmin = 2020.5, xmax = 2021.5, ymin = -Inf, ymax = Inf, fill = "#eeeeee") +
  annotate("text", x = 2021, y = 5, label = "2021\nsin dato", color = "#666666", size = 3.2) +
  geom_line(na.rm = TRUE) +
  geom_point(na.rm = TRUE, size = 2) +
  scale_x_continuous(breaks = 2019:2022) +
  scale_y_continuous(limits = c(0, NA)) +
  labs(title = "A4. Evolución de la brecha por área (no se une 2020 con 2022)",
       subtitle = paste("Brecha global (0 a 500):", paste(sprintf("%d: %.1f", global$anio, global$brecha), collapse = ", ")),
       x = NULL, y = "Brecha por área (puntos, 0 a 100)", color = NULL, caption = FUENTE)
guardar(g, "a4_evolucion", 8.5, 4.5)

# --- A5: mapa y ranking ---------------------------------------------------------------
total <- leer("p5_departamento_zona") |> filter(anio == ANIO, zona == "TOTAL")
limite <- max(abs(total$brecha), na.rm = TRUE)
# Polígonos del GeoJSON como tabla de vértices (sin el paquete sf): un grupo por anillo exterior.
geo <- fromJSON(GEO, simplifyVector = FALSE)
poligonos <- bind_rows(lapply(geo$features, function(f) {
  anillos <- if (f$geometry$type == "Polygon") list(f$geometry$coordinates) else f$geometry$coordinates
  bind_rows(lapply(seq_along(anillos), function(i) {
    xy <- do.call(rbind, lapply(anillos[[i]][[1]], unlist))
    tibble(cod_depto = f$properties$cod_depto, grupo = paste(f$properties$cod_depto, i), lon = xy[, 1], lat = xy[, 2])
  }))
})) |>
  left_join(total, by = "cod_depto")
g <- ggplot(poligonos, aes(lon, lat, group = grupo, fill = brecha)) +
  geom_polygon(color = "white", linewidth = 0.2) +
  coord_quickmap() +
  scale_fill_distiller(palette = "RdBu", limits = c(-limite, limite), na.value = "#d9d9d9",
                       name = "Brecha en\npuntaje global") +
  labs(title = sprintf("A5. Brecha en puntaje global por departamento, %d", ANIO),
       subtitle = "rojo: no oficial por encima · azul: oficial por encima · gris: sin colegios no oficiales",
       caption = paste(FUENTE, "Límites: IGAC, vía Geovisor ANH.")) +
  theme_void() +
  theme(plot.title = element_text(face = "bold"), plot.caption = element_text(color = "#666666", size = 7, hjust = 0))
guardar(g, "a5_mapa", 7, 8)

ranking <- total |> filter(!is.na(brecha)) |> mutate(nombre_oficial = reorder(nombre_oficial, brecha))
g <- ggplot(ranking, aes(brecha, nombre_oficial, fill = brecha)) +
  geom_col() +
  geom_text(aes(label = sprintf("%.1f  (n no oficial = %s)", brecha, format(n_no_oficial, big.mark = ","))),
            hjust = -0.05, size = 2.4) +
  scale_fill_distiller(palette = "RdBu", limits = c(-limite, limite), guide = "none") +
  scale_x_continuous(expand = expansion(mult = c(0.05, 0.35))) +
  labs(title = sprintf("A5. Ranking de la brecha por departamento, %d", ANIO),
       subtitle = "(con pocos estudiantes no oficiales, la brecha es poco estable)",
       x = "Brecha en puntaje global", y = NULL, caption = FUENTE)
guardar(g, "a5_ranking", 8, 8)

# --- A6: dispersiones ------------------------------------------------------------------
corr <- leer("p78_correlaciones") |> filter(anio == ANIO)
datos <- leer("p7_pobreza") |>
  filter(anio == ANIO) |>
  inner_join(leer("p8_cobertura") |> filter(anio == ANIO) |> select(cod_depto, cobertura_neta_media, desercion_media),
             by = "cod_depto")
paneles <- tribble(
  ~variable_x, ~variable_y, ~nombre_x, ~nombre_y,
  "ipm_total", "brecha", "Pobreza multidimensional (%)", "Brecha",
  "pobreza_monetaria", "brecha", "Pobreza monetaria (%)", "Brecha",
  "cobertura_neta_media", "prom_total", "Cobertura neta en media (%)", "Puntaje global promedio",
  "desercion_media", "prom_total", "Deserción en media (%)", "Puntaje global promedio"
) |>
  inner_join(corr, by = c("variable_x", "variable_y")) |>
  mutate(panel = sprintf("%s vs %s\nr de Pearson = %.2f (n = %d)", nombre_y, nombre_x, r_pearson, n),
         panel = factor(panel, levels = panel))
puntos <- bind_rows(lapply(seq_len(nrow(paneles)), function(i) {
  datos |>
    transmute(x = .data[[paneles$variable_x[i]]], y = .data[[paneles$variable_y[i]]], panel = paneles$panel[i]) |>
    filter(!is.na(x), !is.na(y))
}))
g <- ggplot(puntos, aes(x, y)) +
  geom_point(color = "#2563a8", alpha = 0.8, size = 2) +
  facet_wrap(~panel, scales = "free") +
  labs(title = sprintf("A6. Departamentos: brecha y puntaje frente a pobreza, cobertura y deserción, %d", ANIO),
       x = NULL, y = NULL, caption = paste(FUENTE, "MEN y DANE."))
guardar(g, "a6_dispersion", 10, 8)

# --- A7: semáforo ---------------------------------------------------------------------
p9 <- leer("p9_priorizacion") |>
  mutate(semaforo = if_else(is.na(semaforo) | semaforo == "", "Sin dato", semaforo),
         nombre_area = reorder(nombre_area, id_area),
         nombre_oficial = factor(nombre_oficial, levels = rev(sort(unique(nombre_oficial)))),
         texto = if_else(is.na(brecha), "—", sprintf("%.1f | %.0f%%", brecha, pct_bajo)))
cortes <- distinct(p9, corte_brecha, corte_pct_bajo)
g <- ggplot(p9, aes(nombre_area, nombre_oficial, fill = semaforo)) +
  geom_tile(color = "white", linewidth = 0.8) +
  geom_text(aes(label = texto), size = 2.3) +
  scale_fill_manual(values = SEMAFORO, name = NULL) +
  scale_x_discrete(position = "top") +
  labs(title = sprintf("A7. Priorización por departamento y área, %d", ANIO),
       subtitle = sprintf(paste0("Celda: brecha | %% en nivel bajo. Rojo: ambos en el tercil superior ",
                                 "(brecha > %.1f y %% bajo > %.1f);\namarillo: uno de los dos; verde: ninguno; ",
                                 "gris: sin colegios no oficiales"), cortes$corte_brecha, cortes$corte_pct_bajo),
       x = NULL, y = NULL, caption = FUENTE) +
  theme(panel.grid = element_blank(), legend.position = "bottom", plot.subtitle = element_text(size = 8))
guardar(g, "a7_semaforo", 9, 12)
