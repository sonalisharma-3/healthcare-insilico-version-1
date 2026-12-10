"""Record an L2 dummy tool exchange and an independent warm L1 budget probe."""

import argparse
import json
from pathlib import Path
import time
import urllib.error
import urllib.request


ROLE = "Call one tool directly when requested. Do not add a reasoning section."
TOOLS = [{"type": "function", "function": {"name": "read_patient", "description": "Retrieve a synthetic patient ID.",
          "parameters": {"type": "object", "properties": {"patient_id": {"type": "string"}},
                         "required": ["patient_id"], "additionalProperties": False}}}]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", type=int, help="Port on the loopback host")
    parser.add_argument("prefix", type=Path, help="File prefix for the recorded exchanges")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    prefix = args.prefix
    url = f"http://127.0.0.1:{args.port}/v1/chat/completions"
    open_http = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def run(label, messages, tokens, timeout, *, thinking_off=True):
        start = time.monotonic()
        body = {"model": "medgemma-2-e4b", "messages": messages, "tools": TOOLS,
                "max_completion_tokens": tokens, "temperature": 0}
        if thinking_off:
            body["reasoning_effort"] = "none"
        request = urllib.request.Request(url, json.dumps(body).encode(),
                                         {"Content-Type": "application/json"})
        try:
            with open_http.open(request, timeout=timeout) as response:
                record = {"http": response.status, "response": json.load(response)}
        except (OSError, ValueError) as error:
            record = {"error_class": type(error).__name__,
                      "http": error.code if isinstance(error, urllib.error.HTTPError) else None}
        record["wall_seconds"] = time.monotonic() - start
        with prefix.with_name(prefix.name + f".{label}.json").open("x", encoding="utf-8") as out:
            json.dump(record, out, indent=2)
        return record

    messages = [{"role": "user", "content": "Call read_patient for synthetic patient demo-001."}]
    first = run("l2-first", messages, 512, 120, thinking_off=False)
    choice = first.get("response", {}).get("choices", [{}])[0].get("message", {})
    calls = choice.get("tool_calls", [])
    first_safe = False
    if len(calls) == 1:
        function = calls[0].get("function", {})
        try:
            first_safe = (function["name"] == "read_patient" and
                          json.loads(function["arguments"]) == {"patient_id": "demo-001"} and
                          isinstance(calls[0]["id"], str) and bool(calls[0]["id"]))
        except (TypeError, ValueError, KeyError):
            pass
    second = None
    if first_safe:
        tool = {"role": "tool", "tool_call_id": calls[0]["id"],
                "content": json.dumps({"resourceType": "Patient", "id": "demo-001"})}
        second = run("l2-second", [*messages, {"role": "assistant", "content": choice.get("content") or "",
                                             "tool_calls": calls}, tool], 512, 120, thinking_off=False)
    warm = run("l1-budget", [{"role": "system", "content": ROLE},
              {"role": "user", "content": "Call read_patient for synthetic patient demo-001."}], 96, 10)
    second_choice = (second or {}).get("response", {}).get("choices", [{}])[0].get("message", {})
    print(json.dumps({"l2_native_call_and_id": first_safe, "l2_reinjection_http": (second or {}).get("http"),
                      "l2_terminal_expected_id": "demo-001" in (second_choice.get("content") or "")
                      and not second_choice.get("tool_calls"),
                      "l1_budget_http": warm.get("http"), "l1_budget_error": warm.get("error_class")}))


if __name__ == "__main__":
    main()
