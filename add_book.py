import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from openlibrary import search_books, get_book_details, get_cover_url
import urllib.request
import io
from PIL import Image, ImageTk
CATEGORIES = ["Academic", "Non-academic"]
DEFAULT_GENRES = ["Fiction", "Computer Science", "Mystery", "Biography"]


# Handle missing values
def show(value):
    if value is None:
        return ""
    return str(value)


# Window for adding books
class AddBookWindow(tk.Toplevel):
    def __init__(self, parent, db, on_save):
        super().__init__(parent)
        self.db = db
        self.on_save = on_save
        self.title("Add Book")
        self.results = []
        self.selected_book = {}
        self.search_field = tk.StringVar()
        self.search_field.set("title")

        self.search_text = tk.StringVar()
        self.book_title = tk.StringVar()
        self.book_authors = tk.StringVar()
        self.book_year = tk.StringVar()
        self.category = tk.StringVar()
        self.genre = tk.StringVar()
        self.copies = tk.StringVar()
        self.available = tk.StringVar()

        self.create_widgets()

    # Create window layout
    def create_widgets(self):
        search_frame = tk.Frame(self)
        search_frame.pack(padx=10, pady=10)

        tk.Radiobutton(search_frame, text="Title",
                       variable=self.search_field,
                       value="title").grid(row=0, column=0)

        tk.Radiobutton(search_frame, text="Author",
                       variable=self.search_field,
                       value="author").grid(row=0, column=1)

        tk.Radiobutton(search_frame, text="ISBN", variable=self.search_field,
                       value="isbn").grid(row=0, column=2)
        tk.Entry(search_frame, textvariable=self.search_text,
                 width=30).grid(row=1, column=0, columnspan=3)
        tk.Button(search_frame, text="Search", command=self.search).grid(
            row=1, column=3, padx=5)

        # Create search results table
        results_frame = tk.Frame(self)
        results_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.table = ttk.Treeview(results_frame, columns=(
            "author", "year"), selectmode="browse", height=6)
        self.table.heading("#0", text="Title")
        self.table.heading("author", text="Author")
        self.table.heading("year", text="Year")
        self.table.column("#0", width=270)
        self.table.column("author", width=180)
        self.table.column("year", width=70)

        scrollbar = ttk.Scrollbar(
            results_frame, orient=tk.VERTICAL, command=self.table.yview)
        self.table.config(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.table.pack(side="left", fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.select_book)

        details_frame = tk.Frame(self)
        details_frame.pack(padx=10, pady=10)

        fields = [("Title", self.book_title), ("Author", self.book_authors),
                  ("First publication year", self.book_year)]
        for row, field in enumerate(fields):
            tk.Label(details_frame, text=field[0]).grid(
                row=row, column=0, sticky="w", padx=5)
            tk.Label(details_frame, textvariable=field[1]).grid(
                row=row, column=1, sticky="w")
        inventory_frame = tk.Frame(self)
        inventory_frame.pack(padx=10, pady=10)
        tk.Label(inventory_frame, text="Category").grid(row=0, column=0)
        ttk.Combobox(
            inventory_frame,
            textvariable=self.category,
            values=CATEGORIES,
            state="readonly").grid(row=0, column=1)
        tk.Label(inventory_frame, text="Genre").grid(row=1, column=0)
        ttk.Combobox(
            inventory_frame,
            textvariable=self.genre,
            values=sorted(set(DEFAULT_GENRES + self.db.get_genres()))
        ).grid(row=1, column=1)
        tk.Label(inventory_frame, text="Copies").grid(row=2, column=0)
        tk.Entry(inventory_frame, textvariable=self.copies).grid(
            row=2, column=1)

        tk.Label(inventory_frame, text="Available").grid(row=3, column=0)
        tk.Entry(inventory_frame, textvariable=self.available).grid(
            row=3, column=1)

        tk.Button(self, text="Add to Library",
                  command=self.save_book).pack(pady=10)
        tk.Button(self, text="Close", command=self.destroy).pack(pady=10)

    #  Clear book details
    def clear_details(self):
        self.selected_book = {}
        self.book_title.set("")
        self.book_authors.set("")
        self.book_year.set("")

    # Serach for books and show results
    def search(self):
        query = self.search_text.get()
        self.clear_details()
        self.results = []
        for row in self.table.get_children():
            self.table.delete(row)
        if not query:
            messagebox.showwarning("Search", "Enter a title or author.")
            return
        try:
            books = search_books(self.search_field.get(), query)
        except OSError:
            messagebox.showerror(
                "Search Failed", "Could not Reach Open Library")
            return
        self.results = [get_book_details(book) for book in books]
        if not self.results:
            messagebox.showinfo("Search results", "No matching books found.")
            return
        for row, book in enumerate(self.results):
            author = ", ".join([a["name"]
                               for a in book["authors"]])
            year = book["year"]
            if year is None:
                year = ""
            self.table.insert("", "end", iid=str(
                row), text=book["title"], values=(author, year))

    # Show selected book's details
    def select_book(self, event):
        selected = event.widget.selection()
        if not selected:
            self.clear_details()
            return

        book = self.results[int(selected[0])]
        self.selected_book = book
        self.book_title.set(book["title"])
        self.book_authors.set(", ".join([a["name"] for a in book["authors"]]))
        if book["year"] is None:
            self.book_year.set("")
        else:
            self.book_year.set(str(book["year"]))

    # Save book to database
    def save_book(self):
        if not self.selected_book:
            messagebox.showwarning("Add Book", "Please select a book.")
            return

        try:
            book = dict(self.selected_book)
            book["category"] = self.category.get()
            book["genre"] = self.genre.get()
            book["copies"] = self.copies.get()
            book["available"] = self.available.get()

            self.db.add_book(book)
        except ValueError as error:
            messagebox.showerror("Add Book", str(error))
            return

        self.on_save()
        self.destroy()


# Window for viewing book details
class BookDetailWindow(tk.Toplevel):
    def __init__(self, parent, book):
        super().__init__(parent)
        self.title("Book Details")
        self.book = book
        self.create_widgets()

    # Display book details
    def create_widgets(self):
        book = self.book
        authors = ", ".join([a["name"] for a in book["authors"]])

        fields = [
            ("Title", book["title"]),
            ("Author", authors),
            ("Year", book["year"]),
            ("ISBN", book.get("isbn")),
            ("Category", book.get("category")),
            ("Genre", book.get("genre")),
            ("Copies", book.get("copies")),
            ("Available", book.get("available"))]

        for row, field in enumerate(fields):
            tk.Label(self, text=field[0]).grid(row=row, column=0)
            tk.Label(self, text=field[1]).grid(row=row, column=1)
        if book.get("cover_id"):
            try:
                url = get_cover_url(book["cover_id"])
                with urllib.request.urlopen(url, timeout=10) as response:
                    image = Image.open(io.BytesIO(response.read()))
                image.thumbnail((150, 220))
                self.cover = ImageTk.PhotoImage(image)
                tk.Label(self, image=self.cover).grid(row=8, column=1)
            except OSError:
                tk.Label(self, text="Cover unavailable").grid(row=8, column=1)
        # Close Window
        tk.Button(self, text="Close", command=self.destroy).grid(
            row=9, column=1)
