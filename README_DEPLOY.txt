ShadowXcheatZz Dashboard – Updated Flask package

FILES
- app.py: Flask application and embedded dashboard UI
- requirements.txt: Flask and Gunicorn dependencies
- Procfile: production web process command

DEPLOY
1. Upload/extract these four files into the project root.
2. Install dependencies with: pip install -r requirements.txt
3. Start locally with: python app.py
4. On a Procfile-compatible host, the web process is started with Gunicorn automatically.

FIRST ADMIN
For a brand-new database, set ADMIN_USER and ADMIN_PASS as environment variables before the first start.
ADMIN_PASS should be at least 6 characters. Existing admin accounts in an existing database are not overwritten by these variables.

DATABASE / STORAGE NOTE
The app uses SQLite in DB_PATH (defaults to dashboard.db). Payment screenshots and uploaded download files are stored inside that database and included in admin backup/restore. Keep the database on persistent storage and download backups regularly.
Heroku dyno filesystems are ephemeral. This SQLite package can run there, but its local database can be lost on dyno replacement/restart/redeploy. For reliable persistent Heroku data, use an external PostgreSQL database or a host with a persistent disk; this package has not been migrated to PostgreSQL.

FEATURES ADDED
- Reseller wallet top-up requests with payment-method, amount, reference and screenshot upload.
- Admin proof review with approve/reject; approved payments are credited to the reseller wallet and recorded in transactions.
- Customer support ticket inbox and two-way in-dashboard replies.
- Configurable payment instructions and support contact email.
- Admin can create additional admin logins.
- Admin-managed product downloads via external links or uploaded files.
- New items are included in JSON backup/restore.
- The dashboard pages are grouped under Settings; Generate Key remains the main menu item.

SUPPORT EMAIL BEHAVIOUR
The support email is displayed as a mail link. Support form submissions themselves are saved to the in-app admin Support inbox. SMTP delivery is not configured in this package.
