import socket
import json
import threading

ESP32_IP   = "192.168.4.1"
ESP32_PORT = 5005

class JoystickState:
    def __init__(self):
        self.jx = 0
        self.jy = 0
        self.btn = 0

def start_joystick_client(state: JoystickState):
    """
    Conecta ao ESP32 e atualiza o objeto `state` continuamente
    com os valores jx, jy, btn.
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((ESP32_IP, ESP32_PORT))
    print(f"✅ Conectado ao ESP32-ARCADE em {ESP32_IP}:{ESP32_PORT}")

    def reader():
        buf = ""
        while True:
            try:
                chunk = sock.recv(256)
                if not chunk:
                    continue
                buf += chunk.decode(errors="ignore")
                while "\n" in buf:
                    line, buf = buf.split("\n", 1)
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                        state.jx = int(data.get("jx", 0))
                        state.jy = int(data.get("jy", 0))
                        state.btn = int(data.get("btn", 0))
                    except Exception:
                        pass
            except OSError:
                break

    t = threading.Thread(target=reader, daemon=True)
    t.start()
    return sock  # se quiser guardar o socket para fechar depois
