"""Descarga los límites de los departamentos para el mapa de A5 y los guarda en
data/processed/geo/departamentos.geojson, con el código DANE de 2 dígitos.

Fuente: servicio ArcGIS de entidades territoriales del Geovisor de la Agencia
Nacional de Hidrocarburos (ANH), con límites del IGAC. La página de descarga
del Marco Geoestadístico Nacional del DANE no estaba disponible (error 404)
cuando se construyó este script.

- La capa de departamentos trae 32 departamentos y un "Área en litigio Cauca -
  Huila" (código 00), que no es un departamento y se deja fuera.
- Bogotá D.C. no está en la capa de departamentos; se toma de la capa de
  municipios (código 11001).
- La geometría se pide ya simplificada al servicio (tolerancia de 0,01 grados),
  suficiente para un mapa nacional.

Requiere haber ejecutado antes 03_dim_departamento.py.

Uso:
    python src/limpieza/07_geo_departamentos.py
"""
import json
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "data" / "processed" / "geo" / "departamentos.geojson"
DIM_DEPARTAMENTO = RAIZ / "data" / "processed" / "modelo" / "dim_departamento.csv"
SERVICIO = "https://geovisor.anh.gov.co/server/rest/services/GEOVISOR_v32/ANH_ENTIDADES_TERRIT/MapServer"
PARAMETROS = {"returnGeometry": "true", "outSR": "4326", "maxAllowableOffset": "0.01",
              "geometryPrecision": "4", "f": "geojson"}


def consultar(capa, where, campos):
    consulta = urllib.parse.urlencode({"where": where, "outFields": campos, **PARAMETROS})
    with urllib.request.urlopen(f"{SERVICIO}/{capa}/query?{consulta}", timeout=300) as respuesta:
        return json.load(respuesta)["features"]


departamentos = consultar(0, "1=1", "COD_DEPART,DEPARTAMENTO")
bogota = consultar(1, "CODIGO='11001'", "COD_DEPART,NOMBRE_ENT")
assert len(bogota) == 1, "No se encontró Bogotá en la capa de municipios"

features = []
for f in departamentos + bogota:
    p = f["properties"]
    if p["COD_DEPART"] == "00":
        print(f"Se deja fuera: {p['DEPARTAMENTO']} (código 00)")
        continue
    features.append({"type": "Feature",
                     "properties": {"cod_depto": p["COD_DEPART"],
                                    "nombre_igac": p.get("DEPARTAMENTO") or p.get("NOMBRE_ENT")},
                     "geometry": f["geometry"]})

codigos = {f["properties"]["cod_depto"] for f in features}
esperados = set(pd.read_csv(DIM_DEPARTAMENTO, dtype=str)["cod_depto"])
assert len(features) == len(codigos), "Hay departamentos repetidos"
assert codigos == esperados, f"Faltan {esperados - codigos}; sobran {codigos - esperados}"

SALIDA.parent.mkdir(exist_ok=True)
SALIDA.write_text(json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False), encoding="utf-8")
print(f"{len(features)} departamentos, mismos códigos que dim_departamento.csv")
print(f"Archivo: {SALIDA} ({SALIDA.stat().st_size / 1e3:,.0f} KB)")
