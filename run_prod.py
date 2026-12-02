import socket
from waitress import serve
from app import app, init_db


def obtener_ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


if __name__ == "__main__":
    init_db()
    ip_local = obtener_ip_local()
    puerto = 5000
    print("=" * 55)
    print("Servidor multiusuario iniciado con Waitress")
    print(f"Acceso local:  http://127.0.0.1:{puerto}")
    print(f"Acceso en red: http://{ip_local}:{puerto}")
    print("Presiona CTRL+C para detener el servidor")
    print("=" * 55)
    serve(app, host="0.0.0.0", port=puerto, threads=16)