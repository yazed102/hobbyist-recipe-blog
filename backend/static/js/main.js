// Ingredient Analytics

const bars = document.querySelectorAll(".ingredient-bar");

for (let i = 0; i < bars.length; i++) {
    let width = Number(bars[i].dataset.width);

    if (width >= 0 && width <= 100) {
        bars[i].style.width = width + "%";
    }
}

// Remove Bookmarks

const grid = document.getElementById("bookmarksGrid");

if (grid) {
    grid.addEventListener("submit", async function(event) {
        event.preventDefault();

        const form = event.target;
        const card = form.closest(".recipe-card");
        const button = form.querySelector(".remove-bookmark");

        button.disabled = true;

        try {
            const response = await fetch(form.action, {
                method: "POST",
                body: new FormData(form),
                headers: {
                    "X-Requested-With": "XMLHttpRequest"
                }
            });

            if (response.ok) {
                card.style.opacity = "0";

                setTimeout(function() {
                    card.remove();

                    const remaining = grid.querySelectorAll(".recipe-card").length;

                    document.getElementById("bookmarksCount").textContent =
                        remaining + (remaining === 1 ? " Saved Recipe" : " Saved Recipes");

                    if (remaining === 0) {
                        document.getElementById("bookmarksContent").hidden = true;
                        document.getElementById("bookmarksEmpty").hidden = false;
                    }
                }, 200);
            } else {
                alert("Could not remove bookmark.");
                button.disabled = false;
            }
        } catch (error) {
            alert("Could not remove bookmark.");
            button.disabled = false;
        }
    });
}

// Recipe Detail Bookmark

const bookmarkForm = document.getElementById("recipeBookmarkForm");
const bookmarkButton = document.getElementById("recipeBookmarkButton");
const bookmarkLabel = document.getElementById("recipeBookmarkLabel");

if (bookmarkForm) {
    bookmarkForm.addEventListener("submit", async function(event) {
        event.preventDefault();

        if (bookmarkButton.disabled) {
            return;
        }

        bookmarkButton.disabled = true;

        try {
            const response = await fetch(bookmarkForm.action, {
                method: "POST",
                body: new FormData(bookmarkForm),
                headers: {
                    "X-Requested-With": "XMLHttpRequest"
                }
            });

            if (response.ok) {
                const saved = bookmarkButton.classList.toggle("saved");
                const title = bookmarkForm.dataset.title;

                bookmarkButton.setAttribute("aria-pressed", saved);

                if (saved) {
                    bookmarkLabel.textContent = "Saved";
                    bookmarkButton.setAttribute("aria-label",
                        "Remove " + title + " from bookmarks");
                } else {
                    bookmarkLabel.textContent = "Save Recipe";
                    bookmarkButton.setAttribute("aria-label",
                        "Save " + title + " to bookmarks");
                }
            } else {
                alert("Could not update bookmark.");
            }
        } catch (error) {
            alert("Could not update bookmark.");
        }

        bookmarkButton.disabled = false;
    });
}

// Recipe Search and Filtering

const searchForm = document.getElementById("recipeSearchForm");

if (searchForm) {

    const searchInput = document.getElementById("recipeSearchInput");
    const timeInput = document.getElementById("recipeTimeValue");
    const timeDropdown = document.getElementById("recipeTimeDropdown");
    const timeLabel = document.getElementById("recipeTimeLabel");
    const categoryInput = document.getElementById("selectedCategory");
    const categoryFilters = document.getElementById("categoryFilters");
    const results = document.getElementById("recipeResults");
    const clearButton = document.getElementById("clearFilters");

    const timeOptions = document.querySelectorAll(".time-dropdown-option");
    const categoryButtons = categoryFilters.querySelectorAll(".filter-button");

    let requestNumber = 0;

    function updateFilters() {

        timeLabel.textContent = "Any Prep Time";

        for (let i = 0; i < timeOptions.length; i++) {
            const selected = timeOptions[i].dataset.time === timeInput.value;

            timeOptions[i].classList.toggle("active", selected);
            timeOptions[i].setAttribute("aria-pressed", selected);

            if (selected && timeInput.value !== "") {
                timeLabel.textContent = timeInput.value + " minutes or less";
            }
        }

        for (let i = 0; i < categoryButtons.length; i++) {
            const selected = categoryButtons[i].dataset.category === categoryInput.value;

            categoryButtons[i].classList.toggle("active", selected);
        }
    }

    function buildURL() {
        const url = new URL(searchForm.action);

        if (searchInput.value.trim() !== "") {
            url.searchParams.set("q", searchInput.value.trim());
        }

        if (categoryInput.value !== "") {
            url.searchParams.set("category", categoryInput.value);
        }

        if (timeInput.value !== "") {
            url.searchParams.set("max_time", timeInput.value);
        }

        return url;
    }

    async function loadRecipes(url, updateHistory) {

        requestNumber++;
        const currentRequest = requestNumber;

        results.classList.add("is-loading");
        results.setAttribute("aria-busy", "true");

        try {
            const response = await fetch(url, {
                headers: {
                    "X-Requested-With": "XMLHttpRequest"
                }
            });

            if (!response.ok) {
                throw new Error("Could not load recipes");
            }

            const html = await response.text();
            const page = new DOMParser().parseFromString(html, "text/html");
            const newResults = page.getElementById("recipeResults");

            if (currentRequest !== requestNumber) {
                return;
            }

            results.innerHTML = newResults.innerHTML;

            updateFilters();

            if (updateHistory) {
                window.history.pushState({}, "", url);
            }

        } catch (error) {
            if (currentRequest === requestNumber) {
                alert("Could not update recipes. Please try again.");
            }
        }

        if (currentRequest === requestNumber) {
            results.classList.remove("is-loading");
            results.removeAttribute("aria-busy");
        }
    }

    // Search button

    searchForm.addEventListener("submit", function(event) {
        event.preventDefault();
        timeDropdown.open = false;
        loadRecipes(buildURL(), true);
    });

    // Preparation time

    for (let i = 0; i < timeOptions.length; i++) {
        timeOptions[i].addEventListener("click", function() {
            timeInput.value = this.dataset.time;
            timeDropdown.open = false;

            updateFilters();
            loadRecipes(buildURL(), true);
        });
    }

    // Close dropdown

    document.addEventListener("click", function(event) {
        if (!timeDropdown.contains(event.target)) {
            timeDropdown.open = false;
        }
    });

    timeDropdown.addEventListener("keydown", function(event) {
        if (event.key === "Escape") {
            timeDropdown.open = false;
            timeDropdown.querySelector("summary").focus();
        }
    });

    // Category filtering

    for (let i = 0; i < categoryButtons.length; i++) {
        categoryButtons[i].addEventListener("click", function(event) {
            event.preventDefault();

            categoryInput.value = this.dataset.category;
            timeDropdown.open = false;

            updateFilters();
            loadRecipes(buildURL(), true);
        });
    }

    // Clear filters

    clearButton.addEventListener("click", function(event) {
        event.preventDefault();

        searchInput.value = "";
        timeInput.value = "";
        categoryInput.value = "";
        timeDropdown.open = false;

        updateFilters();
        loadRecipes(buildURL(), true);
    });

    // Browser back and forward buttons

    window.addEventListener("popstate", function() {
        const params = new URLSearchParams(window.location.search);

        searchInput.value = params.get("q") || "";
        categoryInput.value = params.get("category") || "";
        timeInput.value = params.get("max_time") || "";

        timeDropdown.open = false;

        updateFilters();
        loadRecipes(new URL(window.location.href), false);
    });

    // Save or remove bookmarks

    results.addEventListener("submit", async function(event) {

        const form = event.target.closest(".bookmark-form");

        if (!form) {
            return;
        }

        event.preventDefault();

        const button = form.querySelector(".bookmark-button");

        if (!button || button.disabled) {
            return;
        }

        button.disabled = true;

        try {
            const response = await fetch(form.action, {
                method: "POST",
                body: new FormData(form),
                headers: {
                    "X-Requested-With": "XMLHttpRequest"
                }
            });

            if (response.ok) {

                const saved = button.classList.toggle("saved");
                const title = button.dataset.recipeTitle;

                button.setAttribute("aria-pressed", saved);

                if (saved) {
                    button.textContent = "♥ Saved";
                    button.setAttribute("aria-label",
                        "Remove " + title + " from bookmarks");
                } else {
                    button.textContent = "♡ Save Recipe";
                    button.setAttribute("aria-label",
                        "Save " + title + " to bookmarks");
                }

            } else {
                alert("Could not update bookmark.");
            }

        } catch (error) {
            alert("Could not update bookmark.");
        }

        button.disabled = false;
    });

    updateFilters();
}

// Recipe Submission

const submitForm = document.getElementById("recipeSubmitForm");

if (submitForm) {

    const submitButton = document.getElementById("submitRecipeButton");

    const categoryDropdown = document.getElementById("categoryDropdown");
    const categoryValue = document.getElementById("categoryValue");
    const categoryError = document.getElementById("categoryError");

    const cuisineDropdown = document.getElementById("cuisineDropdown");
    const cuisineValue = document.getElementById("cuisineValue");
    const cuisineError = document.getElementById("cuisineError");

    // Set up dropdowns

    function setupDropdown(dropdown, input, label, error) {

        const options = dropdown.querySelectorAll(".custom-dropdown-option");

        function updateSelection() {

            for (let i = 0; i < options.length; i++) {

                const selected = options[i].dataset.value === input.value;

                options[i].classList.toggle("active", selected);
                options[i].setAttribute("aria-pressed", selected);

                if (selected) {
                    label.textContent = options[i].textContent.trim();
                }
            }
        }

        for (let i = 0; i < options.length; i++) {

            options[i].addEventListener("click", function() {

                input.value = this.dataset.value;

                updateSelection();

                dropdown.classList.remove("error");
                error.classList.remove("visible");

                dropdown.open = false;
            });
        }

        document.addEventListener("click", function(event) {

            if (!dropdown.contains(event.target)) {
                dropdown.open = false;
            }
        });

        dropdown.addEventListener("keydown", function(event) {

            if (event.key === "Escape") {
                dropdown.open = false;
                dropdown.querySelector("summary").focus();
            }
        });

        updateSelection();
    }

    setupDropdown(
        categoryDropdown,
        categoryValue,
        document.getElementById("categoryText"),
        categoryError
    );

    setupDropdown(
        cuisineDropdown,
        cuisineValue,
        document.getElementById("cuisineText"),
        cuisineError
    );

    // Form validation

    submitForm.addEventListener("submit", function(event) {

        if (submitButton.disabled) {
            event.preventDefault();
            return;
        }

        let invalidDropdown = null;

        categoryDropdown.classList.remove("error");
        categoryError.classList.remove("visible");

        cuisineDropdown.classList.remove("error");
        cuisineError.classList.remove("visible");

        if (categoryValue.value === "") {

            categoryDropdown.classList.add("error");
            categoryError.classList.add("visible");

            invalidDropdown = categoryDropdown;
        }

        if (cuisineValue.value === "") {

            cuisineDropdown.classList.add("error");
            cuisineError.classList.add("visible");

            if (invalidDropdown === null) {
                invalidDropdown = cuisineDropdown;
            }
        }

        if (invalidDropdown !== null) {

            event.preventDefault();

            invalidDropdown.scrollIntoView({
                behavior: "smooth",
                block: "center"
            });

            invalidDropdown.querySelector("summary").focus();
            invalidDropdown.open = true;

        } else if (submitForm.checkValidity()) {

            submitButton.disabled = true;
            submitButton.textContent = "Submitting...";
        }
    });

    // Reset submission button

    window.addEventListener("pageshow", function() {

        submitButton.disabled = false;
        submitButton.textContent = "Submit Recipe";
    });
}