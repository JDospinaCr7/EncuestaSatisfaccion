from datetime import datetime, timedelta
import io
import os
import tempfile
import pymysql
from consultas import buscar_aprendiz_db
from flask import (
    Flask,
    flash,
    jsonify,
    make_response,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter

app = Flask(__name__)

app.secret_key = 'una_clave_muy_segura_y_permanente'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=60)

# Configuración de la conexión a MySQL en el puerto 3307 de XAMPP
DB_HOST = 'localhost'
DB_PORT = 3307
DB_USER = 'root'
DB_PASSWORD = ''
DB_NAME = 'encuesta_sena'


def obtener_conexion():
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )


def _asegurar_columna_estado(cursor, tabla):
    try:
        cursor.execute(f"SHOW COLUMNS FROM `{tabla}` LIKE 'estado'")
        if not cursor.fetchone():
            cursor.execute(
                f"ALTER TABLE `{tabla}` ADD COLUMN `estado` VARCHAR(20) NOT NULL DEFAULT 'Activo'"
            )
    except Exception as e:
        print(f"Aviso verificando columna estado en {tabla}: {e}")


def init_db():
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS administradores (
                id INT AUTO_INCREMENT PRIMARY KEY,
                usuario VARCHAR(50) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                nombre VARCHAR(120) NOT NULL,
                rol VARCHAR(60) NOT NULL DEFAULT 'Administrador',
                activo TINYINT(1) NOT NULL DEFAULT 1,
                fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        cursor.execute("""
            INSERT IGNORE INTO administradores (usuario, password, nombre, rol, activo)
            VALUES ('admin', 'Admin123', 'Administrador Principal', 'Administrador', 1)
        """)
        _asegurar_columna_estado(cursor, 'aprendices')
        _asegurar_columna_estado(cursor, 'instructores')
        conn.close()
    except Exception as e:
        print(f"Error al conectar con MySQL: {e}")


def asegurar_columnas(columnas_extras=None):
    pass


def _normalizar_ficha_str(ficha):
    limpio = str(ficha or '').replace('.0', '').strip()
    return limpio


def _normalizar_estado_db(valor_estado):
    limpio = str(valor_estado or '').strip().lower()
    if limpio in ('inactivo', '0', 'false', 'no'):
        return 'Inactivo'
    return 'Activo'


def _es_admin_autorizado():
    return bool(session.get('es_admin'))


def _validar_admin_bd(usuario=None, password=None, clave=None):
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        if usuario is not None and password is not None:
            identificador = str(usuario).strip().lower()
            clave_limpia = str(password).strip()
            cursor.execute(
                """
                SELECT id, usuario, nombre, rol
                FROM administradores
                WHERE (LOWER(usuario) = %s OR LOWER(nombre) = %s)
                  AND password = %s
                  AND activo = 1
                LIMIT 1
                """,
                (identificador, identificador, clave_limpia),
            )
            admin_row = cursor.fetchone()
            conn.close()
            return admin_row

        if clave is not None:
            cursor.execute(
                """
                SELECT id, usuario, nombre, rol
                FROM administradores
                WHERE password = %s AND activo = 1
                ORDER BY id ASC
                LIMIT 1
                """,
                (str(clave).strip(),),
            )
            admin_row = cursor.fetchone()
            conn.close()
            return admin_row
        conn.close()
    except Exception as e:
        print(f"Error consultando administradores: {e}")
    return None


def _consolidar_registros_encuesta(registros):
    """
    Une los datos de caracterización/calidad con las evaluaciones de instructores
    para cada aprendiz, evitando filas separadas duplicadas en el panel y en el Excel.
    """
    if not registros:
        return []

    campos_calidad = [
        'rango_edad', 'grupo_poblacional', 'estrato', 'sede', 'otra_sede',
        'jornada', 'nivel_formacion',
        'p_0_0', 'p_0_1', 'p_0_2',
        'p_1_0', 'p_1_1', 'p_1_2',
        'p_2_0', 'p_2_1', 'p_2_2',
        'p_3_0', 'p_3_1',
        'p_4_0', 'p_4_1', 'p_4_2', 'p_4_3', 'p_4_4', 'p_4_5',
        'p_5_0', 'p_5_1', 'p_5_2',
        'p17_satisfaccion', 'p18_justificacion', 'p19_proceso',
        'evaluacion_oportuna', 'consulta_sofia', 'aspectos_positivos',
        'reporta_situacion', 'tipo_situacion', 'reporta_situacion_texto'
    ]

    calidad_por_cedula = {}
    info_aprendiz_por_cedula = {}

    for r in registros:
        ced = str(r.get('cedula_aprendiz') or '').strip()
        if not ced:
            continue

        if ced not in info_aprendiz_por_cedula:
            info_aprendiz_por_cedula[ced] = {'nombre': '', 'ficha': ''}

        nom = str(r.get('nombre_aprendiz') or '').strip()
        ficha = str(r.get('ficha_aprendiz') or '').strip()
        if nom and nom != 'N/A' and not info_aprendiz_por_cedula[ced]['nombre']:
            info_aprendiz_por_cedula[ced]['nombre'] = nom
        if ficha and ficha != 'Sin Ficha' and not info_aprendiz_por_cedula[ced]['ficha']:
            info_aprendiz_por_cedula[ced]['ficha'] = ficha

        if ced not in calidad_por_cedula:
            calidad_por_cedula[ced] = {}
        for col in campos_calidad:
            val = r.get(col)
            if val not in (None, '') and not calidad_por_cedula[ced].get(col):
                calidad_por_cedula[ced][col] = val

    consolidados = []
    cedulas_con_evaluacion = set()

    for r in registros:
        ced = str(r.get('cedula_aprendiz') or '').strip()
        inst_id = str(r.get('instructor_id') or '').strip()
        inst_nom = str(r.get('instructor_evaluado') or '').strip()

        if inst_id or inst_nom:
            if ced:
                cedulas_con_evaluacion.add(ced)
            fila = dict(r)
            if ced in info_aprendiz_por_cedula:
                if not fila.get('nombre_aprendiz') or fila.get('nombre_aprendiz') == 'N/A':
                    fila['nombre_aprendiz'] = info_aprendiz_por_cedula[ced]['nombre'] or fila.get('nombre_aprendiz')
                if not fila.get('ficha_aprendiz') or fila.get('ficha_aprendiz') == 'Sin Ficha':
                    fila['ficha_aprendiz'] = info_aprendiz_por_cedula[ced]['ficha'] or fila.get('ficha_aprendiz')
            if ced in calidad_por_cedula:
                for col, val in calidad_por_cedula[ced].items():
                    if fila.get(col) in (None, ''):
                        fila[col] = val
            consolidados.append(fila)

    vistas_sin_inst = set()
    for r in registros:
        ced = str(r.get('cedula_aprendiz') or '').strip()
        inst_id = str(r.get('instructor_id') or '').strip()
        inst_nom = str(r.get('instructor_evaluado') or '').strip()
        if not inst_id and not inst_nom and ced and ced not in cedulas_con_evaluacion and ced not in vistas_sin_inst:
            vistas_sin_inst.add(ced)
            fila = dict(r)
            if ced in info_aprendiz_por_cedula:
                if not fila.get('nombre_aprendiz') or fila.get('nombre_aprendiz') == 'N/A':
                    fila['nombre_aprendiz'] = info_aprendiz_por_cedula[ced]['nombre'] or fila.get('nombre_aprendiz')
                if not fila.get('ficha_aprendiz') or fila.get('ficha_aprendiz') == 'Sin Ficha':
                    fila['ficha_aprendiz'] = info_aprendiz_por_cedula[ced]['ficha'] or fila.get('ficha_aprendiz')
            if not fila.get('instructor_evaluado'):
                fila['instructor_evaluado'] = 'Encuesta General / Calidad'
            consolidados.append(fila)

    return consolidados


# --- RUTAS PRINCIPALES DE ACCESO Y VISTAS HTML ---
@app.route('/')
def index():
    return render_template('login.html')


@app.route('/login.html')
def login_html_route():
    return render_template('login.html')


@app.route('/index.html')
def index_html_route():
    return render_template('index.html')


@app.route('/home')
def home():
    return render_template('index.html')


@app.route('/evaluar', methods=['GET'])
def evaluar_instructor():
    instructor_id = request.args.get('instructor_id')
    cedula = session.get('cedula_busqueda')

    if not instructor_id:
        return redirect(url_for('index'))

    return render_template('evaluar.html', instructor_id=instructor_id)


@app.route('/login')
def login_page():
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


@app.route('/contingencia')
def contingencia():
    if not _es_admin_autorizado():
        return redirect(url_for('index'))
    return render_template('admin.html')


@app.route('/validar_admin', methods=['POST'])
def validar_admin():
    data = request.get_json() or {}
    clave = str(data.get('clave', '')).strip()
    if not clave:
        return jsonify({'autorizado': False})

    admin_db = _validar_admin_bd(clave=clave)
    if admin_db:
        session.permanent = True
        session['es_admin'] = True
        session['admin_usuario'] = admin_db['usuario']
        session['admin_nombre'] = admin_db['nombre']
        return jsonify({'autorizado': True, 'usuario': admin_db['usuario'], 'nombre': admin_db['nombre']})

    if clave == 'Admin123':
        session.permanent = True
        session['es_admin'] = True
        session['admin_usuario'] = 'admin'
        session['admin_nombre'] = 'Administrador Principal'
        return jsonify({'autorizado': True, 'usuario': 'admin', 'nombre': 'Administrador Principal'})

    return jsonify({'autorizado': False})


@app.route('/verificar_login', methods=['POST'])
def verificar_login():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'No se recibieron datos.'}), 400

    usuario = str(data.get('usuario', '')).strip()
    password = str(data.get('password', '')).strip()

    if not usuario or not password:
        return jsonify({'success': False, 'message': 'Por favor, complete todos los campos.'}), 400

    if len(usuario) > 120 or len(password) > 255:
        return jsonify({'success': False, 'message': 'El usuario y la contraseña exceden el límite permitido.'}), 400

    admin_db = _validar_admin_bd(usuario=usuario, password=password)
    if admin_db:
        session.permanent = True
        session['es_admin'] = True
        session['admin_usuario'] = admin_db['usuario']
        session['admin_nombre'] = admin_db['nombre']
        return jsonify({'success': True, 'tipo': 'admin', 'redirect': url_for('contingencia')})

    if usuario.lower() == 'admin' and password == 'Admin123':
        session.permanent = True
        session['es_admin'] = True
        session['admin_usuario'] = 'admin'
        session['admin_nombre'] = 'Administrador Principal'
        return jsonify({'success': True, 'tipo': 'admin', 'redirect': url_for('contingencia')})

    if usuario == password:
        datos_aprendiz = buscar_aprendiz_db(usuario)
        if datos_aprendiz:
            session.permanent = True
            session['es_admin'] = False
            session['cedula_busqueda'] = usuario
            return jsonify({'success': True, 'tipo': 'aprendiz', 'redirect': url_for('home')})
        else:
            return jsonify({'success': False, 'message': 'Cédula no se encuentra en la base de datos.'}), 401

    return jsonify({'success': False, 'message': 'Usuario o contraseña incorrectos.'}), 401


# --- RUTAS DE ESTADO DE INSTRUCTORES POR FICHA (CONECTADAS A MYSQL) ---
@app.route('/api/instructores/<instructor_id>/estado', methods=['POST', 'PUT'])
def api_actualizar_estado_instructor(instructor_id):
    if not _es_admin_autorizado():
        return jsonify({'success': False, 'status': 'error', 'message': 'No autorizado'}), 403

    data = request.get_json(silent=True) or {}
    id_limpio = str(data.get('id') or instructor_id or '').strip()
    nombre_limpio = str(data.get('nombre') or '').strip()
    fichas_raw = data.get('fichas_inactivas')
    tiene_fichas_explicitas = isinstance(fichas_raw, list)
    fichas_limpias = []
    if tiene_fichas_explicitas:
        for f in fichas_raw:
            f_norm = _normalizar_ficha_str(f)
            if f_norm and f_norm not in fichas_limpias:
                fichas_limpias.append(f_norm)

    estado_raw = str(data.get('estado') or '').strip().lower()
    if estado_raw in ('activo', 'inactivo'):
        estado_texto = _normalizar_estado_db(estado_raw)
        inactivo_final = (estado_texto == 'Inactivo')
    elif tiene_fichas_explicitas:
        inactivo_final = len(fichas_limpias) > 0
        estado_texto = 'Inactivo' if inactivo_final else 'Activo'
    else:
        inactivo_final = bool(data.get('inactivo', False)) or (data.get('activo') is False)
        estado_texto = 'Inactivo' if inactivo_final else 'Activo'

    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        _asegurar_columna_estado(cursor, 'instructores')
        if id_limpio.isdigit():
            cursor.execute(
                'UPDATE instructores SET estado = %s WHERE id = %s',
                (estado_texto, int(id_limpio)),
            )
        elif nombre_limpio:
            cursor.execute(
                'UPDATE instructores SET estado = %s WHERE LOWER(TRIM(nombre)) = LOWER(TRIM(%s))',
                (estado_texto, nombre_limpio),
            )
        conn.close()
    except Exception as e:
        print(f"Aviso actualizando estado en MySQL: {e}")

    estado_mapa = dict(session.get('instructores_estado_fichas') or {})
    llave_principal = id_limpio or nombre_limpio

    if llave_principal:
        if inactivo_final:
            estado_mapa[llave_principal] = {
                'id': id_limpio,
                'nombre': nombre_limpio,
                'estado': 'Inactivo',
                'inactivo': True,
                'activo': False,
                'fichas_inactivas': fichas_limpias
            }
        else:
            estado_mapa[llave_principal] = {
                'id': id_limpio,
                'nombre': nombre_limpio,
                'estado': 'Activo',
                'inactivo': False,
                'activo': True,
                'fichas_inactivas': []
            }

    session.permanent = True
    session['instructores_estado_fichas'] = estado_mapa

    return jsonify({
        'success': True,
        'status': 'success',
        'id': id_limpio,
        'nombre': nombre_limpio,
        'estado': estado_texto,
        'inactivo': inactivo_final,
        'activo': not inactivo_final,
        'fichas_inactivas': fichas_limpias
    }), 200


@app.route('/api/instructores/estados', methods=['GET'])
def api_obtener_estados_instructores():
    estados_bd = {}
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        _asegurar_columna_estado(cursor, 'instructores')
        cursor.execute('SELECT id, nombre, ficha, estado FROM instructores ORDER BY id ASC')
        filas = cursor.fetchall()
        conn.close()

        for fila in filas:
            inst_id = str(fila.get('id') or '').strip()
            nombre = str(fila.get('nombre') or '').strip()
            ficha = _normalizar_ficha_str(fila.get('ficha'))
            estado_limpio = _normalizar_estado_db(fila.get('estado'))
            es_inactivo = (estado_limpio == 'Inactivo')

            llave = inst_id or nombre
            if llave:
                estados_bd[llave] = {
                    'id': inst_id,
                    'nombre': nombre,
                    'ficha': ficha,
                    'estado': estado_limpio,
                    'inactivo': es_inactivo,
                    'activo': not es_inactivo,
                    'fichas_inactivas': [ficha] if (es_inactivo and ficha) else []
                }
    except Exception as e:
        print(f"Error leyendo estados de instructores desde MySQL: {e}")

    estado_sesion = session.get('instructores_estado_fichas') or {}
    for llave, info_ses in estado_sesion.items():
        if llave not in estados_bd and isinstance(info_ses, dict):
            estados_bd[llave] = info_ses

    return jsonify({
        'success': True,
        'estados': estados_bd
    }), 200


# --- RUTAS DE GESTIÓN DE USUARIOS ADMINISTRADORES ---
@app.route('/api/listar_administradores')
def listar_administradores():
    if not _es_admin_autorizado():
        return jsonify({'error': 'No autorizado'}), 403
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute('SELECT id, usuario, nombre, rol, activo FROM administradores ORDER BY id ASC')
    admins = cursor.fetchall()
    conn.close()
    return jsonify(admins)


@app.route('/api/crear_administrador', methods=['POST'])
def crear_administrador():
    if not _es_admin_autorizado():
        return jsonify({'success': False, 'message': 'No autorizado'}), 403

    data = request.get_json() or {}
    usuario = str(data.get('usuario', '')).strip()
    password = str(data.get('password', '')).strip()
    nombre = str(data.get('nombre', '')).strip()
    rol = str(data.get('rol', 'Administrador')).strip() or 'Administrador'

    if not usuario or not password or not nombre:
        return jsonify({'success': False, 'message': 'Complete todos los campos obligatorios.'}), 400

    if len(usuario) > 50 or len(password) > 50:
        return jsonify({'success': False, 'message': 'El usuario y la contraseña no deben superar los 50 caracteres.'}), 400

    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM administradores WHERE LOWER(usuario) = LOWER(%s)', (usuario,))
        if cursor.fetchone():
            conn.close()
            return jsonify({'success': False, 'message': 'Ese nombre de usuario ya está registrado.'}), 400

        cursor.execute(
            """
            INSERT INTO administradores (usuario, password, nombre, rol, activo)
            VALUES (%s, %s, %s, %s, 1)
            """,
            (usuario, password, nombre, rol),
        )
        nuevo_id = cursor.lastrowid
        conn.close()
        return jsonify({
            'success': True,
            'message': f'Usuario administrador "{usuario}" ({nombre}) registrado correctamente en el sistema.',
            'admin': {
                'id': nuevo_id,
                'usuario': usuario,
                'nombre': nombre,
                'rol': rol,
                'activo': 1
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/toggle_administrador', methods=['POST'])
def toggle_administrador():
    if not _es_admin_autorizado():
        return jsonify({'success': False, 'message': 'No autorizado'}), 403

    data = request.get_json() or {}
    admin_id = data.get('id')
    if not admin_id:
        return jsonify({'success': False, 'message': 'ID no proporcionado.'}), 400

    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute('SELECT activo FROM administradores WHERE id = %s', (admin_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return jsonify({'success': False, 'message': 'Administrador no encontrado.'}), 404

        nuevo_estado = 0 if row['activo'] else 1
        cursor.execute('UPDATE administradores SET activo = %s WHERE id = %s', (nuevo_estado, admin_id))
        conn.close()
        return jsonify({'success': True, 'activo': nuevo_estado})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/eliminar_administrador', methods=['POST'])
def eliminar_administrador():
    if not _es_admin_autorizado():
        return jsonify({'success': False, 'message': 'No autorizado'}), 403

    data = request.get_json() or {}
    admin_id = data.get('id')
    if not admin_id:
        return jsonify({'success': False, 'message': 'ID no proporcionado.'}), 400

    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) AS total FROM administradores')
        if cursor.fetchone()['total'] <= 1:
            conn.close()
            return jsonify({'success': False, 'message': 'Debe existir al menos un administrador activo.'}), 400

        cursor.execute('DELETE FROM administradores WHERE id = %s', (admin_id,))
        conn.close()
        return jsonify({'success': True, 'message': 'Usuario administrador eliminado.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/buscar_aprendiz')
def buscar_aprendiz():
    cedula = request.args.get('cedula')
    datos = buscar_aprendiz_db(cedula)
    return jsonify({'encontrado': datos is not None, 'datos': datos})


@app.route('/obtener_datos_previos')
def obtener_datos_previos():
    cedula = request.args.get('cedula')
    if not cedula:
        return jsonify({'encontrado': False, 'message': 'Cédula no proporcionada'}), 400

    conn = obtener_conexion()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM resultados WHERE cedula_aprendiz = %s ORDER BY id DESC LIMIT 1', (cedula,))
    row = cursor.fetchone()
    conn.close()

    if row:
        return jsonify({'encontrado': True, 'datos': row})
    return jsonify({'encontrado': False})


@app.route('/buscar_aprendiz_admin')
def buscar_aprendiz_admin():
    if not _es_admin_autorizado():
        return jsonify({'encontrado': False}), 403
    cedula = request.args.get('cedula')
    datos = buscar_aprendiz_db(cedula)
    if not datos:
        return jsonify({'encontrado': False})

    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT instructor_id, instructor_evaluado FROM resultados WHERE cedula_aprendiz = %s',
        (cedula,),
    )
    registros_evaluados = cursor.fetchall()
    conn.close()

    evaluados_ids = set()
    evaluados_nombres = set()
    for row in registros_evaluados:
        if row['instructor_id']:
            evaluados_ids.add(str(row['instructor_id']).strip().lower())
        if row['instructor_evaluado']:
            evaluados_nombres.add(str(row['instructor_evaluado']).strip().lower())

    if 'instructores' in datos:
        for inst in datos['instructores']:
            inst_id = str(inst.get('ID') or inst.get('id') or '').strip().lower()
            inst_nombre = str(inst.get('NOMBRE') or inst.get('nombre') or '').strip().lower()

            inst['completado'] = (inst_id in evaluados_ids) or (inst_nombre in evaluados_nombres)

    return jsonify({'encontrado': True, 'datos': datos})


# --- RUTAS DE EDICIÓN Y GESTIÓN DE APRENDICES E INSTRUCTORES ---
@app.route('/obtener_aprendiz_editar', methods=['GET'])
def obtener_aprendiz_editar():
    if not _es_admin_autorizado():
        return jsonify({'success': False, 'message': 'No autorizado'}), 403

    cedula = request.args.get('cedula')
    conn = obtener_conexion()
    cursor = conn.cursor()
    _asegurar_columna_estado(cursor, 'aprendices')
    cursor.execute('SELECT * FROM aprendices WHERE cedula = %s', (cedula,))
    aprendiz = cursor.fetchone()
    conn.close()

    if aprendiz:
        aprendiz['estado'] = _normalizar_estado_db(aprendiz.get('estado'))
        return jsonify({'success': True, 'aprendiz': aprendiz})
    return jsonify({'success': False, 'message': 'Aprendiz no encontrado'})


@app.route('/actualizar_aprendiz', methods=['POST'])
def actualizar_aprendiz():
    if not _es_admin_autorizado():
        return jsonify({'success': False, 'message': 'No autorizado'}), 403

    data = request.get_json() or {}
    cedula_original = data.get('cedula_original')
    nueva_cedula = data.get('cedula')
    nombre = data.get('nombre')
    ficha = data.get('ficha')
    programa = data.get('programa')
    estado = data.get('estado')

    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        _asegurar_columna_estado(cursor, 'aprendices')
        if estado in ('Activo', 'Inactivo'):
            cursor.execute("""
                UPDATE aprendices 
                SET cedula = %s, nombre = %s, ficha = %s, programa = %s, estado = %s 
                WHERE cedula = %s
            """, (nueva_cedula, nombre, ficha, programa, estado, cedula_original))
        else:
            cursor.execute("""
                UPDATE aprendices 
                SET cedula = %s, nombre = %s, ficha = %s, programa = %s 
                WHERE cedula = %s
            """, (nueva_cedula, nombre, ficha, programa, cedula_original))
        conn.close()

        return jsonify({'success': True, 'message': 'Aprendiz actualizado correctamente.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/listar_aprendices')
def listar_aprendices():
    if not _es_admin_autorizado():
        return jsonify({'error': 'No autorizado'}), 403
    conn = obtener_conexion()
    cursor = conn.cursor()
    _asegurar_columna_estado(cursor, 'aprendices')
    try:
        cursor.execute('SELECT cedula, nombre, ficha, programa, estado FROM aprendices ORDER BY nombre ASC')
    except Exception:
        cursor.execute('SELECT cedula, nombre, ficha, programa FROM aprendices ORDER BY nombre ASC')
    aprendices = cursor.fetchall()
    conn.close()
    for ap in aprendices:
        ap['estado'] = _normalizar_estado_db(ap.get('estado'))
    return jsonify(aprendices)


@app.route('/api/listar_instructores')
def listar_instructores():
    if not _es_admin_autorizado():
        return jsonify({'error': 'No autorizado'}), 403
    conn = obtener_conexion()
    cursor = conn.cursor()
    _asegurar_columna_estado(cursor, 'instructores')
    try:
        cursor.execute('SELECT id, nombre, asignatura, ficha, estado FROM instructores ORDER BY id ASC')
    except Exception:
        cursor.execute('SELECT id, nombre, asignatura, ficha FROM instructores ORDER BY id ASC')
    instructores = cursor.fetchall()
    conn.close()
    for inst in instructores:
        inst['estado'] = _normalizar_estado_db(inst.get('estado'))
    return jsonify(instructores)


@app.route('/obtener_instructor_detalles', methods=['GET'])
def obtener_instructor_detalles():
    if not _es_admin_autorizado():
        return jsonify({'success': False, 'message': 'No autorizado'}), 403

    id_inst = str(request.args.get('id') or '').strip()
    conn = obtener_conexion()
    cursor = conn.cursor()
    _asegurar_columna_estado(cursor, 'instructores')

    if id_inst.isdigit():
        cursor.execute('SELECT * FROM instructores WHERE id = %s', (int(id_inst),))
        instructor = cursor.fetchone()
        if not instructor:
            cursor.execute('SELECT * FROM instructores WHERE LOWER(TRIM(nombre)) = LOWER(TRIM(%s))', (id_inst,))
            instructor = cursor.fetchone()
    else:
        cursor.execute('SELECT * FROM instructores WHERE LOWER(TRIM(nombre)) = LOWER(TRIM(%s))', (id_inst,))
        instructor = cursor.fetchone()

    if not instructor:
        conn.close()
        return jsonify({'success': False, 'message': 'Instructor no encontrado'})

    instructor['estado'] = _normalizar_estado_db(instructor.get('estado'))
    nombre_inst = instructor.get('nombre')
    cursor.execute('SELECT * FROM instructores WHERE LOWER(TRIM(nombre)) = LOWER(TRIM(%s))', (nombre_inst,))
    salones = cursor.fetchall()
    for s in salones:
        s['estado'] = _normalizar_estado_db(s.get('estado'))
    conn.close()

    return jsonify({'success': True, 'instructor': instructor, 'salones': salones})


@app.route('/actualizar_instructor', methods=['POST'])
def actualizar_instructor():
    if not _es_admin_autorizado():
        return jsonify({'success': False, 'message': 'No autorizado'}), 403

    data = request.get_json() or {}
    id_inst = str(data.get('id') or '').strip()
    nombre = str(data.get('nombre') or '').strip()
    asignatura = str(data.get('asignatura') or '').strip()
    ficha = _normalizar_ficha_str(data.get('ficha'))
    estado_raw = data.get('estado')
    estado = _normalizar_estado_db(estado_raw) if estado_raw is not None else None

    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        _asegurar_columna_estado(cursor, 'instructores')

        if id_inst.isdigit():
            if estado in ('Activo', 'Inactivo'):
                cursor.execute("""
                    UPDATE instructores 
                    SET nombre = %s, asignatura = %s, ficha = %s, estado = %s 
                    WHERE id = %s
                """, (nombre, asignatura, ficha, estado, int(id_inst)))
            else:
                cursor.execute("""
                    UPDATE instructores 
                    SET nombre = %s, asignatura = %s, ficha = %s 
                    WHERE id = %s
                """, (nombre, asignatura, ficha, int(id_inst)))
        elif nombre:
            if estado in ('Activo', 'Inactivo'):
                cursor.execute("""
                    UPDATE instructores 
                    SET asignatura = %s, ficha = %s, estado = %s 
                    WHERE LOWER(TRIM(nombre)) = LOWER(TRIM(%s))
                """, (asignatura, ficha, estado, nombre))
            else:
                cursor.execute("""
                    UPDATE instructores 
                    SET asignatura = %s, ficha = %s 
                    WHERE LOWER(TRIM(nombre)) = LOWER(TRIM(%s))
                """, (asignatura, ficha, nombre))

        conn.close()

        return jsonify({'success': True, 'message': 'Instructor actualizado correctamente.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/obtener_evaluaciones_aprendiz')
def obtener_evaluaciones():
    cedula = request.args.get('cedula')
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT DISTINCT instructor_id FROM resultados WHERE cedula_aprendiz = %s'
        ' AND instructor_id IS NOT NULL AND instructor_id != ""',
        (cedula,),
    )
    evaluados = [str(row['instructor_id']).strip() for row in cursor.fetchall()]
    conn.close()
    return jsonify(evaluados)


@app.route('/habilitar_reintento', methods=['POST'])
def habilitar_reintento():
    if not _es_admin_autorizado():
        return jsonify({'status': 'error', 'message': 'No autorizado'}), 403
    data = request.get_json() or {}
    cedula = data.get('cedula')
    instructor_id = str(data.get('instructor_id', '')).strip()
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute(
        'DELETE FROM resultados WHERE cedula_aprendiz = %s AND instructor_id = %s',
        (cedula, instructor_id),
    )
    conn.close()
    return jsonify({'status': 'success'})


@app.route('/reiniciar_sistema_total', methods=['POST'])
def reiniciar_sistema_total():
    if not _es_admin_autorizado():
        return jsonify({'success': False, 'message': 'No autorizado'}), 403

    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM resultados")
        conn.close()

        return jsonify({'success': True, 'message': 'Sistema reiniciado correctamente'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


# --- DESCARGA DE ARCHIVOS BASE DE EXCEL LISTOS PARA EDITAR Y SUBIR (SOLO ADMIN) ---
@app.route('/descargar_plantilla/<tipo>')
def descargar_plantilla(tipo):
    if not _es_admin_autorizado():
        return 'No autorizado', 403

    tipo_limpio = str(tipo or '').strip().lower()
    wb = Workbook()
    ws = wb.active

    if tipo_limpio == 'aprendices':
        ws.title = 'Aprendices'
        ws['A1'] = 'SERVICIO NACIONAL DE APRENDIZAJE - SENA'
        ws['A2'] = 'BASE DE APRENDICES - CARGA MASIVA'
        ws.append([])  # Fila 3
        ws.append([])  # Fila 4
        encabezados = [
            'NUMERO_DOCUMENTO',
            'NOMBRE',
            'PRIMER_APELLIDO',
            'SEGUNDO_APELLIDO',
            'FICHA',
            'PROGRAMA'
        ]
        ws.append(encabezados)  # Fila 5
        ws.append([
            '1012345678',
            'JUAN DAVID',
            'OSPINA',
            'VILLALOBOS',
            '3227025',
            'ANALISIS Y DESARROLLO DE SOFTWARE'
        ])  # Fila 6 (ejemplo)
        nombre_archivo = 'Base_aprendices.xlsx'

    elif tipo_limpio == 'instructores':
        ws.title = 'Instructores'
        encabezados = ['INSTRUCTOR', 'ASIGNATURA', 'FICHA']
        ws.append(encabezados)  # Fila 1
        ws.append([
            'CARLOS ANDRES MENDEZ',
            'DESARROLLO WEB BACKEND',
            '3227025'
        ])  # Fila 2 (ejemplo)
        nombre_archivo = 'Programacion_Instructores.xlsx'

    else:
        return 'Tipo de plantilla no válido', 404

    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value:
                val_str = str(cell.value)
                if len(val_str) > max_len:
                    max_len = len(val_str)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 16)

    salida = io.BytesIO()
    wb.save(salida)
    salida.seek(0)

    response = make_response(send_file(
        salida,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=nombre_archivo
    ))
    response.headers['Content-Disposition'] = (
        f'attachment; filename="{nombre_archivo}"; filename*=UTF-8\'\'{nombre_archivo}'
    )
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response


@app.route('/borrar_base_datos', methods=['POST'])
def borrar_base_datos():
    if not _es_admin_autorizado():
        return jsonify({'success': False, 'message': 'No autorizado'}), 403

    data = request.get_json() or {}
    tipo = str(data.get('tipo') or '').strip().lower()

    if tipo not in ('aprendices', 'instructores'):
        return jsonify({'success': False, 'message': 'Tipo de base de datos no válido.'}), 400

    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        conn.autocommit(False)
        cursor = conn.cursor()

        if tipo == 'aprendices':
            cursor.execute("SELECT COUNT(*) AS total FROM aprendices")
            total_borrados = cursor.fetchone()['total']
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            cursor.execute("DELETE FROM aprendices")
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            conn.commit()
            mensaje = f"Se eliminaron {total_borrados} registro(s) de aprendices de MySQL."
        else:
            cursor.execute("SELECT COUNT(*) AS total FROM instructores")
            total_borrados = cursor.fetchone()['total']
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            cursor.execute("DELETE FROM instructores")
            cursor.execute("ALTER TABLE instructores AUTO_INCREMENT = 1")
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            conn.commit()
            mensaje = f"Se eliminaron {total_borrados} registro(s) de instructores de MySQL."

        return jsonify({
            'success': True,
            'message': mensaje,
            'total_borrados': total_borrados
        })

    except Exception as e:
        if conn is not None:
            try:
                conn.rollback()
                if cursor is not None:
                    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            except Exception:
                pass
        print(f"Error al borrar base de datos ({tipo}): {e}")
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if conn is not None:
            try:
                conn.autocommit(True)
                conn.close()
            except Exception:
                pass


@app.route('/subir_base_datos', methods=['POST'])
def subir_base_datos():
    if not _es_admin_autorizado():
        return jsonify({'status': 'error', 'message': 'No autorizado'}), 403

    if 'archivo' not in request.files:
        return jsonify({'status': 'error', 'message': 'No se adjuntó ningún archivo'}), 400

    archivo = request.files['archivo']
    nombre_archivo = str(archivo.filename or '').strip()
    if not nombre_archivo:
        return jsonify({'status': 'error', 'message': 'Nombre de archivo vacío'}), 400

    if not nombre_archivo.lower().endswith(('.xlsx', '.xls')):
        return jsonify({
            'status': 'error',
            'message': 'Formato de archivo no válido. Debe ser Excel (.xlsx o .xls)'
        }), 400

    ruta_temp = None
    conn = None
    try:
        extension = os.path.splitext(nombre_archivo)[1].lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=extension) as tmp:
            archivo.save(tmp.name)
            ruta_temp = tmp.name

        tipo_formulario = str(request.form.get('tipo') or '').strip().lower()
        es_aprendices = (tipo_formulario == 'aprendices') or ('aprendiz' in nombre_archivo.lower())

        df = pd.read_excel(ruta_temp, header=4 if es_aprendices else 0)
        df.columns = [str(c).strip().upper() for c in df.columns]

        # --- CASO 1: REEMPLAZO COMPLETO DE APRENDICES ---
        if any(col in df.columns for col in ('NUMERO_DOCUMENTO', 'CEDULA', 'DOCUMENTO')):
            registros_aprendices = []
            cedulas_vistas = set()

            for _, row in df.iterrows():
                raw_ced = row.get('NUMERO_DOCUMENTO')
                if pd.isna(raw_ced):
                    raw_ced = row.get('CEDULA')
                if pd.isna(raw_ced):
                    raw_ced = row.get('DOCUMENTO')

                cedula = '' if pd.isna(raw_ced) else str(raw_ced).strip()
                if cedula.endswith('.0'):
                    cedula = cedula[:-2]

                if not cedula or cedula.lower() == 'nan' or cedula in cedulas_vistas:
                    continue

                nombre_base = '' if pd.isna(row.get('NOMBRE')) else str(row.get('NOMBRE')).strip()
                if not nombre_base and not pd.isna(row.get('NOMBRES')):
                    nombre_base = str(row.get('NOMBRES')).strip()

                primer_ap = '' if pd.isna(row.get('PRIMER_APELLIDO')) else str(row.get('PRIMER_APELLIDO')).strip()
                segundo_ap = '' if pd.isna(row.get('SEGUNDO_APELLIDO')) else str(row.get('SEGUNDO_APELLIDO')).strip()
                nombre = ' '.join(p for p in (nombre_base, primer_ap, segundo_ap) if p and p.lower() != 'nan')

                raw_ficha = row.get('FICHA')
                ficha = '' if pd.isna(raw_ficha) else str(raw_ficha).strip()
                if ficha.endswith('.0'):
                    ficha = ficha[:-2]

                raw_prog = row.get('PROGRAMA')
                programa = '' if pd.isna(raw_prog) else str(raw_prog).strip()

                cedulas_vistas.add(cedula)
                registros_aprendices.append((cedula, nombre, ficha, programa, 'Activo'))

            if not registros_aprendices:
                return jsonify({
                    'status': 'error',
                    'message': 'El archivo de aprendices no contiene registros válidos. No se modificó la base de datos.'
                }), 400

            conn = obtener_conexion()
            conn.autocommit(False)
            cursor = conn.cursor()
            _asegurar_columna_estado(cursor, 'aprendices')
            try:
                cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
                cursor.execute("DELETE FROM aprendices")
                try:
                    cursor.executemany("""
                        INSERT INTO aprendices (cedula, nombre, ficha, programa, estado)
                        VALUES (%s, %s, %s, %s, %s)
                    """, registros_aprendices)
                except Exception:
                    cursor.executemany("""
                        INSERT INTO aprendices (cedula, nombre, ficha, programa)
                        VALUES (%s, %s, %s, %s)
                    """, [(c, n, f, p) for c, n, f, p, _ in registros_aprendices])
                cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
                conn.commit()
            except Exception as db_err:
                conn.rollback()
                try:
                    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
                except Exception:
                    pass
                raise db_err

            return jsonify({
                'status': 'success',
                'message': f'¡Base de aprendices reemplazada en MySQL! Registros cargados: {len(registros_aprendices)}.'
            })

        # --- CASO 2: REEMPLAZO COMPLETO DE INSTRUCTORES ---
        if any(col in df.columns for col in ('INSTRUCTOR', 'ASIGNATURA', 'FICHA')):
            registros_instructores = []
            combinaciones_vistas = set()

            for _, row in df.iterrows():
                raw_nom = row.get('INSTRUCTOR')
                if pd.isna(raw_nom):
                    raw_nom = row.get('NOMBRE')
                nombre = '' if pd.isna(raw_nom) else str(raw_nom).strip()

                raw_asig = row.get('ASIGNATURA')
                asignatura = '' if pd.isna(raw_asig) else str(raw_asig).strip()

                raw_ficha = row.get('FICHA')
                ficha = '' if pd.isna(raw_ficha) else str(raw_ficha).strip()
                if ficha.endswith('.0'):
                    ficha = ficha[:-2]

                if not nombre or nombre.lower() == 'nan':
                    continue

                clave_unica = (nombre.lower(), asignatura.lower(), ficha)
                if clave_unica in combinaciones_vistas:
                    continue

                combinaciones_vistas.add(clave_unica)
                registros_instructores.append((nombre, asignatura, ficha, 'Activo'))

            if not registros_instructores:
                return jsonify({
                    'status': 'error',
                    'message': 'El archivo de instructores no contiene registros válidos. No se modificó la base de datos.'
                }), 400

            conn = obtener_conexion()
            conn.autocommit(False)
            cursor = conn.cursor()
            _asegurar_columna_estado(cursor, 'instructores')
            try:
                cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
                cursor.execute("DELETE FROM instructores")
                cursor.execute("ALTER TABLE instructores AUTO_INCREMENT = 1")
                try:
                    cursor.executemany("""
                        INSERT INTO instructores (nombre, asignatura, ficha, estado)
                        VALUES (%s, %s, %s, %s)
                    """, registros_instructores)
                except Exception:
                    cursor.executemany("""
                        INSERT INTO instructores (nombre, asignatura, ficha)
                        VALUES (%s, %s, %s)
                    """, [(n, a, f) for n, a, f, _ in registros_instructores])
                cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
                conn.commit()
            except Exception as db_err:
                conn.rollback()
                try:
                    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
                except Exception:
                    pass
                raise db_err

            return jsonify({
                'status': 'success',
                'message': f'¡Base de instructores reemplazada en MySQL! Registros cargados: {len(registros_instructores)}.'
            })

        return jsonify({
            'status': 'error',
            'message': 'No se reconocieron las columnas requeridas en el archivo Excel.'
        }), 400

    except Exception as e:
        print(f"Error al subir base de datos: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500
    finally:
        if conn is not None:
            try:
                conn.autocommit(True)
                conn.close()
            except Exception:
                pass
        if ruta_temp and os.path.exists(ruta_temp):
            try:
                os.remove(ruta_temp)
            except Exception:
                pass


@app.route('/guardar_encuesta_calidad', methods=['POST'])
def guardar_encuesta_calidad():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'No data'}), 400

    try:
        cedula = str(data.get('cedula') or '').strip()
        nombre = data.get('nombre_aprendiz', '')
        ficha = data.get('ficha_aprendiz', '')
        caracterizacion = data.get('caracterizacion', {})
        respuestas = data.get('respuestas_encuesta', {})

        if not cedula:
            return jsonify({'success': False, 'message': 'Cédula no proporcionada.'}), 400

        # Completar nombre y ficha desde la tabla aprendices si vienen vacíos
        if not nombre or not ficha:
            info_ap = buscar_aprendiz_db(cedula)
            if info_ap:
                nombre = nombre or info_ap.get('nombre', '')
                ficha = ficha or info_ap.get('ficha', '')

        datos_fila = {
            'cedula_aprendiz': cedula,
            'nombre_aprendiz': nombre,
            'ficha_aprendiz': ficha,
            'rango_edad': caracterizacion.get('rango_edad'),
            'grupo_poblacional': caracterizacion.get('grupo_poblacional'),
            'estrato': caracterizacion.get('estrato'),
            'sede': caracterizacion.get('sede'),
            'otra_sede': caracterizacion.get('otra_sede'),
            'jornada': caracterizacion.get('jornada'),
            'nivel_formacion': caracterizacion.get('nivel_formacion'),
        }

        for clave, valor in respuestas.items():
            datos_fila[clave] = valor

        conn = obtener_conexion()
        cursor = conn.cursor()

        cursor.execute('SELECT id FROM resultados WHERE cedula_aprendiz = %s', (cedula,))
        filas_existentes = cursor.fetchall()

        if filas_existentes:
            set_clause = ', '.join([f'{k} = %s' for k in datos_fila.keys() if k != 'cedula_aprendiz'])
            valores = [v for k, v in datos_fila.items() if k != 'cedula_aprendiz']
            valores.append(cedula)
            cursor.execute(f'UPDATE resultados SET {set_clause} WHERE cedula_aprendiz = %s', tuple(valores))

            # Eliminar filas duplicadas sin instructor si ya existe al menos una evaluación con instructor
            cursor.execute(
                'SELECT COUNT(*) AS total FROM resultados WHERE cedula_aprendiz = %s AND instructor_id IS NOT NULL AND instructor_id != ""',
                (cedula,),
            )
            if cursor.fetchone()['total'] > 0:
                cursor.execute(
                    'DELETE FROM resultados WHERE cedula_aprendiz = %s AND (instructor_id IS NULL OR instructor_id = "")',
                    (cedula,),
                )
        else:
            columnas = ', '.join(datos_fila.keys())
            placeholders = ', '.join(['%s'] * len(datos_fila))
            query = f'INSERT INTO resultados ({columnas}) VALUES ({placeholders})'
            cursor.execute(query, tuple(datos_fila.values()))

        conn.close()
        return jsonify({'success': True, 'message': 'Encuesta guardada y unificada exitosamente.'})

    except Exception as e:
        print(f'Error al guardar encuesta de calidad: {e}')
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/guardar_encuesta', methods=['POST'])
def guardar_encuesta():
    datos = request.get_json()
    if not datos:
        return jsonify({'status': 'error', 'message': 'No data'}), 400

    try:
        inst_id = str(datos.get('instructor_id', '')).strip()
        cedula = str(datos.get('cedula_aprendiz', '')).strip()
        datos['instructor_id'] = inst_id
        datos['cedula_aprendiz'] = cedula

        conn = obtener_conexion()
        cursor = conn.cursor()

        cursor.execute(
            'SELECT id FROM resultados WHERE cedula_aprendiz = %s AND instructor_id = %s',
            (cedula, inst_id),
        )
        if cursor.fetchone():
            conn.close()
            return jsonify({'status': 'error', 'message': 'Evaluación ya registrada'}), 400

        # Heredar automáticamente datos de caracterización y calidad previos del aprendiz
        cursor.execute(
            'SELECT * FROM resultados WHERE cedula_aprendiz = %s ORDER BY id DESC LIMIT 1',
            (cedula,),
        )
        datos_calidad = cursor.fetchone()
        if datos_calidad:
            campos_ignorar = {
                'id', 'instructor_id', 'instructor_evaluado', 'fecha',
                'i1', 'i2', 'i3', 'i4', 'i5', 'i6', 'i7', 'i8', 'i9', 'i10', 'i11'
            }
            for col, val in datos_calidad.items():
                if col not in campos_ignorar and val not in (None, '') and not datos.get(col):
                    datos[col] = val

        columnas = ', '.join(datos.keys())
        placeholders = ', '.join(['%s'] * len(datos))
        query = f'INSERT INTO resultados ({columnas}) VALUES ({placeholders})'

        cursor.execute(query, tuple(datos.values()))

        # Limpiar fila suelta sin instructor si ya quedó consolidada en esta evaluación
        cursor.execute(
            'DELETE FROM resultados WHERE cedula_aprendiz = %s AND (instructor_id IS NULL OR instructor_id = "")',
            (cedula,),
        )
        conn.close()
        return jsonify({'status': 'success'})
    except Exception as e:
        print(f'Error al guardar: {e}')
        return jsonify({'status': 'error', 'message': str(e)}), 400


@app.route('/ver_resultados')
def ver_resultados():
    if not _es_admin_autorizado():
        return jsonify({'error': 'No autorizado'}), 403

    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM resultados ORDER BY fecha DESC, id DESC')
    registros = cursor.fetchall()
    conn.close()
    return jsonify(_consolidar_registros_encuesta(registros))


@app.route('/api/estadisticas')
def api_estadisticas():
    if not _es_admin_autorizado():
        return jsonify({'error': 'No autorizado'}), 403

    conn = obtener_conexion()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM resultados')
    registros = _consolidar_registros_encuesta(cursor.fetchall())
    conn.close()

    total_encuestas = len(registros)
    total_aprendices = len({str(r.get('cedula_aprendiz')).strip() for r in registros if r.get('cedula_aprendiz')})
    total_instructores = len({str(r.get('instructor_id')).strip() for r in registros if r.get('instructor_id')})

    return jsonify({
        'total_encuestas': total_encuestas,
        'total_aprendices': total_aprendices,
        'total_instructores': total_instructores
    })


@app.route('/descargar_excel')
def descargar_excel():
    if not _es_admin_autorizado():
        return 'No autorizado', 403

    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM resultados ORDER BY id ASC')
    registros_consolidados = _consolidar_registros_encuesta(cursor.fetchall())
    conn.close()

    nombres_preguntas = {
        'id': 'ID Registro',
        'cedula_aprendiz': 'Cédula Aprendiz',
        'nombre_aprendiz': 'Nombre Aprendiz',
        'ficha_aprendiz': 'Ficha',
        'instructor_id': 'ID Instructor',
        'instructor_evaluado': 'Instructor Evaluado',
        'rango_edad': 'Rango de Edad',
        'grupo_poblacional': 'Grupo Poblacional',
        'estrato': 'Estrato',
        'sede': 'Sede',
        'otra_sede': 'Otra Sede',
        'jornada': 'Jornada',
        'nivel_formacion': 'Nivel de Formación',
        'i1': '1. Explicó los temas de manera clara y comprensible',
        'i2': '2. Utilizó ejemplos y estrategias que facilitaron el aprendizaje',
        'i3': '3. Demostró dominio de los temas impartidos',
        'i4': '4. Presentó actualizados los contenidos y materiales de formación',
        'i5': '5. Generó relaciones respetuosas y cordiales con los aprendices',
        'i6': '6. Fomentó un ambiente de respeto, inclusión y participación',
        'i7': '7. Mostró disposición para escuchar y orientar a los aprendices',
        'i8': '8. Planificó las actividades de formación',
        'i9': '9. Gestionó los tiempos y el desarrollo de las actividades',
        'i10': '10. Actuó con imparcialidad y respeto hacia todos los aprendices',
        'i11': '11. Aplicó instrumentos de evaluación en las sesiones de formación',
        'p_0_0': '11.1. Los contenidos desarrollados fueron claros y comprensibles',
        'p_0_1': '11.2. Los temas abordados fueron pertinentes para mi formación y desempeño laboral',
        'p_0_2': '11.3. El proceso de formación cumplió con mis expectativas',
        'p_1_0': '12.1. La programación de las actividades de formación fue organizada y adecuada',
        'p_1_1': '12.2. Los ambientes de formación estuvieron disponibles cuando fueron requeridos',
        'p_1_2': '12.3. Los cambios o ajustes en las actividades de programación fueron comunicados oportunamente',
        'p_2_0': '13.1. Recibí una atención amable y respetuosa por parte del personal de apoyo en coordinación',
        'p_2_1': '13.2. Mis solicitudes fueron atendidas oportunamente',
        'p_2_2': '13.3. Los canales de atención fueron adecuados y accesibles',
        'p_3_0': '14.1. Disponibilidad de materiales e insumos para el desarrollo de actividades',
        'p_3_1': '14.2. Condiciones físicas de los ambientes de formación',
        'p_4_0': '15.1. Biblioteca',
        'p_4_1': '15.2. Gimnasio',
        'p_4_2': '15.3. Campos deportivos',
        'p_4_3': '15.4. Ambiente Global',
        'p_4_4': '15.5. Cafetería',
        'p_4_5': '15.6. Baños',
        'p_5_0': '16.1. Orientación y acompañamiento psicosocial recibido',
        'p_5_1': '16.2. Información y acompañamiento para acceder a apoyos económicos',
        'p_5_2': '16.3. Actividades que bienestar brinda para los aprendices',
        'p17_satisfaccion': '17. ¿Está satisfecho con su experiencia general?',
        'p18_justificacion': '18. ¿Por qué no?',
        'p19_proceso': '19. ¿Satisfecho con su proceso de formación?',
        'evaluacion_oportuna': '21. Evaluación oportuna y retroalimentación',
        'consulta_sofia': '22. Consulta en SofiaPlus',
        'aspectos_positivos': '23. Aspectos positivos',
        'reporta_situacion': '24. Reporta situación',
        'tipo_situacion': '25. Tipo de situación',
        'reporta_situacion_texto': '26. Descripción de situación',
        'fecha': 'Fecha de Registro'
    }

    if registros_consolidados:
        df = pd.DataFrame(registros_consolidados)
        if 'cedula_aprendiz' in df.columns:
            df = df[df['cedula_aprendiz'].astype(str).str.strip().str.lower() != 'cedula_aprendiz']
    else:
        df = pd.DataFrame(columns=list(nombres_preguntas.keys()))

    columnas_a_renombrar = {k: v for k, v in nombres_preguntas.items() if k in df.columns}
    df = df.rename(columns=columnas_a_renombrar)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Resultados')
    output.seek(0)

    wb = load_workbook(output)
    ws = wb['Resultados']

    # --- AJUSTE AUTOMÁTICO DE ANCHO DE COLUMNAS ---
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value:
                val_str = str(cell.value)
                if len(val_str) > max_len:
                    max_len = len(val_str)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 15)

    # --- APLICAR TABLA DE EXCEL ---
    if ws.max_row > 1:
        max_row = ws.max_row
        max_col = ws.max_column
        col_letter_max = get_column_letter(max_col)
        rango_tabla = f"A1:{col_letter_max}{max_row}"

        tab = Table(displayName="TablaResultadosEvaluacion", ref=rango_tabla)
        style = TableStyleInfo(
            name="TableStyleMedium9",
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=True,
            showColumnStripes=False
        )
        tab.tableStyleInfo = style
        try:
            ws.add_table(tab)
        except Exception as e:
            print(f"Aviso al agregar formato de tabla: {e}")

    output_final = io.BytesIO()
    wb.save(output_final)
    output_final.seek(0)

    response = make_response(send_file(
        output_final,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name='reporte_evaluaciones.xlsx'
    ))
    response.headers['Content-Disposition'] = (
        'attachment; filename="reporte_evaluaciones.xlsx"; filename*=UTF-8\'\'reporte_evaluaciones.xlsx'
    )
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response


@app.route('/borrar_registro', methods=['POST'])
def borrar_registro():
    if not _es_admin_autorizado():
        return jsonify({'success': False}), 403
    id_reg = (request.get_json(silent=True) or {}).get('id')
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM resultados WHERE id = %s', (id_reg,))
    conn.close()
    return jsonify({'status': 'success'})


if __name__ == '__main__':
    init_db()
    app.run(debug=True)