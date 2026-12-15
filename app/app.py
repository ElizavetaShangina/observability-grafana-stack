import json
import logging
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

LOG_PATH = "/var/log/app/app.log"

logger = logging.getLogger("demo-app")
logger.setLevel(logging.INFO)
handler = logging.FileHandler(LOG_PATH)
logger.addHandler(handler)

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["endpoint"],
    buckets=[0.05, 0.1, 0.25, 0.5, 1.0, 2.5],
)
IN_PROGRESS = Gauge("http_requests_in_progress", "In-progress HTTP requests")


def write_json_log(level: str, endpoint: str, status: int, duration_ms: float, msg: str) -> None:
    record = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "level": level,
        "service": "demo-app",
        "endpoint": endpoint,
        "status": status,
        "duration_ms": round(duration_ms, 2),
        "message": msg,
    }
    logger.info(json.dumps(record))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_GET(self):
        if self.path == "/metrics":
            payload = generate_latest()
            self.send_response(200)
            self.send_header("Content-Type", CONTENT_TYPE_LATEST)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        IN_PROGRESS.inc()
        start = time.perf_counter()
        status = 200
        body = b'{"status":"ok"}\n'
        level = "INFO"
        msg = "request processed"

        try:
            if self.path == "/slow":
                time.sleep(0.6)
                body = b'{"status":"slow-ok"}\n'
                level = "WARN"
                msg = "slow response detected"
            elif self.path == "/error":
                status = 500
                body = b'{"status":"internal error"}\n'
                level = "ERROR"
                msg = "simulated server error"
            elif self.path != "/":
                status = 404
                body = b'{"status":"not found"}\n'
                level = "WARN"
                msg = "route not found"

            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        finally:
            elapsed = time.perf_counter() - start
            REQUEST_COUNT.labels(method="GET", endpoint=self.path, status=str(status)).inc()
            REQUEST_LATENCY.labels(endpoint=self.path).observe(elapsed)
            IN_PROGRESS.dec()
            write_json_log(level, self.path, status, elapsed * 1000, msg)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", 8080), Handler)
    print("Demo app listening on :8080")
    server.serve_forever()
