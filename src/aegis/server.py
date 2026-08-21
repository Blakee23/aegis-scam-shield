"""Dependency-free JSON API and static web server for Aegis."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import re
from typing import Any
from urllib.parse import parse_qs, urlparse

from .agent import AegisAgent
from .config import Settings
from .domain import CaseInput, ValidationError
from .evals import load_eval_cases, run_eval_suite
from .providers import ProviderError, build_provider
from .storage import AssessmentStore


ROOT = Path(__file__).resolve().parents[2]
WEB_ROOT = ROOT / "web"
MAX_BODY_BYTES = 128_000


def _handler_factory(agent: AegisAgent, store: AssessmentStore, settings: Settings):
    class AegisHandler(BaseHTTPRequestHandler):
        server_version = "Aegis/0.1"

        def _security_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; img-src 'self' data:")

        def _send_json(self, status: int, payload: Any) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self._security_headers()
            self.end_headers()
            self.wfile.write(body)

        def _send_file(self, path: Path) -> None:
            if not path.is_file() or WEB_ROOT not in path.resolve().parents:
                self._send_json(404, {"error": "Not found"})
                return
            body = path.read_bytes()
            content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8" if content_type.startswith("text/") else content_type)
            self.send_header("Content-Length", str(len(body)))
            no_cache = path.suffix == ".html" or path.name == "service-worker.js"
            self.send_header("Cache-Control", "no-cache" if no_cache else "public, max-age=3600")
            self._security_headers()
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict[str, Any]:
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError as exc:
                raise ValidationError("Invalid Content-Length header.") from exc
            if length <= 0 or length > MAX_BODY_BYTES:
                raise ValidationError("Request body is empty or too large.")
            try:
                value = json.loads(self.rfile.read(length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValidationError("Request body must be valid UTF-8 JSON.") from exc
            if not isinstance(value, dict):
                raise ValidationError("Request body must be a JSON object.")
            return value

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            if path == "/api/health":
                self._send_json(200, {"status": "ok", "version": "0.1.0", "provider": agent.provider.name})
            elif path == "/api/config":
                model = settings.openai_model if settings.provider == "openai" else settings.vllm_model if settings.provider == "vllm" else "deterministic"
                self._send_json(200, {"provider": agent.provider.name, "model": model, "policy_version": "2026.08.2"})
            elif path == "/api/demo-cases":
                cases = [{"id": item["id"], "title": item["title"], "input": item["input"]} for item in load_eval_cases()]
                self._send_json(200, {"cases": cases})
            elif path == "/api/metrics":
                self._send_json(200, run_eval_suite()["metrics"])
            elif path == "/api/assessments":
                limit = int(parse_qs(parsed.query).get("limit", ["20"])[0])
                self._send_json(200, {"assessments": store.recent(limit)})
            elif match := re.fullmatch(r"/api/assessments/([a-zA-Z0-9_-]+)", path):
                payload = store.get(match.group(1))
                self._send_json(200, payload) if payload else self._send_json(404, {"error": "Assessment not found"})
            elif path == "/":
                self._send_file(WEB_ROOT / "index.html")
            elif path in {"/review", "/review.html"}:
                self._send_file(WEB_ROOT / "review.html")
            elif path in {
                "/styles.css", "/accessibility.css", "/large-text.css", "/static-engine.js", "/app.js", "/enhancements.js", "/review.js", "/manifest.webmanifest",
                "/service-worker.js", "/offline.html", "/offline.js", "/icon.svg",
            }:
                self._send_file(WEB_ROOT / path.lstrip("/"))
            else:
                self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:  # noqa: N802
            try:
                if self.path == "/api/analyze":
                    case = CaseInput.from_mapping(self._read_json())
                    assessment = agent.analyze(case)
                    self._send_json(201, store.save(assessment))
                    return
                if match := re.fullmatch(r"/api/assessments/([a-zA-Z0-9_-]+)/review", self.path):
                    try:
                        payload = store.add_review(match.group(1), self._read_json())
                    except KeyError:
                        self._send_json(404, {"error": "Assessment not found"})
                        return
                    self._send_json(200, payload)
                    return
                self._send_json(404, {"error": "Not found"})
            except ValidationError as exc:
                self._send_json(422, {"error": str(exc)})
            except Exception:
                self._send_json(500, {"error": "Aegis could not complete the request safely."})

        def log_message(self, format: str, *args: Any) -> None:
            print(f"[aegis] {self.address_string()} - {format % args}")

    return AegisHandler


def main() -> None:
    settings = Settings.from_env(ROOT)
    try:
        provider = build_provider(settings)
    except ProviderError as exc:
        raise SystemExit(f"Configuration error: {exc}") from exc
    database = Path(settings.database_path)
    if not database.is_absolute():
        database = ROOT / database
    store = AssessmentStore(database)
    server = ThreadingHTTPServer((settings.host, settings.port), _handler_factory(AegisAgent(provider), store, settings))
    print(f"Aegis is running at http://{settings.host}:{settings.port}")
    print(f"Provider: {provider.name} | Policy: 2026.08.2 | Stop with Ctrl+C")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nAegis stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
