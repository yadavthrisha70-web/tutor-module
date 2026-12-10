import mysql.connector
from flask import g, current_app


def get_db():
    if 'db' not in g:
        c = current_app.config
        g.db = mysql.connector.connect(
            host=c['DB_HOST'], port=c['DB_PORT'], user=c['DB_USER'],
            password=c['DB_PASSWORD'], database=c['DB_NAME'])
    return g.db


def close_db(_e=None):
    conn = g.pop('db', None)
    if conn is not None:
        conn.close()


def init_app(app):
    app.teardown_appcontext(close_db)


def query(sql, args=(), one=False):
    cur = get_db().cursor(dictionary=True)
    cur.execute(sql, args)
    rows = cur.fetchall()
    cur.close()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, args=()):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(sql, args)
    conn.commit()
    last_id, n = cur.lastrowid, cur.rowcount
    cur.close()
    return last_id, n
