"""Public, customer and artist routes for Lumen Atelier."""
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from mimetypes import guess_type
from pathlib import Path
import re
import secrets
from urllib.parse import quote, urlsplit
from uuid import uuid4

from flask import (
    Blueprint, abort, current_app, flash, redirect, render_template,
    request, send_file, send_from_directory, url_for,
)
from flask_login import current_user, login_user, logout_user
from sqlalchemy import or_
from werkzeug.utils import secure_filename

from .decorators import artist_required, customer_required
from .extensions import db
from .models import (
    Customer, Invitation, Order, OrderAttachment, OrderStatusHistory,
    PortfolioItem, User, ORDER_STATUSES, utcnow,
)

main = Blueprint("main", __name__)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
PREVIEW_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
FINAL_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".pdf", ".zip"}
VIDEO_EXTENSIONS = {".mp4", ".webm"}
PORTFOLIO_CATEGORIES = ["Character", "Illustration", "Fantasy", "Process", "Other"]


def normalize_whatsapp(value):
    """Keep only digits and validate a plausible international phone number."""
    digits = "".join(char for char in (value or "") if char.isdigit())
    if not 8 <= len(digits) <= 15 or digits.startswith("0"):
        raise ValueError("Enter a valid international WhatsApp number, including its country code (for example, 6012...).")
    return digits


def whatsapp_url(number, message=""):
    digits = "".join(char for char in (number or "") if char.isdigit())
    base = f"https://wa.me/{digits}" if digits else "https://wa.me/"
    return f"{base}?text={quote(message)}" if message else base


def studio_whatsapp_link(message=""):
    return whatsapp_url(current_app.config.get("STUDIO_WHATSAPP_NUMBER", ""), message)


def token_digest(token):
    return sha256(token.encode("utf-8")).hexdigest()


def invitation_url(token):
    path = url_for("main.claim_invitation", token=token)
    base = current_app.config.get("SITE_URL", "").strip()
    return f"{base}{path}" if base else url_for("main.claim_invitation", token=token, _external=True)


def safe_next_url(value):
    if not value:
        return None
    parsed = urlsplit(value)
    if parsed.scheme or parsed.netloc or not parsed.path.startswith("/") or parsed.path.startswith("//") or "\\" in value:
        return None
    return value


def save_upload(file_storage, folder, allowed_extensions):
    """Save an uploaded file under a random server-generated name."""
    if not file_storage or not file_storage.filename:
        raise ValueError("Choose a file to upload.")
    original = secure_filename(file_storage.filename)
    extension = Path(original).suffix.lower()
    if not original or extension not in allowed_extensions:
        allowed = ", ".join(sorted(allowed_extensions))
        raise ValueError(f"Unsupported file type. Allowed types: {allowed}.")
    storage_name = f"{uuid4().hex}{extension}"
    destination = Path(folder) / storage_name
    destination.parent.mkdir(parents=True, exist_ok=True)
    file_storage.save(destination)
    mime_type = guess_type(original)[0] or "application/octet-stream"
    return storage_name, original, mime_type


def remove_stored_file(folder, storage_name):
    if not storage_name or storage_name.startswith("builtin:"):
        return
    path = Path(folder) / storage_name
    try:
        path.unlink(missing_ok=True)
    except OSError:
        current_app.logger.warning("Could not remove uploaded file %s", path)


def parse_video_chapters(raw_text):
    chapters = []
    for line_number, raw_line in enumerate((raw_text or "").splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        match = re.match(r"^(\d{1,3}):([0-5]\d)\s+(.+)$", line)
        if not match:
            raise ValueError(f"Chapter line {line_number} must look like 00:15 Sketch.")
        minutes, seconds, title = match.groups()
        total_seconds = int(minutes) * 60 + int(seconds)
        chapters.append({
            "timestamp": f"{int(minutes):02d}:{seconds}",
            "seconds": total_seconds,
            "title": title.strip()[:100],
        })
    return chapters


def order_number():
    return f"LA-{datetime.utcnow():%y%m}-{secrets.token_hex(4).upper()}"


def order_customer_message(order, link, account_exists=False):
    if account_exists:
        return (
            f"Hi {order.customer.name}! Your commission {order.order_number} "
            f"({order.title}) is confirmed and has been added to your customer space. "
            f"Please sign in to view updates: {link}"
        )
    return (
        f"Hi {order.customer.name}! Your commission {order.order_number} "
        f"({order.title}) is confirmed. Create your private customer login and view "
        f"order updates here: {link}"
    )


@main.app_context_processor
def inject_helpers():
    return {
        "whatsapp_link": studio_whatsapp_link,
        "customer_whatsapp_link": whatsapp_url,
        "studio_whatsapp_configured": bool("".join(
            char for char in current_app.config.get("STUDIO_WHATSAPP_NUMBER", "") if char.isdigit()
        )),
        "portfolio_media_url": lambda item: url_for("main.portfolio_media", item_id=item.id),
        "portfolio_poster_url": lambda item: url_for("main.portfolio_poster", item_id=item.id),
        "private_file_url": lambda attachment, download=False: url_for(
            "main.order_file", attachment_id=attachment.id, download=1 if download else 0
        ),
        "order_statuses": ORDER_STATUSES,
        "portfolio_categories": PORTFOLIO_CATEGORIES,
    }


# ---------------------------------------------------------------------------
# Public website
# ---------------------------------------------------------------------------

@main.get("/")
def home():
    featured = PortfolioItem.query.filter_by(is_published=True, is_featured=True).order_by(PortfolioItem.created_at.desc()).limit(3).all()
    if len(featured) < 3:
        extra = PortfolioItem.query.filter_by(is_published=True).order_by(PortfolioItem.created_at.desc()).limit(3).all()
        featured = (featured + [item for item in extra if item not in featured])[:3]
    return render_template("public/home.html", page_title="A little art, made just for you", featured=featured, active_page="home")


@main.get("/portfolio")
def portfolio():
    artworks = PortfolioItem.query.filter_by(is_published=True).order_by(PortfolioItem.is_featured.desc(), PortfolioItem.created_at.desc()).all()
    categories = sorted({item.category for item in artworks})
    return render_template("public/portfolio.html", page_title="Selected works", artworks=artworks, categories=categories, active_page="portfolio")


@main.get("/portfolio/media/<int:item_id>")
def portfolio_media(item_id):
    item = db.get_or_404(PortfolioItem, item_id)
    if not item.is_published and not (current_user.is_authenticated and current_user.role == "artist"):
        abort(404)
    return _send_portfolio_asset(item.storage_name)


@main.get("/portfolio/media/<int:item_id>/poster")
def portfolio_poster(item_id):
    item = db.get_or_404(PortfolioItem, item_id)
    if not item.is_published and not (current_user.is_authenticated and current_user.role == "artist"):
        abort(404)
    if not item.poster_storage_name:
        abort(404)
    return _send_portfolio_asset(item.poster_storage_name)


def _send_portfolio_asset(storage_name):
    if storage_name.startswith("builtin:"):
        relative = storage_name.removeprefix("builtin:")
        return send_from_directory(current_app.static_folder, relative, conditional=True)
    return send_from_directory(current_app.config["PORTFOLIO_UPLOAD_FOLDER"], storage_name, conditional=True)


@main.get("/commissions")
def commissions():
    return render_template("public/commissions.html", page_title="Let's make something personal", active_page="commissions")


@main.get("/about")
def about():
    return render_template("public/about.html", page_title="A little about the artist", active_page="about")


# ---------------------------------------------------------------------------
# Authentication and invitation claiming
# ---------------------------------------------------------------------------

@main.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.artist_dashboard" if current_user.role == "artist" else "main.customer_dashboard"))
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("The email or password is not correct.", "error")
        else:
            login_user(user)
            flash(f"Welcome back, {user.display_name}.", "success")
            next_url = safe_next_url(request.args.get("next") or request.form.get("next"))
            if next_url:
                return redirect(next_url)
            return redirect(url_for("main.artist_dashboard" if user.role == "artist" else "main.customer_dashboard"))
    return render_template("public/login.html", page_title="Welcome back", active_page="login")


@main.post("/logout")
def logout():
    logout_user()
    flash("You have signed out.", "success")
    return redirect(url_for("main.home"))


@main.route("/invite/<token>", methods=["GET", "POST"])
def claim_invitation(token):
    invitation = Invitation.query.filter_by(token_hash=token_digest(token)).first()
    if (not invitation or invitation.used_at or invitation.expires_at < utcnow()
            or invitation.customer.user_id is not None):
        return render_template("public/claim_invitation.html", page_title="Invitation unavailable", invitation=None), 410

    if request.method == "POST":
        name = (request.form.get("name") or invitation.customer.name).strip()[:120]
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        if not name or "@" not in email or len(password) < 8:
            flash("Enter your name, a valid email address and a password with at least 8 characters.", "error")
        elif User.query.filter_by(email=email).first():
            flash("An account with that email already exists. Please sign in or contact the artist.", "error")
        else:
            user = User(email=email, display_name=name, role="customer")
            user.set_password(password)
            invitation.customer.name = name
            invitation.customer.email = email
            invitation.customer.user = user
            invitation.used_at = utcnow()
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Your customer space is ready. Your confirmed commission is linked to your account.", "success")
            return redirect(url_for("main.customer_order", order_number=invitation.order.order_number))

    return render_template("public/claim_invitation.html", page_title="Accept your studio invitation", invitation=invitation)


@main.get("/register")
def register():
    # Registration is deliberately invitation-only.
    return render_template("public/register.html", page_title="Access by invitation", active_page="login")


# ---------------------------------------------------------------------------
# Customer space (read-only order updates; discussions stay on WhatsApp)
# ---------------------------------------------------------------------------

@main.get("/customer")
@customer_required
def customer_dashboard():
    customer = Customer.query.filter_by(user_id=current_user.id).first_or_404()
    orders = Order.query.filter_by(customer_id=customer.id).order_by(Order.updated_at.desc()).all()
    active_count = sum(order.status not in {"delivered", "cancelled"} for order in orders)
    completed_count = sum(order.status == "delivered" for order in orders)
    preview_count = sum(order.latest_preview is not None for order in orders)
    return render_template(
        "customer/dashboard.html", page_title="Your commissions", active_area="orders",
        customer=customer, orders=orders, active_count=active_count,
        completed_count=completed_count, preview_count=preview_count,
    )


@main.get("/customer/order")
@customer_required
def customer_latest_order():
    customer = Customer.query.filter_by(user_id=current_user.id).first_or_404()
    order = Order.query.filter_by(customer_id=customer.id).order_by(Order.updated_at.desc()).first()
    if not order:
        return redirect(url_for("main.customer_dashboard"))
    return redirect(url_for("main.customer_order", order_number=order.order_number))


@main.get("/customer/order/<order_number>")
@customer_required
def customer_order(order_number):
    customer = Customer.query.filter_by(user_id=current_user.id).first_or_404()
    order = Order.query.filter_by(order_number=order_number, customer_id=customer.id).first_or_404()
    return render_template("customer/order.html", page_title=f"Order {order.order_number}", active_area="orders", order=order)


# ---------------------------------------------------------------------------
# Artist workspace
# ---------------------------------------------------------------------------

@main.get("/studio")
@artist_required
def artist_dashboard():
    orders = Order.query.order_by(Order.updated_at.desc()).limit(6).all()
    counts = {
        "total": Order.query.count(),
        "active": Order.query.filter(Order.status.notin_(["delivered", "cancelled"])).count(),
        "preview": Order.query.filter_by(status="preview_shared").count(),
        "delivered": Order.query.filter_by(status="delivered").count(),
        "customers": Customer.query.count(),
    }
    return render_template("artist/dashboard.html", page_title="Studio overview", active_area="overview", orders=orders, counts=counts)


@main.get("/studio/orders")
@artist_required
def artist_orders():
    query = Order.query.join(Customer)
    search = (request.args.get("q") or "").strip()
    status = request.args.get("status", "all")
    if search:
        pattern = f"%{search}%"
        query = query.filter(or_(Order.order_number.ilike(pattern), Order.title.ilike(pattern), Customer.name.ilike(pattern), Customer.whatsapp_number.ilike(pattern)))
    if status in ORDER_STATUSES:
        query = query.filter(Order.status == status)
    orders = query.order_by(Order.updated_at.desc()).all()
    return render_template("artist/orders.html", page_title="Commission orders", active_area="orders", orders=orders, search=search, selected_status=status)


@main.route("/studio/orders/new", methods=["GET", "POST"])
@artist_required
def artist_new_order():
    if request.method == "POST":
        try:
            name = (request.form.get("customer_name") or "").strip()[:120]
            phone = normalize_whatsapp(request.form.get("whatsapp_number"))
            email = (request.form.get("customer_email") or "").strip().lower() or None
            title = (request.form.get("order_title") or "").strip()[:160]
            commission_type = (request.form.get("commission_type") or "Custom request").strip()[:80]
            description = (request.form.get("order_description") or "").strip()
            if not name or not title:
                raise ValueError("Customer name and commission title are required.")
            if request.form.get("confirmed_on_whatsapp") != "on":
                raise ValueError("Confirm that this commission was agreed through WhatsApp before saving it.")
            try:
                price = Decimal(request.form.get("agreed_price", ""))
            except InvalidOperation:
                raise ValueError("Enter a valid agreed price.")
            if price < 0 or price > Decimal("99999999.99"):
                raise ValueError("Enter a valid agreed price.")
            completion_raw = (request.form.get("completion_date") or "").strip()
            completion_date = datetime.strptime(completion_raw, "%Y-%m-%d").date() if completion_raw else None

            customer = Customer.query.filter_by(whatsapp_number=phone).first()
            if customer:
                customer.name = name
                if email:
                    customer.email = email
            else:
                customer = Customer(name=name, whatsapp_number=phone, email=email)
                db.session.add(customer)
                db.session.flush()

            order = Order(
                order_number=order_number(), customer=customer, title=title,
                commission_type=commission_type, description=description,
                agreed_price=price, estimated_completion_date=completion_date,
                status="confirmed",
            )
            db.session.add(order)
            db.session.flush()
            db.session.add(OrderStatusHistory(
                order=order, changed_by=current_user, status="confirmed",
                note="Commission and price confirmed through WhatsApp.",
            ))

            invite_link = None
            if customer.user_id is None:
                # Revoke older unclaimed links when a new order is registered.
                Invitation.query.filter_by(customer_id=customer.id, used_at=None).delete(synchronize_session=False)
                raw_token = secrets.token_urlsafe(32)
                db.session.add(Invitation(
                    customer=customer, order=order, token_hash=token_digest(raw_token),
                    expires_at=utcnow() + timedelta(days=7),
                ))
                invite_link = invitation_url(raw_token)
            else:
                invite_link = current_app.config.get("SITE_URL") or request.url_root.rstrip("/")
                invite_link += url_for("main.login")

            db.session.commit()
            message = order_customer_message(order, invite_link, account_exists=customer.user_id is not None)
            return render_template(
                "artist/order_created.html", page_title="Confirmed order created",
                active_area="orders", order=order, invitation_link=invite_link,
                invitation_expires=customer.user_id is None,
                whatsapp_message=message, whatsapp_send_url=whatsapp_url(customer.whatsapp_number, message),
            )
        except ValueError as error:
            db.session.rollback()
            flash(str(error), "error")
        except Exception:
            db.session.rollback()
            current_app.logger.exception("Could not create commission order")
            flash("The order could not be created. Check the details and try again.", "error")
    return render_template("artist/create_order.html", page_title="Create confirmed order", active_area="orders")


@main.get("/studio/customers")
@artist_required
def artist_customers():
    search = (request.args.get("q") or "").strip()
    query = Customer.query
    if search:
        pattern = f"%{search}%"
        query = query.filter(or_(Customer.name.ilike(pattern), Customer.whatsapp_number.ilike(pattern), Customer.email.ilike(pattern)))
    customers = query.order_by(Customer.created_at.desc()).all()
    return render_template("artist/customers.html", page_title="Customers", active_area="customers", customers=customers, search=search)


@main.get("/studio/orders/<order_number>")
@artist_required
def artist_order_detail(order_number):
    order = Order.query.filter_by(order_number=order_number).first_or_404()
    return render_template("artist/order_detail.html", page_title=f"Order {order.order_number}", active_area="orders", order=order)


@main.post("/studio/orders/<order_number>/status")
@artist_required
def artist_update_order_status(order_number):
    order = Order.query.filter_by(order_number=order_number).first_or_404()
    new_status = request.form.get("status", "")
    note = (request.form.get("note") or "").strip()[:500]
    if new_status not in ORDER_STATUSES:
        flash("Choose a valid order status.", "error")
    elif new_status == order.status and not note:
        flash("There is no progress change to save.", "info")
    else:
        old_status = order.status
        order.status = new_status
        order.updated_at = utcnow()
        db.session.add(OrderStatusHistory(
            order=order, changed_by=current_user, status=new_status,
            note=note or (f"Status changed from {ORDER_STATUSES.get(old_status, old_status)}." if old_status != new_status else "Progress note added."),
        ))
        db.session.commit()
        flash("Order progress has been saved.", "success")
    return redirect(url_for("main.artist_order_detail", order_number=order.order_number))


@main.post("/studio/orders/<order_number>/upload")
@artist_required
def artist_upload_order_file(order_number):
    order = Order.query.filter_by(order_number=order_number).first_or_404()
    attachment_type = request.form.get("attachment_type", "preview")
    if attachment_type not in {"preview", "final"}:
        flash("Choose a preview or final artwork file.", "error")
        return redirect(url_for("main.artist_order_detail", order_number=order.order_number))
    if order.status == "cancelled":
        flash("This order is cancelled. Reopen its status before uploading artwork.", "error")
        return redirect(url_for("main.artist_order_detail", order_number=order.order_number))
    allowed = PREVIEW_EXTENSIONS if attachment_type == "preview" else FINAL_EXTENSIONS
    try:
        storage_name, original, mime_type = save_upload(
            request.files.get("artwork_file"), current_app.config["PRIVATE_UPLOAD_FOLDER"], allowed
        )
        version = OrderAttachment.query.filter_by(order_id=order.id, attachment_type=attachment_type).count() + 1
        note = (request.form.get("file_note") or "").strip()[:500]
        attachment = OrderAttachment(
            order=order, uploaded_by=current_user, attachment_type=attachment_type,
            storage_name=storage_name, original_filename=original, mime_type=mime_type,
            version_number=version, note=note,
        )
        db.session.add(attachment)
        if attachment_type == "final":
            new_status = "delivered"
            status_note = "Final artwork uploaded and marked as delivered."
        else:
            # Do not move a nearly finished or delivered order backwards just because
            # the artist shares one more progress image.
            new_status = order.status if order.status in {"finalising", "delivered"} else "preview_shared"
            status_note = "A new artwork preview was uploaded for reference."
        order.status = new_status
        db.session.add(OrderStatusHistory(order=order, changed_by=current_user, status=new_status, note=status_note))
        order.updated_at = utcnow()
        db.session.commit()
        flash("Final artwork uploaded and delivered." if attachment_type == "final" else "Preview uploaded. The customer can now view it in their order space.", "success")
    except ValueError as error:
        flash(str(error), "error")
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Order file upload failed")
        flash("The file could not be uploaded. Check the file type and size.", "error")
    return redirect(url_for("main.artist_order_detail", order_number=order.order_number))


@main.get("/orders/files/<int:attachment_id>")
def order_file(attachment_id):
    attachment = db.get_or_404(OrderAttachment, attachment_id)
    if not current_user.is_authenticated:
        abort(403)
    if current_user.role != "artist":
        customer = Customer.query.filter_by(user_id=current_user.id).first()
        if not customer or attachment.order.customer_id != customer.id:
            abort(404)
    path = Path(current_app.config["PRIVATE_UPLOAD_FOLDER"]) / attachment.storage_name
    if not path.is_file():
        abort(404)
    download = request.args.get("download") == "1"
    if download and attachment.attachment_type != "final":
        abort(403)
    response = send_file(path, mimetype=attachment.mime_type, as_attachment=download, download_name=attachment.original_filename, conditional=True)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


# ---------------------------------------------------------------------------
# Artist portfolio management
# ---------------------------------------------------------------------------

@main.get("/studio/portfolio")
@artist_required
def artist_portfolio():
    artworks = PortfolioItem.query.order_by(PortfolioItem.created_at.desc()).all()
    return render_template("artist/portfolio.html", page_title="Manage portfolio", active_area="portfolio", artworks=artworks)


@main.post("/studio/portfolio/new")
@artist_required
def artist_create_portfolio_item():
    try:
        title = (request.form.get("title") or "").strip()[:160]
        description = (request.form.get("description") or "").strip()[:500]
        category = request.form.get("category", "Character")
        if not title:
            raise ValueError("Enter an artwork title.")
        if category not in PORTFOLIO_CATEGORIES:
            category = "Other"
        file = request.files.get("media_file")
        filename = secure_filename(file.filename or "")
        extension = Path(filename).suffix.lower()
        if extension in IMAGE_EXTENSIONS:
            media_type, allowed = "image", IMAGE_EXTENSIONS
        elif extension in VIDEO_EXTENSIONS:
            media_type, allowed = "video", VIDEO_EXTENSIONS
        else:
            raise ValueError("Choose an image (JPG, PNG, WebP, GIF) or video (MP4, WebM).")
        chapters = parse_video_chapters(request.form.get("chapters", "")) if media_type == "video" else []
        storage_name, _original, _mime = save_upload(file, current_app.config["PORTFOLIO_UPLOAD_FOLDER"], allowed)
        item = PortfolioItem(
            title=title, description=description, category=category, media_type=media_type,
            storage_name=storage_name, chapters=chapters,
            is_featured=request.form.get("is_featured") == "on",
            is_published=request.form.get("is_published") == "on",
        )
        db.session.add(item)
        db.session.commit()
        flash("Portfolio item has been saved.", "success")
    except ValueError as error:
        db.session.rollback()
        flash(str(error), "error")
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Portfolio upload failed")
        flash("The portfolio item could not be saved.", "error")
    return redirect(url_for("main.artist_portfolio"))


@main.post("/studio/portfolio/<int:item_id>/edit")
@artist_required
def artist_edit_portfolio_item(item_id):
    item = db.get_or_404(PortfolioItem, item_id)
    old_storage = None
    try:
        title = (request.form.get("title") or "").strip()[:160]
        if not title:
            raise ValueError("Enter an artwork title.")
        category = request.form.get("category", "Other")
        item.title = title
        item.description = (request.form.get("description") or "").strip()[:500]
        item.category = category if category in PORTFOLIO_CATEGORIES else "Other"
        item.is_featured = request.form.get("is_featured") == "on"
        item.is_published = request.form.get("is_published") == "on"
        if item.media_type == "video":
            item.chapters = parse_video_chapters(request.form.get("chapters", ""))
        new_file = request.files.get("media_file")
        if new_file and new_file.filename:
            extension = Path(secure_filename(new_file.filename)).suffix.lower()
            allowed = IMAGE_EXTENSIONS if item.media_type == "image" else VIDEO_EXTENSIONS
            if extension not in allowed:
                raise ValueError("The replacement file must match this entry's media type.")
            storage_name, _original, _mime = save_upload(new_file, current_app.config["PORTFOLIO_UPLOAD_FOLDER"], allowed)
            old_storage = item.storage_name
            item.storage_name = storage_name
        db.session.commit()
        if old_storage:
            remove_stored_file(current_app.config["PORTFOLIO_UPLOAD_FOLDER"], old_storage)
        flash("Portfolio changes have been saved.", "success")
    except ValueError as error:
        db.session.rollback()
        flash(str(error), "error")
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Portfolio update failed")
        flash("The portfolio changes could not be saved.", "error")
    return redirect(url_for("main.artist_portfolio"))


@main.post("/studio/portfolio/<int:item_id>/delete")
@artist_required
def artist_delete_portfolio_item(item_id):
    item = db.get_or_404(PortfolioItem, item_id)
    storage_name = item.storage_name
    db.session.delete(item)
    db.session.commit()
    remove_stored_file(current_app.config["PORTFOLIO_UPLOAD_FOLDER"], storage_name)
    flash("Portfolio item removed.", "success")
    return redirect(url_for("main.artist_portfolio"))
