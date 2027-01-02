# SPDX-License-Identifier: Apache-2.0
"""One shared copy of the little HTTP helpers tests use against stub and real servers (dup-scan found the same
bodies in five test files after audit3). Standard library only."""
import json
import socket


def raw_status(port, method, path, headers, timeout=5):
    """Audit3 AG-P1-03: send headers only (no body) and read the status line. A server that trusts a negative
    Content-Length calls rfile.read(-1) and waits for EOF, so the answer is TIMEOUT instead of 400."""
    s = socket.create_connection(("127.0.0.1", port), timeout=timeout)
    try:
        head = "%s %s HTTP/1.1\r\nHost: 127.0.0.1:%d\r\n" % (method, path, port)
        s.sendall((head + "".join("%s: %s\r\n" % kv for kv in headers.items()) + "\r\n").encode())
        try:
            return s.recv(200).split(b"\r\n")[0].decode()
        except socket.timeout:
            return "TIMEOUT"
    finally:
        s.close()


def json_reply(handler, body, status=200):
    """Answer a BaseHTTPRequestHandler request with body as JSON."""
    data = json.dumps(body).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)
