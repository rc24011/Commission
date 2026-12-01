"""Role checks used by protected routes."""
from functools import wraps
from flask import abort
from flask_login import current_user, login_required


def artist_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "artist":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def customer_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "customer":
            abort(403)
        return view(*args, **kwargs)
    return wrapped
