// static/js/global.js - Unified Theme Persistence Across All Pages
(function () {
    var THEME_KEY = 'theme';
    var COOKIE_KEY = 'neurascan_theme';

    function readCookieTheme() {
        try {
            var match = document.cookie.match(/(?:^|;\s*)neurascan_theme=(light|dark)/);
            return match ? match[1] : null;
        } catch (e) {
            return null;
        }
    }

    function writeCookieTheme(theme) {
        try {
            var attrs = '; path=/; max-age=31536000';
            if (window.location && window.location.protocol === 'https:') {
                attrs += '; SameSite=None; Secure';
            } else {
                attrs += '; SameSite=Lax';
            }
            document.cookie = COOKIE_KEY + '=' + theme + attrs;
        } catch (e) {}
    }

    function getThemePreference() {
        var theme = null;
        try {
            theme = localStorage.getItem(THEME_KEY);
        } catch (e) {}
        if (theme !== 'light' && theme !== 'dark') {
            try {
                theme = sessionStorage.getItem(THEME_KEY);
            } catch (e) {}
        }
        if (theme !== 'light' && theme !== 'dark') {
            theme = readCookieTheme();
        }
        return theme === 'light' ? 'light' : 'dark';
    }

    function applyThemeClasses(theme) {
        var isLight = theme === 'light';
        if (document.documentElement) {
            document.documentElement.classList.toggle('light-mode', isLight);
        }
        if (document.body) {
            document.body.classList.toggle('light-mode', isLight);
        }
        var toggle = document.getElementById('themeToggle');
        if (toggle) {
            toggle.checked = isLight;
        }
    }

    function setThemePreference(theme) {
        var normalized = theme === 'light' ? 'light' : 'dark';
        try {
            localStorage.setItem(THEME_KEY, normalized);
        } catch (e) {}
        try {
            sessionStorage.setItem(THEME_KEY, normalized);
        } catch (e) {}
        writeCookieTheme(normalized);
        applyThemeClasses(normalized);
        return normalized;
    }

    function loadThemePreference() {
        var theme = getThemePreference();
        applyThemeClasses(theme);
        return theme;
    }

    window.getThemePreference = getThemePreference;
    window.setThemePreference = setThemePreference;
    window.loadThemePreference = loadThemePreference;

    // Apply immediately to <html> before paint to prevent theme flash
    applyThemeClasses(getThemePreference());

    document.addEventListener('DOMContentLoaded', function () {
        loadThemePreference();
    });

    window.addEventListener('storage', function (e) {
        if (e.key === THEME_KEY) {
            loadThemePreference();
        }
    });
})();
