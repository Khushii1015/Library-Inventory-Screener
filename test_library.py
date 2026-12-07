import unittest

from dashboard import author_names
from database import DatabaseModel
from openlibrary import get_book_details, get_cover_url
from validators import validate_book


# Sample book for the tests
def make_book(isbn="9780000000011"):
    return {
        "title": "Third Girl",
        "year": 1966,
        "isbn": isbn,
        "ol_work_key": "/works/" + isbn,
        "cover_id": None,
        "authors": [{"ol_key": "OL1A", "name": "Agatha Christie"}],
        "category": "Non-academic",
        "genre": "Mystery",
        "copies": 2,
        "available": 2,
    }


# Tests for validators.py
class TestValidators(unittest.TestCase):

    # Valid book passes
    def test_valid_book(self):
        book = validate_book(make_book())
        self.assertEqual(book["title"], "Third Girl")
        self.assertEqual(book["copies"], 2)

    # Empty title is rejected
    def test_empty_title(self):
        book = make_book()
        book["title"] = "  "
        with self.assertRaises(ValueError):
            validate_book(book)

    # Book with no authors is rejected
    def test_no_authors(self):
        book = make_book()
        book["authors"] = []
        with self.assertRaises(ValueError):
            validate_book(book)

    # Zero copies is rejected
    def test_zero_copies(self):
        book = make_book()
        book["copies"] = 0
        with self.assertRaises(ValueError):
            validate_book(book)

    # More available than copies is rejected
    def test_more_available_than_copies(self):
        book = make_book()
        book["available"] = 5
        with self.assertRaises(ValueError):
            validate_book(book)


# Tests for database.py
class TestDatabase(unittest.TestCase):

    # Use a test database in memory
    def setUp(self):
        self.db = DatabaseModel()
        self.db.close()
        self.db.path = ":memory:"
        self.db.open()
        self.db.create_tables()

    # Close the test database
    def tearDown(self):
        self.db.close()

    # Add a book and get it back
    def test_add_and_get_book(self):
        book_id = self.db.add_book(make_book())
        book = self.db.get_book(book_id)
        self.assertEqual(book["title"], "Third Girl")
        self.assertEqual(book["authors"][0]["name"], "Agatha Christie")
        self.assertEqual(len(self.db.get_all_books()), 1)

    # Same ISBN cannot be added twice
    def test_duplicate_isbn(self):
        self.db.add_book(make_book())
        with self.assertRaises(ValueError):
            self.db.add_book(make_book())

    # Update copies, available and genre
    def test_update_book(self):
        book_id = self.db.add_book(make_book())
        self.db.update_book(book_id, 5, 3, "Academic", "Computer Science")
        book = self.db.get_book(book_id)
        self.assertEqual(book["copies"], 5)
        self.assertEqual(book["available"], 3)
        self.assertEqual(book["genre"], "Computer Science")

    # Invalid update is rejected
    def test_update_book_invalid(self):
        book_id = self.db.add_book(make_book())
        with self.assertRaises(ValueError):
            self.db.update_book(book_id, 0, 0, "Academic", "Fiction")

    # Delete a book
    def test_delete_book(self):
        book_id = self.db.add_book(make_book())
        self.db.delete_book(book_id)
        self.assertEqual(self.db.get_all_books(), [])

    # Get the list of genres
    def test_get_genres(self):
        self.db.add_book(make_book())
        self.assertEqual(self.db.get_genres(), ["Mystery"])


# Tests for openlibrary.py
class TestOpenLibrary(unittest.TestCase):

    # Turn a search result into a book
    def test_get_book_details(self):
        result = {"title": "Third Girl", "author_name": ["Agatha Christie"],
                  "author_key": ["OL1A"], "first_publish_year": 1966,
                  "isbn": ["9780000000011"], "cover_i": 12,
                  "key": "/works/OL1W"}
        book = get_book_details(result)
        self.assertEqual(book["title"], "Third Girl")
        self.assertEqual(book["year"], 1966)
        self.assertEqual(book["isbn"], "9780000000011")
        self.assertEqual(book["authors"],
                         [{"ol_key": "OL1A", "name": "Agatha Christie"}])

    # Handle missing details
    def test_missing_details(self):
        book = get_book_details({"title": "Unknown"})
        self.assertIsNone(book["isbn"])
        self.assertEqual(book["authors"], [])

    # Build the cover image link
    def test_cover_url(self):
        self.assertEqual(get_cover_url(12),
                         "https://covers.openlibrary.org/b/id/12-M.jpg")
        self.assertEqual(get_cover_url(None), "")


# Tests for dashboard.py
class TestDashboardHelpers(unittest.TestCase):

    # Join author names
    def test_author_names(self):
        book = {"authors": [{"name": "A"}, {"name": "B"}]}
        self.assertEqual(author_names(book), "A, B")


# Run all the tests
if __name__ == "__main__":
    unittest.main()
