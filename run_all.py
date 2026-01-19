import contextlib
import http.server
import socketserver
import threading
import webbrowser

from faceid import main as run_faceid

HOST = "127.0.0.1"
PORT = 8000


def start_server():
    handler = http.server.SimpleHTTPRequestHandler
    with socketserver.ThreadingTCPServer((HOST, PORT), handler) as httpd:
        httpd.daemon_threads = True
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        return httpd


def main():
    with contextlib.closing(start_server()) as httpd:
        webbrowser.open(f"http://{HOST}:{PORT}/index.html")
        run_faceid()
        httpd.shutdown()


if __name__ == "__main__":
    main()
