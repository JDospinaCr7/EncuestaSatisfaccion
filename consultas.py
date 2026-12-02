import pymysql


def obtener_conexion():
    return pymysql.connect(
        host='localhost',
        port=3307,
        user='root',
        password='',
        database='encuesta_sena',
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )


def buscar_aprendiz_db(cedula):
    conn = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()

        cedula_limpia = str(cedula).strip()

        # Búsqueda del aprendiz por cédula
        query = """
            SELECT *, nombre AS NOMBRE_COMPLETO 
            FROM aprendices 
            WHERE TRIM(cedula) = TRIM(%s)
        """
        cursor.execute(query, (cedula_limpia,))
        row = cursor.fetchone()

        if not row:
            if conn and open_conn_check(conn):
                conn.close()
            return None

        data_est = row

        ficha = str(data_est.get('ficha', '')).strip()
        if ficha.endswith('.0'):
            ficha = ficha[:-2]

        # Búsqueda robusta de instructores ignorando diferencias de .0 y espacios en MySQL
        cursor.execute("""
            SELECT DISTINCT nombre, asignatura 
            FROM instructores 
            WHERE REPLACE(TRIM(ficha), '.0', '') = REPLACE(TRIM(%s), '.0', '')
        """, (ficha,))

        instructores = [
            {
                "nombre": r.get('nombre'),
                "asignatura": r.get('asignatura') or "Sin competencia"
            }
            for r in cursor.fetchall() if r.get('nombre')
        ]

        if conn and open_conn_check(conn):
            conn.close()

        return {"estudiante": data_est, "instructores": instructores}

    except Exception as e:
        print(f"Error al consultar la base de datos: {e}")
        if conn:
            try:
                conn.close()
            except Exception:
                pass
        return None


def open_conn_check(connection):
    try:
        return connection.open
    except AttributeError:
        return True