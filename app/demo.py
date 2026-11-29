# AI-assisted: written by Claude (Anthropic) at Daniel Cronin's direction and reviewed by him.
# The demo dogs and their ZIP codes come from Elizabeth Lee's presentation script (slide 6).
import secrets

import click
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

from app.db import get_db, init_db_if_needed

# The other owners' dogs in the live demo (presentation slide 6). Against a new
# medium / athletic / outgoing dog in Bryant (72022) they rank:
#   Bella  72205  ~13 mi  same traits      24.0 / 24  (local tier, no distance penalty)
#   Buddy  72201  ~15 mi  same traits      22.5 / 24  (just past 15 mi, mid-tier penalty)
#   Tank   90210  ~1474 mi opposite traits  4.0 / 24
# tests/test_release.py pins these scores so the demo can't drift from the slides.
DEMO_DOGS = [
    # owner email, dog name, age, sex, ZIP, size, energy level, temperament
    ('bella.owner@pawlink.demo', 'Bella', 2, 'Female', '72205', 3, 4, 4),
    ('buddy.owner@pawlink.demo', 'Buddy', 3, 'Male', '72201', 3, 4, 4),
    ('tank.owner@pawlink.demo', 'Tank', 6, 'Male', '90210', 5, 1, 1),
]


def seed_demo():
    """Adds the demo owners and dogs that are missing; returns how many dogs it added."""
    init_db_if_needed()
    db = get_db()
    added = 0
    for email, name, age, sex, zip_code, size, energy_level, temperament in DEMO_DOGS:
        owner = db.execute('SELECT id FROM users WHERE email = ?', (email,)).fetchone()
        if owner is None:
            # Nobody logs in as a demo owner and the repo is public, so the
            # password is random and never stored anywhere but as a hash
            cursor = db.execute(
                'INSERT INTO users (email, username, password_hash) VALUES (?, ?, ?)',
                (email, email.split('@')[0], generate_password_hash(secrets.token_urlsafe(24)))
            )
            owner_id = cursor.lastrowid
        else:
            owner_id = owner['id']

        exists = db.execute(
            'SELECT 1 FROM dogs WHERE owner_id = ? AND name = ?', (owner_id, name)
        ).fetchone()
        if exists is None:
            db.execute(
                'INSERT INTO dogs (owner_id, name, age, sex, zip_code, size, energy_level, temperament)'
                ' VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                (owner_id, name, age, sex, zip_code, size, energy_level, temperament)
            )
            added += 1
    db.commit()
    return added


@click.command('seed-demo')
@with_appcontext
def seed_demo_command():
    added = seed_demo()
    click.echo(f'Added {added} demo dog(s).')


def init_app(app):
    app.cli.add_command(seed_demo_command)
