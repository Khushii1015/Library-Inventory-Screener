# CCT211-Project-2
A Tkinter desktop app for managing a small library catalogue. Books are looked up through the Open Library API, given library details (category, genre, copies, copies available), and saved in a local SQLite database. The catalogue can be searched, filtered, sorted, edited, deleted from and exported to CSV.
## Team
Khushboo Gill, Aya Zabian, David Gbolge
## Run

    python3 main.py

The first time the app opens with an empty database, it fills the catalogue with books from Open Library (internet needed once). To start fresh, delete `data/library.db`.
## Group member work
- David: database.py & validators.py
- Aya: openlibrary.pu & add_book.py
- Khushboo: dashboard.py & main.py
## Quick Note
There are around 20 books that are shown when the application is opened. All the other books from the API can be added by clicking "Add Book". They won't show up when they are searched for without being added if they are not already on the table when the application is opened. 
