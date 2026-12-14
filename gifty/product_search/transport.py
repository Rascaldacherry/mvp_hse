import json
import socket
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .contracts import ProviderError


MAX_RESPONSE_BYTES = 5 * 1024 * 1024
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # In particular, never forward the optional Ozon cookie to another host.
        return None


class JsonTransport:
    def __init__(self, timeout=10):
        self.timeout = timeout

    def get(self, url, params, headers=None):
        return self._request(url + "?" + urlencode(params), headers)

    def post(self, url, payload, headers):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        return self._request(url, {"Content-Type": "application/json", **headers}, body)

    def _request(self, url, headers, body=None):
        request = Request(url, data=body, headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "Accept-Language": "ru-RU,ru;q=0.9",
            **(headers or {}),
        })
        try:
            # One opener per call: no mutable session shared between worker threads.
            with build_opener(NoRedirects()).open(request, timeout=self.timeout) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
            if len(body) > MAX_RESPONSE_BYTES:
                raise ProviderError("response_too_large")
            result = json.loads(body)
        except HTTPError as exc:
            code = "upstream_error"
            if exc.code in {401, 403, 498}:
                code = "access_denied"
            elif exc.code == 429:
                code = "rate_limited"
            elif 300 <= exc.code < 400:
                code = "redirect_rejected"
            exc.close()
            raise ProviderError(code) from None
        except (TimeoutError, socket.timeout):
            raise ProviderError("timeout") from None
        except URLError as exc:
            code = "timeout" if isinstance(exc.reason, TimeoutError) else "network_error"
            raise ProviderError(code) from None
        except (ValueError, UnicodeError):
            raise ProviderError("invalid_response") from None
        except OSError:
            raise ProviderError("network_error") from None
        if not isinstance(result, dict):
            raise ProviderError("invalid_response")
        return result
