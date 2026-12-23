# Deployment Guide

## Current state

No public hosting account, production database, domain, or live URL is configured. The private GitHub repository contains the source, but the app has not been deployed. MySQL was not tested; the automated suite and migration checks use SQLite.

## Local setup

1. Create and activate Python 3.12 virtual environment.
2. Install `requirements.txt`.
3. Create a private `.env` with `FLASK_SECRET_KEY`, `DATABASE_URL`, and `FLASK_DEBUG=1` for local development. Never commit `.env`.
4. Run `flask --app app:create_app db upgrade` and `flask --app app:create_app sync-model`.
5. Run `flask --app app:create_app create-admin` to create an administrator from an interactive prompt.
6. Start local development with `flask --app app:create_app run --debug`.

SQLite is the default for development. To use MySQL, create a dedicated `upi_shield` database and an app account with privileges only on that database. Do not connect as root. Set `DATABASE_URL` to a `mysql+pymysql` URL and percent-encode reserved password characters. Run migrations and test `/healthz`, registration, transaction analysis, history, alerts, analytics, CSV ownership, and admin authorization before accepting the configuration.

## Production configuration

- Use an external managed database with backups, private network access where available, and a least-privilege app user.
- Set a strong `FLASK_SECRET_KEY` in the host's secret manager, `FLASK_DEBUG=0`, and `SESSION_COOKIE_SECURE=1` behind HTTPS.
- Set `DATABASE_URL` in the host environment. Do not upload `.env` or credentials.
- Install the pinned project requirements and run `flask --app app:create_app db upgrade` as a release step.
- Register model metadata with `flask --app app:create_app sync-model` after migrations.
- Run the WSGI application, not Flask's development server:

  ```powershell
  waitress-serve --host=0.0.0.0 --port=8080 --call app:create_app
  ```

- Configure the platform health check to `GET /healthz`; it returns HTTP 200 only when the database can answer a query.
- Forward application logs to the hosting platform. Do not log passwords, complete database URLs, or user transaction details.
- Verify login, logout, CSRF, transaction inference, persistence, alerts, histories, analytics, CSV scope, and admin restrictions through the public URL.

The command above requires Waitress, which is included in `requirements.txt` for a portable WSGI server. The public server should terminate HTTPS and set secure cookies. No live provider has been selected or verified.

## Platform selection reviewed 2026-12-23

| Provider | Current free option | Fit for this project |
|---|---|---|
| Railway | The Free plan includes $5 of monthly usage, no credit card, up to 0.5 GB RAM per service and a 0.5 GB volume. Container services sleep after 5–10 minutes without outbound traffic. MySQL is available as a one-click single-node database. When credits run out, services stop until the next cycle. | Best fit for an academic demo that must use MySQL and stay within a hard free usage cap. A web service and MySQL database use separate services; no free-plan backup schedule or uptime SLA is promised. See [Railway Free plan](https://docs.railway.com/pricing/free-plan), [MySQL](https://docs.railway.com/databases/mysql), and [backups](https://docs.railway.com/volumes/backups). |
| Render | Free web service is available; local filesystem data is ephemeral. Free Postgres is limited and expires after 30 days. | Not suitable for the required durable MySQL database on the free tier. See [Render free deployment limits](https://render.com/docs/free). |
| PythonAnywhere | New free accounts no longer include MySQL; MySQL requires a paid Developer account listed at $10/month. | Do not use without explicit paid-service approval. See [free account features](https://help.pythonanywhere.com/pages/FreeAccountsFeatures) and [pricing](https://www.pythonanywhere.com/pricing/). |

Recommendation: Railway Free for a temporary academic demonstration, with a low-traffic expectation and the understanding that both services may sleep and the app will stop when its monthly credits are exhausted. This is not a production reliability recommendation. No provider account has been created or connected. Do not upgrade or activate a paid plan without the user's authorization. Do not treat the local Windows MySQL service as a public database.

### Railway setup plan

After GitHub and Railway accounts are available:

1. Create a Railway project from the UPI Shield GitHub repository and add a MySQL service from Railway's database menu.
2. Add an app service from the same repository. Railway's MySQL template exposes `MYSQL_URL`; set the app service's `DATABASE_URL` to the private service reference `${{MySQL.MYSQL_URL}}` if the database service is named `MySQL`. `config.py` converts the generic `mysql://` scheme to the installed PyMySQL driver.
3. Add `FLASK_SECRET_KEY` as a generated private value, `FLASK_DEBUG=0`, and `SESSION_COOKIE_SECURE=1` in Railway's Variables page.
4. In the app service's Start Command setting, run:

   ```sh
   /bin/sh -c 'flask --app app:create_app db upgrade && flask --app app:create_app sync-model && exec waitress-serve --listen=0.0.0.0:$PORT --call app:create_app'
   ```

   This starts the app after applying migrations and registering model metadata. Keep one web replica on the Free plan.
5. Set the health check path to `/healthz`, deploy, and run all public workflow checks in the deployment protocol.

Railway currently recommends its Railpack build/start workflow. Its older `railway.json`/`railway.toml` Config as Code is deprecated and unavailable for new services, so this project does not add one. See [Railway build/start commands](https://docs.railway.com/builds/build-and-start-commands), [service variables](https://docs.railway.com/variables/reference), [health checks](https://docs.railway.com/deployments/healthchecks), and [Config as Code status](https://docs.railway.com/config-as-code).

## GitHub publication gate

Before creating a remote or pushing:

1. Complete the full secret scan and inspect all staged files.
2. Review PaySim CC BY-SA obligations for the model and reports. Attribution is documented. Creative Commons' conservative [AI-training guidance](https://creativecommons.org/wp-content/uploads/2025/05/Using-CC-licensed-Works-for-AI-Training.pdf) recommends that publicly shared models trained on ShareAlike material use the same license, while describing this as a conservative approach.
3. Confirm no raw dataset, local database, `.env`, personal email, or cache is staged.
4. Check whether `UPI-SHIELD` exists on the authenticated account before creating a repository.
5. Keep the repository private until the public-release license review is complete; never overwrite existing history.

Current status: the source is pushed to the [private repository](https://github.com/V1SH47/UPI-SHIELD) on `main`. Public release and live deployment remain pending.

The current `pip-audit` review has one low-severity Pillow advisory open. The vulnerable image operation is not used by this app, but check for the published fix and rerun the audit before deployment.
