#!/usr/bin/env python3
import json
import os
import re
import subprocess
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from invoke import EventsNavigator


API_DIR = ROOT / "api"
HTML_FILE = Path(__file__).resolve().parent / "local_ui.html"
PORT = 8765
MAX_REQUEST_SIZE = 2 * 1024 * 1024
EVENT_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.()-]*\.json$")
LOCAL_HOSTS = {"localhost", "127.0.0.1"}


def project_path(name):
    if not isinstance(name, str) or not name or Path(name).name != name:
        raise ValueError("Invalid project name")
    candidate = (API_DIR / name).resolve()
    if candidate.parent != API_DIR.resolve() or not candidate.is_dir():
        raise ValueError("Unknown project")
    return candidate


def event_path(project, name):
    if not isinstance(name, str) or not EVENT_NAME_PATTERN.fullmatch(name):
        raise ValueError("Event filename must be a simple .json filename")
    directory = project_path(project) / "events"
    candidate = (directory / name).resolve()
    if candidate.parent != directory.resolve():
        raise ValueError("Invalid event filename")
    return candidate


class LocalUIHandler(BaseHTTPRequestHandler):
    server_version = "LocalEventUI/1.0"

    def _json(self, status, value):
        payload = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _check_local_request(self):
        host = urlparse("//" + self.headers.get("Host", "")).hostname
        if host not in LOCAL_HOSTS:
            self._json(403, {"error": "Only local browser requests are allowed"})
            return False
        origin = self.headers.get("Origin")
        if origin:
            parsed = urlparse(origin)
            if parsed.hostname not in LOCAL_HOSTS or parsed.port != PORT:
                self._json(403, {"error": "Cross-origin requests are not allowed"})
                return False
        return True

    def _read_json(self):
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError as error:
            raise ValueError("Invalid Content-Length") from error
        if size < 0 or size > MAX_REQUEST_SIZE:
            raise ValueError("Request body must be smaller than 2 MB")
        try:
            payload = json.loads(self.rfile.read(size))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValueError("Request body must contain valid JSON") from error
        if not isinstance(payload, dict):
            raise ValueError("Request body must be a JSON object")
        return payload

    def do_GET(self):
        if not self._check_local_request():
            return
        parsed = urlparse(self.path)
        if parsed.path == "/":
            content = HTML_FILE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(content)
            return
        if parsed.path == "/api/projects":
            projects = sorted(
                item.name for item in API_DIR.iterdir()
                if item.is_dir() and item.name != "__pycache__"
                and (item / "events").is_dir()
            )
            self._json(200, {"projects": projects})
            return
        if parsed.path == "/api/events":
            query = parse_qs(parsed.query)
            project = query.get("project", [""])[0]
            directory = project_path(project) / "events"
            events = sorted(
                path.name for path in directory.glob("*.json")
                if path.is_file()
            ) if directory.is_dir() else []
            self._json(200, {"events": events})
            return
        if parsed.path == "/api/event":
            query = parse_qs(parsed.query)
            project = query.get("project", [""])[0]
            name = query.get("name", [""])[0]
            try:
                path = event_path(project, name)
                data = json.loads(path.read_text(encoding="utf-8-sig"))
            except FileNotFoundError:
                self._json(404, {"error": "Event does not exist"})
                return
            except ValueError as error:
                self._json(400, {"error": str(error)})
                return
            except json.JSONDecodeError:
                self._json(422, {"error": "Saved event contains invalid JSON"})
                return
            self._json(200, {"event": data})
            return
        self._json(404, {"error": "Not found"})

    def do_POST(self):
        if not self._check_local_request():
            return
        try:
            data = self._read_json()
            if self.path == "/api/save":
                self._save_event(data)
            elif self.path == "/api/delete":
                self._delete_event(data)
            elif self.path == "/api/run":
                self._run_event(data)
            else:
                self._json(404, {"error": "Not found"})
        except (ValueError, KeyError) as error:
            self._json(400, {"error": str(error)})
        except FileNotFoundError as error:
            self._json(500, {"error": f"Required tool or file not found: {error}"})
        except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as error:
            self._json(500, {"error": str(error)})

    def _save_event(self, data):
        project = data.get("project")
        name = data.get("name")
        previous_name = data.get("previousName")
        event = data.get("event")
        if not isinstance(event, dict):
            raise ValueError("Event must be a JSON object")
        target = event_path(project, name)
        if previous_name and previous_name != name:
            old_path = event_path(project, previous_name)
            if target.exists():
                raise ValueError("An event with that filename already exists")
        else:
            old_path = None

        target.parent.mkdir(parents=True, exist_ok=True)
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=target.parent,
                prefix=".event-", suffix=".tmp", delete=False,
            ) as output:
                json.dump(event, output, indent=2, ensure_ascii=False)
                output.write("\n")
                temp_path = Path(output.name)
            os.replace(temp_path, target)
            if old_path and old_path.exists():
                old_path.unlink()
        finally:
            if temp_path and temp_path.exists():
                temp_path.unlink()
        self._json(200, {"name": name})

    def _delete_event(self, data):
        path = event_path(data.get("project"), data.get("name"))
        if not path.is_file():
            raise ValueError("Event does not exist")
        path.unlink()
        self._json(200, {"deleted": True})

    def _run_event(self, data):
        project = data.get("project")
        if not isinstance(data.get("event"), dict):
            raise ValueError("Event must be a JSON object")
        runner = EventsNavigator(str(API_DIR))
        result = runner.invoke_event_payload(project, data["event"])
        self._json(200, result)

    def log_message(self, format_string, *args):
        print(f"[local-ui] {self.address_string()} - {format_string % args}")


def main():
    os.chdir(ROOT)
    server = ThreadingHTTPServer(("127.0.0.1", PORT), LocalUIHandler)
    print(f"Local event editor running at http://127.0.0.1:{PORT}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping local event editor.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
