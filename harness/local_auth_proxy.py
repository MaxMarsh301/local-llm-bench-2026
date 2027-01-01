#!/usr/bin/env python3
"""Local unauthenticated HTTP proxy that forwards to the authenticated upstream proxy.

Chrome cannot put proxy credentials on its command line; a local proxy lets the
benchmark's headless Chrome use an explicit --proxy-server without credentials.
Usage: local_auth_proxy.py [listen_port]
"""
import base64
import os
import socket
import sys
import threading
import time
import urllib.parse

LISTEN_HOST = '127.0.0.1'
LISTEN_PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 41000
raw = os.environ.get('HTTPS_PROXY') or os.environ.get('HTTP_PROXY')
if not raw:
    raise SystemExit('no upstream proxy in environment')
up = urllib.parse.urlsplit(raw)
UP_HOST, UP_PORT = up.hostname, up.port or 8888
AUTH = 'Basic ' + base64.b64encode(
    (urllib.parse.unquote(up.username or '') + ':' + urllib.parse.unquote(up.password or '')).encode()
).decode()
LOG = '/home/anton/projects/anton/anton-llm/research/local-llm-bench/model-bench-v2/local_auth_proxy.log'


def log(line):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(time.strftime('%H:%M:%S ') + line + '\n')


def recv_headers(sock):
    data = b''
    while b'\r\n\r\n' not in data:
        chunk = sock.recv(65536)
        if not chunk:
            break
        data += chunk
    return data


def pipe(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d:
                break
            b.sendall(d)
    except Exception:
        pass
    finally:
        try:
            b.shutdown(socket.SHUT_WR)
        except Exception:
            pass


def handle(client):
    upstream = None
    try:
        client.settimeout(30)
        data = recv_headers(client)
        if not data:
            return
        head = data.split(b'\r\n\r\n', 1)[0]
        first = head.split(b'\r\n', 1)[0].decode('latin1')
        parts = first.split()
        if len(parts) < 2:
            return
        method, target = parts[0], parts[1]
        if method.upper() == 'CONNECT':
            upstream = socket.create_connection((UP_HOST, UP_PORT), timeout=20)
            upstream.sendall(
                f'CONNECT {target} HTTP/1.1\r\nHost: {target}\r\nProxy-Authorization: {AUTH}\r\n\r\n'.encode()
            )
            resp = recv_headers(upstream)
            status = resp.split(b'\r\n', 1)[0]
            if b' 200 ' not in status:
                log(f'CONNECT {target} upstream {status.decode("latin1", "replace")}')
                client.sendall(b'HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n')
                return
            log(f'CONNECT {target} ok')
            client.sendall(b'HTTP/1.1 200 Connection Established\r\n\r\n')
            # Any bytes after headers belong to the tunnel.
            rest = resp.split(b'\r\n\r\n', 1)[1]
            if rest:
                client.sendall(rest)
            t = threading.Thread(target=pipe, args=(client, upstream), daemon=True)
            t.start()
            pipe(upstream, client)
            t.join(timeout=60)
        else:
            # Plain HTTP proxy request: add upstream Proxy-Authorization.
            lines = head.split(b'\r\n')
            filtered = [lines[0]]
            for line in lines[1:]:
                if line.lower().startswith(b'proxy-authorization:'):
                    continue
                filtered.append(line)
            filtered.append(b'Proxy-Authorization: ' + AUTH.encode())
            upstream = socket.create_connection((UP_HOST, UP_PORT), timeout=20)
            upstream.sendall(b'\r\n'.join(filtered) + b'\r\n\r\n' + data.split(b'\r\n\r\n', 1)[1])
            log(f'{method} {target}')
            t = threading.Thread(target=pipe, args=(client, upstream), daemon=True)
            t.start()
            pipe(upstream, client)
            t.join(timeout=60)
    except Exception as e:
        log(f'ERR {type(e).__name__}: {e}')
    finally:
        for s in (client, upstream):
            if s is not None:
                try:
                    s.close()
                except Exception:
                    pass


def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((LISTEN_HOST, LISTEN_PORT))
    srv.listen(128)
    log(f'listening {LISTEN_HOST}:{LISTEN_PORT} -> {UP_HOST}:{UP_PORT}')
    while True:
        client, _ = srv.accept()
        threading.Thread(target=handle, args=(client,), daemon=True).start()


if __name__ == '__main__':
    main()
