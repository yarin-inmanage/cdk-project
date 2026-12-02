# books-store

Onboarding example project: one AWS Lambda behind API Gateway, built with AWS CDK (Python 3.11), reading books from MySQL.

The project has a single read-only endpoint. Study it end to end before adding your own.

## The endpoint

| Method | URL | Result |
|--------|-----|--------|
| GET | `/api/website/1.0/book` | List of all books |
| GET | `/api/website/1.0/book/{id}` | One book, or 404 |
| POST / PUT / DELETE | `/api/website/1.0/book` | 405 Method not allowed |

## Request flow

```
API Gateway
  -> api/books/lambdas/Books.py          Entry point: builds Database -> BooksManager -> BooksHandler
    -> handlers/BooksHandler.py          read(): reads the request, builds the response
      -> managers/BooksManager.py        SQL queries, returns Book entities
        -> shared/.../Database.py        MySQL connection pool
```

Read the files in that order. Each layer has one job:

| Layer | File | Responsibility |
|-------|------|----------------|
| Lambda entry point | `api/books/lambdas/Books.py` | Wires the objects together, exposes `handler(event, context)` |
| Handler | `api/books/handlers/BooksHandler.py` | HTTP only: parse the request, choose the status code |
| Manager | `api/books/managers/BooksManager.py` | Business logic and SQL. No HTTP knowledge |
| Entity | `api/books/entities/Book.py` | `from_row()` (DB row to object), `to_dict()` (object to JSON) |
| CDK stack | `api/books/BooksStack.py` | Creates the Lambda and registers its routes |

## How routes are registered

- `RootStack.py` creates one `ApiGatewayConstruct` (`infrastructure/ApiStack.py`) and passes it to each service stack as `api_construct`.
- `api_construct.get_platform_version_resource(Platform.WEBSITE, "1.0")` returns the shared `/api/website/1.0` node. It is cached, so several services can share the same prefix.
- Each service stack declares `SUPPORTED_PLATFORMS` and creates its routes inside its own nested stack with `add_route()` (`infrastructure/ApiRoute.py`). This keeps the root stack under CloudFormation's 500-resource limit.
- A child route such as `{id}` must also be created with `add_route()` (passing the parent route), otherwise it has no Lambda permission and returns 500.

## Shared layer (`shared/python/shared/`)

Deployed as a Lambda layer, so every Lambda can `import shared.*`.

- `handlers/BaseCRUDHandler.py`: routes `httpMethod` to `read/create/update/delete` and maps errors to responses (`BadRequestError` gives 400, `DatabaseError` and anything unexpected give 500 with a generic message).
- `utils/Response.py`: builds API Gateway response dicts.
- `utils/HttpStatus.py`: enum of HTTP status codes. Use it instead of writing numbers like `404` in code.
- `utils/Database.py`: MySQL connection pool with `fetch_all`, `fetch_one`, `execute`, `execute_update`.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows PowerShell
pip install -r requirements.txt
```

The Lambda layer dependencies (e.g. the MySQL driver) are listed in `shared/python/requirements.txt`. You do not install them by hand: `cdk synth` builds the layer with `pip install` (Linux wheels, Python 3.11) via `infrastructure/SharedLayerBundling.py`, and falls back to Docker if that fails. To add a dependency, add it to that file and run `cdk synth` again. If you change the bundling logic itself, bump `BUNDLING_VERSION` in `SharedLayerBundling.py`, because the layer hash covers files only.

Create a `.env` file in the project root:

```
DB_HOST=
DB_PORT=
DB_USER=
DB_PASSWORD=
DB_NAME=
```

Never commit `.env`. It is already in `.gitignore`.

## Commands

```bash
cdk synth       # validate the CDK app without deploying
cdk diff        # preview what a deploy would change
cdk deploy      # deploy
```

`cdk synth` is the quickest way to catch import errors and CDK mistakes.

## Local invocation

Sample events are in `api/books/events/` (`get_books.json`, `get_book.json`). `invoke.py` is an interactive runner that invokes the Lambda locally through SAM using those events. It needs Docker and SAM CLI.

To edit, save, duplicate, delete, and run API Gateway event JSON in a browser, start the local event editor:

```bash
cdk synth
python ui/local_ui.py
```

Open `http://127.0.0.1:8765`. The editor runs `sam local invoke` against the project's local Lambda code; it does not call a deployed API. Docker and the AWS SAM CLI are required. The browser keeps the last ten run results in its local storage. Events using `POST`, `PUT`, `PATCH`, or `DELETE` ask for confirmation because they may change local database data. Set the database values in `.env` before running events that need MySQL.

## Things to know

- `.env` uses `DB_NAME`, but `Database.py` reads `DB_DATABASE`. `invoke.py` maps one to the other for local runs. In a deployed Lambda the variable must be named `DB_DATABASE`.
- `tb_books` columns: `id`, `title`, `author`, `publication_year`, `price`, `last_update`.

## Adding a new endpoint

1. Copy `api/books/` to `api/<name>/` and rename the files and classes.
2. Change the entity fields, the SQL in the manager and the route name in the stack.
3. Register the new stack in `RootStack.py`, passing `api_construct`.
4. Run `cdk synth`.
