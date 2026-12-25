# Service Contract: cabinet-api

Future activation must preserve the following contract:

- **Service Port**: 8080
- **Target Port**: 8080
- **HTTP**: `200 OK` on `/`
- **Readiness Endpoint**: Planned as `/healthz`
- **Liveness Endpoint**: Planned as `/livez`
- **Forbidden State**: No `llm-api`, `vllm`, `GPU`, or `RuntimeClass` requirements.
