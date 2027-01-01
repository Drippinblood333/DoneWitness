"""A single-user todo list served locally with Python's standard library."""

import argparse
import json
import os
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from typing import TypedDict
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4


class Todo(TypedDict):
    title: str
    done: bool


def save(path: Path, todos: dict[str, Todo]) -> None:
    # Replace the previous file only after the entire new list has been written.
    with TemporaryDirectory(dir=path.parent) as directory:
        temp = Path(directory) / "todos.json"
        temp.write_text(json.dumps(todos, indent=2), encoding="utf-8")
        temp.replace(path)


def row(key: str, todo: Todo) -> str:
    mark = '<button class="done" name="action" value="done">Mark done</button>'
    return f"""<li>
      <form method="post" action="/update">
        <input type="hidden" name="id" value="{escape(key)}">
        <span class="title">{escape(todo["title"])}</span>
        <span class="status">{"Done" if todo["done"] else "Open"}</span>
        {"" if todo["done"] else mark}
        <button class="delete" name="action" value="delete">Delete</button>
      </form>
    </li>"""


def home(todos: dict[str, Todo], error: str = "") -> str:
    alert = f'<p id="error" role="alert">{escape(error)}</p>' if error else ""
    return f"""<h1>My todos</h1>
    <form method="post" action="/add">
      <label for="title">Title</label>
      <input id="title" name="title">
      <button id="add">Add</button>
    </form>
    {alert}
    <ul id="todos">{"".join(row(key, todo) for key, todo in todos.items())}</ul>
    <a href="/about">About this list</a>"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=os.environ.get("PORT", "8765"))
    parser.add_argument("--data-file", type=Path, default=Path("todos.json"))
    args = parser.parse_args()
    path: Path = args.data_file
    todos: dict[str, Todo] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    lock = Lock()

    class Handler(BaseHTTPRequestHandler):
        def html(self, content: str, status: int = 200) -> None:
            page = f"""<!doctype html>
            <html lang="en"><meta charset="utf-8"><title>My todos</title>
            <body><main>{content}</main></body></html>""".encode()
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(page)

        def do_GET(self) -> None:  # noqa: N802
            match urlsplit(self.path).path:
                case "/":
                    with lock:
                        content = home(todos)
                    self.html(content)
                case "/about":
                    self.html(
                        '<h1>About this list</h1><p>Saved locally on this server.</p>'
                        '<a href="/">Back to my todos</a>'
                    )
                case _:
                    self.send_error(404)

        def do_POST(self) -> None:  # noqa: N802
            nonlocal todos
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 <= length <= 65536:
                    self.send_error(413)
                    return
                form = parse_qs(self.rfile.read(length).decode())
            except ValueError:
                self.send_error(400)
                return
            with lock:
                updated = todos.copy()
                if self.path == "/add":
                    title = form.get("title", [""])[0].strip()
                    if not title:
                        self.html(home(todos, "Title is required"), 400)
                        return
                    updated[uuid4().hex] = Todo(title=title, done=False)
                elif self.path == "/update":
                    key = form.get("id", [""])[0]
                    if key not in updated:
                        self.send_error(404)
                        return
                    match form.get("action", [""])[0]:
                        case "done":
                            updated[key] = Todo(title=todos[key]["title"], done=True)
                        case "delete":
                            del updated[key]
                        case _:
                            self.send_error(400)
                            return
                else:
                    self.send_error(404)
                    return

                try:
                    save(path, updated)
                except OSError:
                    self.send_error(500, "Could not save the todo list")
                    return
                todos = updated

            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()

        def log_message(self, format: str, *args: object) -> None:
            return

    with ThreadingHTTPServer((args.host, args.port), Handler) as server:
        print(f"Todo list listening on http://{args.host}:{server.server_port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
