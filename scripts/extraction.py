import pandas as pd
import time
from datetime import datetime, timezone
import requests
from tenacity import ( retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type)

# Configuración
base_url="https://findic.cl/api"
indicadores = ["uf","utm","dolar","ipc","tpm"]

# Cliente HTTP
session = requests.Session()

session.headers.update({
    "User-Agent": "ChileMacroPipeline/1.0",
    "Accept": "application/json"
})

##Politica Reintentos
@retry(
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=1, min=2, max=5),
            retry=retry_if_exception_type(
                requests.exceptions.RequestException
            ),
            reraise=True
          )

def get_request(url: str) -> dict:
        response = session.get(url, timeout=15)
        response.raise_for_status()
        datos = response.json()
        return datos 

##Extraccion
def extraer_indicadores():
    registros = [] #lista vacia para nuevo esquema de datos
    for item_indicadores in indicadores:
        url = f"{base_url}/{item_indicadores}/{2026}"
        try:
            datos = get_request(url)

            unidad = datos["unidad_medida"] #extraemos la unidad_medida del elemento
            serie = datos["serie"] #extraemos todos los datos coincidentes

            for item in serie: #por cada item en serie vamos a crear nuestro esquema
                registros.append({
                     "indicador_code": item_indicadores,
                     "indicador_date": item["fecha"],
                     "value": item["valor"],
                     "unit": unidad
                })
            print(f"Extracción exitosa: {item_indicadores}")
            time.sleep(0.5)
        except requests.exceptions.RequestException as error:
            print(f"Error extrayendo {item_indicadores}: {error}")
    return registros


    ##Transformacion
def transformar_datos(registros):
         df = pd.DataFrame(registros)
         if df.empty:
               return pd.DataFrame(
                    columns=[
                         "indicador_code",
                         "indicador_date",
                         "value",
                         "unit",
                         "ingested_at"
                    ]
               )
         #fecha sin hora ni zona horaria
         df["indicador_date"] = (
              pd.to_datetime(df["indicador_date"], utc=True).dt.date
         )
         #Tipos de datos
         df["indicador_code"] = df["indicador_code"].astype("string")
         df["value"] = df["value"].astype("float64")
         df["unit"] = df["unit"].astype("string")
    
         # Timestamp UTC de ingesta
         ingested_at = datetime.now(timezone.utc)

         df["ingested_at"] = pd.Timestamp(ingested_at)

         # Orden y selección exacta de columnas
         df = df[[
            "indicador_code",
            "indicador_date",
            "value",
            "unit",
            "ingested_at"
         ]]
         return df
# Ejecución del pipeline
try:

    registros = extraer_indicadores()

    df = transformar_datos(registros)

    print(df.head())
    print(df.dtypes)
finally:

    session.close()