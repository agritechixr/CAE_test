# Deployment, backups and beta launch

The production stack runs on one Linux VPS with Docker:

```
Internet ──443──▶ Caddy (HTTPS, automatic certificates)
                    ├── /api/*  ──▶ backend  (FastAPI, 3 worker processes)
                    └── /*      ──▶ frontend (Next.js)
                 backend ──▶ db (PostgreSQL 16, not reachable from outside)
                 backup  ──▶ daily pg_dump + app data → ./backups
```

Files: [`docker-compose.prod.yml`](../docker-compose.prod.yml) and the [`deploy/`](../deploy) folder.

## 1. Server

- **Size:** 2 vCPU, 4 GB RAM, 40 GB SSD is enough for the beta (the load test below ran
  500 students starting a test at the same moment on a laptop). Ubuntu 24.04 LTS.
  Any provider works; pick a region in India (Mumbai/Bengaluru) for students' latency.
- Create a non-root user with sudo and SSH keys; turn off password SSH login.
- Firewall: allow only 22, 80, 443.

```bash
sudo ufw allow OpenSSH && sudo ufw allow 80 && sudo ufw allow 443/tcp && sudo ufw allow 443/udp && sudo ufw enable
# Docker Engine + compose plugin: https://docs.docker.com/engine/install/ubuntu/
sudo apt install -y unattended-upgrades   # security updates
```

## 2. Domain and HTTPS

1. Buy the domain, then in its DNS add an **A record** `@ → <server IP>` and `www → <server IP>`
   (and AAAA records if the server has IPv6).
2. Wait until `ping yourdomain.in` shows the server IP. Caddy then gets the Let's Encrypt
   certificate by itself on first start and renews it automatically. `www.` redirects to the bare domain.

## 3. Configure

```bash
git clone https://github.com/agritechixr/CAE_test.git exam && cd exam
cp deploy/stack.env.example deploy/stack.env        # DOMAIN, ACME_EMAIL, POSTGRES_PASSWORD
cp deploy/backend.env.example deploy/backend.env    # SECRET_KEY, SMTP, Razorpay
chmod 600 deploy/*.env
```

Both filled files are git-ignored. Generate secrets with
`python3 -c "import secrets; print(secrets.token_urlsafe(48))"`.

The API refuses to start in production if `SECRET_KEY` is weak, OTPs would only be printed
to the log, SMTP is missing, or payments are not real Razorpay with all three keys.

### OTP email (SMTP)

Any SMTP provider works. With Google Workspace or Gmail: turn on 2-step verification, create an
**app password**, then `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_USERNAME=<address>`,
`SMTP_PASSWORD=<app password>`. Gmail allows about 500 emails a day. For more, use Amazon SES,
Brevo or Zoho ZeptoMail, and set SPF/DKIM for the domain so codes don't land in spam.
Students who log in with their mobile number get the code at their registered email until an
SMS provider is added.

### Razorpay

1. Razorpay Dashboard → complete KYC (needed for live payments).
2. **API keys:** start with Test Mode keys (`rzp_test_…`) for the dry run, then switch to Live keys.
3. **Webhook:** Settings → Webhooks → Add:
   URL `https://<DOMAIN>/api/v1/payments/razorpay/webhook`, a secret of your choice (put the
   same value in `RAZORPAY_WEBHOOK_SECRET`), events `payment.captured`, `payment.failed`,
   `order.paid`, `refund.processed`.
4. Access is granted only after the server verifies the payment signature and fetches the
   payment from Razorpay (right order, amount, captured). The webhook grants it if the student
   closes the browser right after paying. Refunds made in the dashboard remove access.

### Documents (optional Google Drive)

Leave `DOCUMENTS_STORAGE=local` to keep documents in the app data volume (it is backed up).
For Google Drive, follow [google-drive-storage.md](google-drive-storage.md), publish the
OAuth app (otherwise the token expires every 7 days), then copy the token into the volume:

```bash
docker compose -f docker-compose.prod.yml --env-file deploy/stack.env run --rm --no-deps \
  -v "$PWD/backend/data:/in:ro" --entrypoint sh backend -c "cp /in/gdrive_token.json /app/data/"
```

## 4. Start

```bash
docker compose -f docker-compose.prod.yml --env-file deploy/stack.env up -d --build
docker compose -f docker-compose.prod.yml --env-file deploy/stack.env logs -f backend caddy
```

On start the backend applies database migrations and the catalogue seed (exams, syllabus,
marking schemes; safe to repeat). Then:

```bash
python3 deploy/smoke_test.py https://<DOMAIN>       # all checks must pass
```

Create the first admin: sign up on the site, then

```bash
docker compose -f docker-compose.prod.yml --env-file deploy/stack.env exec backend \
  python -m app.auth.manage make-admin you@example.com
```

**Updating** to a new version: `git pull` then the same `up -d --build`. Migrations run automatically.

## 5. Backups

- The `backup` service runs [`deploy/backup.sh`](../deploy/backup.sh) every day at
  `BACKUP_HOUR` (server time). It writes `backups/db-<time>.dump` (PostgreSQL, custom format,
  checked readable) and `backups/appdata-<time>.tar.gz` (accounts CSV, audit log, question
  images, documents, Drive token), and keeps `BACKUP_KEEP_DAYS` days.
- Run one now:
  `docker compose -f docker-compose.prod.yml --env-file deploy/stack.env exec backup sh /backup.sh`
- **Copy backups off the server.** A backup on the same disk does not survive losing the
  server. For example, a nightly cron on your own computer:
  `rsync -a user@server:exam/backups/ ~/exam-backups/`, or `rclone` to cloud storage.
  `appdata` contains personal data and password hashes, so keep the copies private.
- **Restore** (tested: a dump restored into a fresh database gave identical row counts):
  `deploy/restore.sh backups/db-….dump [backups/appdata-….tar.gz]`. It restores into a new
  database first and swaps only on success. The old database is kept as `agri_before_restore_<time>`.
- Practise a restore once before launch, on a second small server.

## 6. Security measures in place

| Area | What is done |
| --- | --- |
| Transport | HTTPS only (Caddy), HSTS, HTTP → HTTPS redirect |
| Network | Only Caddy is published; PostgreSQL and the API are internal to Docker |
| Login | OTP (hashed, 5 min, 5 tries, resend cooldown, 5 per 15 min per account), HTTP-only signed cookie, `Secure` in production, session revoked on password change |
| Abuse | Per-IP rate limits on login/OTP, orders and payments, test starts, uploads (429 + Retry-After) |
| Access | Every non-public API route needs a login, every `/admin` route needs an admin (automated tests walk all routes) |
| Payments | Signature + server-side payment fetch + amount check; webhook signature; idempotent orders; fake gateway impossible in production |
| Headers | CSP (own scripts + Razorpay only), `X-Frame-Options: DENY`, `nosniff`, referrer policy, no `X-Powered-By`; API responses `no-store` |
| Secrets | Not in the repository or images (`.dockerignore`), env files `chmod 600`; API docs hidden in production |
| Dependencies | `pip-audit`: no known issues. `npm audit`: PostCSS advisories via Next.js 15 (build-time only, our own CSS); fixed by moving to Next.js 16 (open item) |

## 7. Load test

[`loadtest/exam_rush.py`](../loadtest/exam_rush.py) simulates many students who all start the
same test at the same moment, autosave five times and submit. Run it against a staging copy
in development mode (it logs in with the development OTP), never the live site.

Results on a 10-core laptop (API with 4 workers, PostgreSQL and the load generator on the same machine):

| Students at once | Finished | Server errors | Start test p50 / p95 | Autosave p50 / p95 | Submit p50 / p95 |
| --- | --- | --- | --- | --- | --- |
| 200 | 200 | 0 | 0.65 s / 0.80 s | 15 ms / 0.41 s | 0.26 s / 0.85 s |
| 500 | 500 | 0 | 0.80 s / 0.88 s | 7 ms / 0.38 s | 0.25 s / 0.56 s |
| 1000 | 640 connected, 640 finished | 0 | 0.87 s / 1.07 s | 33 ms / 0.97 s | 0.66 s / 1.40 s |

At 1000, 360 connections were refused by macOS's listen queue (128) before reaching the API;
Linux allows 4096 and Caddy keeps connections open, so this does not apply on the server.

The first runs found three problems, all fixed:
1. **Deadlock under a burst.** Request threads waited for database connections that
   were only returned by request clean-ups waiting for a thread, so requests timed out after 30 s.
   Fixed: request concurrency is limited to the connection pool, and sessions close on the event loop.
2. **Accounts file parsed on every request.** It is now cached until the file changes.
3. **Result page loaded every student's answers.** Statistics are now added up by the database.

Also fixed for production: pending OTPs were kept in each worker's memory, so an OTP issued by
one worker failed on another. They now live in a shared, locked file.

## 8. Beta launch checklist

- [ ] VPS up, firewall on, domain resolves, `smoke_test.py` passes over HTTPS
- [ ] `deploy/backend.env`: strong `SECRET_KEY`, SMTP tested (log in with email **and** with mobile number)
- [ ] Razorpay **test mode**: buy a series with a test card/UPI, confirm access, refund it in the dashboard, confirm access ends; webhook deliveries show 200
- [ ] First admin created; exam patterns checked against the latest official notifications (they are marked *unverified*)
- [ ] Question bank: enough reviewed questions per exam; tests built, checked by a second person, published
- [ ] At least one **free demo test** per exam, and test series with prices and validity
- [ ] A coupon for beta students (for example 100% off for invited testers, or a launch discount)
- [ ] Backup ran, copied off the server, and a restore practised on a spare server
- [ ] Switch Razorpay to **live keys**, then make one real low-value purchase and refund it
- [ ] Privacy policy, terms, and refund policy pages linked in the footer (Razorpay requires them)
- [ ] Invite a small group (20–50 students), collect feedback, watch `docker compose logs` and the Sales page
- [ ] Decide the support channel (email/WhatsApp) and show it on the purchases page
