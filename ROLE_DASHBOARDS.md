# Landlord and renter dashboards

The home page offers separate landlord and renter sign-in links. Each account
opens its own dashboard after sign-in. Signing in as another role ends the
previous role's session.

## Landlords

Use Landlord login to sign in or create a landlord account. The dashboard
provides listing management, applications, nearby requests, negotiations,
availability, viewing schedules, and income and tenancy links.

## Renters

Use Renter login to sign in or create a renter account. The dashboard shows
applications, room requests, offers, saved searches, viewing schedules and
tenancy links. Applying or requesting a room requires a renter account.

Existing applications and requests are matched to the renter's account email.
Previous browser-only profiles do not sign you in. Register using the email
used for those records.

## Running locally

Install dependencies with `python -m pip install -r requirements.txt`, then
run `python app.py` and open http://127.0.0.1:5000.

To enable the optional demo landlord on a fresh database, set
`TANSTAR_SEED_EXAMPLES=1` before starting. The demo credentials are
`demo@tanstarsafehousing.co.zw` and `demo1234`. Keep demo seeding disabled
for real deployments.

Run `python test_role_dashboards.py`, `python test_search_alerts.py` and
`python test_connected.py` for local tests.

## Deployment notes

Back up the database and uploads before upgrading. The renter account table
is created automatically. Set a stable, random `TANSTAR_SECRET_KEY` across
web workers and restarts. Without it, the app generates a temporary key at
startup and existing sessions become invalid. The Render blueprint generates
a key for new deployments.

Email ownership verification and password recovery are still needed before
using renter registration with real private records. An unverified account
can currently claim records associated with its supplied email. Add verified
email onboarding and a controlled legacy-account migration before production.
