import sqlite3
import pandas as pd
import os

def actualizar_base_datos():
    archivo_inst = 'Programación Grupos Trim II-Junio 08 2026 Instructores.xlsx'
    archivo_apr = 'Base aprendices DF14.xlsx'
    
    conn = sqlite3.connect('datos.db')
    
    # 1. Procesar Aprendices
    if os.path.exists(archivo_apr):
        print("Procesando aprendices...")
        df_apr = pd.read_excel(archivo_apr, header=4)
        df_apr.columns = [str(c).replace(' ', '_').upper() for c in df_apr.columns]
        if 'NUMERO_DOCUMENTO' in df_apr.columns:
            df_apr.to_sql('aprendices', conn, if_exists='replace', index=False)
            print(">>> ÉXITO: Tabla 'aprendices' actualizada.")
    
    # 2. Procesar Instructores (AQUÍ ESTÁ LA SOLUCIÓN)
    if os.path.exists(archivo_inst):
        print("Procesando instructores...")
        df_inst = pd.read_excel(archivo_inst)
        df_inst.columns = [str(c).replace(' ', '_').upper() for c in df_inst.columns]
        
        # Si la columna COMPETENCIA no existe en el Excel, la creamos vacía para que el código no falle
        if 'COMPETENCIA' not in df_inst.columns:
            df_inst['COMPETENCIA'] = 'Sin competencia'
            
        df_inst.to_sql('instructores', conn, if_exists='replace', index=False)
        print(">>> ÉXITO: Tabla 'instructores' actualizada.")
    
    conn.close()
    print("--- PROCESO FINALIZADO ---")

if __name__ == "__main__":
    actualizar_base_datos()