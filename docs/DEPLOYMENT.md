# Deployment (plan)

- Linux VPS: Nginx serves the static SPA and proxies `/api` to Gunicorn; PostgreSQL; TLS. Docker Compose for dev and prod.
- Nightly database backup stored off the server, with a restore rehearsal before release.
- Service worker: precache shell and assets; `/api` is network-only and never cached; prompt before applying an update. Disabled inside the Android app.
- Android: signing key held by the owner, never committed, backed up offline.

Open items: hosting location and reachability from Iranian mobile networks; domain; Myket publishing requirements (check current developer terms, including any identity or payment-related obligations).

## Backend configuration (FND-01)
Variables are listed in `.env.example`. Debug is off unless set. With debug off, HTTP redirects to HTTPS, so Nginx must send `X-Forwarded-Proto` and must strip any client-supplied value. A WSGI server (Gunicorn) is added with the deployment work.
