import csv
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from add_book import (AddBookWindow, BookDetailWindow, CATEGORIES,
                      DEFAULT_GENRES, show)
from database import DatabaseModel
from openlibrary import get_book_details, search_books

# Names of the tables columns
COLUMNS = (
    ("title", "Title", 250),
    ("authors", "Author(s)", 120),
    ("year", "Year", 70),
    ("isbn", "ISBN", 120),
    ("category", "Category", 120),
    ("genre", "Genre", 120),
    ("copies", "Copies", 70),
    ("available", "Available", 70),
)
COLUMN_IDS = ("title", "authors", "year", "isbn", "category", "genre",
              "copies", "available")  # ids for the table columns

# Books added the first time the app opens
STARTER_SEARCHES = [
    ("author", "agatha christie", "Non-academic", "Mystery"),
    ("author", "jane austen", "Non-academic", "Fiction"),
    ("title", "introduction to algorithms", "Academic", "Computer Science"),
    ("author", "walter isaacson", "Non-academic", "Biography"),
]


# Joins the author names into one string
def author_names(book):
    names = []
    for author in book["authors"]:
        names.append(author["name"])
    return ", ".join(names)


# Value used to sort a column (empty years count as 0)
def sort_key(value):
    if value is None:
        return 0
    if isinstance(value, str):
        return value.lower()
    return value


class Dashboard:
    # Builds the main window
    def __init__(self, root):
        self.root = root
        self.root.title("Library Inventory Screener")
        self.root.geometry("1000x600")
        self.root.minsize(960, 500)
        # Runs quit_app when the X button is clicked
        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)

        # Every section of the window
        self.main_frame = ttk.Frame(self.root, padding=10)
        self.main_frame.pack(fill="both", expand=True)

        self.db = DatabaseModel()
        self.books = []

        # Which column the table is sorted by, and in which direction
        self.sort_column = None
        self.sort_reverse = False

        self.build_menu_bar()
        self.build_search_bar()
        self.build_status_bar()
        self.build_buttons()
        self.build_table()
        self.add_starter_books()
        self.load_books()

    # Books, View and File menus at the top
    def build_menu_bar(self):
        menu_frame = ttk.Frame(self.main_frame)
        menu_frame.pack(fill="x", pady=(0, 5))

        self.add_menu(menu_frame, "Books", [
            ("Add Book", self.add_book),
            ("Edit", self.edit_book),
            ("Delete", self.delete_book),
            ("View Details", self.view_details),
        ])
        self.add_menu(menu_frame, "View", [
            ("Refresh", self.load_books),
        ])
        self.add_menu(menu_frame, "File", [
            ("Export to CSV", self.export_csv),
            (None, None),
            ("Quit", self.quit_app),
        ])

    # Makes one menu
    def add_menu(self, parent, label, items):
        button = ttk.Menubutton(parent, text=label)
        menu = tk.Menu(button, tearoff=0)
        button["menu"] = menu
        for item_label, command in items:
            if item_label is None:
                menu.add_separator()
            else:
                menu.add_command(label=item_label, command=command)
        button.pack(side="left")

    # Search box, field dropdown, filters and buttons
    def build_search_bar(self):
        self.search_text = tk.StringVar()
        self.search_field = tk.StringVar(value="Title")
        self.category_filter = tk.StringVar(value="All")
        self.genre_filter = tk.StringVar(value="All")

        search_frame = ttk.Frame(self.main_frame)
        search_frame.pack(fill="x", pady=(0, 10))

        ttk.Button(search_frame, text="Clear",
                   command=self.clear_search).pack(side="right", padx=5)
        ttk.Button(search_frame, text="Search",
                   command=self.search).pack(side="right", padx=5)

        ttk.Label(search_frame, text="Search:").pack(side="left", padx=5)
        search_entry = ttk.Entry(search_frame, textvariable=self.search_text,
                                 width=10)
        search_entry.pack(side="left", padx=5, fill="x", expand=True)
        search_entry.bind("<Return>", self.search)
        ttk.Combobox(search_frame, textvariable=self.search_field,
                     values=["Title", "Author", "ISBN"], state="readonly",
                     width=8).pack(side="left", padx=5)

        ttk.Label(search_frame, text="Category:").pack(side="left", padx=5)
        ttk.Combobox(search_frame, textvariable=self.category_filter,
                     values=["All"] + CATEGORIES, state="readonly",
                     width=16).pack(side="left", padx=5)

        ttk.Label(search_frame, text="Genre:").pack(side="left", padx=5)
        self.genre_box = ttk.Combobox(search_frame,
                                      textvariable=self.genre_filter,
                                      values=["All"], state="readonly",
                                      width=16)
        self.genre_box.pack(side="left", padx=5)

    # The catalogue table with a scrollbar
    def build_table(self):
        table_frame = ttk.Frame(self.main_frame)
        table_frame.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(table_frame, columns=COLUMN_IDS,
                                 show="headings", selectmode="browse")

        for col_id, heading, width in COLUMNS:
            # c=col_id so each heading sorts its own column
            self.tree.heading(col_id, text=heading,
                              command=lambda c=col_id: self.sort_by(c))
            if width == 70:
                anchor = "center"
            else:
                anchor = "w"
            self.tree.column(col_id, width=width, anchor=anchor)

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical",
                                  command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)

    # Book count at the bottom of the window
    def build_status_bar(self):
        self.status_text = tk.StringVar()
        ttk.Label(self.main_frame, textvariable=self.status_text,
                  anchor="w").pack(side="bottom", fill="x", pady=(5, 0))

    # Add, Edit, Delete and View Details buttons at the bottom
    def build_buttons(self):
        button_frame = ttk.Frame(self.main_frame)
        button_frame.pack(side="bottom", fill="x", pady=(10, 0))

        buttons = [
            ("Add Book", self.add_book),
            ("Edit", self.edit_book),
            ("Delete", self.delete_book),
            ("View Details", self.view_details),
        ]
        for text, command in buttons:
            ttk.Button(button_frame, text=text,
                       command=command).pack(side="left", padx=5)

    # Adds books from Open Library if the database is empty
    def add_starter_books(self):
        if self.db.get_all_books():
            return
        for field, text, category, genre in STARTER_SEARCHES:
            try:
                results = search_books(field, text)
            except OSError:
                messagebox.showwarning(
                    "Starter Books",
                    "Could not connect to Open Library.")
                return
            for result in results[:5]:
                book = get_book_details(result)
                book["category"] = category
                book["genre"] = genre
                book["copies"] = 3
                book["available"] = 3
                try:
                    self.db.add_book(book)
                except ValueError:
                    # Skip books that are already saved or missing info
                    continue

    # Gets all the books from the database
    def load_books(self):
        self.books = self.db.get_all_books()

        # Updates the genre filter
        genres = self.db.get_genres()
        self.genre_box["values"] = ["All"] + genres
        if self.genre_filter.get() not in ["All"] + genres:
            self.genre_filter.set("All")

        self.apply_sort()
        self.reload_books()

    # Shows the books that match the search
    def reload_books(self):
        self.refresh_table(self.matching_books())

    # Sorts the books by the chosen column
    def apply_sort(self):
        if self.sort_column is None:
            return
        index = COLUMN_IDS.index(self.sort_column)
        self.books.sort(key=lambda b: sort_key(self.raw_values(b)[index]),
                        reverse=self.sort_reverse)

    # Books that match the search and filters
    def matching_books(self):
        text = self.search_text.get().strip().lower()
        field = self.search_field.get()
        category = self.category_filter.get()
        genre = self.genre_filter.get()

        results = []
        for book in self.books:
            if field == "Title":
                value = book["title"]
            elif field == "Author":
                value = author_names(book)
            else:
                value = book["isbn"] or ""

            if text not in str(value).lower():
                continue
            if category != "All" and category != book["category"]:
                continue
            if genre != "All" and genre != book["genre"]:
                continue
            results.append(book)
        return results

    # Fills the table with the books
    def refresh_table(self, books):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for book in books:
            self.tree.insert("", "end", iid=str(book["id"]),
                             values=self.book_values(book))
        self.status_text.set(str(len(books)) + " books")

    # The values for one row
    def raw_values(self, book):
        return (book["title"], author_names(book), book["year"],
                book["isbn"] or "", book["category"], book["genre"],
                book["copies"], book["available"])

    # The values shown in the table
    def book_values(self, book):
        values = []
        for value in self.raw_values(book):
            values.append(show(value))
        return tuple(values)

    # Sorts when a column heading is clicked
    def sort_by(self, col_id):
        if col_id == self.sort_column:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column = col_id
            self.sort_reverse = False

        self.apply_sort()
        self.reload_books()

    # Clears the search and filters
    def clear_search(self):
        self.search_text.set("")
        self.search_field.set("Title")
        self.category_filter.set("All")
        self.genre_filter.set("All")
        self.reload_books()

    # Called by the Search button and the Enter key
    def search(self, event=None):
        self.reload_books()

    # Gets the id of the selected book
    def get_selected_id(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No selection",
                                   "Please select a book first.")
            return None
        return int(selected[0])

    # Finds the book with this id
    def find_book(self, book_id):
        for book in self.books:
            if book["id"] == book_id:
                return book

    # Opens the Add Book window
    def add_book(self):
        self.add_window = AddBookWindow(self.root, self.db, self.load_books)

    # Opens the Edit window for the selected book
    def edit_book(self):
        book_id = self.get_selected_id()
        if book_id is None:
            return
        book = self.find_book(book_id)
        self.edit_window = EditBookWindow(self.root, self.db, book,
                                          self.load_books)

    # Deletes the selected book
    def delete_book(self):
        book_id = self.get_selected_id()
        if book_id is None:
            return
        book = self.find_book(book_id)
        if messagebox.askyesno("Delete", "Delete '" + book["title"] + "'?"):
            self.db.delete_book(book_id)
            self.load_books()

    # Opens the Book Details window for the selected book
    def view_details(self):
        book_id = self.get_selected_id()
        if book_id is None:
            return
        self.details_window = BookDetailWindow(self.root,
                                               self.find_book(book_id))

    # Saves every book to a CSV file
    def export_csv(self):
        path = filedialog.asksaveasfilename(
            title="Export to CSV", defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if not path:
            return

        headings = []
        for col_id, heading, width in COLUMNS:
            headings.append(heading)

        with open(path, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(headings)
            for book in self.books:
                writer.writerow(self.book_values(book))
        messagebox.showinfo("Export to CSV",
                            "Exported " + str(len(self.books)) + " books")

    # Asks before closing the app
    def quit_app(self):
        if messagebox.askokcancel("Quit",
                                  "Do you want to quit?"):
            self.root.destroy()


class EditBookWindow:
    # Builds the edit window
    def __init__(self, parent, db, book, on_save):
        self.db = db
        self.book = book
        self.on_save = on_save

        self.window = tk.Toplevel(parent)
        self.window.title("Edit Book")
        # Keeps this window on top until it is closed
        self.window.transient(parent)
        self.window.grab_set()

        self.build_info_section()
        self.build_library_section()
        self.build_buttons()
        self.window.bind("<Return>", self.save)

    # Locked fields that come from Open Library
    def build_info_section(self):
        frame = ttk.LabelFrame(self.window, text="From Open Library",
                               padding=10)
        frame.pack(fill="x", padx=10, pady=(10, 5))

        fields = [
            ("Title:", self.book["title"]),
            ("Author(s):", author_names(self.book)),
            ("Year:", self.book["year"]),
            ("ISBN:", self.book["isbn"]),
        ]
        # Kept on self so the boxes do not go blank
        self.info_vars = []
        row = 0
        for label, value in fields:
            var = tk.StringVar(value=str(value))
            self.info_vars.append(var)
            ttk.Label(frame, text=label).grid(row=row, column=0,
                                              sticky="w", padx=5, pady=2)
            ttk.Entry(frame, textvariable=var, state="readonly",
                      width=40).grid(row=row, column=1, sticky="ew",
                                     padx=5, pady=2)
            row += 1

        frame.columnconfigure(1, weight=1)

    # Fields that can be edited
    def build_library_section(self):
        frame = ttk.LabelFrame(self.window, text="Library details",
                               padding=10)
        frame.pack(fill="x", padx=10, pady=5)

        self.category_var = tk.StringVar(value=self.book["category"])
        self.genre_var = tk.StringVar(value=self.book["genre"])
        self.copies_var = tk.StringVar(value=str(self.book["copies"]))
        self.available_var = tk.StringVar(value=str(self.book["available"]))

        # Category and Genre are dropdowns
        dropdowns = [
            ("Category:", self.category_var, CATEGORIES),
            ("Genre:", self.genre_var, DEFAULT_GENRES),
        ]
        row = 0
        for label, var, values in dropdowns:
            ttk.Label(frame, text=label).grid(row=row, column=0,
                                              sticky="w", padx=5, pady=2)
            ttk.Combobox(frame, textvariable=var, values=values,
                         state="readonly").grid(row=row, column=1,
                                                sticky="ew", padx=5, pady=2)
            row += 1

        # Copies and Available are text boxes
        entries = [
            ("Copies:", self.copies_var),
            ("Available:", self.available_var),
        ]
        for label, var in entries:
            ttk.Label(frame, text=label).grid(row=row, column=0,
                                              sticky="w", padx=5, pady=2)
            ttk.Entry(frame, textvariable=var).grid(row=row, column=1,
                                                    sticky="ew",
                                                    padx=5, pady=2)
            row += 1

        frame.columnconfigure(1, weight=1)

    # Save and Cancel buttons
    def build_buttons(self):
        frame = ttk.Frame(self.window)
        frame.pack(fill="x", padx=10, pady=(5, 10))
        ttk.Button(frame, text="Cancel",
                   command=self.window.destroy).pack(side="right")
        ttk.Button(frame, text="Save",
                   command=self.save).pack(side="right", padx=5)

    # Saves the changes
    def save(self, event=None):
        try:
            self.db.update_book(self.book["id"], self.copies_var.get(),
                                self.available_var.get(),
                                self.category_var.get(),
                                self.genre_var.get())
        except ValueError as error:
            messagebox.showerror("Invalid input", str(error),
                                 parent=self.window)
            return
        self.on_save()
        self.window.destroy()
