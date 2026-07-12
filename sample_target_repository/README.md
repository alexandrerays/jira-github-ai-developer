# Sample Customer API

A simple FastAPI application used as the target repository for the Jira-to-GitHub AI Developer demonstrations.

## Endpoints

- `GET /health` — Health check
- `GET /customers/` — List all customers
- `GET /customers/{customer_id}` — Get a customer by ID
- `POST /customers/` — Create a new customer
- `DELETE /customers/{customer_id}` — Delete a customer

## Conventions

- Use FastAPI with type hints.
- Use Pydantic models for request/response.
- Return appropriate HTTP status codes.
- Include tests for all endpoints.
- Use ruff for linting.

## Running

```bash
pip install fastapi uvicorn pytest httpx ruff
uvicorn app.main:app --reload
```

## Testing

```bash
pytest
ruff check .
```
