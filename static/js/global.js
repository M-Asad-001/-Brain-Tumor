// static/js/global.js - Enforce Light Theme Across Entire Project
(function () {
    function enforceLightTheme() {
        try {
            localStorage.setItem('theme', 'light');
        } catch (e) {}
        try {
            sessionStorage.setItem('theme', 'light');
        } catch (e) {}
        if (document.documentElement) {
            document.documentElement.classList.add('light-mode');
        }
        if (document.body) {
            document.body.classList.add('light-mode');
        }
    }

    window.getThemePreference = function () { return 'light'; };
    window.setThemePreference = function () { enforceLightTheme(); return 'light'; };
    window.loadThemePreference = function () { enforceLightTheme(); return 'light'; };

    enforceLightTheme();
    document.addEventListener('DOMContentLoaded', enforceLightTheme);
})();
