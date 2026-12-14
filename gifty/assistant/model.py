import json
from http.client import HTTPConnection, HTTPException


class ModelError(Exception):
    pass


class LocalModel:
    """OpenAI-compatible Function Calling on loopback only, without proxies or redirects."""

    def __init__(self, port, model):
        self.port = port
        self.model = model

    def complete(self, payload):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=240)
        try:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            connection.request("POST", "/v1/chat/completions", body, {"Content-Type": "application/json"})
            response = connection.getresponse()
            if response.status != 200:
                raise ModelError("model_unavailable")
            return json.loads(response.read(1024 * 1024))
        except (OSError, HTTPException, ValueError, RecursionError):
            raise ModelError("model_unavailable") from None
        finally:
            connection.close()

    def call(self, instructions, messages, tools):
        response = self.complete({
            "model": self.model,
            "messages": [{"role": "system", "content": instructions}, *messages],
            "tools": [{"type": "function", "function": tool} for tool in tools],
            "tool_choice": "required", "parallel_tool_calls": False,
            "temperature": 0.2, "max_tokens": 700,
        })
        try:
            choice = response["choices"][0]
            calls = choice["message"]["tool_calls"]
            if choice["finish_reason"] != "tool_calls" or not isinstance(calls, list) or len(calls) != 1:
                raise ModelError("invalid_model_response")
            call = calls[0]
            if call["type"] != "function" or not isinstance(call["id"], str) or not call["id"]:
                raise ModelError("invalid_model_response")
            name = call["function"]["name"]
            arguments = json.loads(call["function"]["arguments"])
        except (KeyError, IndexError, TypeError, ValueError, RecursionError):
            raise ModelError("invalid_model_response") from None
        schema = next((tool["parameters"] for tool in tools if tool["name"] == name), None)
        if not schema or not isinstance(arguments, dict) or arguments.keys() != schema["properties"].keys():
            raise ModelError("invalid_model_response")
        return call, arguments
