import socket
import threading
import sqlite3
import json

DB_NAME = "library_distributed.db"
db_lock = threading.Lock()


def check_and_init_db():
    with db_lock:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                category TEXT NOT NULL,
                status TEXT DEFAULT 'Available'
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                client_address TEXT,
                action TEXT,
                details TEXT
            )
        """)

        cursor.execute("SELECT COUNT(*) FROM books")

        if cursor.fetchone()[0] == 0:
            sample_books = [
                ("Distributed Systems", "Andrew S. Tanenbaum", "Computer Science"),
                ("Parallel Computing", "Ananth Grama", "Computer Science"),
                ("Cloud Architecture", "Richard Stevens", "Networking"),
                ("Main Anmol", "AnizaAmna", "Literature")
            ]

            for i, book in enumerate(sample_books, start=1):
                cursor.execute(
                    """
                    INSERT INTO books
                    (id, title, author, category)
                    VALUES (?, ?, ?, ?)
                    """,
                    (i, book[0], book[1], book[2])
                )

        conn.commit()
        conn.close()


def log_transaction(addr, action, details):
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO logs
            (client_address, action, details)
            VALUES (?, ?, ?)
            """,
            (str(addr), action, details)
        )

        conn.commit()
        conn.close()

    except Exception as e:
        print("Log Error:", e)


def handle_client(conn, addr):

    print(f"⚡ Client Connected: {addr}")

    while True:

        try:
            data = conn.recv(4096).decode("utf-8")

            if not data:
                break

            request = json.loads(data)

            action = request.get("action")

            response = {
                "status": "error",
                "message": "Unknown Request"
            }

            with db_lock:

                db_conn = sqlite3.connect(DB_NAME)
                cursor = db_conn.cursor()

                # VIEW BOOKS
                if action == "view_books":

                    cursor.execute(
                        "SELECT * FROM books ORDER BY id"
                    )

                    books = cursor.fetchall()

                    response = {
                        "status": "success",
                        "data": books
                    }

                # ADD BOOK
                elif action == "add_book":

                    title = request.get("title")
                    author = request.get("author")
                    category = request.get("category")

                    cursor.execute(
                        "SELECT MAX(id) FROM books"
                    )

                    max_id = cursor.fetchone()[0]

                    if max_id is None:
                        new_id = 1
                    else:
                        new_id = max_id + 1

                    cursor.execute(
                        """
                        INSERT INTO books
                        (id, title, author, category)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            new_id,
                            title,
                            author,
                            category
                        )
                    )

                    db_conn.commit()

                    response = {
                        "status": "success",
                        "message": f"Book '{title}' added successfully."
                    }

                # ISSUE BOOK
                elif action == "issue_book":

                    book_id = request.get("book_id")

                    cursor.execute(
                        """
                        SELECT status
                        FROM books
                        WHERE id = ?
                        """,
                        (book_id,)
                    )

                    row = cursor.fetchone()

                    if row and row[0] == "Available":

                        cursor.execute(
                            """
                            UPDATE books
                            SET status='Issued'
                            WHERE id=?
                            """,
                            (book_id,)
                        )

                        db_conn.commit()

                        response = {
                            "status": "success",
                            "message": "Book issued successfully."
                        }

                    else:

                        response = {
                            "status": "error",
                            "message": "Book already issued."
                        }

                # RETURN BOOK
                elif action == "return_book":

                    book_id = request.get("book_id")

                    cursor.execute(
                        """
                        SELECT status
                        FROM books
                        WHERE id=?
                        """,
                        (book_id,)
                    )

                    row = cursor.fetchone()

                    if row and row[0] == "Issued":

                        cursor.execute(
                            """
                            UPDATE books
                            SET status='Available'
                            WHERE id=?
                            """,
                            (book_id,)
                        )

                        db_conn.commit()

                        response = {
                            "status": "success",
                            "message": "Book returned successfully."
                        }

                    else:

                        response = {
                            "status": "error",
                            "message": "Book was not issued."
                        }

                # DELETE BOOK + RESET IDS
                elif action == "delete_book":

                    book_id = request.get("book_id")

                    cursor.execute(
                        """
                        SELECT *
                        FROM books
                        WHERE id=?
                        """,
                        (book_id,)
                    )

                    row = cursor.fetchone()

                    if row:

                        cursor.execute(
                            """
                            DELETE FROM books
                            WHERE id=?
                            """,
                            (book_id,)
                        )

                        # Temp table
                        cursor.execute("""
                            CREATE TABLE books_temp (
                                id INTEGER PRIMARY KEY,
                                title TEXT NOT NULL,
                                author TEXT NOT NULL,
                                category TEXT NOT NULL,
                                status TEXT DEFAULT 'Available'
                            )
                        """)

                        books = cursor.execute("""
                            SELECT title,
                                   author,
                                   category,
                                   status
                            FROM books
                            ORDER BY id
                        """).fetchall()

                        counter = 1

                        for book in books:

                            cursor.execute(
                                """
                                INSERT INTO books_temp
                                (id, title, author, category, status)
                                VALUES (?, ?, ?, ?, ?)
                                """,
                                (
                                    counter,
                                    book[0],
                                    book[1],
                                    book[2],
                                    book[3]
                                )
                            )

                            counter += 1

                        cursor.execute(
                            "DROP TABLE books"
                        )

                        cursor.execute(
                            """
                            ALTER TABLE books_temp
                            RENAME TO books
                            """
                        )

                        db_conn.commit()

                        response = {
                            "status": "success",
                            "message": "Book deleted and IDs refreshed."
                        }

                    else:

                        response = {
                            "status": "error",
                            "message": "Book not found."
                        }

                db_conn.close()

            conn.send(
                json.dumps(response).encode("utf-8")
            )

        except Exception as e:
            print("Error:", e)
            break

    conn.close()
    print(f"❌ Client Disconnected: {addr}")


def start_server():

    check_and_init_db()

    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.bind(("localhost", 9999))

    server.listen()

    print("🖥️ Primary Server Running On Port 9999")

    while True:

        conn, addr = server.accept()

        thread = threading.Thread(
            target=handle_client,
            args=(conn, addr)
        )

        thread.start()


if __name__ == "__main__":
    start_server()