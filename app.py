import os, secrets
from flask import Flask, abort, g, render_template, request, session
from config import Config
from database.db import get_db, init_db, close_db
from database.seed import seed_data
from routes.auth import bp as auth
from routes.portal import bp as portal

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(test_config or {})
    app.register_blueprint(auth)
    app.register_blueprint(portal)
    app.teardown_appcontext(close_db)

    @app.before_request
    def load_user():
        uid = session.get("uid")
        g.user = get_db().execute("SELECT * FROM users WHERE id=? AND active=1", (uid,)).fetchone() if uid else None
        if request.method == "POST" and not app.config.get("TESTING"):
            if not secrets.compare_digest(request.form.get("csrf", ""), session.get("csrf", "-")):
                abort(400)

    @app.context_processor
    def csrf():
        session.setdefault("csrf", secrets.token_hex(16))
        return {"csrf": session["csrf"]}

    @app.get("/")
    def index():
        stats = get_db().execute("""SELECT (SELECT COUNT(*) FROM donations) donations,
          (SELECT COUNT(*) FROM requests) requests,
          (SELECT COUNT(*) FROM deliveries WHERE delivery_status='delivered') delivered""").fetchone()
        return render_template("index.html", stats=stats)

    for code in (400, 403, 404, 500):
        app.register_error_handler(code, lambda e: (render_template("error.html", e=e), getattr(e, "code", 500)))

    @app.cli.command("init-db")
    def init_command():
        init_db()
        print("Database ready:", app.config["DATABASE"])

    if os.environ.get("VERCEL"):
        # Never give a public site the documented admin password
        if not os.environ.get("ADMIN_PASSWORD"):
            os.environ["ADMIN_PASSWORD"] = secrets.token_urlsafe(16)
        with app.app_context():
            seed_data()
    return app

app = create_app()

if __name__ == "__main__":
    app.run()
