import datetime as dt
import html
import json
import os
import re
import sqlite3
import threading
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

DB = os.getenv('DB', '/data/events.sqlite')
ORIGINS = {'https://brainworks.io', 'https://www.brainworks.io'}


def today():
    return dt.datetime.now(dt.timezone.utc).date()


def init():
    with closing(sqlite3.connect(DB)) as db:
        db.execute('PRAGMA journal_mode=WAL')
        db.execute('CREATE TABLE IF NOT EXISTS events(day TEXT, action TEXT, source TEXT, device TEXT, region TEXT)')
        db.execute('CREATE INDEX IF NOT EXISTS by_day ON events(day)')


def record(event):
    if not isinstance(event, dict) or set(event) != {'action','source','device','region'}:
        raise ValueError
    a, s, d, r = (event[k] for k in ('action','source','device','region'))
    if not all(isinstance(x, str) for x in (a,s,d,r)) or a not in ('visit','view','email','phone'):
        raise ValueError
    if d not in ('Mobile','Desktop','Tablet') or not re.fullmatch('[A-Z]{2}|Unknown', r):
        raise ValueError
    if len(s) > 100 or not re.fullmatch('[a-z0-9.-]+', s):
        raise ValueError
    day = today()
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute('DELETE FROM events WHERE day < ?', (str(day-dt.timedelta(days=365)),))
        db.execute('INSERT INTO events VALUES(?,?,?,?,?)', (str(day),a,s,d,r))


def report(query):
    end = dt.date.fromisoformat(query.get('end',[str(today())])[0])
    start = dt.date.fromisoformat(query.get('start',[str(end-dt.timedelta(days=29))])[0])
    if not 0 <= (end-start).days <= 365:
        raise ValueError
    with closing(sqlite3.connect(DB)) as db:
        db.execute('BEGIN')
        def counts(column, views=False):
            where = " AND action IN ('visit','view')" if views else ''
            sql = f'SELECT {column}, count(*) FROM events WHERE day BETWEEN ? AND ?{where} GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 366'
            return dict(db.execute(sql, (str(start),str(end))))
        totals = counts('action')
        daily = counts('day', True)
        groups = [(title, counts(col, True)) for title,col in [('Referring domains','source'),('Devices','device'),('Browser regions','region')]]
    visits = totals.get('visit',0)
    views = visits + totals.get('view',0)
    metrics = [('Page views', views), ('New tab visits', visits), ('Email clicks', totals.get('email',0)), ('Phone clicks', totals.get('phone',0))]
    cards = ''.join(f'<article>{name}<strong>{n:,}</strong></article>' for name,n in metrics)
    peak = max(daily.values(),default=1)
    bars = ''
    for i in range((end-start).days+1):
        day = start + dt.timedelta(days=i)
        n = daily.get(str(day),0)
        bars += f'<i title="{day}: {n} views" style="height:{100*n/peak:.2f}%"></i>'
    panels = ''
    for title,items in groups:
        rows = ''.join(f'<p><span>{html.escape(label)}</span><b>{n:,}</b></p>' for label,n in list(items.items())[:10])
        panels += f'<article><h2>{title}</h2>{rows or "No views yet"}</article>'
    template = Path(__file__).with_name('dashboard.html').read_text()
    return template.replace('@start',str(start)).replace('@end',str(end)).replace('@cards',cards).replace('@bars',bars).replace('@panels',panels).encode()


class Quiet(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *args):
        pass

    def reply(self, code, body=b''):
        self.send_response(code)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(body)


class Collector(Quiet):
    def do_GET(self):
        self.reply(404)

    def do_POST(self):
        if self.path != '/event' or self.headers.get('Origin') not in ORIGINS:
            return self.reply(403)
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0 < size <= 512 or self.headers.get_content_type() != 'text/plain':
                raise ValueError
            record(json.loads(self.rfile.read(size)))
        except ValueError:
            return self.reply(400)
        self.reply(204)


class Dashboard(Quiet):
    def do_GET(self):
        if self.headers.get('Host') not in ('127.0.0.1:8787','localhost:8787'):
            return self.reply(403)
        try:
            url = urlsplit(self.path)
            if url.path != '/':
                return self.reply(404)
            body = report(parse_qs(url.query))
        except ValueError:
            return self.reply(400,b'Choose a valid date range of up to 366 days.')
        self.reply(200,body)


if __name__ == '__main__':
    init()
    collector = ThreadingHTTPServer(('',8788),Collector)
    dashboard = ThreadingHTTPServer(('',8787),Dashboard)
    threading.Thread(target=collector.serve_forever,daemon=True).start()
    dashboard.serve_forever()
