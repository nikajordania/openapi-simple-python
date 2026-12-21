# openapi-simple-python

API tests in Python with a **generated API client**.

You do not write HTTP code by hand. OpenAPI Generator reads the OpenAPI spec of a service
and writes a typed Python client for it. The tests call Python methods, not URLs.

```python
person = person_service.get_person_by_id(6)
# Person(name='Nino', lastname='Beridze', group_name='QA', age=30, id=6)
```

## How it works

```
pyproject.toml          hatch_build.py              .venv
(package = spec URL) -> (download spec, generate) -> person_api_client/
        uv sync runs it                                  used by tests/
```

1. `pyproject.toml` lists the clients: one line, **package name = spec URL**.
2. `uv sync` builds this project. The build runs the hook in `hatch_build.py`.
3. The hook downloads the spec to `openapi/<package>.json` (only if the file is missing).
4. The hook runs OpenAPI Generator: `-g python`, `generateSourceCodeOnly=true`.
5. The generated package is installed into `.venv`. It is **not** in the project and **not** in git.
6. When `pyproject.toml`, `hatch_build.py` or `openapi/*.json` changes, `uv sync` generates the client again.

## Project files

| File | What it does |
|---|---|
| `pyproject.toml` | Dependencies, the list of clients, pytest settings, the build setup |
| `hatch_build.py` | Build hook: downloads the spec and runs the generator |
| `openapi/*.json` | Saved specs (created by the first `uv sync`) |
| `tests/logging_client.py` | `LoggingApiClient`: the generated client + a log of every request and response |
| `tests/test_person_service.py` | Tests for the Persons API |
| `SETUP.md` | How to install and run |
| `openapi-generator-python-resources.md` | Links to read more |

## What is generated

One package per client, for example `person_api_client`:

| Part | Files | What it is |
|---|---|---|
| API | `api/person_controller_api.py` | One method per operation: `get_person_by_id()`, `create_person()`, ... |
| Models | `models/person.py` | One pydantic class per schema: `Person` |
| Invoker | `api_client.py`, `configuration.py`, `rest.py` | Sends the HTTP request (urllib3), reads the response |
| Errors | `exceptions.py` | `NotFoundException` for 404, `BadRequestException` for 400, ... |

Every operation has three forms:

| Call | Returns |
|---|---|
| `get_person_by_id(id)` | `Person` |
| `get_person_by_id_with_http_info(id)` | `ApiResponse`: status code, headers, data |
| `get_person_by_id_without_preload_content(id)` | the raw urllib3 response |

## The tests

```python
person_service = PersonControllerApi(LoggingApiClient())

def test_created_person_can_be_read_by_id():
    created = person_service.create_person(Person(name="Nino", lastname="Beridze", group_name="QA", age=30))
    try:
        person = person_service.get_person_by_id(created.id)

        assert_that(person_service.api_client.last_response.status).is_equal_to(200)
        assert_that(person).is_equal_to(Person(id=created.id, name="Nino", lastname="Beridze", group_name="QA", age=30))
    finally:
        person_service.delete_person(created.id)
```

- **Typed data:** requests and responses are pydantic models. A wrong type fails at once.
- **Errors are exceptions:** a 404 raises `NotFoundException`, so a test can use `pytest.raises`.
- **Logging:** `LoggingApiClient` overrides `call_api()`, so every request and response is in the log.
  The `Authorization` header is hidden (`***`).
- **Assertions:** [assertpy](https://github.com/assertpy/assertpy): `assert_that(...)`.
- **Clean data:** each test deletes what it created (`try` / `finally`).

## Add a new API client

1. Add one line to `pyproject.toml`:

   ```toml
   [tool.hatch.build.hooks.custom.clients]
   my_api_client = "http://localhost:9090/v3/api-docs"
   ```

2. Run `uv sync` (the service must be running the first time).
3. Use it in tests: `from my_api_client import ...`

## Quick start

You need Java 25 and uv (Windows, macOS or Linux).

```bash
uv sync           # generate the clients
uv run pytest     # run the tests
```
