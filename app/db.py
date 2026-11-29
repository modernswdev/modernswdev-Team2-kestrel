import sqlite3
from flask import current_app, g
from flask.cli import with_appcontext
import click

def get_db():
    if 'db' not in g:
        # In demo-sandbox mode each visitor has their own file (app/sandbox.py sets g.db_path)
        g.db = sqlite3.connect(g.get('db_path') or current_app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()

    with current_app.open_resource('schema.sql') as f:
        db.executescript(f.read().decode('utf8'))

def init_db_if_needed():
    # schema.sql drops every table before creating it, so a container running
    # init-db on each start would wipe its data; this only runs it on an empty database
    db = get_db()
    has_tables = db.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'users'"
    ).fetchone()
    if has_tables is None:
        init_db()
        return True
    add_missing_tables()
    return False

def add_missing_tables():
    # A table added to schema.sql later (e.g. meetups) must reach databases that
    # already exist, without touching their data: run the CREATE TABLEs as
    # IF NOT EXISTS and skip the DROPs. Changing an existing table isn't covered.
    with current_app.open_resource('schema.sql') as f:
        schema = f.read().decode('utf8')
    statements = '\n'.join(line for line in schema.splitlines() if not line.startswith('DROP TABLE'))
    get_db().executescript(statements.replace('CREATE TABLE ', 'CREATE TABLE IF NOT EXISTS '))

@click.command('init-db')
def init_db_command():
    init_db()
    click.echo('Initialized the database.')

@click.command('ensure-db')
@with_appcontext
def ensure_db_command():
    if init_db_if_needed():
        click.echo('Initialized the database.')
    else:
        click.echo('Database already initialized; left it as is.')

def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(ensure_db_command)
    