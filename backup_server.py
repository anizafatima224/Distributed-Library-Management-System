
import socket
import threading
import sqlite3
import json

DB_NAME = "library_distributed.db"
db_lock = threading.Lock()


def handle_client(conn, addr):

    print(f"⚠️ [BACKUP THREAD] Handling client {addr} on Secondary Node")

    while True:

        try:

            request_data = conn.recv(4096).decode("utf-8")

            if not request_data:
                break

            request = json.loads(request_data)
            action = request.get("action")

            response = {
                "status": "error",
                "message": "Invalid Request"
            }

            with db_lock:

                db_conn = sqlite3.connect(DB_NAME)
                cursor = db_conn.cursor()

                # View Books
                if action == "view_books":

                    cursor.execute("SELECT * FROM books")

                    response = {
                        "status": "success",
                        "data": cursor.fetchall()
                    }

                # Add Book
                elif action == "add_book":

                    cursor.execute(
                        """
                        INSERT INTO books
                        (title, author, category)
                        VALUES (?, ?, ?)
                        """,
                        (
                            request.get("title"),
                            request.get("author"),
                            request.get("category")
                        )
                    )

                    db_conn.commit()

                    response = {
                        "status": "success",
                        "message": "[BACKUP NODE] Book added successfully."
                    }

                # Issue Book
                elif action == "issue_book":

                    book_id = request.get("book_id")

                    cursor.execute(
                        "UPDATE books SET status='Issued' WHERE id=?",
                        (book_id,)
                    )

                    db_conn.commit()

                    response = {
                        "status": "success",
                        "message": "[BACKUP NODE] Book issued successfully."
                    }

                # Return Book
                elif action == "return_book":

                    book_id = request.get("book_id")

                    cursor.execute(
                        "UPDATE books SET status='Available' WHERE id=?",
                        (book_id,)
                    )

                    db_conn.commit()

                    response = {
                        "status": "success",
                        "message": "[BACKUP NODE] Book returned successfully."
                    }

                # Delete Book
                elif action == "delete_book":

                    book_id = request.get("book_id")

                    cursor.execute(
                        "SELECT * FROM books WHERE id=?",
                        (book_id,)
                    )

                    row = cursor.fetchone()

                    if row:

                        cursor.execute(
                            "DELETE FROM books WHERE id=?",
                            (book_id,)
                        )

                        db_conn.commit()

                        response = {
                            "status": "success",
                            "message": f"[BACKUP NODE] Book ID {book_id} deleted successfully."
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

            print(f"[BACKUP ERROR] {e}")
            break

    conn.close()

    print(
        f"🔴 [BACKUP THREAD CLOSED] Client {addr} disconnected."
    )


def start_backup():

    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.bind(("localhost", 9998))

    server.listen()

    print(
        "💾 [BACKUP NODE] Secondary Failover Server active on Port 9998..."
    )

    while True:

        conn, addr = server.accept()

        thread = threading.Thread(
            target=handle_client,
            args=(conn, addr)
        )

        thread.daemon = True
        thread.start()


if __name__ == "__main__":
    start_backup()

