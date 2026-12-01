LUMEN ATELIER — PHASE 2 CHANGED FILES PATCH

This patch contains only the files that were added or replaced for Phase 2.
It does not include the Phase 1 artwork SVGs, sample process video or original main stylesheet.
Those assets must remain in your existing project.

APPLY THIS PATCH
1. Make a backup of your current Lumen_Atelier_Phase1 folder.
2. This patch is intended for the Phase 1 v5 project with the WhatsApp-centred workflow update already applied.
3. Extract this ZIP into the existing project root (the folder containing run.py).
4. Allow Windows to merge folders and replace matching files.
5. Keep the existing app/static/css/style.css, app/static/images/ and app/static/videos/ folders.
6. Create a virtual environment and install the updated requirements.txt.
7. Copy .env.example to .env and configure SECRET_KEY and STUDIO_WHATSAPP_NUMBER.
8. Create the artist login with: py -m flask --app run.py create-artist
9. Start the site with: py run.py

The database is created at first startup in instance/lumen_atelier.db.
Do not share or delete the instance folder: it contains order records and uploaded media.
Read README.md for full setup and security details.

IMPORTANT
- Existing Phase 1 browser previews were not saved data. Phase 2 creates a new SQLite database.
- If you already created a database while testing a previous Phase 2 build, back it up before replacing files.
- Do not deploy with the local development SECRET_KEY or Flask debug server.
