import os
import pandas as pd
from procesar_excel import actualizar_base_datos

# Diagnóstico de archivos
archivo_apr = 'Base aprendices DF14.xlsx'

print(f"Buscando archivo en: {os.path.abspath(archivo_apr)}")
if os.path.exists(archivo_apr):
    print("¡Archivo encontrado! Intentando procesar...")
    actualizar_base_datos()
    print("Proceso finalizado.")
else:
    print("ERROR: No se encontró el archivo. Revisa si el nombre está bien escrito en la carpeta.")