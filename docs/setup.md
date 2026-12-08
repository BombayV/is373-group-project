# Source Desk setup and access

The app is hosted at https://portfolio.bombayv.com/team/ through a scoped Traefik file-provider route. The existing portfolio remains the root route. PostgreSQL/pgvector and the app use their own private network and persistent database volume. No database port is published.

The runtime uses FastAPI 0.162.0, httpx 0.28.1, uvicorn 0.54.0, psycopg 3.3.9, PostgreSQL 16 with pgvector, Jina jina-embeddings-v5-text-nano (768 dimensions), and Groq openai/gpt-oss-20b. Deployment records retain the resolved image digests. Existing provider access was reused without enabling paid fallback.

From a trusted server checkout with private `.env` configuration:

1. Run `docker compose up -d db` and wait for database readiness.
2. Run `docker compose build web`, then `docker compose run --rm --no-deps web python manage.py init`.
3. Run `docker compose run --rm --no-deps web python manage.py import` to validate and embed the three source paraphrases. Records have stable IDs and content hashes. The transaction updates source records and withdraws affected published guides when imported content changes.
4. Run `docker compose run --rm --no-deps web python manage.py draft` to generate one clearly labeled AI setup draft.
5. Run `docker compose up -d web`. Install only the scoped `/team` route from the operator-reviewed deployment bundle.
6. Open the Review desk and use the privately provisioned editor account. Open the original source passages, inspect every claim, record a reason, and approve or return. Only approved, current-source guides appear in the public library.

The operator provisions another editor with `python3 scripts/add_editor.py` in a private interactive terminal, then recreates only the app. Account names identify authenticated accounts. They do not verify personal identity or imply learning. The latest editor cannot approve their own content revision. The AI setup draft is labeled as AI-authored and can be reviewed by a human editor.

Private settings include provider keys, a random database password, and salted PBKDF2 editor password hashes. Sessions expire after eight hours and use Secure, HttpOnly, SameSite Strict cookies. Cross-origin writes, public imports, stale review versions, and unknown citations are rejected. Login attempts and generation requests are bounded. Review notes are visible with published guides, so keep personal information out.

Run the workflow tests only against a separate database whose name ends in `_test`. CI does that. Tests use synthetic source and guide fixtures and real PostgreSQL transactions; they establish workflow boundaries rather than model correctness. Live model traces are recorded separately.

A content hash covers the imported paraphrase and metadata. Changes to the original webpage at the same URL still require the human reviewer to reopen and compare that passage. The app does not automatically detect arbitrary upstream webpage edits.
