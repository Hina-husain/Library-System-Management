import json
import os
from typing import Dict, List, Optional, Any
from collections import OrderedDict

class Book:
    """Book data model."""
    def __init__(self, book_id: str, title: str, author: str, quantity: int):
        self.book_id = book_id
        self.title = title
        self.author = author
        self.quantity = quantity

    def to_dict(self) -> Dict[str, Any]:
        return {
            'book_id': self.book_id,
            'title': self.title,
            'author': self.author,
            'quantity': self.quantity
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Book':
        return cls(data['book_id'], data['title'], data['author'], data['quantity'])

class Issue:
    """Issued book record."""
    def __init__(self, book_id: str, user_name: str, issue_date: str = ''):
        self.book_id = book_id
        self.user_name = user_name
        self.issue_date = issue_date or ''

    def to_dict(self) -> Dict[str, Any]:
        return {
            'book_id': self.book_id,
            'user_name': self.user_name,
            'issue_date': self.issue_date
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Issue':
        return cls(data['book_id'], data['user_name'], data['issue_date'])

class BookManager:
    """Manages books with JSON persistence and cache."""
    DATA_FILE = 'library_data.json'
    CACHE_SIZE = 10

    def __init__(self):
        self.books: Dict[str, Book] = {}
        self.cache: OrderedDict[str, Book] = OrderedDict()
        self.load_data()

    def load_data(self):
        """Load books from JSON."""
        if os.path.exists(self.DATA_FILE):
            try:
                with open(self.DATA_FILE, 'r') as f:
                    data = json.load(f)
                    for b_data in data.get('books', []):
                        book = Book.from_dict(b_data)
                        self.books[book.book_id] = book
            except (json.JSONDecodeError, KeyError, IOError) as e:
                print(f"Error loading data: {e}. Starting fresh.")

    def save_data(self, issues: List[Issue] = None):
        """Save books and issues to JSON."""
        data = {
            'books': [book.to_dict() for book in self.books.values()],
            'issues': [issue.to_dict() for issue in (issues or [])]
        }
        try:
            with open(self.DATA_FILE, 'w') as f:
                json.dump(data, f, indent=4)
        except IOError as e:
            print(f"Error saving data: {e}")

    def add_book(self, book_id: str, title: str, author: str, quantity: int) -> bool:
        """Add new book. Returns True if success."""
        if not self._validate_id(book_id):
            print("Invalid book ID (alphanumeric, max 10 chars).")
            return False
        if book_id in self.books:
            print("Book ID already exists.")
            return False
        if quantity < 0:
            print("Quantity cannot be negative.")
            return False
        self.books[book_id] = Book(book_id, title, author, quantity)
        self._update_cache(book_id)
        print(f"Book '{title}' added successfully.")
        return True

    def view_all_books(self):
        """View all books."""
        if not self.books:
            print("No books available.")
            return
        print("\n--- All Books ---")
        for book in self.books.values():
            print(f"ID: {book.book_id}, Title: {book.title}, Author: {book.author}, Qty: {book.quantity}")

    def search_book(self, query: str) -> List[Book]:
        """Search by ID or title. Returns list of matches."""
        matches = []
        query_lower = query.lower()
        for book_id, book in self.books.items():
            if query == book_id or query_lower in book.title.lower():
                matches.append(book)
                self._update_cache(book_id)
        if matches:
            print("\n--- Search Results ---")
            for book in matches:
                print(f"ID: {book.book_id}, Title: {book.title}, Author: {book.author}, Qty: {book.quantity}")
        else:
            print("No books found.")
        return matches

    def update_book(self, book_id: str, **kwargs) -> bool:
        """Update book details."""
        if book_id not in self.books:
            print("Book not found.")
            return False
        book = self.books[book_id]
        if 'title' in kwargs:
            book.title = kwargs['title']
        if 'author' in kwargs:
            book.author = kwargs['author']
        if 'quantity' in kwargs:
            if kwargs['quantity'] < 0:
                print("Quantity cannot be negative.")
                return False
            book.quantity = kwargs['quantity']
        self._update_cache(book_id)
        print("Book updated successfully.")
        return True

    def delete_book(self, book_id: str) -> bool:
        """Delete book."""
        if book_id not in self.books:
            print("Book not found.")
            return False
        del self.books[book_id]
        self.cache.pop(book_id, None)
        print("Book deleted successfully.")
        return True

    def get_book(self, book_id: str) -> Optional[Book]:
        """Get book, update cache."""
        book = self.books.get(book_id)
        if book:
            self._update_cache(book_id)
        return book

    def update_quantity(self, book_id: str, delta: int):
        """Update quantity (for issue/return)."""
        book = self.books.get(book_id)
        if book:
            book.quantity += delta
            self._update_cache(book_id)

    def _validate_id(self, book_id: str) -> bool:
        """Validate book ID."""
        return book_id.isalnum() and len(book_id) <= 10

    def _update_cache(self, book_id: str):
        """Update LRU cache."""
        if book_id in self.books:
            self.cache[book_id] = self.books[book_id]
            self.cache.move_to_end(book_id)
            if len(self.cache) > self.CACHE_SIZE:
                self.cache.popitem(last=False)

    def get_cache_status(self):
        """Show cache info."""
        return f"Cache size: {len(self.cache)}/{self.CACHE_SIZE}, Recent: {list(self.cache.keys())[-3:] if self.cache else []}"

class IssueManager:
    """Manages book issues/returns."""
    def __init__(self, book_manager: BookManager):
        self.book_manager = book_manager
        self.issues: List[Issue] = []
        # Load issues on init? Handled by BookManager save/load

    def load_issues(self):
        """Load issues from JSON (call after book load)."""
        self.issues = []  # Will be loaded via book_manager

    def issue_book(self, book_id: str, user_name: str) -> bool:
        """Issue book to user."""
        book = self.book_manager.get_book(book_id)
        if not book:
            print("Book not found.")
            return False
        if book.quantity <= 0:
            print("No copies available.")
            return False
        if not user_name.strip():
            print("Invalid user name.")
            return False
        # Check if already issued? Simplified: allow multiple if qty >1
        self.issues.append(Issue(book_id, user_name))
        self.book_manager.update_quantity(book_id, -1)
        print(f"Book '{book.title}' issued to {user_name}.")
        return True

    def return_book(self, book_id: str) -> bool:
        """Return book by ID (assumes first matching)."""
        for i, issue in enumerate(self.issues):
            if issue.book_id == book_id:
                del self.issues[i]
                self.book_manager.update_quantity(book_id, +1)
                print(f"Book {book_id} returned.")
                return True
        print("No issued book found with that ID.")
        return False

    def view_issued_books(self):
        """Show all issued books."""
        if not self.issues:
            print("No issued books.")
            return
        print("\n--- Issued Books ---")
        for issue in self.issues:
            book = self.book_manager.get_book(issue.book_id)
            title = book.title if book else "Unknown"
            print(f"Book ID: {issue.book_id}, Title: {title}, User: {issue.user_name}")

    def get_issues(self) -> List[Issue]:
        return self.issues

def get_int_input(prompt: str, min_val: int = 0) -> Optional[int]:
    """Safe int input."""
    try:
        return int(input(prompt))
    except ValueError:
        print("Invalid number.")
        return None

def get_str_input(prompt: str) -> str:
    """Safe string input."""
    return input(prompt).strip()

def show_main_menu():
    print("\n=== Library Management System ===")
    print("1. Book Management")
    print("2. Issue/Return Book")
    print("3. View Issued Books")
    print("4. Cache Status")
    print("5. Run Tests")
    print("6. Exit")

def show_book_menu():
    print("\n--- Book Management ---")
    print("1. Add Book")
    print("2. View All Books")
    print("3. Search Book")
    print("4. Update Book")
    print("5. Delete Book")
    print("0. Back")

def show_issue_menu():
    print("\n--- Issue/Return ---")
    print("1. Issue Book")
    print("2. Return Book")
    print("0. Back")

def main():
    """Main CLI loop."""
    book_mgr = BookManager()
    issue_mgr = IssueManager(book_mgr)
    
    # Load issues if any
    if os.path.exists(book_mgr.DATA_FILE):
        try:
            with open(book_mgr.DATA_FILE, 'r') as f:
                data = json.load(f)
                issue_mgr.issues = [Issue.from_dict(i) for i in data.get('issues', [])]
        except:
            pass

    while True:
        show_main_menu()
        choice = get_int_input("Choose: ")
        if choice is None:
            continue

        if choice == 1:  # Books
            while True:
                show_book_menu()
                sub = get_int_input("Choose: ")
                if sub is None:
                    continue
                if sub == 0:
                    book_mgr.save_data(issue_mgr.get_issues())
                    break
                elif sub == 1:
                    book_id = get_str_input("Book ID: ")
                    title = get_str_input("Title: ")
                    author = get_str_input("Author: ")
                    qty = get_int_input("Quantity: ")
                    if qty is not None:
                        book_mgr.add_book(book_id, title, author, qty)
                elif sub == 2:
                    book_mgr.view_all_books()
                elif sub == 3:
                    query = get_str_input("Search ID/title: ")
                    book_mgr.search_book(query)
                elif sub == 4:
                    bid = get_str_input("Book ID: ")
                    print("Update: 1=title, 2=author, 3=qty")
                    u = get_int_input("Update type: ")
                    if u == 1:
                        new_t = get_str_input("New title: ")
                        book_mgr.update_book(bid, title=new_t)
                    elif u == 2:
                        new_a = get_str_input("New author: ")
                        book_mgr.update_book(bid, author=new_a)
                    elif u == 3:
                        new_q = get_int_input("New qty: ")
                        if new_q is not None:
                            book_mgr.update_book(bid, quantity=new_q)
                elif sub == 5:
                    bid = get_str_input("Book ID to delete: ")
                    book_mgr.delete_book(bid)

        elif choice == 2:  # Issue
            while True:
                show_issue_menu()
                sub = get_int_input("Choose: ")
                if sub is None:
                    continue
                if sub == 0:
                    break
                elif sub == 1:
                    bid = get_str_input("Book ID: ")
                    user = get_str_input("User name: ")
                    issue_mgr.issue_book(bid, user)
                elif sub == 2:
                    bid = get_str_input("Book ID: ")
                    issue_mgr.return_book(bid)

        elif choice == 3:
            issue_mgr.view_issued_books()

        elif choice == 4:
            print(book_mgr.get_cache_status())

        elif choice == 5:
            run_tests(book_mgr, issue_mgr)

        elif choice == 6:
            book_mgr.save_data(issue_mgr.get_issues())
            print("Data saved. Goodbye!")
            break

def run_tests(book_mgr: BookManager, issue_mgr: IssueManager):
    """Basic unit tests."""
    print("\n--- Running Tests ---")
    tests_passed = 0
    total_tests = 0

    # Test 1: Add book
    total_tests += 1
    book_mgr.add_book('TEST1', 'Test Book', 'Test Author', 5)
    if 'TEST1' in book_mgr.books:
        tests_passed += 1
    book_mgr.delete_book('TEST1')  # Cleanup

    # Test 2: Quantity check
    total_tests += 1
    book_mgr.add_book('TEST2', 'Test2', 'A2', 0)
    if not issue_mgr.issue_book('TEST2', 'TestUser'):
        tests_passed += 1
    book_mgr.delete_book('TEST2')

    # Test 3: Search
    total_tests += 1
    book_mgr.add_book('SEARCH1', 'Search Title', 'S Author', 3)
    results = book_mgr.search_book('SEARCH1')
    if len(results) > 0:
        tests_passed += 1
    book_mgr.delete_book('SEARCH1')

    # Test 4: Update
    total_tests += 1
    book_mgr.add_book('UPD1', 'Old Title', 'Old Auth', 1)
    book_mgr.update_book('UPD1', title='New Title')
    if book_mgr.books['UPD1'].title == 'New Title':
        tests_passed += 1
    book_mgr.delete_book('UPD1')

    print(f"Tests passed: {tests_passed}/{total_tests}")

if __name__ == "__main__":
    main()

