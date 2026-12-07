# CCT211-Project-2
A Tkinter desktop app for managing a small library catalogue. Books are looked up through the Open Library API, given library details (category, genre, copies, copies available), and saved in a local SQLite database. The catalogue can be searched, filtered, sorted, edited, deleted from and exported to CSV.
## Team
Khushboo Gill, Aya Zabian, David Gbolge
## Features
- Search by title, author or ISBN
- Filter by category and genre
- Sort by clicking a column heading
- Add books from Open Library
- Edit and delete books
- View book details with the cover image
- Export the catalogue to CSV
## Setup
Tkinter comes with Python, so the only thing to install is Pillow:

    pip install -r requirements.txt

## Run

    python3 main.py

The first time the app opens with an empty database, it fills the catalogue with books from Open Library (internet needed once). To start fresh, delete `data/library.db`.
## Tests

    python3 test_library.py

## Group member work
- David: database.py & validators.py
- Aya: openlibrary.py & add_book.py
- Khushboo: dashboard.py & main.py
## Quick Note
About 20 books are added the first time the app opens. To add more, use Add Book to search Open Library. Searching the main table only finds books already in the library.
