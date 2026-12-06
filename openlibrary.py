import urllib.request
import urllib.parse
import json

# Search open library for books
def search_books(search_field, search_text):
    if search_text.strip() == "":
        return []

    query = urllib.parse.urlencode({search_field: search_text})
    url = "https://openlibrary.org/search.json?" + query

    with urllib.request.urlopen(url, timeout=10) as response:
        data = json.load(response)

    return data["docs"]

# Get the book info the app needs
def get_book_details(book):
    authors = []
    names = book.get("author_name", [])
    keys = book.get("author_key", [])
    for i, name in enumerate(names):
        key = None
        if i < len(keys):
            key = keys[i]
        authors.append({"ol_key": key, "name": name})
    isbns = book.get("isbn", [])
    isbn = None
    if isbns:
        isbn = isbns[0]
    details = {
        "title": book.get("title", ""),
        "year": book.get("first_publish_year"),
        "isbn": isbn,
        "cover_id": book.get("cover_i"),
        "ol_work_key": book.get("key", ""),
        "authors": authors
    }
    return details

# Make the cover link 
def get_cover_url(cover_id):
    if cover_id is None:
        return ""
    url = "https://covers.openlibrary.org/b/id/"
    url = url + str(cover_id) + "-M.jpg"

    return url
