import json
import time
import uuid
from urllib.error import HTTPError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class TrenovaError(Exception):
    def __init__(self, status: int, problem: dict):
        self.status = status
        self.problem = problem
        super().__init__(problem.get("detail") or problem.get("title") or f"Trenova request failed ({status})")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def segment(value: str) -> str:
    if not value or value in (".", ".."):
        raise ValueError("Invalid path parameter")
    return quote(value, safe="")


class Transport:
    def __init__(self, base_url: str, api_key: str, timeout: float, retries: int):
        url = urlsplit(base_url)
        local = url.scheme == "http" and url.hostname in ("localhost", "127.0.0.1", "::1")
        if (not url.hostname or url.username is not None or url.query or url.fragment
                or url.path not in ("", "/") or not (local or url.scheme == "https")):
            raise ValueError("Expected an HTTPS origin or local development server")
        if not api_key or any(c.isspace() for c in api_key):
            raise ValueError("Invalid API key")
        if timeout <= 0 or not 0 <= retries <= 10:
            raise ValueError("Invalid timeout or retries")
        self._base = base_url.rstrip("/")
        self._token = api_key
        self._timeout = timeout
        self._retries = retries
        self._opener = build_opener(_NoRedirect)

    def call(self, method, path, query, body, keyed, key=None):
        params = {k: str(v).lower() if isinstance(v, bool) else v
                  for k, v in query.items() if v is not None}
        url = self._base + path + ("?" + urlencode(params, doseq=True) if params else "")
        headers = {"Authorization": "Bearer " + self._token, "Accept": "application/json"}
        if keyed:
            headers["Idempotency-Key"] = key or str(uuid.uuid4())
        data = None
        if body is not None:
            data = json.dumps(body, allow_nan=False).encode()
            headers["Content-Type"] = "application/json"
        for attempt in range(self._retries + 1):
            request = Request(url, data, headers, method=method)
            try:
                with self._opener.open(request, timeout=self._timeout) as response:
                    return None if response.status == 204 else json.load(response)
            except HTTPError as exc:
                with exc:
                    delay = exc.headers.get("Retry-After")
                    wait = 0.1 * 2 ** attempt if delay is None else (int(delay) if delay.isdigit() else -1)
                    if ((keyed or method == "GET") and attempt < self._retries
                            and exc.code in (429, 502, 503, 504) and 0 <= wait <= self._timeout):
                        time.sleep(wait)
                        continue
                    try:
                        problem = json.load(exc)
                    except (ValueError, UnicodeError):
                        problem = {}
                    raise TrenovaError(exc.code, problem if isinstance(problem, dict) else {}) from None
