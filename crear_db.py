import sqlite3

conn = sqlite3.connect('datos.db')
cursor = conn.cursor()
cursor.execute('''
    CREATE TABLE IF NOT EXISTS encuestas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cedula TEXT,
        instructor_id TEXT,
        pregunta1 INTEGER,
        observaciones TEXT
    )
''')
conn.commit()
conn.close()
print("Tabla 'encuestas' creada con éxito.")