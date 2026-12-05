"""Offline model doubles for unit tests only."""
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from bt.llm import LLMResponse, LLMRetryable, Usage


BLOCK_RE = re.compile(r'<block id="([^"]+)">(.*?)</block>', re.S)


class MockClient:
    """Детерминированная «модель» для тестов и демонстрации конвейера без сети.

    Ничего не переводит: помечает текст внутри каждого блока. Этого достаточно,
    чтобы проверить разбор ответа, валидацию, кэш, сборку EPUB и прогресс.
    """

    def __init__(self, marker: str = "ПЕРЕВОД: ", fail_first: int = 0):
        self.marker = marker
        self.fail_first = fail_first
        self.calls = 0

    def chat(self, system: str, user: str, **_: Any) -> LLMResponse:
        self.calls += 1
        if self.calls <= self.fail_first:
            raise LLMRetryable("мок: временная ошибка")

        blocks = BLOCK_RE.findall(user)
        out = {}
        for block_id, html in blocks:
            out[block_id] = _mark(html, self.marker)

        text = json.dumps(
            {"blocks": [{"id": k, "ru": v} for k, v in out.items()], "new_terms": [], "uncertain": []},
            ensure_ascii=False,
        )
        return LLMResponse(
            text=text,
            usage=Usage(prompt_tokens=len(user) // 4, completion_tokens=len(text) // 4),
        )


VOID_TAGS = {"img", "br", "hr", "meta", "link", "input", "source"}


def _mark(html: str, marker: str) -> str:
    stripped = html.strip()
    match = re.match(r"\s*<([a-zA-Z0-9]+)([^>]*)>", stripped)
    if not match:
        return marker + stripped
    tag, attrs = match.group(1), match.group(2)
    if tag.lower() in VOID_TAGS or attrs.rstrip().endswith("/"):
        return stripped
    rest = stripped[match.end():]
    close = f"</{tag}>"
    body = rest[: -len(close)] if rest.endswith(close) else rest
    return f"<{tag}{attrs}>{marker}{body}{close}"


class MockReviewer:
    """Мок редактора: меняет маркер перевода на «ГОТОВО:» в первом блоке фрагмента."""

    def __init__(self, find: str = "ПЕРЕВОД:", replace: str = "ГОТОВО:"):
        self.find = find
        self.replace = replace
        self.calls = 0

    def chat(self, system: str, user: str, **_: Any) -> LLMResponse:
        self.calls += 1
        ids = re.findall(r"### Блок (\S+)", user)
        edits = []
        if ids:
            edits.append(
                {
                    "id": ids[0],
                    "priority": "minor",
                    "find": self.find,
                    "replace": self.replace,
                    "problem": "мок: проверка применения правок",
                }
            )
        text = json.dumps({"edits": edits}, ensure_ascii=False)
        return LLMResponse(text=text, usage=Usage(prompt_tokens=len(user) // 4,
                                                  completion_tokens=len(text) // 4))


class _Handler(BaseHTTPRequestHandler):
    """OpenAI-совместимый эндпоинт поверх MockClient."""

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        payload = json.loads(self.rfile.read(length) or b"{}")
        user = ""
        for message in payload.get("messages", []):
            if message.get("role") == "user":
                user = message.get("content") or ""
        response = MockClient().chat("", user)
        body = json.dumps(
            {
                "choices": [{"message": {"content": response.text}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 10},
            },
            ensure_ascii=False,
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path.rstrip("/").endswith("/models"):
            body = json.dumps({"data": [{"id": "stub-model"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

    def log_message(self, *args) -> None:
        pass


class ModelServer:
    """Локальный HTTP-сервер с моделью: GUI-тесты идут настоящим клиентом.

    Живёт на 127.0.0.1, поэтому Settings считает адрес локальным и не требует
    ключа. Никакой сети за пределами процесса.
    """

    def __init__(self) -> None:
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        host, port = self._server.server_address[:2]
        return f"http://{host}:{port}"

    def __enter__(self) -> "ModelServer":
        self._thread.start()
        return self

    def __exit__(self, *exc) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)
