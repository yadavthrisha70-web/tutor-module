"""Minimal tutor auth so this module runs on its own.
If another member provides shared login/register, keep `tutor_required` and
make sure it sets session['user_id'], session['role'] and session['name']."""
import re
from functools import wraps
from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
import db

bp = Blueprint('auth', __name__)


def tutor_required(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if session.get('role') != 'tutor':
            if request.path.startswith('/api/'):
                return jsonify(error='Please log in as a tutor.'), 401
            return redirect(url_for('auth.login', next=request.path))
        return view(*a, **kw)
    return wrapped


def _safe_next(target):
    return target if target and target.startswith('/') and not target.startswith('//') else url_for('tutor.profile_page')


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        f = request.form
        name, email, phone = f.get('name', '').strip(), f.get('email', '').strip().lower(), f.get('phone', '').strip()
        pw, pw2 = f.get('password', ''), f.get('confirm', '')
        errors = []
        if len(name) < 2: errors.append('Enter your full name.')
        if not re.fullmatch(r'\S+@\S+\.\S+', email): errors.append('Enter a valid email address.')
        if not re.fullmatch(r'[+\d][\d\s-]{6,}', phone): errors.append('Enter a valid phone number.')
        if not re.fullmatch(r'(?=.*[A-Za-z])(?=.*\d).{8,}', pw): errors.append('Password needs 8+ characters with a letter and a number.')
        if pw != pw2: errors.append('Passwords do not match.')
        if not errors and db.query('SELECT id FROM users WHERE email=%s', (email,), one=True):
            errors.append('An account with this email already exists. Log in instead.')
        if errors:
            for e in errors: flash(e, 'danger')
            return render_template('register.html', form=f), 400
        uid, _ = db.execute("INSERT INTO users (name,email,phone,password_hash,role) VALUES (%s,%s,%s,%s,'tutor')",
                            (name, email, phone, generate_password_hash(pw)))
        db.execute('INSERT INTO tutor_profiles (user_id) VALUES (%s)', (uid,))
        session.clear()
        session.update(user_id=uid, role='tutor', name=name)
        return redirect(url_for('tutor.profile_page'))
    return render_template('register.html', form={})


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email, pw = request.form.get('email', '').strip().lower(), request.form.get('password', '')
        u = db.query('SELECT * FROM users WHERE email=%s', (email,), one=True)
        if not u or not check_password_hash(u['password_hash'], pw):
            flash('Email or password is incorrect.', 'danger')
        elif u['role'] != 'tutor':
            flash('This is a student account. Use the student login.', 'danger')
        else:
            session.clear()
            session.update(user_id=u['id'], role='tutor', name=u['name'])
            return redirect(_safe_next(request.args.get('next')))
        return render_template('login.html'), 401
    return render_template('login.html')


@bp.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))
