from datetime import date, datetime, timedelta
from flask import Blueprint, jsonify, render_template, request, session
from auth import tutor_required
import db

bp = Blueprint('tutor', __name__)
MODES = ('online', 'offline', 'both')


def tid():
    return session['user_id']


def fail(msg, code=400, fields=None):
    return jsonify(error=msg, fields=fields or {}), code


def parse_time(s):
    try:
        return datetime.strptime(s or '', '%H:%M').strftime('%H:%M')
    except ValueError:
        return None


# ---------------------------------------------------------------- pages
@bp.get('/tutor/profile')
@tutor_required
def profile_page():
    return render_template('tutor/profile.html')


@bp.get('/tutor/availability')
@tutor_required
def availability_page():
    return render_template('tutor/availability.html')


@bp.get('/tutor/requests')
@tutor_required
def requests_page():
    return render_template('tutor/requests.html')


# ---------------------------------------------------------------- profile API
@bp.get('/api/tutor/profile')
@tutor_required
def get_profile():
    p = db.query("""SELECT bio, experience_years, CAST(hourly_fee AS DOUBLE) AS hourly_fee, teaching_mode,
                           area_name, CAST(latitude AS DOUBLE) AS latitude, CAST(longitude AS DOUBLE) AS longitude, radius_km
                    FROM tutor_profiles WHERE user_id=%s""", (tid(),), one=True) or {}
    p['subjects'] = db.query('SELECT subject, level FROM tutor_subjects WHERE tutor_id=%s ORDER BY subject', (tid(),))
    p['qualifications'] = db.query('SELECT degree, institution, year FROM tutor_qualifications WHERE tutor_id=%s ORDER BY year DESC', (tid(),))
    return jsonify(p)


@bp.put('/api/tutor/profile')
@tutor_required
def save_profile():
    d = request.get_json(silent=True) or {}
    f = {}

    bio = (d.get('bio') or '').strip()[:1000]
    try:
        fee = round(float(d.get('hourly_fee')), 2)
        if not 0 < fee <= 10000: raise ValueError
    except (TypeError, ValueError):
        fee = None; f['hourly_fee'] = 'Enter an hourly fee between 1 and 10,000.'
    try:
        exp = int(d.get('experience_years'))
        if not 0 <= exp <= 60: raise ValueError
    except (TypeError, ValueError):
        exp = None; f['experience_years'] = 'Enter years of experience between 0 and 60.'
    mode = d.get('teaching_mode')
    if mode not in MODES:
        f['teaching_mode'] = 'Choose a teaching mode.'

    subjects, seen = [], set()
    for s in d.get('subjects') or []:
        name, level = (s.get('subject') or '').strip()[:100], (s.get('level') or '').strip()[:50]
        if name and (name.lower(), level) not in seen:
            seen.add((name.lower(), level)); subjects.append((name, level))
    if not subjects:
        f['subjects'] = 'Add at least one subject.'

    quals = []
    for q in d.get('qualifications') or []:
        deg, inst = (q.get('degree') or '').strip()[:150], (q.get('institution') or '').strip()[:150]
        try:
            yr = int(q.get('year')) if q.get('year') not in (None, '') else None
            if yr is not None and not 1950 <= yr <= date.today().year + 1: raise ValueError
        except (TypeError, ValueError):
            f['qualifications'] = 'Check the year on each qualification.'; continue
        if deg and inst: quals.append((deg, inst, yr))

    area = (d.get('area_name') or '').strip()[:150] or None
    lat = lng = None; radius = 5
    if mode in ('offline', 'both'):
        try:
            lat, lng = float(d.get('latitude')), float(d.get('longitude'))
            if not (-90 <= lat <= 90 and -180 <= lng <= 180): raise ValueError
        except (TypeError, ValueError):
            f['area'] = 'Pick your teaching area on the map.'
        try:
            radius = int(d.get('radius_km'))
            if not 1 <= radius <= 100: raise ValueError
        except (TypeError, ValueError):
            f['radius_km'] = 'Radius must be 1 to 100 km.'

    if f:
        return fail('Please fix the highlighted fields.', 422, f)

    conn = db.get_db(); cur = conn.cursor()
    try:
        cur.execute("""INSERT INTO tutor_profiles (user_id,bio,experience_years,hourly_fee,teaching_mode,area_name,latitude,longitude,radius_km)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                       ON DUPLICATE KEY UPDATE bio=VALUES(bio), experience_years=VALUES(experience_years),
                         hourly_fee=VALUES(hourly_fee), teaching_mode=VALUES(teaching_mode), area_name=VALUES(area_name),
                         latitude=VALUES(latitude), longitude=VALUES(longitude), radius_km=VALUES(radius_km)""",
                    (tid(), bio, exp, fee, mode, area, lat, lng, radius))
        cur.execute('DELETE FROM tutor_subjects WHERE tutor_id=%s', (tid(),))
        cur.executemany('INSERT INTO tutor_subjects (tutor_id,subject,level) VALUES (%s,%s,%s)', [(tid(), *s) for s in subjects])
        cur.execute('DELETE FROM tutor_qualifications WHERE tutor_id=%s', (tid(),))
        if quals:
            cur.executemany('INSERT INTO tutor_qualifications (tutor_id,degree,institution,year) VALUES (%s,%s,%s,%s)', [(tid(), *q) for q in quals])
        conn.commit()
    except Exception:
        conn.rollback(); raise
    finally:
        cur.close()
    return jsonify(ok=True)


# ---------------------------------------------------------------- availability API
@bp.get('/api/tutor/slots')
@tutor_required
def list_slots():
    op = '>=' if request.args.get('scope', 'upcoming') == 'upcoming' else '<'   # whitelisted, safe to format
    rows = db.query(f"""SELECT id, DATE_FORMAT(slot_date,'%%Y-%%m-%%d') AS `date`, TIME_FORMAT(start_time,'%%H:%%i') AS `start`,
                              TIME_FORMAT(end_time,'%%H:%%i') AS `end`, is_booked
                       FROM availability_slots WHERE tutor_id=%s AND slot_date {op} CURDATE()
                       ORDER BY slot_date, start_time""", (tid(),))
    return jsonify(slots=rows)


@bp.post('/api/tutor/slots')
@tutor_required
def add_slots():
    d = request.get_json(silent=True) or {}
    try:
        day = datetime.strptime(d.get('date') or '', '%Y-%m-%d').date()
    except ValueError:
        return fail('Choose a date.')
    start, end = parse_time(d.get('start')), parse_time(d.get('end'))
    if not start or not end: return fail('Choose a start and end time.')
    if end <= start: return fail('End time must be after start time.')
    if day < date.today(): return fail('Choose today or a future date.')
    try:
        weeks = max(0, min(int(d.get('repeat_weeks') or 0), 12))
    except (TypeError, ValueError):
        weeks = 0

    created = skipped = 0
    conn = db.get_db(); cur = conn.cursor()
    try:
        for w in range(weeks + 1):
            dd = day + timedelta(weeks=w)
            cur.execute("""SELECT 1 FROM availability_slots WHERE tutor_id=%s AND slot_date=%s
                           AND start_time < %s AND end_time > %s LIMIT 1""", (tid(), dd, end, start))
            if cur.fetchone():
                skipped += 1; continue
            cur.execute('INSERT INTO availability_slots (tutor_id,slot_date,start_time,end_time) VALUES (%s,%s,%s,%s)', (tid(), dd, start, end))
            created += 1
        conn.commit()
    except Exception:
        conn.rollback(); raise
    finally:
        cur.close()
    if not created:
        return fail('This overlaps a slot you already added.', 409)
    return jsonify(created=created, skipped=skipped), 201


@bp.delete('/api/tutor/slots/<int:slot_id>')
@tutor_required
def delete_slot(slot_id):
    _, n = db.execute('DELETE FROM availability_slots WHERE id=%s AND tutor_id=%s AND is_booked=0', (slot_id, tid()))
    if not n:
        return fail('This slot is booked or no longer exists.', 409)
    return jsonify(ok=True)


# ---------------------------------------------------------------- booking requests API
@bp.get('/api/tutor/bookings')
@tutor_required
def list_bookings():
    status = request.args.get('status', 'pending')
    if status not in ('pending', 'accepted', 'rejected', 'cancelled'):
        return fail('Unknown status.')
    rows = db.query("""SELECT b.id, u.name AS student, u.email AS student_email, u.phone AS student_phone, b.subject,
                              DATE_FORMAT(b.booking_date,'%%Y-%%m-%%d') AS `date`, TIME_FORMAT(b.start_time,'%%H:%%i') AS `start`,
                              TIME_FORMAT(b.end_time,'%%H:%%i') AS `end`, b.mode, b.note, b.status
                       FROM bookings b JOIN users u ON u.id=b.student_id
                       WHERE b.tutor_id=%s AND b.status=%s ORDER BY b.booking_date, b.start_time""", (tid(), status))
    for r in rows:                      # contact details only after acceptance
        if r['status'] != 'accepted':
            r.pop('student_email'); r.pop('student_phone')
    counts = {r['status']: r['n'] for r in db.query('SELECT status, COUNT(*) AS n FROM bookings WHERE tutor_id=%s GROUP BY status', (tid(),))}
    return jsonify(bookings=rows, counts=counts)


@bp.post('/api/tutor/bookings/<int:booking_id>/<action>')
@tutor_required
def decide_booking(booking_id, action):
    if action not in ('accept', 'reject'):
        return fail('Unknown action.', 404)
    conn = db.get_db(); cur = conn.cursor(dictionary=True)
    try:
        cur.execute('SELECT * FROM bookings WHERE id=%s AND tutor_id=%s FOR UPDATE', (booking_id, tid()))
        b = cur.fetchone()
        if not b: conn.rollback(); return fail('Request not found.', 404)
        if b['status'] != 'pending': conn.rollback(); return fail(f"This request was already {b['status']}.", 409)
        if action == 'accept':
            cur.execute("""SELECT 1 FROM bookings WHERE tutor_id=%s AND status='accepted' AND booking_date=%s
                           AND start_time < %s AND end_time > %s LIMIT 1""", (tid(), b['booking_date'], b['end_time'], b['start_time']))
            if cur.fetchone(): conn.rollback(); return fail('This overlaps a session you already accepted.', 409)
            cur.execute("UPDATE bookings SET status='accepted' WHERE id=%s", (booking_id,))
            cur.execute("""UPDATE availability_slots SET is_booked=1 WHERE tutor_id=%s AND slot_date=%s
                           AND start_time < %s AND end_time > %s""", (tid(), b['booking_date'], b['end_time'], b['start_time']))
        else:
            cur.execute("UPDATE bookings SET status='rejected' WHERE id=%s", (booking_id,))
        conn.commit()
    except Exception:
        conn.rollback(); raise
    finally:
        cur.close()
    return jsonify(ok=True, status='accepted' if action == 'accept' else 'rejected')
