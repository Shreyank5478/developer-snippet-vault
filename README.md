# Developer Snippet Vault

`Python` `Flask` `PostgreSQL` `SQLite` `Alembic` `pytest` `Docker`

Save a command in your browser and retrieve it later from the terminal. Both clients use the same Flask REST API. Each account has its own snippets and a rotatable API key.

[Project walkthrough](https://shreyank-parmar.vercel.app/projects/developer-snippet-vault) · [Open the web app](https://developer-snippet-vault.onrender.com/app) · [Check the API](https://developer-snippet-vault.onrender.com/) · [Read the tests](tests/)

The hosted app can take a minute to wake up. Try it with a sample command like `git status`. Save the API key when it appears and keep it private.

![Saving a Git command and editing it without creating a duplicate](docs/edit-snippet.gif)

## [Playwright browser automation](qa/)

Six Chromium tests exercise account switching, editing, deletion, sign-out and mobile rendering against the real Flask app. [Test scenarios and setup](qa/) · [Browser checks](qa/browser_checks.py)

## What the 25 API and CLI tests cover

- [Account isolation](tests/test_app.py#L137-L160) — a second account sees an empty list and receives a 404 when it tries to delete the first account’s snippet. The test checks that the owner's code is still there.
- [Editing](tests/test_app.py#L250-L275) — repeating a PUT preserves the ID and indentation. Invalid or unauthorized changes leave the original record intact.
- [Command line](tests/test_cli.py) — the tests cover configuration, piped input, filtering, editing and deletion.

## Features

- REST API for creating, listing, editing and deleting snippets
- API-key authentication with per-user ownership
- PostgreSQL support for deployed environments
- SQLite fallback for local development
- Alembic migrations for controlled schema changes
- Plain HTML, CSS, and JavaScript web UI
- `snip` CLI for terminal use
- Docker and Gunicorn deployment

## Why I changed the storage and authentication

The first version kept snippets in memory, which meant a restart erased
everything. That was replaced with SQLite, then moved to PostgreSQL for the
deployed application. PostgreSQL is a better fit for multiple users and
concurrent requests, and Neon keeps the database independent from Render's
temporary service filesystem.

Authentication was added because an open snippet API would let any user read
or delete anyone else's data. API keys are stored as hashes, and the raw key is
shown only when the account is created or the key is rotated.

The web UI and CLI were added so the service can be used without writing curl
commands for every operation.

## Running locally

Use Python 3.10 or newer. Run these commands from the repository root.

**Windows PowerShell**

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**macOS or Linux**

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

The default local database is `data/snippets.db`. Apply the schema before
starting the server:

```bash
alembic upgrade head
python app.py
```

The API is available at `http://127.0.0.1:5000` and the web UI is at:

```text
http://127.0.0.1:5000/app
```

## Web UI

Open `/app` in a browser. You can either paste an existing API key or create a
new account. A new key is displayed once, so save it before leaving the page.

The UI supports:

- Creating an account
- Signing in and signing out
- Adding and editing snippets
- Viewing your snippets
- Copying code
- Deleting snippets

## CLI

Install the project in editable mode:

```bash
pip install -e .
```

Configure the server and API key:

```bash
snip config set-url http://127.0.0.1:5000
snip config set-key <your-api-key>
```

Use the commands:

```bash
snip add "Hello World" -c python
echo "print('hello')" | snip add "Hello World" -c python
snip list
snip list -c python
# Replace 1 with an ID from snip list
echo "print('updated')" | snip update 1 "Updated example" -c python
snip rm 1
```

The CLI stores its settings in `~/.snippet-vault/config.json`.

## API

### Health check

```http
GET /
```

### Create a user

```bash
curl -X POST http://127.0.0.1:5000/users \
  -H "Content-Type: application/json" \
  -d '{"name":"Your Name"}'
```

The response contains the API key. The server does not provide it again later.

### Create a snippet

```bash
curl -X POST http://127.0.0.1:5000/snippets \
  -H "Authorization: Bearer <api-key>" \
  -H "Content-Type: application/json" \
  -d '{"title":"Hello World","code":"print(1)","category":"python"}'
```

### List snippets

```bash
curl http://127.0.0.1:5000/snippets \
  -H "Authorization: Bearer <api-key>"
```

### Replace a snippet

In the browser, choose **Edit**, change the fields and select **Save changes**.
**Cancel edit** discards the draft. In the CLI, use the ID returned by `snip list`:

```bash
printf 'git status -sb' | snip update 7 "Short status" -c git
```

The API requires all three fields. A successful replacement keeps the same ID.
Invalid input returns 400, missing credentials return 401, and missing or unowned IDs return 404.

```bash
curl -X PUT http://127.0.0.1:5000/snippets/7 -H "Authorization: Bearer $API_KEY" -H "Content-Type: application/json" -d '{"title":"Short status","code":"git status -sb","category":"git"}'
```

### Delete a snippet

Replace 7 with the ID of a snippet you want to delete.

```bash
curl -X DELETE http://127.0.0.1:5000/snippets/7 \
  -H "Authorization: Bearer <api-key>"
```

### Rotate an API key

```bash
curl -X POST http://127.0.0.1:5000/users/me/rotate-key \
  -H "Authorization: Bearer <current-api-key>"
```

Rotating a key invalidates the old one immediately. Save the new key from the
response.

## Database Configuration

The application uses PostgreSQL when `DATABASE_URL` is set. This is the
recommended configuration for Render and Neon:

```text
DATABASE_URL=<Neon PostgreSQL connection string>
```

Do not commit the connection string or put it in chat. Add it as a secret in
Render's environment settings.

When `DATABASE_URL` is not set, the app uses local SQLite:

```text
DATABASE_PATH=data/snippets.db
```

Run migrations with:

```bash
alembic upgrade head
```

The migrations create the schema, remove pre-authentication snippets that have
no owner, and require every new snippet to belong to a user. The orphan cleanup
is a migration step, not something that runs on every application request.

## Environment Variables

- `DATABASE_URL`: PostgreSQL connection string; preferred for deployment
- `DATABASE_PATH`: SQLite file path used when `DATABASE_URL` is absent
- `PORT`: server port, default `5000`
- `MAX_CONTENT_LENGTH`: maximum request size in bytes, default `1048576`
- `CORS_ORIGINS`: comma-separated allowed origins; defaults to `*` for now

For production, set `CORS_ORIGINS` to the exact origins that should call the
API and use rate limiting for the public `POST /users` endpoint.

## Docker and Render

Build and run locally:

```bash
docker build -t developer-snippet-vault .
docker run -p 5000:5000 developer-snippet-vault
```

The container runs `alembic upgrade head` before starting Gunicorn. On Render,
set `DATABASE_URL` to the Neon connection string and deploy the branch that
contains the migrations. Do not rely on a local SQLite file for deployed data.

Note: on free-tier hosting, both the web service and database may take up to a
minute to respond after a period of inactivity.

Once `DATABASE_URL` is configured and the service is deployed, the UI is
available at:

```text
https://developer-snippet-vault.onrender.com/app
```

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for
more details.

## Testing

Install development dependencies and run the full suite:

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest tests -q
```

The smoke test expects a running server:

```bash
python test_api.py https://developer-snippet-vault.onrender.com
```
