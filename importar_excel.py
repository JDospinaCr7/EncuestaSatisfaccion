from pathlib import Path
import pandas as pd
import pymysql
import zipfile
import xml.etree.ElementTree as ET

DB_HOST = 'localhost'
DB_PORT = 3306
DB_USER = 'root'
DB_PASSWORD = ''
DB_NAME = 'encuesta_sena'

NS_MAIN = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'


def importar():
    base_dir = Path(__file__).resolve().parent
    archivo_aprendices = base_dir / "Base aprendices DF14.xlsx"
    archivo_instructores_trim = base_dir / "Programación Grupos Trim II-Junio 08 2026 Instructores.xlsx"
    archivo_instructores_prog = base_dir / "Programacion_Instructores.xlsx"

    print("Conectando a MySQL...")
    conn = pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )
    cursor = conn.cursor()

    print("Procesando archivo de aprendices...")
    df_ap = pd.read_excel(archivo_aprendices, header=4)
    df_ap.columns = [str(c).strip().upper() for c in df_ap.columns]

    count_ap = 0
    for _, row in df_ap.iterrows():
        cedula_raw = row.get('NUMERO_DOCUMENTO')
        nombre_raw = row.get('NOMBRE')
        apellido1_raw = row.get('PRIMER_APELLIDO')
        apellido2_raw = row.get('SEGUNDO_APELLIDO')
        ficha_raw = row.get('FICHA')
        programa_raw = row.get('PROGRAMA')

        cedula = '' if pd.isna(cedula_raw) else str(cedula_raw).strip()
        nombre = '' if pd.isna(nombre_raw) else str(nombre_raw).strip()
        apellido1 = '' if pd.isna(apellido1_raw) else str(apellido1_raw).strip()
        apellido2 = '' if pd.isna(apellido2_raw) else str(apellido2_raw).strip()
        full_name = " ".join(part for part in [nombre, apellido1, apellido2] if part).strip()
        ficha = '' if pd.isna(ficha_raw) else str(ficha_raw).strip()
        programa = '' if pd.isna(programa_raw) else str(programa_raw).strip()

        if cedula and cedula.lower() not in ('nan', 'numero_documento'):
            cursor.execute('''
                INSERT INTO aprendices (cedula, nombre, ficha, programa)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE nombre=%s, ficha=%s, programa=%s
            ''', (cedula, full_name, ficha, programa, full_name, ficha, programa))
            count_ap += 1

    print(f"¡Se importaron {count_ap} aprendices exitosamente!")

    print("Procesando archivo de instructores...")
    archivo_inst = archivo_instructores_trim if archivo_instructores_trim.exists() else archivo_instructores_prog
    with zipfile.ZipFile(archivo_inst, 'r') as z:
        strings = []
        if 'xl/sharedStrings.xml' in z.namelist():
            strings_xml = z.read('xl/sharedStrings.xml')
            root_s = ET.fromstring(strings_xml)
            for si in root_s.findall(f'{NS_MAIN}si'):
                texto_item = "".join(t.text or '' for t in si.iter(f'{NS_MAIN}t'))
                strings.append(texto_item)

        sheet_xml = z.read('xl/worksheets/sheet1.xml')
        root_sh = ET.fromstring(sheet_xml)

        rows_data = []
        for row in root_sh.findall(f'.//{NS_MAIN}row'):
            row_cells = {}
            for c in row.findall(f'{NS_MAIN}c'):
                v = c.find(f'{NS_MAIN}v')
                t = c.get('t')
                val = (v.text or '') if v is not None else ''
                if t == 's' and val.isdigit():
                    idx = int(val)
                    val = strings[idx] if idx < len(strings) else ''
                cell_ref = c.get('r') or ''
                col_letter = ''.join(char for char in cell_ref if char.isalpha())
                if col_letter:
                    row_cells[col_letter] = val
            rows_data.append(row_cells)

    count_inst = 0
    for r in rows_data[1:]:
        nombre = str(r.get('K') or '').strip()
        ficha = str(r.get('D') or '').strip()
        asignatura = str(r.get('H') or '').strip()
        if nombre and nombre.lower() != 'nan':
            cursor.execute('''
                INSERT INTO instructores (nombre, asignatura, ficha)
                VALUES (%s, %s, %s)
            ''', (nombre, asignatura, ficha))
            count_inst += 1

    print(f"¡Se importaron {count_inst} registros de instructores exitosamente!")
    conn.close()
    print("¡Importación completa finalizada con éxito!")


if __name__ == '__main__':
    importar()
