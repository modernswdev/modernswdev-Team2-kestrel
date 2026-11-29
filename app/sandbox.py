# AI-assisted: written by Claude (Anthropic) at Daniel Cronin's direction and reviewed by him.
"""Demo sandbox mode: every visitor gets a private, throwaway copy of PawLink.

Turned on with PAWLINK_SANDBOX (FLASK_PAWLINK_SANDBOX=true in the container).
The first request from a browser copies a pre-seeded template database to a file
of its own, starts that browser logged in as the demo owner, and sets a cookie
naming the copy. Everything the visitor does (registering, adding dogs, blocking)
stays in their copy. A copy nobody has visited for SANDBOX_HOURS is deleted.

The sandbox id lives in its own cookie rather than the login session, because
logging in and out clears the session and would otherwise throw the sandbox away.
"""
import glob
import hashlib
import os
import re
import secrets
import shutil
import time
from datetime import datetime, timedelta

from flask import Blueprint, current_app, g, redirect, request, session, url_for
from werkzeug.security import generate_password_hash

from app.db import close_db, get_db, init_db
from app.demo import DEMO_DOGS, seed_demo

COOKIE = 'pawlink_sandbox'
VALID_ID = re.compile(r'^[0-9a-f]{32}$')
# Health probes and static files never touch visitor data, so they must not create sandboxes
NO_SANDBOX_ENDPOINTS = {'static', 'healthz', 'service_worker'}

# The account every new sandbox starts logged in as. The password is shown on the
# banner: it only opens the visitor's own private copy.
VISITOR_EMAIL = 'demo@pawlink.demo'
VISITOR_PASSWORD = 'pawlink-demo'
# name, age, sex, ZIP, size, energy level, temperament: the Bryant dog from slide 6
VISITOR_DOG = ('Scout', 4, 'Male', '72022', 3, 4, 4)
DEMO_MEETUP_PARK = 'Burns Park, North Little Rock'
DEMO_MESSAGE = ("Hi! Bella would love to meet Scout. I sent a meetup request for Burns Park. "
                "She's friendly but a little shy at first, so a quiet corner would be best.")

bp = Blueprint('sandbox', __name__, url_prefix='/sandbox')


def _directory():
    path = current_app.config.get('SANDBOX_DIR') or os.path.join(
        os.path.dirname(current_app.config['DATABASE']), 'sandboxes')
    os.makedirs(path, exist_ok=True)
    return path


def _template_version(app):
    # A new schema or new demo data gets a new template; copies of the old one just expire
    with app.open_resource('schema.sql') as f:
        schema = f.read()
    data = repr((DEMO_DOGS, VISITOR_EMAIL, VISITOR_DOG, DEMO_MEETUP_PARK, DEMO_MESSAGE)).encode()
    return hashlib.sha256(schema + data).hexdigest()[:12]


def _build_template(path):
    tmp = f'{path}.{os.getpid()}.tmp'
    with current_app.app_context():
        g.db_path = tmp
        init_db()
        seed_demo()
        db = get_db()
        cursor = db.execute(
            'INSERT INTO users (email, username, password_hash) VALUES (?, ?, ?)',
            (VISITOR_EMAIL, 'demo', generate_password_hash(VISITOR_PASSWORD))
        )
        visitor_id = cursor.lastrowid
        cursor = db.execute(
            'INSERT INTO dogs (owner_id, name, age, sex, zip_code, size, energy_level, temperament)'
            ' VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            (visitor_id, *VISITOR_DOG)
        )
        # Bella's owner has already asked to meet, so the visitor can try accepting;
        # the date is set for each new sandbox in _use_sandbox
        bella = db.execute(
            "SELECT d.id, d.owner_id FROM dogs d JOIN users u ON u.id = d.owner_id"
            " WHERE u.email = 'bella.owner@pawlink.demo'"
        ).fetchone()
        db.execute(
            'INSERT INTO meetups (requester_id, recipient_id, requester_dog_id, recipient_dog_id, park, meet_at)'
            ' VALUES (?, ?, ?, ?, ?, ?)',
            (bella['owner_id'], visitor_id, bella['id'], cursor.lastrowid, DEMO_MEETUP_PARK, '2000-01-01 10:00')
        )
        db.execute(
            'INSERT INTO messages (sender_id, recipient_id, body) VALUES (?, ?, ?)',
            (bella['owner_id'], visitor_id, DEMO_MESSAGE)
        )
        db.commit()
        close_db()
    # Atomic, so another gunicorn worker never copies a half-built template
    os.replace(tmp, path)


def _prune(directory, keep):
    cutoff = time.time() - current_app.config['SANDBOX_HOURS'] * 3600
    for path in glob.glob(os.path.join(directory, '*.sqlite')):
        if path != keep and os.path.getmtime(path) < cutoff:
            try:
                os.remove(path)
            except FileNotFoundError:
                pass  # another worker got there first


def _use_sandbox():
    directory = _directory()
    version = current_app.extensions['pawlink_sandbox_version']
    template = os.path.join(directory, f'template-{version}.sqlite')

    sandbox_id = request.cookies.get(COOKIE, '')
    path = os.path.join(directory, f'{version}-{sandbox_id}.sqlite')
    exists = bool(VALID_ID.match(sandbox_id)) and os.path.exists(path)
    if request.endpoint in NO_SANDBOX_ENDPOINTS:
        # Never create a sandbox for these, but they carry the login cookie too, so
        # auth must look the user up in the visitor's sandbox, not the main database
        if exists:
            g.db_path = path
        return

    is_new = not exists
    if is_new:
        _prune(directory, keep=template)
        if not os.path.exists(template):
            _build_template(template)
        sandbox_id = secrets.token_hex(16)
        path = os.path.join(directory, f'{version}-{sandbox_id}.sqlite')
        shutil.copyfile(template, path)
    else:
        os.utime(path)  # the expiry counts from the last visit, not the first

    g.sandbox_id = sandbox_id
    g.db_path = path
    if is_new:
        # A fresh sandbox starts logged in as the demo owner, so Matches has results straight away
        session.clear()
        db = get_db()
        session['user_id'] = db.execute(
            'SELECT id FROM users WHERE email = ?', (VISITOR_EMAIL,)
        ).fetchone()['id']
        # The demo meetup request is always two days out, at 10 AM
        soon = (datetime.now() + timedelta(days=2)).strftime('%Y-%m-%d 10:00')
        db.execute("UPDATE meetups SET meet_at = ? WHERE status = 'pending'", (soon,))
        # ...and Bella's owner wrote 20 minutes before the visitor arrived
        db.execute("UPDATE messages SET sent_at = datetime('now', '-20 minutes')")
        db.commit()
    # Keep the login for as long as the sandbox, instead of until the browser closes
    session.permanent = True


def _set_cookie(response):
    if 'sandbox_id' in g:
        response.set_cookie(
            COOKIE, g.sandbox_id,
            max_age=current_app.config['SANDBOX_HOURS'] * 3600,
            httponly=True, samesite='Lax', secure=request.is_secure,
        )
    return response


@bp.route('/reset', methods=('POST',))
def reset():
    path = g.pop('db_path', None)
    g.pop('sandbox_id', None)
    close_db()
    if path:
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
    session.clear()
    response = redirect(url_for('index'))
    response.delete_cookie(COOKIE)
    return response


def init_app(app):
    if not app.config.get('PAWLINK_SANDBOX'):
        return
    app.extensions['pawlink_sandbox_version'] = _template_version(app)
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=app.config['SANDBOX_HOURS'])
    # Registered before the auth blueprint, so the visitor's database is chosen
    # before auth looks the logged-in user up in it
    app.before_request(_use_sandbox)
    app.after_request(_set_cookie)
    app.register_blueprint(bp)

    @app.context_processor
    def sandbox_banner():
        return {
            'sandbox_hours': app.config['SANDBOX_HOURS'],
            'sandbox_login': (VISITOR_EMAIL, VISITOR_PASSWORD),
        }
