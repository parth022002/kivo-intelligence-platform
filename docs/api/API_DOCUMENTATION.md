# KIVO — API Documentation (`/api/v1`)

Live OpenAPI docs are served automatically by FastAPI at `http://localhost:8000/docs` and `/api/v1/openapi.json`.

## Standard Error Envelope
```json
{
  "error": {
    "code": "SOURCE_NOT_READY",
    "message": "Human-readable safe description.",
    "correlation_id": "<uuid>",
    "retryable": false,
    "details": {}
  }
}
```

## Release 1 Endpoints
- **Health:** `GET /health`, `GET /health/ready`
- **Users & Privacy:** `GET /users/me`, `PATCH /users/me/preferences`, `POST /users/me/consent`, `GET /privacy/export`, `POST /privacy/deletion-requests`, `GET /privacy/deletion-requests`
- **Workspaces:** `GET /workspaces`, `POST /workspaces`, `GET /workspaces/{id}`, `PATCH /workspaces/{id}`, `DELETE /workspaces/{id}`, `GET /workspaces/{id}/audit-events`
- **Knowledge Vault:** `GET /sources`, `POST /sources/upload-url`, `POST /sources/{id}/complete`, `POST /sources/direct-upload`, `GET /sources/{id}`, `GET /sources/{id}/segments`, `GET /sources/{id}/download-url`, `DELETE /sources/{id}`, `GET /jobs/{id}`, `POST /vault/search`
- **Evidence:** `GET /evidence/segments/{id}`, `POST /evidence/claims`, `GET /evidence/claims/{id}`
- **Learn Studio:** `GET /subjects`, `POST /subjects`, `GET /subjects/{id}`, `POST /subjects/{id}/topics`, `POST /subjects/{id}/topic-map/generate`, `PATCH /topics/{id}`, `DELETE /topics/{id}`, `GET /subjects/{id}/plan`, `GET /subjects/{id}/progress`, `POST /subjects/{id}/diagnostics`, `POST /diagnostics/{id}/skip`, `POST /learn/tutor/turn`, `GET /learn/tutor/sessions`, `POST /learn/practice/generate`, `GET /subjects/{id}/questions`, `POST /questions/{id}/flag`, `POST /learn/attempts`, `GET /learn/misconceptions`, `PATCH /learn/misconceptions/{id}`, `GET /learn/reviews/due`, `POST /learn/reviews/{id}/complete`, `POST /learn/applications`
- **Exports:** `GET /exports`, `POST /exports/download` (`pdf` or `docx`)
