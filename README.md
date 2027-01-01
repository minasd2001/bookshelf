# Bookshelf

Bookshelf is a social book-tracking website in the spirit of Goodreads. Readers search a catalogue of books, place them on personal shelves, rate and review them, follow other readers and receive book recommendations. It is a server-rendered web application built with Python and Django, and it runs locally with an SQLite database.



## Contents

- [Features](#features)
- [Tech stack](#tech-stack)
- [Getting started](#getting-started)
- [Management commands](#management-commands)
- [Pages and routes](#pages-and-routes)
- [Architecture](#architecture)
- [Data model](#data-model)
- [Data source and import](#data-source-and-import)
- [Ratings, shelves and follows](#ratings-shelves-and-follows)
- [Recommendation engine](#recommendation-engine)
- [Security](#security)
- [Testing](#testing)
- [Front end](#front-end)
- [Admin panel](#admin-panel)
- [Project structure](#project-structure)
- [Limitations and possible extensions](#limitations-and-possible-extensions)

## Features

**For visitors and readers**

- Search by book title or author name, available from the header of every page. Results are paginated and show each book’s average rating.
- Sign up, log in and log out.
- Book pages with the cover, title, authors, genres, average rating and a breakdown showing the percentage of 1–5 star ratings.
- Author pages listing all of an author’s books.
- Public profiles for every user.

**For signed-in users**

- Editable profile: bio and avatar.
- Four shelves per user: **Read**, **Reading**, **Didn’t finish** and **To read**. A book sits on one shelf at a time and can be moved or removed.
- Star ratings (1–5) with an optional written comment. Reviews can be edited or deleted.
- Follow and unfollow other readers, with followers and following lists.
- Personalised recommendations on the home page, each with a short reason.

## Tech stack

| Component | Choice | Why |
|---|---|---|
| Language and framework | Python 3, Django | Authentication, password hashing, forms, admin and security defaults are built in |
| Database | SQLite | No setup and sufficient for local use |
| Templates and styling | Django templates, Bootstrap 5 (CDN) and one stylesheet | Responsive layout; colours are CSS variables so themes switch in one place |
| Data import | pandas | Cleaning and importing the CSV dataset |
| Images | Pillow | Avatar uploads and validation |

## Getting started

**Requirements:** Python 3.11 or newer, Git, and an internet connection when viewing the site (Bootstrap and the fonts load from CDNs).

```bash
git clone <https://github.com/minasd2001/bookshelf>
cd bookshelf
python -m venv venv
```

Activate the virtual environment:

```bash
# Windows (PowerShell)
venv\Scripts\Activate.ps1
# macOS / Linux
source venv/bin/activate
```

Install the dependencies and create the database:

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
```

**Add the data.** The book dataset is not included in the repository. Download **Goodbooks-10k** from Kaggle and place these files in a `data/` folder in the project root:

`books.csv`, `book_tags.csv`, `tags.csv`, `ratings.csv`, `to_read.csv`

Then import the catalogue, optionally create demo readers, and start the server:

```bash
python manage.py import_books
python manage.py seed_demo --users 5000
python manage.py runserver
```

Open http://127.0.0.1:8000/.

Demo readers are named `reader_<id>` and share the password `demo12345`. That is acceptable for a local demo only. Creating thousands of demo readers takes a few minutes and makes the database file much larger; use a smaller `--users` value for a faster start.

### Run with Docker

Requires Docker Desktop (or Docker Engine with Compose).

1. Put the dataset files (`books.csv`, `book_tags.csv`, `tags.csv`, `ratings.csv`, `to_read.csv`) in a folder named `data/`, and create an empty folder named `db/`.
2. Build and start the site:

   ```bash
   docker compose up --build
   ```

3. In a second terminal, create the admin account and the data:

   ```bash
   docker compose exec web python manage.py createsuperuser
   docker compose exec web python manage.py import_books
   docker compose exec web python manage.py seed_demo --users 5000
   ```

4. Open http://127.0.0.1:8000/.

How it is set up:

- `Dockerfile` builds a Python 3.13 image, installs `requirements.txt`, and on start runs the migrations and the development server.
- `docker-compose.yml` publishes port 8000 and mounts three folders from your computer: `db/` (the SQLite database), `media/` (uploaded avatars) and `data/` (the dataset). The data stays outside the image and survives restarts.
- After changing the code, rebuild with `docker compose up --build`.
- Stop the site with `docker compose down`.

## Management commands

| Command | Purpose |
|---|---|
| `python manage.py import_books [--limit N]` | Creates books, authors and genres from the dataset. Books without a usable cover are skipped. Safe to run repeatedly. |
| `python manage.py seed_demo [--users N]` | Creates demo readers (default 3000) with ratings, shelves and follows, taken from the dataset’s real, anonymised ratings. Safe to run repeatedly. |
| `python manage.py try_recs <username>` | Prints each recommendation strategy’s suggestions and the combined result for a user. |
| `python manage.py test` | Runs the automated tests. |

## Pages and routes

| Route | Description |
|---|---|
| `/` | Home: recommendations (signed in) and popular books |
| `/search/?q=` | Search by title or author |
| `/book/<id>/` | Book page |
| `/author/<id>/` | Author page |
| `/accounts/register/`, `/accounts/login/`, `/accounts/logout/` | Authentication |
| `/accounts/profile/<username>/` | Public profile with shelves and reviews |
| `/accounts/profile/edit/` | Edit your own profile |
| `/accounts/profile/<username>/shelf/<status>/` | Full, paginated shelf |
| `/people/<username>/followers/`, `/people/<username>/following/` | Follow lists |
| `/shelf/<id>/`, `/review/<id>/`, `/review/<id>/delete/` | Shelf and review actions (POST, login required) |
| `/follow/<username>/`, `/unfollow/<username>/` | Follow actions (POST, login required) |
| `/admin/` | Admin panel |

## Architecture

The project is a Django project with three apps:

| App | Responsibility |
|---|---|
| `accounts` | Registration, login, profiles and avatars |
| `books` | Books, authors, genres, search, author pages and the data importer |
| `social` | Shelves, reviews, follows, the rating summary and the recommendation engine |

A request is handled in layers:

1. **URL routes** map an address to a view.
2. **Views** read the request, validate input and render a response. They stay thin.
3. **Services** (`social/services.py`) contain the rules: saving a review, setting a shelf, following a user, computing the rating summary.
4. **Models** define the tables and the database-level rules.
5. **Templates** build the HTML page.

A profile is created automatically for each new user through a `post_save` signal.

## Data model

| Model | Fields | Rules |
|---|---|---|
| `Book` | title, cover URL, synopsis, authors, genres, dataset ID | Authors and genres are many-to-many |
| `Author` | name | |
| `Genre` | name | Unique |
| `Profile` | user, bio (up to 500 characters), avatar | One per user |
| `ShelfEntry` | user, book, status, last updated | One entry per user and book |
| `Review` | user, book, rating 1–5, text (up to 2000 characters), created | One review per user and book |
| `Follow` | follower, followed | Unique pair, and a user cannot follow themselves |

The uniqueness and self-follow rules are enforced by database constraints, not only in application code.

## Data source and import

The catalogue comes from the **Goodbooks-10k** dataset: 10,000 popular books, ratings from about 53,000 anonymous readers, and user-assigned tags.

`import_books`:

- skips books whose cover is missing or a placeholder image;
- splits comma-separated author names into separate authors;
- builds genres from user tags, filtered through a hand-picked genre list, keeping up to the three most-used genre tags per book;
- stores the dataset’s book ID so repeated runs update nothing twice.

`seed_demo` turns real, anonymised ratings into demo readers. A new site has no activity, so without seeded data the rating charts and recommendations would be empty (the cold-start problem). The command takes the most active raters, creates their reviews and shelf entries (rated books go on the Read shelf, the dataset’s to-read lists on To read), gives roughly one in ten reviews a short comment, and connects readers with random follows. The ratings file uses the dataset’s own 1–10,000 book numbering, which the command maps to the Goodreads IDs stored on each book.

The demo readers are synthetic accounts and do not represent real people.

## Ratings, shelves and follows

- **Ratings and reviews:** every review carries a rating, and the comment is optional. The average rating and star breakdown count all ratings; the review list on a book page and on profiles shows only reviews with text. The breakdown lists percentages for 5 down to 1 stars, rounded to whole numbers.
- **Shelves:** a profile shows the five most recently updated books on each shelf, with a link to the full paginated shelf.
- **Follows:** follow buttons appear on profiles, in follow lists and beside reviews. Whether you already follow someone is looked up once per page, not once per row.

## Recommendation engine

The engine is rule-based and explains every suggestion. Each strategy returns suggestions with a score from 0 to 1 and a reason; a coordinator merges them.

| Strategy | How it works | Weight |
|---|---|---|
| Followed | Books rated 4 or 5 by people you follow, ranked by how many of them liked each book | 3.0 |
| Genre | Takes the three genres most common among books you rated 4 or 5, then finds books in them that other readers rated 4 or 5, ranked by how many did | 5.0 |
| Popular | Weighted rating: each book’s average is pulled towards the site-wide average, more strongly when it has few ratings, so a book ranks high only if it is both well rated and widely rated. It is the fallback for new users. | 1.0 |

The coordinator:

1. collects the books you have already read or rated, and excludes them;
2. asks each strategy for suggestions;
3. multiplies each score by the strategy’s weight and adds the scores of duplicates, keeping every reason;
4. returns the top results for the home page.

Every strategy has the same two members, `weight` and `suggest(user, exclude_ids, limit)`. A new strategy is a new class registered in one factory function, with no change to the existing ones.

## Security

- Passwords are hashed by Django. Login errors do not reveal whether the username or the password was wrong.
- Every form has a CSRF token. All state-changing actions, including logout, use POST.
- User-written text is escaped in templates (XSS), and all queries use the ORM (SQL injection).
- Edit and delete actions operate only on the signed-in user’s own data. The target is never taken from the address, so another user’s review or profile cannot be changed by editing a URL.
- Avatar uploads are validated as real images and limited to 2 MB.
- Redirect targets after follow and unfollow are checked to stay on the same site.

The project is meant for local use. It has no HTTPS configuration, rate limiting or production settings, and `DEBUG` is on by default.

## Testing

Run `python manage.py test`. The tests run against a temporary database and cover:

- books a user has rated are never recommended;
- users cannot change or delete another user’s review, and logged-out visitors cannot post;
- self-follows are refused in the service and by the database;
- following twice creates a single record;
- the rating average and star percentages are computed correctly, including a book with no ratings.

## Front end

- Server-rendered Django templates extending a shared `base.html`, with small reusable partials such as the follow button.
- Bootstrap 5 grid, loaded from a CDN, plus one stylesheet, `static/css/site.css`.
- All colours are CSS variables. The theme is selected by the `data-theme` attribute on the `<html>` tag in `base.html`. Available themes: `paper`, `sky`, `lavender`, `sage` (light) and `dusk`, `ocean`, `plum` (dark).
- Fonts: Fraunces for headings and Instrument Sans for text.
- Custom 404 and 500 pages, and flash messages for review actions.

## Admin panel

The Django admin at `/admin/` has sortable columns, filters and search for books, authors, genres, reviews, shelf entries and follows. The user list also shows each user’s review count.

## Project structure

```
config/      Django settings and the main URL routes
accounts/    Registration, login, profiles and avatars
books/       Models, search, author pages, importer (importing.py and the import_books command)
social/      Shelves, reviews, follows, services, recommendations.py, seed_demo and try_recs commands
templates/   HTML templates (base.html, books/, accounts/, social/)
static/      css/site.css
data/        Dataset files (not in version control)
media/       Uploaded avatars (not in version control)
manage.py    Django entry point
```

## Limitations and possible extensions

- Books have no synopses, and authors have no photos or biographies, because the dataset does not include them. The synopsis field is ready for a data source such as Open Library.
- Recommendations are recalculated on every home page load. Caching would speed this up for large datasets.
- Recommendations are rule-based. Collaborative filtering or matrix factorisation would be a natural machine-learning extension, using the same strategy interface.
- Search is a simple text match without typo tolerance or relevance ranking.
- The `books` and `social` apps depend on each other at the view level, and the search rule lives in a view rather than on the model.
- Single-user local setup: SQLite, debug mode and no HTTPS. A production deployment needs a proper database, secure settings and a web server.
