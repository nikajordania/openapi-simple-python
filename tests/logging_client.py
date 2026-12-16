import json
import logging

from person_api_client import ApiClient

log = logging.getLogger("http")


class LoggingApiClient(ApiClient):
    """The generated client that also logs every request and response and keeps the last response."""

    last_response = None

    def call_api(self, method, url, header_params=None, body=None, post_params=None, _request_timeout=None):
        log.info("--> %s %s%s%s", method, url, _headers(header_params), _body(body))
        response = super().call_api(method, url, header_params, body, post_params, _request_timeout)
        self.last_response = response
        log.info("<-- %s %s%s%s", response.status, url, _headers(response.headers), _body(response.read()))
        return response


def _headers(headers) -> str:
    return "".join(
        f"\n{name}: {'***' if name.lower() == 'authorization' else value}" for name, value in (headers or {}).items()
    )


def _body(body) -> str:
    if not body:
        return ""
    if isinstance(body, bytes):
        body = body.decode("utf-8", errors="replace")
    try:
        data = json.loads(body) if isinstance(body, str) else body
        return "\n" + json.dumps(data, indent=2, ensure_ascii=False, default=str)
    except ValueError:
        return f"\n{body}"  # not JSON
