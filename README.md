# MiniCRM – Lead Distribution Service

Small FastAPI + SQLite backend that routes leads from multiple sources to human operators using a weighted random
algorithm with load limits.

## Stack & Constraints

- Python 3.10+
- FastAPI (sync)
- SQLAlchemy (sync Session)
- SQLite (file-based)
- Server: `uvicorn app.main:app`
- No async DB/routes; PRAGMA foreign_keys enforced for SQLite.

## Project Layout

```
app/
  main.py           # FastAPI app wiring & table creation
  database.py       # Engine, SessionLocal, Base, FK PRAGMA
  models.py         # SQLAlchemy models
  schemas.py        # Pydantic DTOs
  logic.py          # Weighted operator selection
  routers/
    admin.py        # Operators, Sources, Configs
    leads.py        # Lead registration, list, close interactions
    stats.py        # Aggregated counts
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

SQLite DB file: `minicrm.db` in project root (created automatically).

## Кратко (RU)
- Запуск: `uvicorn app.main:app --host 0.0.0.0 --port 8000` (или `docker run -p 8000:8000 minicrm`).
- Модель данных: Operator (active, load_limit) ←> Source через SourceOperatorConfig (weight>0, уникальная пара, CASCADE), Lead (unique external_id, extra_data JSON), Interaction (lead + source + optional operator, status open/closed).
- Алгоритм распределения: ищем/создаём Lead по `external_id`; считаем текущую нагрузку как число открытых Interaction на оператора; фильтруем неактивных и перегруженных; выбираем `random.choices` по весам из конфигов для данного source; если кандидатов нет — создаём Interaction с `operator_id=null` и всё равно возвращаем 201.

## Data Model (high level)

- Operator: active flag, load_limit.
- Source: unique name.
- SourceOperatorConfig: links source→operator with positive weight; unique per pair.
- Lead: unique `external_id`, optional `extra_data` (stored as JSON).
- Interaction: lead + source + optional operator; status `open|closed`; created_at UTC.

## Routing Algorithm (app/logic.py)

1. Fetch configs for the source.
2. For each operator: skip if inactive; compute current load = count of open interactions; skip if at/over load_limit.
3. If candidates exist, pick one via `random.choices(population, weights, k=1)` using config weights.
4. If none, return `None` (fallback to unassigned interaction).

Load definition: number of `Interaction` rows with matching operator_id and `status='open'`.

## API Surface

- `POST /admin/operators` create; `GET /admin/operators` list; `PATCH /admin/operators/{id}` toggle active/load_limit.
- `POST /admin/sources` create; `PATCH /admin/sources/{id}` rename; `DELETE /admin/sources/{id}` delete.
- `POST /admin/config` create source↔operator weight link; `PATCH /admin/config/{id}` update weight;
  `DELETE /admin/config/{id}` delete.
- `POST /leads/register` register or find Lead by `external_id`, run routing, create Interaction (operator_id nullable),
  return 201.
- `GET /leads` list leads with interactions.
- `PATCH /leads/interactions/{id}` set status='closed'.
- `GET /stats` aggregated counts by operator_id + source_id with `open_count` and `total_count`.

## Fallback & Unassigned Leads

If routing returns no candidate, the registration still records an Interaction with `operator_id=null`, `status='open'`,
and responds 201. These appear in stats grouped with `operator_id=null`.

## Testing

Unit tests for routing logic live in `tests/test_logic.py` (in-memory SQLite). Run:

```bash
pytest -q
```

End-to-end smoke: `./qa_walkthrough.sh` (uses Docker image `minicrm` on host port 8001 via httpie + jq).

## Notes on Constraints

- Foreign keys are enforced via PRAGMA on connect.
- Unique constraints: Lead.external_id, Source name, SourceOperatorConfig (source_id, operator_id).
- Weights must be >0 (validated by Pydantic and DB CheckConstraint).
- Concurrency: slight over-assignment is acceptable for this exercise; no locking added.

## Example Lead Registration

Request:

```json
{
  "external_id": "lead-123",
  "source_id": 1,
  "extra_data": {
    "plan": "pro"
  }
}
```

Response (assigned):

```json
{
  "interaction": {
    "id": 10,
    "lead_id": 5,
    "source_id": 1,
    "operator_id": 2,
    "status": "open",
    "created_at": "..."
  },
  "lead": {
    "id": 5,
    "external_id": "lead-123",
    "extra_data": {
      "plan": "pro"
    },
    "interactions": []
  }
}
```

If unassigned, `operator_id` is `null` with status `open` and still HTTP 201.

## Docker (verified build)

```Dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build/run:

```bash
docker build -t minicrm .
docker run -p 8000:8000 minicrm
```

Docker image build was verified locally on 2025-11-25; run with the command above to expose port 8000.

docker-compose (with persistent sqlite file) — requires Docker Compose v2; if v1 errors, use `docker run` above:

```bash
docker-compose up --build
```
