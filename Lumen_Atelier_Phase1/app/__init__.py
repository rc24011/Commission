"""Application factory for Lumen Atelier."""
from pathlib import Path

import click
from flask import Flask
from flask_login import current_user

from config import Config
from .extensions import csrf, db, login_manager


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["PRIVATE_UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["PORTFOLIO_UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = "main.login"
    login_manager.login_message = "Please sign in to continue."
    login_manager.login_message_category = "info"

    from . import models  # Register models before create_all.
    from .routes import main
    app.register_blueprint(main)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(models.User, int(user_id))

    @app.context_processor
    def inject_template_values():
        return {
            "artist_name": app.config.get("ARTIST_BRAND_NAME", "Lumen Atelier"),
            "signed_in_user": current_user if current_user.is_authenticated else None,
            "order_statuses": models.ORDER_STATUSES,
        }

    @app.cli.command("create-artist")
    @click.option("--email", prompt=True)
    @click.option("--name", prompt="Artist display name")
    @click.password_option(confirmation_prompt=True)
    def create_artist(email, name, password):
        """Create the first artist administrator account."""
        email = email.strip().lower()
        if "@" not in email:
            raise click.ClickException("Enter a valid email address.")
        if len(password) < 12:
            raise click.ClickException("Use an artist password with at least 12 characters.")
        if models.User.query.filter_by(email=email).first():
            raise click.ClickException("An account with that email already exists.")
        user = models.User(email=email, display_name=name.strip(), role="artist")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Artist account created for {email}.")

    with app.app_context():
        db.create_all()
        seed_public_portfolio_if_empty()

    return app


def seed_public_portfolio_if_empty():
    """Add the original Phase 1 sample artworks on a fresh database."""
    from .models import AppSetting, PortfolioItem
    if AppSetting.query.filter_by(key="sample_portfolio_seeded").first():
        return

    if not PortfolioItem.query.first():
        samples = [
            ("A quiet kind of magic", "Character", "images/art-aurora.svg", "Character portrait · Sample artwork", True),
            ("Where the flowers dream", "Illustration", "images/art-bloom.svg", "Personal illustration · Sample artwork", True),
            ("Moonlit daydream", "Fantasy", "images/art-nocturne.svg", "Fantasy portrait · Sample artwork", True),
            ("A little afterglow", "Character", "images/art-afterglow.svg", "Character design · Sample artwork", False),
            ("The softest season", "Illustration", "images/art-season.svg", "Editorial illustration · Sample artwork", False),
            ("Garden of stars", "Fantasy", "images/art-stargarden.svg", "Fantasy study · Sample artwork", False),
        ]
        for title, category, storage, description, featured in samples:
            db.session.add(PortfolioItem(
                title=title, category=category, storage_name=f"builtin:{storage}",
                description=description, media_type="image", is_featured=featured, is_published=True,
            ))
        db.session.add(PortfolioItem(
            title="From first sketch to final colour", category="Process",
            description="A short look at the creative process · Sample reel", media_type="video",
            storage_name="builtin:videos/commission-process-demo.mp4",
            poster_storage_name="builtin:images/art-bloom.svg",
            chapters=[
                {"timestamp": "00:00", "seconds": 0, "title": "Concept"},
                {"timestamp": "00:03", "seconds": 3, "title": "Line art"},
                {"timestamp": "00:06", "seconds": 6, "title": "Colour"},
                {"timestamp": "00:09", "seconds": 9, "title": "Final"},
            ], is_published=True,
        ))
    db.session.add(AppSetting(key="sample_portfolio_seeded", value="1"))
    db.session.commit()
