# Lumen Atelier — Phase 2 changelog

Phase 2 builds on the approved Phase 1 visual design and the later WhatsApp-centred workflow patch.

## Backend added
- SQLAlchemy models for users, customer contacts, orders, status history, private order attachments, invitations and portfolio media.
- SQLite is created automatically on first run.
- Flask-Login authentication with separate artist/customer roles.
- CSRF protection on POST forms.
- CLI command for creating the artist account.

## WhatsApp-first order flow
- Artist creates a customer record and confirmed commission after agreeing details on WhatsApp.
- Customers are matched by normalized WhatsApp number.
- Customers are not asked to register before an enquiry.
- The first confirmed order creates a hashed, single-use invitation token with a seven-day expiry.
- Customer claims the invitation and creates their own email/password; the new account is associated with their customer record and all its orders.
- Returning customers with an existing account are directed to sign in.

## Artist and customer features
- Artist dashboard, order search/filter, customer search, order detail, status history.
- Artist can upload multiple previews and a final file.
- Customers can only see their own order progress, uploaded previews and final deliverables.
- Website has no draft approval, revision-request or chat feature; all discussion remains on WhatsApp.
- Artist portfolio supports saved image/video uploads, edits, publish/unpublish, featured entries and clickable video timestamps.

## Security
- Passwords use Werkzeug password hashing.
- Private order files are outside the public static folder and served only after role/ownership checks.
- Portfolio uploads use generated storage names and allowlisted extensions.
- Public users can only access published portfolio media.
- Forms use CSRF tokens.

## Setup
See `README.md` for Windows setup, environment variables, artist account creation and local run instructions.
