import mysql.connector

def obtener_conexion():
    try:
        conexion = mysql.connector.connect(
            host="localhost",
            port=3307,
            user="root",          # Tu usuario de MySQL
            password="",          # Tu contraseña de MySQL (si tienes, colócala aquí)
            database="encuesta_sena" # El nombre de tu base de datos en MySQL
        )
        return conexion
    except mysql.connector.Error as error:
        print("Error al conectar a la base de datos: {}".format(error))
        return None