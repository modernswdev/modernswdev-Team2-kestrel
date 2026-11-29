from flask import Flask, render_template, send_from_directory
import os

def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY='dev',
        DATABASE=os.path.join(app.instance_path, 'pawlink.sqlite'),
        PAWLINK_SANDBOX=False,  # public demo mode: a private throwaway copy per visitor (app/sandbox.py)
        SANDBOX_HOURS=24,
    )
    # FLASK_-prefixed environment variables override the defaults above, e.g.
    # FLASK_SECRET_KEY so a deployment doesn't ship with 'dev', FLASK_PAWLINK_SANDBOX=true
    app.config.from_prefixed_env()

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/healthz')
    def healthz():
        # For container health checks; answers without touching the database
        return {'status': 'healthy'}

    @app.route("/sw.js")
    def service_worker():
        return send_from_directory(app.static_folder, "sw.js",
                                   mimetype="application/javascript")

    if test_config is not None:
        app.config.from_mapping(test_config)
    
    os.makedirs(app.instance_path, exist_ok=True)

    from . import db
    db.init_app(app)

    # Before auth: in sandbox mode the visitor's database must be chosen first
    from . import sandbox
    sandbox.init_app(app)

    from . import auth
    app.register_blueprint(auth.bp)

    from . import dogs
    app.register_blueprint(dogs.bp)

    from . import matches
    app.register_blueprint(matches.bp)

    from . import meetups
    app.register_blueprint(meetups.bp)

    from . import messages
    app.register_blueprint(messages.bp)

    from . import demo
    demo.init_app(app)


    return app
