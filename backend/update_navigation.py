
from pathlib import Path
import re
import shutil

# Find the Django templates folder
project_folder = Path(__file__).resolve().parent

possible_folders = [
    project_folder / "backend" / "recipes" / "templates" / "recipes",
    project_folder / "recipes" / "templates" / "recipes"
]

templates_folder = None

for folder in possible_folders:
    if folder.is_dir():
        templates_folder = folder
        break

if templates_folder is None:
    print("ERROR: Could not find the Django templates folder.")
    raise SystemExit(1)


# All five website pages
files = [
    "home.html",
    "feed.html",
    "detail.html",
    "submit.html",
    "bookmarks.html"
]


# Administrator-only navigation link
analytics_link = """
                        {% if request.user.is_staff %}
                        <li class="nav-item">
                            <a class="nav-link"
                               href="{% url 'ingredient_analytics' %}">
                                Analytics
                            </a>
                        </li>
                        {% endif %}
"""


# Find the Recipes navigation item
recipes_link_pattern = re.compile(
    r'<li\b[^>]*class=["\'][^"\']*\bnav-item\b[^"\']*["\'][^>]*>'
    r'(?:(?!</li>).)*?'
    r'href=["\']\{% url ["\']recipe_feed["\'] %\}["\']'
    r'(?:(?!</li>).)*?</li>',
    re.DOTALL
)


for filename in files:

    path = templates_folder / filename

    if not path.exists():
        print(f"NOT FOUND: {filename}")
        continue

    content = path.read_text(encoding="utf-8")

    # Locate only the header navigation
    header_start = content.find("<header")
    header_end = content.find("</header>", header_start)

    if header_start == -1 or header_end == -1:
        print(f"SKIPPED: {filename} - header not found")
        continue

    header_end += len("</header>")

    header = content[header_start:header_end]

    # Don't add the link more than once
    if "ingredient_analytics" in header:
        print(f"ALREADY UPDATED: {filename}")
        continue

    match = recipes_link_pattern.search(header)

    if not match:
        print(f"SKIPPED: {filename} - Recipes link not found")
        continue

    # Insert Analytics immediately after Recipes
    insertion_point = match.end()

    updated_header = (
        header[:insertion_point]
        + "\n"
        + analytics_link
        + header[insertion_point:]
    )

    updated_content = (
        content[:header_start]
        + updated_header
        + content[header_end:]
    )

    # Save a backup before changing the original
    backup_path = path.with_suffix(".html.bak")
    shutil.copy2(path, backup_path)

    # Save complete updated HTML
    path.write_text(updated_content, encoding="utf-8")

    print(f"UPDATED: {filename}")


print("\nNavigation update finished.")
print("All existing website features and styling were preserved.")
