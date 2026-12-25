# Health Contract

This document defines the health check endpoints required for Kubernetes probes.

## Endpoints

### GET `/healthz`
Used for Liveness Probe. Returns 200 OK when the application is running.
**Response:**
```json
{
  "status": "healthy"
}
```

### GET `/livez`
Used for Readiness Probe. Returns 200 OK when the application is ready to receive traffic.
**Response:**
```json
{
  "status": "alive"
}
```
