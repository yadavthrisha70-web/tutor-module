import hmac
import secrets
from flask import Flask, abort, redirect, request, session, url_for
from config import Config
import db


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)

    from auth import bp as auth_bp
    from tutor import bp as tutor_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(tutor_bp)

    @app.before_request
    def csrf_protect():
        if 'csrf' not in session:
            session['csrf'] = secrets.token_hex(16)
        if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            token = request.headers.get('X-CSRF-Token') or request.form.get('csrf_token') or ''
            if not hmac.compare_digest(token, session['csrf']):
                abort(400)

    @app.context_processor
    def inject():
        pending = 0
        if session.get('role') == 'tutor':
            row = db.query("SELECT COUNT(*) AS n FROM bookings WHERE tutor_id=%s AND status='pending'",
                           (session['user_id'],), one=True)
            pending = row['n']
        return dict(csrf_token=session.get('csrf', ''), pending_count=pending)

    @app.get('/')
    def index():
        return redirect(url_for('tutor.profile_page'))

    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=True)
