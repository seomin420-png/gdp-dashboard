import sqlite3
import pandas as pd

DB_NAME = "trading_journal.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trade_date TEXT,
            ticker TEXT,
            buy_price REAL,
            buy_qty INTEGER,
            sell_price REAL,
            sell_qty INTEGER,
            tranche TEXT,
            buy_reason TEXT,
            sell_reason TEXT,
            pnl REAL,
            pnl_pct REAL
        )
    ''')
    
    # 안전한 컬럼 추가 (기존 데이터 보존)
    try: cursor.execute("ALTER TABLE trades ADD COLUMN status TEXT DEFAULT '🟢 최종 매매 마감'")
    except: pass
    try: cursor.execute("ALTER TABLE trades ADD COLUMN image_path TEXT DEFAULT ''") # 일봉용으로 사용
    except: pass
    try: cursor.execute("ALTER TABLE trades ADD COLUMN image_path_minute TEXT DEFAULT ''") # 분봉용 추가!
    except: pass
        
    conn.commit()
    conn.close()

def insert_trade(trade_date, ticker, buy_price, buy_qty, sell_price, sell_qty, tranche, buy_reason, sell_reason, pnl, pnl_pct, status, image_path, image_path_minute):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO trades (trade_date, ticker, buy_price, buy_qty, sell_price, sell_qty, tranche, buy_reason, sell_reason, pnl, pnl_pct, status, image_path, image_path_minute)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (str(trade_date), ticker, buy_price, buy_qty, sell_price, sell_qty, tranche, buy_reason, sell_reason, pnl, pnl_pct, status, image_path, image_path_minute))
    conn.commit()
    conn.close()

def get_all_trades():
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query("SELECT * FROM trades ORDER BY trade_date DESC", conn)
    conn.close()
    return df

def get_daily_summary():
    conn = sqlite3.connect(DB_NAME)
    query = "SELECT trade_date, SUM(pnl) as total_pnl FROM trades GROUP BY trade_date"
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def update_trade(trade_id, trade_date, ticker, buy_price, buy_qty, sell_price, sell_qty, tranche, buy_reason, sell_reason, pnl, pnl_pct, status):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE trades SET 
        trade_date = ?, ticker = ?, buy_price = ?, buy_qty = ?, sell_price = ?, sell_qty = ?, 
        tranche = ?, buy_reason = ?, sell_reason = ?, pnl = ?, pnl_pct = ?, status = ?
        WHERE id = ?
    ''', (str(trade_date), ticker, buy_price, buy_qty, sell_price, sell_qty, tranche, buy_reason, sell_reason, pnl, pnl_pct, status, trade_id))
    conn.commit()
    conn.close()

def delete_trade(trade_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM trades WHERE id = ?', (trade_id,))
    conn.commit()
    conn.close()