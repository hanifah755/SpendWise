/* ========================================
   SPENDWISE - MAIN JAVASCRIPT
======================================== */

document.addEventListener("DOMContentLoaded", function () {

    const themeToggle = document.getElementById("theme-toggle");

    const THEME_KEY = "spendwise-theme";


    /* ========================================
       1. APPLY THEME
    ======================================== */

    function applyTheme(theme) {

        const isDark = theme === "dark";

        // Apply theme to the page
        document.body.classList.toggle("dark-mode", isDark);

        // Set theme attributes for CSS compatibility
        document.body.setAttribute(
            "data-theme",
            isDark ? "dark" : "light"
        );

        document.documentElement.setAttribute(
            "data-theme",
            isDark ? "dark" : "light"
        );

        // Update button appearance
        if (themeToggle) {

            themeToggle.textContent = isDark
                ? "☀ Light mode"
                : "☾ Dark mode";

            themeToggle.setAttribute(
                "aria-pressed",
                isDark.toString()
            );
        }

        // Remember selected theme
        localStorage.setItem(THEME_KEY, theme);
    }


    /* ========================================
       2. LOAD SAVED THEME
    ======================================== */

    const savedTheme = localStorage.getItem(THEME_KEY);

    applyTheme(savedTheme || "light");


    /* ========================================
       3. THEME TOGGLE BUTTON
    ======================================== */

    if (themeToggle) {

        themeToggle.addEventListener("click", function () {

            const isDarkMode =
                document.body.classList.contains("dark-mode");

            const newTheme = isDarkMode ? "light" : "dark";

            applyTheme(newTheme);

        });

    }

});