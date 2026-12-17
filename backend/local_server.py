import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit

PROJECT = Path(__file__).resolve().parent.parent
FRONTEND = PROJECT / "frontend"

sys.path.insert(0, str(PROJECT / "backend"))
from app import lambda_handler


class MargMargHandler(BaseHTTPRequestHandler):

    def send_response_data(self, result):
        body = result["body"].encode("utf-8")

        self.send_response(result["statusCode"])

        for name, value in result["headers"].items():
            self.send_header(name, value)

        self.send_header("Content-Length", str(len(body)))
        self.end_headers()

        if body:
            self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path

        if path in ("/", "/index.html"):
            content = (FRONTEND / "index.html").read_bytes()

            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        event = {
            "requestContext": {"http": {"method": "GET"}},
            "rawPath": path,
        }

        self.send_response_data(lambda_handler(event, None))

    def do_POST(self):
        path = urlsplit(self.path).path
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8")

        event = {
            "requestContext": {"http": {"method": "POST"}},
            "rawPath": path,
            "body": body,
        }

        self.send_response_data(lambda_handler(event, None))

    def do_OPTIONS(self):
        path = urlsplit(self.path).path

        event = {
            "requestContext": {"http": {"method": "OPTIONS"}},
            "rawPath": path,
        }

        self.send_response_data(lambda_handler(event, None))

    def log_message(self, format_string, *args):
        print("MargMarg:", format_string % args)


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8000), MargMargHandler)

    print("MargMarg local server is running.")
    print("Website: http://127.0.0.1:8000")
    print("Health:  http://127.0.0.1:8000/health")
    print("Keep this Terminal window open.")
    print("Press Control+C to stop.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping MargMarg server.")
        server.server_close()
