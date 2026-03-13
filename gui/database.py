import sqlite3
import json
import datetime

DB_FILE = "judge_history.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS submissions
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  timestamp TEXT,
                  source_code TEXT,
                  language TEXT,
                  verdict TEXT,
                  time REAL,
                  memory REAL,
                  compilation_output TEXT,
                  test_results JSON)''')
    conn.commit()
    conn.close()

def add_submission(source_code, language, verdict, time, memory, compilation_output, test_results):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    timestamp = datetime.datetime.now().isoformat()
    c.execute("INSERT INTO submissions (timestamp, source_code, language, verdict, time, memory, compilation_output, test_results) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
              (timestamp, source_code, language, verdict, time, memory, compilation_output, json.dumps(test_results)))
    conn.commit()
    conn.close()
    return c.lastrowid

def get_all_submissions():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, timestamp, language, verdict, time, memory FROM submissions ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    return rows

def get_submission(submission_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT * FROM submissions WHERE id=?", (submission_id,))
    row = c.fetchone()
    conn.close()
    return row

def clear_all_submissions():
    """Удаляет все записи из таблицы submissions и сбрасывает счётчик автоинкремента."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # Удаляем все строки
    c.execute("DELETE FROM submissions")
    # Сбрасываем автоинкремент (удаляем запись о последнем ID)
    c.execute("DELETE FROM sqlite_sequence WHERE name = 'submissions'")
    conn.commit()
    conn.close()