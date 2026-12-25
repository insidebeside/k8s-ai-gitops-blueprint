# Hard Rules

1. GitOps is production authority.
2. No Service named `vllm`.
3. Use `llm-api` for vLLM service.
4. Infrastructure policies must not know business intent labels.
5. PostgreSQL/MinIO are source of truth.
6. Qdrant is derived index.
7. External fallback must pass Semantic Integrity Gate and CRM Write Gate.
8. P5 blocked fallback must trigger business-continuity actions.
