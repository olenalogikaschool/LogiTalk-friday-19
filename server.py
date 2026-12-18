import socket
import threading

HOST = "0.0.0.0"
PORT = 8080

clients = []
clients_lock = threading.Lock()


def broadcast(data: bytes, exclude_socket=None):
    with clients_lock:
        targets = [c for c in clients if c != exclude_socket]

    for client in targets:
        try:
            client.sendall(data)
        except Exception:
            # якщо клієнт відвалився — приберемо
            with clients_lock:
                if client in clients:
                    clients.remove(client)
            try:
                client.close()
            except Exception:
                pass


def handle_client(client_socket):
    # makefile читає повідомлення по одному рядку.
    # Це вирішує проблему з обрізанням зображень: recv(4096) різав
    # base64 на шматки, тепер читаємо ДО \n (скільки б байтів не було).
    try:
        f = client_socket.makefile("r", encoding="utf-8", errors="ignore")
        for line in f:
            line = line.strip()
            if not line:
                continue
            broadcast((line + "\n").encode("utf-8"), exclude_socket=client_socket)
    except Exception:
        pass
    finally:
        with clients_lock:
            if client_socket in clients:
                clients.remove(client_socket)
        try:
            client_socket.close()
        except Exception:
            pass


def main():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((HOST, PORT))
    server_socket.listen(100)
    print(f"Сервер запущено на {HOST}:{PORT}")

    while True:
        client_socket, addr = server_socket.accept()
        print(f"Підключився клієнт {addr}")
        with clients_lock:
            clients.append(client_socket)

        t = threading.Thread(
            target=handle_client, args=(client_socket,), daemon=True
        )
        t.start()


if __name__ == "__main__":
    main()