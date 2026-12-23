"""Library Management System - Python, Tkinter (GUI) and SQLite (database)."""
import csv
import sqlite3
import tkinter as tk
from datetime import date, timedelta
from tkinter import ttk, messagebox, simpledialog

LOAN_DAYS = 14      # days a book may be kept
FINE_PER_DAY = 10   # fine for each late day
NAVY, BG, GOLD = "#1f3d36", "#f7f3ea", "#c9a24b"


class Library:
    """Database and business rules (kept separate from the GUI)."""

    def __init__(self, path="library_pro.db"):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS books(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, author TEXT NOT NULL,
            member TEXT, due TEXT)""")

    def add(self, title, author):
        title, author = title.strip(), author.strip()
        if not title or not author:
            raise ValueError("Title and author are required.")
        with self.db:
            return self.db.execute(
                "INSERT INTO books(title, author) VALUES(?, ?)",
                (title, author)).lastrowid

    def get(self, book_id):
        row = self.db.execute(
            "SELECT member, due FROM books WHERE id=?", (book_id,)).fetchone()
        if row is None:
            raise ValueError("Book not found.")
        return row

    def issue(self, book_id, member, today=None):
        member = member.strip()
        if not member:
            raise ValueError("Enter the member name.")
        if self.get(book_id)[0]:
            raise ValueError("Book is already issued.")
        due = (today or date.today()) + timedelta(days=LOAN_DAYS)
        with self.db:
            self.db.execute("UPDATE books SET member=?, due=? WHERE id=?",
                            (member, due.isoformat(), book_id))
        return due

    def give_back(self, book_id, today=None):
        member, due = self.get(book_id)
        if not member:
            raise ValueError("Book is not issued.")
        late = ((today or date.today()) - date.fromisoformat(due)).days
        with self.db:
            self.db.execute("UPDATE books SET member=NULL, due=NULL WHERE id=?",
                            (book_id,))
        return max(late, 0) * FINE_PER_DAY

    def set_due(self, book_id, text):
        if not self.get(book_id)[0]:
            raise ValueError("Book is not issued.")
        try:
            due = date.fromisoformat(text.strip())
        except ValueError:
            raise ValueError("Use a real date as YYYY-MM-DD.")
        with self.db:
            self.db.execute("UPDATE books SET due=? WHERE id=?",
                            (due.isoformat(), book_id))

    def delete(self, book_id):
        if self.get(book_id)[0]:
            raise ValueError("Return the book before deleting it.")
        with self.db:
            self.db.execute("DELETE FROM books WHERE id=?", (book_id,))

    def search(self, text=""):
        like = f"%{text.strip()}%"
        return self.db.execute(
            """SELECT id, title, author, COALESCE(member, 'Available'),
                      COALESCE(due, '-') FROM books
               WHERE title LIKE ? OR author LIKE ? ORDER BY id""",
            (like, like)).fetchall()


def add_sample_data(lib):
    """Fill an empty library with demo books (two issued, one overdue)."""
    if lib.search():
        return
    for title, author in (
            ("Introduction to Algorithms", "Thomas H. Cormen"),
            ("Clean Code", "Robert C. Martin"),
            ("Database System Concepts", "Abraham Silberschatz"),
            ("Computer Networks", "Andrew S. Tanenbaum"),
            ("Operating System Concepts", "Abraham Silberschatz"),
            ("Pride and Prejudice", "Jane Austen"),
            ("Peer-e-Kamil", "Umera Ahmed"),
            ("Raja Gidh", "Bano Qudsia")):
        lib.add(title, author)
    lib.issue(2, "Ayesha")
    lib.issue(7, "Fatima")
    lib.issue(4, "Sana", date.today() - timedelta(days=LOAN_DAYS + 3))


class App(tk.Tk):
    """Graphical user interface."""

    def __init__(self, library):
        super().__init__()
        self.lib = library
        self.title("Library Management System")
        self.geometry("1100x740")
        self.minsize(900, 620)
        self.configure(bg=BG)
        self.style_widgets()

        header = tk.Frame(self, bg=NAVY)
        header.pack(fill="x")
        tk.Label(header, text="\U0001F4DA  Library Management System", bg=NAVY, fg="white",
                 font=("Georgia", 24, "bold")).pack(pady=(18, 2))
        tk.Label(header, text="Designed by Khadija", bg=NAVY, fg=GOLD,
                 font=("Georgia", 11, "italic")).pack(pady=(0, 14))
        tk.Frame(self, bg=GOLD, height=4).pack(fill="x")

        cards = tk.Frame(self, bg=BG)
        cards.pack(fill="x", padx=14, pady=(16, 0))
        self.stats = {}
        for name in ("\U0001F4D6 Total Books", "\u2705 Available", "\U0001F464 Issued", "\u23F0 Overdue"):
            card = tk.Frame(cards, bg="white", highlightthickness=1,
                            highlightbackground=GOLD)
            card.pack(side="left", expand=True, fill="x", padx=6)
            self.stats[name] = tk.Label(card, text="0", bg="white", fg=NAVY,
                                        font=("Georgia", 22, "bold"))
            self.stats[name].pack(pady=(8, 0))
            tk.Label(card, text=name, bg="white", fg="#6b6257",
                     font=("Segoe UI", 10)).pack(pady=(0, 8))

        form = tk.Frame(self, bg="white", padx=16, pady=14)
        form.pack(fill="x", padx=20, pady=(20, 12))
        self.fields = {}
        for col, name in enumerate(("Title", "Author", "Member", "Search")):
            form.columnconfigure(col, weight=1)
            tk.Label(form, text=name, bg="white", fg=NAVY,
                     font=("Segoe UI", 10, "bold")).grid(row=0, column=col, sticky="w", padx=6)
            self.fields[name] = ttk.Entry(form, font=("Segoe UI", 11))
            self.fields[name].grid(row=1, column=col, sticky="ew", padx=6, ipady=4)
        self.fields["Search"].bind("<KeyRelease>", lambda e: self.refresh())

        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=20)
        for text, action, color in (("\u2795 Add Book", self.add, "#1f6f5b"),
                                    ("\U0001F4E4 Issue", self.issue, "#8a6d1f"),
                                    ("\U0001F4E5 Return", self.give_back, "#46627f"),
                                    ("\U0001F5D1 Delete", self.delete, "#8c3b3b"),
                                    ("\U0001F4C5 Due Date", self.edit_due, "#6b4c7a"),
                                    ("\U0001F4BE Export", self.export, "#1f3d36")):
            tk.Button(bar, text=text, command=action, bg=color, fg="white",
                      activebackground=NAVY, activeforeground="white",
                      font=("Segoe UI", 11, "bold"), relief="flat", cursor="hand2",
                      width=12, pady=6).pack(side="left", padx=(0, 8))

        row = tk.Frame(self, bg=BG)
        row.pack(fill="x", padx=20, pady=(12, 0))
        tk.Label(row, text="\U0001F50D Show:", bg=BG, fg=NAVY,
                 font=("Segoe UI", 11, "bold")).pack(side="left")
        self.view = ttk.Combobox(row, state="readonly", width=12,
                                 values=("All", "Available", "Issued", "Overdue"))
        self.view.set("All")
        self.view.pack(side="left", padx=8)
        self.view.bind("<<ComboboxSelected>>", lambda e: self.refresh())

        cols = ("ID", "Title", "Author", "Status / Member", "Due Date", "Fine (Rs.)")
        self.table = ttk.Treeview(self, columns=cols, show="headings")
        for c, w in zip(cols, (50, 290, 220, 170, 120, 100)):
            self.table.heading(c, text=c)
            self.table.column(c, width=w, anchor="center" if c in ("ID", "Due Date", "Fine (Rs.)") else "w")
        self.table.tag_configure("even", background="#f3ecda")
        self.table.tag_configure("issued", foreground="#8a6d1f")
        self.table.tag_configure("late", foreground="#c0392b")
        self.table.pack(fill="both", expand=True, padx=20, pady=16)
        self.refresh()

    def style_widgets(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", font=("Segoe UI", 11), rowheight=32,
                        background="white", fieldbackground="white")
        style.configure("Treeview.Heading", font=("Segoe UI", 11, "bold"),
                        background=NAVY, foreground="white", padding=8)
        style.map("Treeview.Heading", background=[("active", NAVY)])
        style.map("Treeview", background=[("selected", "#1f6f5b")],
                  foreground=[("selected", "white")])

    def value(self, name):
        return self.fields[name].get()

    def selected(self):
        chosen = self.table.selection()
        if not chosen:
            raise ValueError("Select a book in the table first.")
        return self.table.item(chosen[0])["values"][0]

    def run(self, action):
        """Run an action, show its message or error, then redraw the table."""
        try:
            message = action()
            if message:
                messagebox.showinfo("Done", message)
        except ValueError as error:
            messagebox.showerror("Error", str(error))
        self.refresh()

    def add(self):
        def action():
            self.lib.add(self.value("Title"), self.value("Author"))
            self.fields["Title"].delete(0, "end")
            self.fields["Author"].delete(0, "end")
        self.run(action)

    def issue(self):
        self.run(lambda: f"Due on {self.lib.issue(self.selected(), self.value('Member'))}")

    def give_back(self):
        self.run(lambda: f"Returned. Fine: Rs. {self.lib.give_back(self.selected())}")

    def edit_due(self):
        def action():
            book_id = self.selected()
            member, due = self.lib.get(book_id)
            if not member:
                raise ValueError("Book is not issued.")
            text = simpledialog.askstring("Edit Due Date", "New date (YYYY-MM-DD):",
                                          initialvalue=due, parent=self)
            if text:
                self.lib.set_due(book_id, text)
        self.run(action)

    def delete(self):
        def action():
            book_id = self.selected()
            if messagebox.askyesno("Confirm", "Delete this book?"):
                self.lib.delete(book_id)
        self.run(action)

    def refresh(self):
        self.table.delete(*self.table.get_children())
        books = self.lib.search()
        issued = [row for row in books if row[3] != "Available"]
        today = date.today().isoformat()
        counts = (len(books), len(books) - len(issued), len(issued),
                  sum(row[4] < today for row in issued))
        for label, count in zip(self.stats.values(), counts):
            label.config(text=count)
        view, number = self.view.get(), 0
        for row in self.lib.search(self.value("Search")):
            taken = row[3] != "Available"
            late = (date.today() - date.fromisoformat(row[4])).days if taken else 0
            if ((view == "Available" and taken) or (view == "Issued" and not taken)
                    or (view == "Overdue" and late <= 0)):
                continue
            tags = ["even"] if number % 2 else []
            if taken:
                tags.append("late" if late > 0 else "issued")
            self.table.insert("", "end", tags=tags,
                              values=(*row, max(late, 0) * FINE_PER_DAY))
            number += 1

    def export(self):
        def action():
            with open("library_report.csv", "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file)
                writer.writerow(("ID", "Title", "Author", "Status / Member", "Due Date"))
                writer.writerows(self.lib.search())
            return "Report saved as library_report.csv"
        self.run(action)


if __name__ == "__main__":
    library = Library()
    add_sample_data(library)
    App(library).mainloop()
