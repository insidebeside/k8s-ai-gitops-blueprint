# Cabinet API Contract

This document defines the API contract for the initial version of the AI Platform Cabinet API.

## Base URL
The API runs on port 8080.

## Endpoints

### GET `/`
Root endpoint returning service identity.
**Response:**
```json
{
  "service": "cabinet-api",
  "status": "ok"
}
```

### GET `/version`
Version endpoint returning build information.
**Response:**
```json
{
  "version": "0.1.0",
  "stage": "stage29-minimal-real-cabinet-api"
}
```

*Note: This is a minimal contract for Stage 29. Future stages will introduce business endpoints.*
