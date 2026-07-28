import sqlite3
from pathlib import Path

p = Path('streak_tracker.db')
print('exists', p.exists(), 'path', p.resolve())
conn = sqlite3.connect(p)
cur = conn.cursor()
cur.execute('SELECT name FROM sqlite_master WHERE type="table"')
print(cur.fetchall())
cur.execute('SELECT slug, topic FROM trackers ORDER BY slug')
print(cur.fetchall())
conn.close()
