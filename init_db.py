def init_db():
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        # Estructura corregida: Ahora incluye todos los campos enviados por el formulario
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS resultados (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cedula_aprendiz TEXT,
                nombre_aprendiz TEXT,
                instructor TEXT,
                rango_edad TEXT,
                grupo_poblacional TEXT,
                estrato TEXT,
                sede TEXT,
                jornada TEXT,
                nivel_formacion TEXT,
                i1 INTEGER, i2 INTEGER, i3 INTEGER, i4 INTEGER, i5 INTEGER,
                i6 INTEGER, i7 INTEGER, i8 INTEGER, i9 INTEGER, i10 INTEGER, i11 INTEGER,
                evaluacion_oportuna TEXT,
                consulta_sofia TEXT,
                aspectos_positivos TEXT,
                reporta_situacion TEXT,
                tipo_situacion TEXT,
                detalle_situacion TEXT,
                fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
        print("BASE DE DATOS Y TABLA 'resultados' CREADAS CORRECTAMENTE CON TODOS LOS CAMPOS.")
    except Exception as e:
        print("ERROR CRÍTICO AL CREAR LA TABLA:", e)