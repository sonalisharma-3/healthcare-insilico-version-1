# MedGemma 2 LiteRT-LM loopback tool round trip

This example exercises the OpenAI-compatible LiteRT-LM endpoint with one synthetic tool. It verifies the model's first tool call, retains its ID, sends a dummy result using that ID and checks the second response. It requests a separate 96-token warm smoke test with a 10-second client deadline.

Use LiteRT-LM 0.20.1 on Linux with the bundle `litert-community/medgemma-2-e4b-it-litert-lm` at revision `077ef7b1dcf9f25bc846966d45fbe7f9264a3ddc`. The 4,692,606,976-byte bundle should match SHA-256 `559f7104cf562b26d201019879ab3f122b5566817915bdb3b86099c3e6f4d793`. Import your verified local bundle under `medgemma-2-e4b` in an isolated registry and start LiteRT-LM on a loopback address.

```bash
litert-lm import /path/to/medgemma-2-e4b-it.litertlm medgemma-2-e4b
litert-lm serve --host 127.0.0.1 --port 9379
```

Run from a second terminal with a fresh output prefix in a local writable directory.

```bash
python3 clients/python/litert_tool_roundtrip.py 9379 ./medgemma-l2
```

The tool result contains a dummy Patient resource. Review the three saved HTTP records alongside the printed compatibility summary. The Linux CPU run completed the two-turn exchange with the dummy ID. Under the 10-second deadline the separate warm request timed out. The compatibility result establishes that the endpoint can handle the tool protocol at the wider probe budget. [LiteRT-LM OpenAI server documentation](https://developers.google.com/edge/litert-lm/cli/openai_server)
