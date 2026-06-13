
import sqlite3

DB_NAME = "library_distributed.db"


def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Books Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            category TEXT NOT NULL,
            status TEXT DEFAULT 'Available'
        )
    """)

    # Transaction Logs Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            client_address TEXT,
            action TEXT,
            details TEXT
        )
    """)

    # Sample Data
    cursor.execute("SELECT COUNT(*) FROM books")

    if cursor.fetchone()[0] == 0:

        sample_books = [
            ("Distributed Systems", "Andrew S. Tanenbaum", "Computer Science"),
            ("Parallel Computing", "Ananth Grama", "Computer Science"),
            ("Cloud Architecture", "Richard Stevens", "Networking"),
            ("Main Anmol", "AnizaAmna", "Literature")
        ]

        cursor.executemany(
            "INSERT INTO books (title, author, category) VALUES (?, ?, ?)",
            sample_books
        )

        conn.commit()
        print("✅ Distributed Database Initialized Successfully!")

    else:
        print("✅ Database Already Exists.")

    conn.close()


def show_books():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM books")

    books = cursor.fetchall()

    print("\n📚 BOOK RECORDS\n")

    for book in books:
        print(book)

    conn.close()


if __name__ == "__main__":
    init_db()
    show_books()

