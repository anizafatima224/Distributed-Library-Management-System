
import socket
import json
import tkinter as tk
from tkinter import messagebox, ttk
import threading


class AdvancedDistributedClient:

    def __init__(self, root):
        self.root = root
        self.root.title("Enterprise Distributed Library Network (PDC Project)")
        self.root.geometry("850x550")
        self.root.configure(bg="#f4f6f9")

        self.server_ports = [9999, 9998]
        self.current_port = 9999

        self.setup_ui()
        self.refresh_catalog_async()

    def send_request_on_fresh_socket(self, request):

        for port in self.server_ports:
            try:
                client_sock = socket.socket(
                    socket.AF_INET,
                    socket.SOCK_STREAM
                )

                client_sock.settimeout(2.5)
                client_sock.connect(("localhost", port))

                client_sock.sendall(
                    json.dumps(request).encode("utf-8")
                )

                response_data = client_sock.recv(8192).decode("utf-8")

                client_sock.close()

                if response_data:
                    self.current_port = port
                    return json.loads(response_data)

            except Exception:
                print(f"⚠️ Node on Port {port} unavailable...")
                continue

        return {
            "status": "error",
            "message": "Cluster Communication Error!"
        }

    def send_request_worker(self, request, callback):

        response = self.send_request_on_fresh_socket(request)

        self.root.after(
            0,
            self.update_node_label
        )

        self.root.after(
            0,
            lambda: callback(response)
        )

    def send_request_async(self, request, callback):

        threading.Thread(
            target=self.send_request_worker,
            args=(request, callback),
            daemon=True
        ).start()

    def update_node_label(self):

        if self.current_port == 9999:

            self.node_label.config(
                text=f"Connected Node: Port {self.current_port} (Primary Operational)",
                fg="#2ecc71"
            )

        elif self.current_port == 9998:

            self.node_label.config(
                text=f"Connected Node: Port {self.current_port} (Backup Node Active)",
                fg="#e74c3c"
            )

        else:

            self.node_label.config(
                text="Cluster Offline",
                fg="#7f8c8d"
            )

    def setup_ui(self):

        status_frame = tk.Frame(
            self.root,
            bg="#2c3e50",
            height=40
        )

        status_frame.pack(fill="x")

        self.node_label = tk.Label(
            status_frame,
            text="Checking Cluster...",
            bg="#2c3e50",
            fg="white",
            font=("Arial", 10, "bold")
        )

        self.node_label.pack(
            side="left",
            padx=15,
            pady=8
        )

        form_frame = tk.LabelFrame(
            self.root,
            text="➕ Add Distributed Book",
            bg="#f4f6f9",
            font=("Arial", 11, "bold")
        )

        form_frame.pack(
            fill="x",
            padx=15,
            pady=10
        )

        tk.Label(
            form_frame,
            text="Title:",
            bg="#f4f6f9"
        ).grid(row=0, column=0, padx=5)

        self.title_ent = tk.Entry(form_frame, width=20)
        self.title_ent.grid(row=0, column=1)

        tk.Label(
            form_frame,
            text="Author:",
            bg="#f4f6f9"
        ).grid(row=0, column=2, padx=5)

        self.author_ent = tk.Entry(form_frame, width=20)
        self.author_ent.grid(row=0, column=3)

        tk.Label(
            form_frame,
            text="Category:",
            bg="#f4f6f9"
        ).grid(row=0, column=4, padx=5)

        self.cat_combo = ttk.Combobox(
            form_frame,
            values=[
                "Computer Science",
                "Literature",
                "Networking",
                "Mathematics"
            ],
            width=15
        )

        self.cat_combo.current(0)
        self.cat_combo.grid(row=0, column=5)

        tk.Button(
            form_frame,
            text="Add Book",
            bg="#27ae60",
            fg="white",
            command=self.add_book
        ).grid(row=0, column=6, padx=10)

        catalog_frame = tk.LabelFrame(
            self.root,
            text="📚 Library Catalog",
            bg="#f4f6f9",
            font=("Arial", 11, "bold")
        )

        catalog_frame.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=5
        )

        self.tree = ttk.Treeview(
            catalog_frame,
            columns=(
                "ID",
                "Title",
                "Author",
                "Category",
                "Status"
            ),
            show="headings"
        )

        self.tree.heading("ID", text="ID")
        self.tree.heading("Title", text="Title")
        self.tree.heading("Author", text="Author")
        self.tree.heading("Category", text="Category")
        self.tree.heading("Status", text="Status")

        self.tree.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        act_frame = tk.Frame(
            self.root,
            bg="#f4f6f9"
        )

        act_frame.pack(pady=15)

        tk.Button(
            act_frame,
            text="🔄 Refresh",
            bg="#2980b9",
            fg="white",
            width=15,
            command=self.refresh_catalog_async
        ).pack(side="left", padx=5)

        tk.Button(
            act_frame,
            text="🔒 Issue Book",
            bg="#e67e22",
            fg="white",
            width=15,
            command=self.issue_book
        ).pack(side="left", padx=5)

        tk.Button(
            act_frame,
            text="🔓 Return Book",
            bg="#8e44ad",
            fg="white",
            width=15,
            command=self.return_book
        ).pack(side="left", padx=5)

        tk.Button(
            act_frame,
            text="🗑 Delete Book",
            bg="#c0392b",
            fg="white",
            width=15,
            command=self.delete_book
        ).pack(side="left", padx=5)

    def refresh_catalog_async(self):

        self.send_request_async(
            {"action": "view_books"},
            self.handle_view_books_response
        )

    def handle_view_books_response(self, response):

        if response.get("status") == "success":

            for item in self.tree.get_children():
                self.tree.delete(item)

            for book in response["data"]:
                self.tree.insert("", "end", values=book)

        else:
            messagebox.showerror(
                "Error",
                response.get("message")
            )

    def add_book(self):

        title = self.title_ent.get().strip()
        author = self.author_ent.get().strip()
        category = self.cat_combo.get()

        if not title or not author:
            messagebox.showwarning(
                "Input Missing",
                "Enter title and author."
            )
            return

        def callback(response):

            if response.get("status") == "success":

                messagebox.showinfo(
                    "Success",
                    response["message"]
                )

                self.title_ent.delete(0, tk.END)
                self.author_ent.delete(0, tk.END)

                self.refresh_catalog_async()

            else:
                messagebox.showerror(
                    "Error",
                    response.get("message")
                )

        self.send_request_async(
            {
                "action": "add_book",
                "title": title,
                "author": author,
                "category": category
            },
            callback
        )

    def issue_book(self):

        selected = self.tree.selection()

        if not selected:
            return

        book_id = self.tree.item(selected)["values"][0]

        self.send_request_async(
            {
                "action": "issue_book",
                "book_id": book_id
            },
            lambda r: self.refresh_catalog_async()
        )

    def return_book(self):

        selected = self.tree.selection()

        if not selected:
            return

        book_id = self.tree.item(selected)["values"][0]

        self.send_request_async(
            {
                "action": "return_book",
                "book_id": book_id
            },
            lambda r: self.refresh_catalog_async()
        )

    def delete_book(self):

        selected = self.tree.selection()

        if not selected:
            messagebox.showwarning(
                "Select Book",
                "Please select a book."
            )
            return

        book_id = self.tree.item(selected)["values"][0]

        if not messagebox.askyesno(
            "Confirm Delete",
            f"Delete Book ID {book_id} ?"
        ):
            return

        def callback(response):

            if response.get("status") == "success":

                messagebox.showinfo(
                    "Deleted",
                    response["message"]
                )

                self.refresh_catalog_async()

            else:

                messagebox.showerror(
                    "Error",
                    response.get("message")
                )

        self.send_request_async(
            {
                "action": "delete_book",
                "book_id": book_id
            },
            callback
        )


if __name__ == "__main__":

    root = tk.Tk()

    app = AdvancedDistributedClient(root)

    root.mainloop()

