
import socket
import threading
import sqlite3
import json

# Thread-safe database access
db_lock = threading.Lock()

def handle_client(conn, addr):
    print(f"[NEW CONNECTION] {addr} connected.")

    while True:
        try:
            request_data = conn.recv(4096).decode('utf-8')

            if not request_data:
                break

            request = json.loads(request_data)
            action = request.get("action")

            response = {
                "status": "error",
                "message": "Invalid Action"
            }

            with db_lock:
                db_conn = sqlite3.connect("library.db")
                cursor = db_conn.cursor()

                # View Books
                if action == "view_books":

                    cursor.execute("SELECT * FROM books")
                    books = cursor.fetchall()

                    response = {
                        "status": "success",
                        "data": books
                    }

                # Add Book
                elif action == "add_book":

                    title = request.get("title")
                    author = request.get("author")

                    cursor.execute(
                        "INSERT INTO books (title, author) VALUES (?, ?)",
                        (title, author)
                    )

                    db_conn.commit()

                    response = {
                        "status": "success",
                        "message": f"Book '{title}' added successfully!"
                    }

                # Issue Book
                elif action == "issue_book":

                    book_id = request.get("book_id")

                    cursor.execute(
                        "SELECT status FROM books WHERE id = ?",
                        (book_id,)
                    )

                    row = cursor.fetchone()

                    if row and row[0] == "Available":

                        cursor.execute(
                            "UPDATE books SET status = 'Issued' WHERE id = ?",
                            (book_id,)
                        )

                        db_conn.commit()

                        response = {
                            "status": "success",
                            "message": "Book issued successfully!"
                        }

                    else:
                        response = {
                            "status": "error",
                            "message": "Book is already issued or not found!"
                        }

                # Return Book
                elif action == "return_book":

                    book_id = request.get("book_id")

                    cursor.execute(
                        "SELECT status FROM books WHERE id = ?",
                        (book_id,)
                    )

                    row = cursor.fetchone()

                    if row and row[0] == "Issued":

                        cursor.execute(
                            "UPDATE books SET status = 'Available' WHERE id = ?",
                            (book_id,)
                        )

                        db_conn.commit()

                        response = {
                            "status": "success",
                            "message": "Book returned successfully!"
                        }

                    else:
                        response = {
                            "status": "error",
                            "message": "Book was not issued!"
                        }

                # Delete Book
                elif action == "delete_book":

                    book_id = request.get("book_id")

                    cursor.execute(
                        "SELECT * FROM books WHERE id = ?",
                        (book_id,)
                    )

                    row = cursor.fetchone()

                    if row:

                        cursor.execute(
                            "DELETE FROM books WHERE id = ?",
                            (book_id,)
                        )

                        db_conn.commit()

                        response = {
                            "status": "success",
                            "message": f"Book ID {book_id} deleted successfully!"
                        }

                    else:
                        response = {
                            "status": "error",
                            "message": "Book not found!"
                        }

                db_conn.close()

            conn.send(
                json.dumps(response).encode('utf-8')
            )

        except Exception as e:
            print(f"[ERROR] {e}")
            break

    conn.close()
    print(f"[DISCONNECTED] {addr} disconnected.")


def start_server():

    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.bind(("localhost", 9999))
    server.listen()

    print("[STARTING] Server is listening on port 9999...")

    while True:

        conn, addr = server.accept()

        thread = threading.Thread(
            target=handle_client,
            args=(conn, addr)
        )

        thread.start()

        print(
            f"[ACTIVE CONNECTIONS] {threading.active_count() - 1}"
        )


if __name__ == "__main__":
    start_server()