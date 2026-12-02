import pandas as pd

# ==========================================
# 1. ARCHIVO DE PRUEBA: APRENDICES
# - Debe incluir la palabra "aprendiz" en el nombre
# - Encabezados en la FILA 5 (filas 1 a 4 de membrete)
# - Datos desde la FILA 6
# ==========================================
nombre_aprendices = "prueba_aprendices_3227025.xlsx"

encabezados_aprendices = [
    "NUMERO_DOCUMENTO",
    "NOMBRE",
    "PRIMER_APELLIDO",
    "SEGUNDO_APELLIDO",
    "FICHA",
    "PROGRAMA",
]

filas_aprendices = [
    ["1099001101", "VALERIA", "RODRIGUEZ", "GOMEZ", "3227025", "ANALISIS Y DESARROLLO DE SOFTWARE"],
    ["1099001102", "MATEO", "HERNANDEZ", "PEREZ", "3227025", "ANALISIS Y DESARROLLO DE SOFTWARE"],
    ["1099001103", "SOFIA", "CASTILLO", "TORRES", "3227025", "ANALISIS Y DESARROLLO DE SOFTWARE"],
]

with pd.ExcelWriter(nombre_aprendices, engine="openpyxl") as writer:
    # Escribir membrete en filas 1-4 (índices 0-3)
    membrete = pd.DataFrame([
        ["SERVICIO NACIONAL DE APRENDIZAJE - SENA"],
        ["CENTRO DE MANUFACTURA EN TEXTIL Y CUERO"],
        ["REPORTE DE PRUEBA - APRENDICES"],
        [""],
    ])
    membrete.to_excel(writer, sheet_name="Aprendices", index=False, header=False, startrow=0)

    # Escribir encabezados en fila 5 (índice 4) y datos desde fila 6 (índice 5)
    df_aprendices = pd.DataFrame(filas_aprendices, columns=encabezados_aprendices)
    df_aprendices.to_excel(writer, sheet_name="Aprendices", index=False, header=True, startrow=4)

# ==========================================
# 2. ARCHIVO DE PRUEBA: INSTRUCTORES
# - NO debe contener la palabra "aprendiz"
# - Encabezados en la FILA 1
# - Datos desde la FILA 2
# ==========================================
nombre_instructores = "Prueba_Programacion_Instructores.xlsx"

df_instructores = pd.DataFrame([
    {
        "INSTRUCTOR": "LAURA ANDREA MARTINEZ",
        "ASIGNATURA": "CALIDAD Y PRUEBAS DE SOFTWARE",
        "FICHA": "3227025",
    },
    {
        "INSTRUCTOR": "DIEGO FERNANDO RAMIREZ",
        "ASIGNATURA": "ARQUITECTURA DE BASES DE DATOS",
        "FICHA": "3227025",
    },
])

df_instructores.to_excel(nombre_instructores, sheet_name="Instructores", index=False)

print("Archivos generados con éxito:")
print(" -", nombre_aprendices)
print(" -", nombre_instructores)