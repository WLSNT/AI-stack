import sqlite3

def migrate():
    print("Migrating database...")
    conn = sqlite3.connect("ai_teams.db")
    cursor = conn.cursor()
    
    try:
        # Check if column exists
        cursor.execute("SELECT is_pinned FROM sessions LIMIT 1")
    except sqlite3.OperationalError:
        # Column doesn't exist, add it
        print("Adding is_pinned column to sessions table...")
        cursor.execute("ALTER TABLE sessions ADD COLUMN is_pinned BOOLEAN DEFAULT 0")
        conn.commit()
        print("Migration successful!")
    except Exception as e:
        print(f"Migration failed: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    migrate()
