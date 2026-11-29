# AI-assisted: written by Claude (Anthropic) at Daniel Cronin's direction and reviewed by him.
from datetime import datetime

from flask import (
    Blueprint, abort, flash, g, redirect, render_template, request, url_for
)

from app.auth import login_required
from app.db import get_db

bp = Blueprint('meetups', __name__, url_prefix='/meetups')

MEET_AT_FORMAT = '%Y-%m-%d %H:%M'


def _blocked_between(db, user_a, user_b):
    # Either direction counts, as on the matches page
    return db.execute(
        'SELECT 1 FROM blocks WHERE (blocker_id = ? AND blocked_id = ?)'
        ' OR (blocker_id = ? AND blocked_id = ?)',
        (user_a, user_b, user_b, user_a)
    ).fetchone() is not None


@bp.app_template_filter('meetup_time')
def meetup_time(value):
    # '2026-12-05 10:00' -> 'Sat, Dec 5 at 10:00 AM'
    moment = datetime.strptime(value, MEET_AT_FORMAT)
    return moment.strftime('%a, %b ') + str(moment.day) + moment.strftime(' at %I:%M %p').replace(' 0', ' ')


@bp.route('/')
@login_required
def index():
    me = g.user['id']
    rows = get_db().execute(
        'SELECT m.*, rd.name AS requester_dog, td.name AS recipient_dog,'
        ' ru.username AS requester_name, tu.username AS recipient_name'
        ' FROM meetups m'
        ' JOIN dogs rd ON rd.id = m.requester_dog_id JOIN dogs td ON td.id = m.recipient_dog_id'
        ' JOIN users ru ON ru.id = m.requester_id JOIN users tu ON tu.id = m.recipient_id'
        ' WHERE m.requester_id = ? OR m.recipient_id = ? ORDER BY m.meet_at',
        (me, me)
    ).fetchall()
    return render_template(
        'meetups/index.html',
        incoming=[m for m in rows if m['recipient_id'] == me and m['status'] == 'pending'],
        upcoming=[m for m in rows if m['status'] == 'accepted'],
        sent=[m for m in rows if m['requester_id'] == me and m['status'] != 'accepted'],
    )


@bp.route('/new/<int:dog_id>', methods=('GET', 'POST'))
@login_required
def create(dog_id):
    db = get_db()
    me = g.user['id']
    their_dog = db.execute(
        'SELECT d.*, u.username AS owner_name FROM dogs d JOIN users u ON u.id = d.owner_id'
        ' WHERE d.id = ?', (dog_id,)
    ).fetchone()
    if their_dog is None or their_dog['owner_id'] == me or _blocked_between(db, me, their_dog['owner_id']):
        abort(404)

    my_dogs = db.execute('SELECT * FROM dogs WHERE owner_id = ? ORDER BY name', (me,)).fetchall()
    if not my_dogs:
        flash('Add a dog profile first to request a meetup.')
        return redirect(url_for('dogs.create'))

    if request.method == 'POST':
        my_dog_id = request.form.get('my_dog_id', '')
        park = request.form.get('park', '').strip()
        day = request.form.get('date', '').strip()
        time = request.form.get('time', '').strip()
        my_dog = next((d for d in my_dogs if str(d['id']) == my_dog_id), None)
        try:
            meet_at = datetime.strptime(f'{day} {time}', MEET_AT_FORMAT)
        except ValueError:
            meet_at = None
        error = None

        if my_dog is None:
            error = 'Choose which of your dogs is going.'
        elif not park:
            error = 'Park is required.'
        elif meet_at is None:
            error = 'Date and time are required.'
        elif meet_at <= datetime.now():
            error = 'Pick a date and time in the future.'

        if error is None:
            db.execute(
                'INSERT INTO meetups (requester_id, recipient_id, requester_dog_id, recipient_dog_id, park, meet_at)'
                ' VALUES (?, ?, ?, ?, ?, ?)',
                (me, their_dog['owner_id'], my_dog['id'], their_dog['id'], park, meet_at.strftime(MEET_AT_FORMAT))
            )
            db.commit()
            flash(f"Meetup request sent to {their_dog['owner_name']}.")
            return redirect(url_for('meetups.index'))

        flash(error)

    return render_template('meetups/create.html', dog=their_dog, my_dogs=my_dogs)


@bp.route('/<int:meetup_id>/<any(accept, decline):action>', methods=('POST',))
@login_required
def respond(meetup_id, action):
    db = get_db()
    meetup = db.execute(
        "SELECT * FROM meetups WHERE id = ? AND recipient_id = ? AND status = 'pending'",
        (meetup_id, g.user['id'])
    ).fetchone()
    if meetup is None:
        abort(404)
    status = 'accepted' if action == 'accept' else 'declined'
    db.execute('UPDATE meetups SET status = ? WHERE id = ?', (status, meetup_id))
    db.commit()
    flash('Meetup accepted.' if status == 'accepted' else 'Meetup declined.')
    return redirect(url_for('meetups.index'))
