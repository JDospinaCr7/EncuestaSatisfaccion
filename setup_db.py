import sqlite3
import os

def buscar_aprendiz_db(cedula):
    # Imprimimos la ruta del archivo para estar seguros de qué estamos abriendo
    db_path = 'datos.db'
    print(f"Buscando en: {os.path.abspath(db_path)}")
    
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Verificamos qué tablas existen
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        print("Tablas encontradas en la BD:", cursor.fetchall())
        
        cursor.execute("SELECT * FROM aprendices WHERE NUMERO_DOCUMENTO = ?", (str(cedula),))
        row = cursor.fetchone()
        
        if not row:
            return None
            
        cols = [column[0] for column in cursor.description]
        data_est = dict(zip(cols, row))
        
        ficha = str(data_est.get('FICHA', ''))
        
        cursor.execute("SELECT DISTINCT INSTRUCTOR, 'Sin competencia' FROM instructores WHERE FICHA = ?", (ficha,))
        
        instructores = []
        for r in cursor.fetchall():
            if r[0] is not None:
                instructores.append({"nombre": r[0], "asignatura": r[1]})
        
        return {"estudiante": data_est, "instructores": instructores}

    except Exception as e:
        print(f"ERROR: {e}")
        return None
    finally:
        if conn:
            conn.close()