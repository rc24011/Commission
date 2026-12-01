# Lumen Atelier — Phase 2 (Flask + SQLite)

Phase 2 turns the approved mobile-first Phase 1 design into a working Flask application. It keeps the agreed business workflow: **WhatsApp is used for enquiries, price/design discussions and draft feedback; the website is used mainly by the artist to record and track confirmed orders, upload previews/final files and manage the portfolio.**

This project does not use Node.js, React, npm or a frontend build process.

## Technology

- Python 3.10+
- Flask
- Flask-SQLAlchemy / SQLite
- Flask-Login for sessions
- Flask-WTF for CSRF protection
- Werkzeug password hashing
- HTML, Jinja templates, CSS and vanilla JavaScript

## What's functional in Phase 2

### Artist account and access
- Artist account is created through a command-line setup command. Public visitors cannot register as an artist.
- Artist-only pages are protected by role checks.
- Passwords are hashed; raw passwords are never stored.
- Sign-in and sign-out use Flask-Login.

### WhatsApp-first customers and orders
- The artist creates a customer contact after confirming the order in WhatsApp.
- Customer records are matched by normalised international WhatsApp number. One customer may have multiple orders.
- Order number, commission title/type, agreed price, design notes, expected completion date and status are saved in SQLite.
- The artist can search/filter orders and search customer records.
- After creating the first order for a customer without an account, the app creates a random, single-use invitation token that expires after seven days. Only a SHA-256 hash of the token is stored in the database.
- The artist sends the invitation through WhatsApp. The customer creates their own email/password through that link; the artist never handles the password.
- Returning customers who already have an account receive a sign-in link rather than a second account.

### Order progress and private artwork files
- The artist controls order status and can add a customer-visible progress note.
- The artist can upload multiple progress previews. The latest preview appears in the customer's read-only order page; previous previews remain in artist history.
- Draft discussion and revision requests remain on WhatsApp. There are no customer-side draft approval/revision controls or website chat system.
- The artist can upload a final file and mark the order delivered.
- Customer previews and final artwork are stored outside the public `static` folder. Authenticated file routes check the signed-in user's order ownership. Final files can be downloaded by the owning customer.
- Supported preview files: JPG, JPEG, PNG, WebP, GIF. Supported final files: JPG, JPEG, PNG, WebP, PDF, ZIP.

### Portfolio management
- Artist can create, edit, publish/unpublish, feature and delete portfolio entries.
- Supports image files (JPG, JPEG, PNG, WebP, GIF) and process videos (MP4, WebM).
- Video chapter format is one line per timestamp, for example `00:15 Line art` or `02:45 Final details`.
- Published entries appear on the public portfolio. Unpublished media is accessible only to the signed-in artist.
- The original Phase 1 sample artworks and sample process video are seeded into a fresh database.

## Setup on Windows (VS Code)

1. Extract the project folder and open it in VS Code.
2. Open the terminal in the folder containing `run.py`.
3. Create and activate a virtual environment:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt instead:

```bat
.venv\Scripts\activate.bat
```

4. Install Python dependencies:

```powershell
py -m pip install -r requirements.txt
```

5. Create your local environment file and edit it:

```powershell
Copy-Item .env.example .env
```

Set a long random `SECRET_KEY`. Set `STUDIO_WHATSAPP_NUMBER` to the artist's WhatsApp number in international digits only (Malaysia example format: `60123456789`; replace it with the real number). For local testing, `SITE_URL` can remain `http://127.0.0.1:5000` and `COOKIE_SECURE=0`.

6. Create the artist administrator account. The command asks for the email, display name and password; the password is entered securely:

```powershell
py -m flask --app run.py create-artist
```

7. Start the website:

```powershell
py run.py
```

8. Open `http://127.0.0.1:5000`.

Stop Flask with `Ctrl+C`.

## Important routes

| Page | URL |
|---|---|
| Public homepage | `/` |
| Portfolio | `/portfolio` |
| Commission guide | `/commissions` |
| Customer sign-in | `/login` |
| Invitation claim | `/invite/<private-token>` |
| Customer dashboard | `/customer` |
| Artist dashboard | `/studio` |
| Artist orders | `/studio/orders` |
| Create confirmed order | `/studio/orders/new` |
| Artist customers | `/studio/customers` |
| Artist order detail | `/studio/orders/<order-number>` |
| Artist portfolio manager | `/studio/portfolio` |

Customer pages require a customer account. Artist pages require an artist account.

## Database and uploaded file locations

The first run creates the SQLite database automatically:

```text
instance/lumen_atelier.db
```

Uploads are stored separately:

```text
instance/private_uploads/      # customer order previews and final artwork
instance/portfolio_uploads/    # public portfolio images and process videos
```

Do not move private uploads into `app/static`. That would make customer artwork publicly accessible.

**Back up all three locations together** (`lumen_atelier.db`, `private_uploads`, and `portfolio_uploads`). Losing the database also loses the records that associate uploaded files with their orders.

## Security and deployment notes

- Keep `.env` private and do not commit it to Git.
- Before public deployment, set a strong random `SECRET_KEY`, configure `SITE_URL` to the real HTTPS domain and set `COOKIE_SECURE=1`.
- Use HTTPS. Do not expose Flask's debug server to the internet.
- The default SQLite setup is appropriate for initial use and low traffic. For a larger hosted service or multiple app workers, move to PostgreSQL and persistent object storage in a later hardening step.
- The current Phase 2 app uses `db.create_all()` for first-time table creation. It does not automatically migrate an existing database when model columns change. Before schema changes after real customer data is entered, make a backup and add/run a database migration rather than deleting the database.
- Email notifications and WhatsApp API synchronisation are not included. The artist manually sends the invitation link using WhatsApp click-to-chat.
- The app does not collect payment. The price is a record of the agreement made in WhatsApp.

## Phase 2 verification checklist

1. Create an artist account and sign in.
2. Create a confirmed order for a new WhatsApp number.
3. Copy the invitation link and open it in a private/incognito browser window.
4. Claim the invitation with a customer email and password.
5. Confirm the customer sees only their own order.
6. As the artist, upload a preview and change the order status; refresh the customer's page and confirm it updates.
7. Upload a final file and download it from the customer account.
8. Add an image and a process video with chapters to the portfolio; publish them and confirm they appear publicly.
9. Unpublish an entry and confirm a signed-out visitor cannot open its media URL.
10. Create a second customer and verify the first customer's account cannot access the second customer's order or attachment URL.

## Known limitations / next hardening work

- No password reset flow or email delivery yet; customers receive their invitation manually through WhatsApp.
- No automatic WhatsApp message sync or delivery confirmation.
- No payment gateway.
- No built-in video transcoding or thumbnail generator; the artist should upload web-friendly MP4/WebM files.
- Production deployment, HTTPS, automated backups and a migration tool should be configured before accepting many real customer orders.
