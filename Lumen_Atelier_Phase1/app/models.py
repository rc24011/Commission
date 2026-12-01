"""Database models for Lumen Atelier's commission workflow."""
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from .extensions import db


def utcnow():
    """Return a UTC timestamp stored as a timezone-naive database value."""
    return datetime.utcnow()


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    customer_record = db.relationship("Customer", back_populates="user", uselist=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Customer(db.Model):
    """A WhatsApp contact. A customer record can exist before login is created."""
    __tablename__ = "customers"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    whatsapp_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    email = db.Column(db.String(255), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="customer_record")
    orders = db.relationship("Order", back_populates="customer", cascade="all, delete-orphan")


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(32), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    commission_type = db.Column(db.String(80), nullable=False, default="Custom request")
    description = db.Column(db.Text, nullable=True)
    agreed_price = db.Column(db.Numeric(10, 2), nullable=False)
    estimated_completion_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(32), nullable=False, default="confirmed", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    customer = db.relationship("Customer", back_populates="orders")
    history = db.relationship("OrderStatusHistory", back_populates="order", cascade="all, delete-orphan", order_by="OrderStatusHistory.created_at")
    attachments = db.relationship("OrderAttachment", back_populates="order", cascade="all, delete-orphan", order_by="OrderAttachment.created_at.desc()")

    @property
    def status_label(self):
        return ORDER_STATUSES.get(self.status, self.status.replace("_", " ").title())

    @property
    def progress_percent(self):
        values = {"confirmed": 15, "in_progress": 35, "preview_shared": 60, "finalising": 82, "delivered": 100, "cancelled": 0}
        return values.get(self.status, 15)

    @property
    def latest_preview(self):
        return next((item for item in self.attachments if item.attachment_type == "preview"), None)

    @property
    def final_file(self):
        return next((item for item in self.attachments if item.attachment_type == "final"), None)


class OrderStatusHistory(db.Model):
    __tablename__ = "order_status_history"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True)
    changed_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    status = db.Column(db.String(32), nullable=False)
    note = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    order = db.relationship("Order", back_populates="history")
    changed_by = db.relationship("User")


class OrderAttachment(db.Model):
    __tablename__ = "order_attachments"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True)
    uploaded_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    attachment_type = db.Column(db.String(20), nullable=False, index=True)  # preview or final
    storage_name = db.Column(db.String(255), nullable=False, unique=True)
    original_filename = db.Column(db.String(255), nullable=False)
    mime_type = db.Column(db.String(120), nullable=False)
    version_number = db.Column(db.Integer, nullable=False, default=1)
    note = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    order = db.relationship("Order", back_populates="attachments")
    uploaded_by = db.relationship("User")


class Invitation(db.Model):
    __tablename__ = "invitations"

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False, index=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True)
    token_hash = db.Column(db.String(64), unique=True, nullable=False, index=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    used_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    customer = db.relationship("Customer")
    order = db.relationship("Order")


class PortfolioItem(db.Model):
    __tablename__ = "portfolio_items"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.String(500), nullable=True)
    category = db.Column(db.String(60), nullable=False, default="Character")
    media_type = db.Column(db.String(12), nullable=False, default="image")
    storage_name = db.Column(db.String(255), nullable=False)
    poster_storage_name = db.Column(db.String(255), nullable=True)
    chapters = db.Column(db.JSON, nullable=False, default=list)
    is_featured = db.Column(db.Boolean, nullable=False, default=False)
    is_published = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)


ORDER_STATUSES = {
    "confirmed": "Confirmed",
    "in_progress": "Artwork in progress",
    "preview_shared": "Preview shared",
    "finalising": "Final artwork",
    "delivered": "Delivered",
    "cancelled": "Cancelled",
}

STATUS_ORDER = ["confirmed", "in_progress", "preview_shared", "finalising", "delivered"]


class AppSetting(db.Model):
    """Small persistent flags for one-time setup tasks."""
    __tablename__ = "app_settings"

    key = db.Column(db.String(80), primary_key=True)
    value = db.Column(db.String(255), nullable=False)
