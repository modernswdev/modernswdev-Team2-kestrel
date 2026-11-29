# AI-assisted: written by Claude (Anthropic) at Daniel Cronin's direction and reviewed by him.
from flask import (
    Blueprint, abort, flash, g, redirect, render_template, request, url_for
)

from app.auth import login_required
from app.db import get_db
from app.meetups import blocked_between

bp = Blueprint('messages', __name__, url_prefix='/messages')

MAX_LENGTH = 1000


@bp.app_template_filter('utc_iso')
def utc_iso(value):
    # SQLite's CURRENT_TIMESTAMP ('2026-11-29 15:04:05', UTC) as ISO 8601 for <time datetime>
    return value.replace(' ', 'T') + 'Z'


@bp.app_template_filter('utc_label')
def utc_label(value):
    # Shown until the page script swaps in the reader's local time
    return value[:16] + ' UTC'


def _other_owner(db, user_id):
    # Someone the logged-in user may message: another owner with a dog, not blocked either way
    if user_id == g.user['id']:
        return None
    owner = db.execute(
        'SELECT u.id, u.username, (SELECT name FROM dogs WHERE owner_id = u.id ORDER BY id LIMIT 1) AS dog_name'
        ' FROM users u WHERE u.id = ?', (user_id,)
    ).fetchone()
    if owner is None or owner['dog_name'] is None or blocked_between(db, g.user['id'], user_id):
        return None
    return owner


@bp.route('/')
@login_required
def index():
    me = g.user['id']
    # One row per person: the latest message either way, newest conversations first
    conversations = get_db().execute(
        'SELECT u.id AS other_id, u.username, m.body, m.sent_at, m.sender_id'
        ' FROM messages m JOIN users u'
        ' ON u.id = CASE WHEN m.sender_id = ? THEN m.recipient_id ELSE m.sender_id END'
        ' WHERE m.id IN (SELECT MAX(id) FROM messages WHERE sender_id = ? OR recipient_id = ?'
        '   GROUP BY CASE WHEN sender_id = ? THEN recipient_id ELSE sender_id END)'
        ' AND u.id NOT IN (SELECT blocked_id FROM blocks WHERE blocker_id = ?)'
        ' AND u.id NOT IN (SELECT blocker_id FROM blocks WHERE blocked_id = ?)'
        ' ORDER BY m.id DESC',
        (me, me, me, me, me, me)
    ).fetchall()
    return render_template('messages/index.html', conversations=conversations)


@bp.route('/<int:user_id>', methods=('GET', 'POST'))
@login_required
def thread(user_id):
    db = get_db()
    other = _other_owner(db, user_id)
    if other is None:
        abort(404)

    if request.method == 'POST':
        body = request.form.get('body', '').strip()
        if not body:
            flash("Message can't be blank.")
        elif len(body) > MAX_LENGTH:
            flash(f'Messages can be at most {MAX_LENGTH} characters.')
        else:
            db.execute(
                'INSERT INTO messages (sender_id, recipient_id, body) VALUES (?, ?, ?)',
                (g.user['id'], user_id, body)
            )
            db.commit()
            return redirect(url_for('messages.thread', user_id=user_id))

    messages = db.execute(
        'SELECT * FROM messages WHERE (sender_id = ? AND recipient_id = ?)'
        ' OR (sender_id = ? AND recipient_id = ?) ORDER BY id',
        (g.user['id'], user_id, user_id, g.user['id'])
    ).fetchall()
    return render_template('messages/thread.html', other=other, messages=messages, max_length=MAX_LENGTH)
