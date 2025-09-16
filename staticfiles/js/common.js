// Theme management script - Apply immediately 
(function() {
    // Get theme preference from localStorage
    const currentTheme = localStorage.getItem('theme');
    const prefersDarkScheme = window.matchMedia('(prefers-color-scheme: dark)').matches;
    const serverTheme = document.documentElement.getAttribute('data-theme');
    
    // Check for server-set theme first, then localStorage
    let theme = 'light';
    if (serverTheme) {
        theme = serverTheme;
    } else if (currentTheme) {
        theme = currentTheme;
    } else if (prefersDarkScheme) {
        theme = 'dark';
    }
    
    // Apply theme immediately
    if (theme === 'dark') {
        document.documentElement.classList.add('dark-theme');
        document.body.classList.add('dark-theme');
        localStorage.setItem('theme', 'dark');
        
        // Also send to server if it doesn't match
        if (serverTheme !== 'dark') {
            syncThemeWithServer('dark');
        }
    } else {
        document.documentElement.classList.remove('dark-theme');
        document.body.classList.remove('dark-theme');
        localStorage.setItem('theme', 'light');
        
        // Also send to server if it doesn't match
        if (serverTheme === 'dark') {
            syncThemeWithServer('light');
        }
    }
})();

// Sync theme with server
function syncThemeWithServer(theme) {
    try {
        const request = new XMLHttpRequest();
        request.open('POST', '/save-theme/', true);
        request.setRequestHeader('Content-Type', 'application/x-www-form-urlencoded');
        
        // Get the CSRF token from the meta tag
        const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
        if (csrfToken) {
            request.setRequestHeader('X-CSRFToken', csrfToken);
        }
        
        request.send(`theme=${theme}`);
    } catch (error) {
        console.error('Error syncing theme with server:', error);
    }
}

// When DOM is loaded, set up theme toggle and other interactions
document.addEventListener('DOMContentLoaded', function() {
    // Find any theme toggle switches
    const themeToggle = document.getElementById('themeToggle');
    if (themeToggle) {
        // Set the toggle to match current theme
        const currentTheme = localStorage.getItem('theme');
        const prefersDarkScheme = window.matchMedia('(prefers-color-scheme: dark)').matches;
        
        // Set toggle state based on current theme
        if (currentTheme === 'dark' || (!currentTheme && prefersDarkScheme)) {
            themeToggle.checked = true;
        } else {
            themeToggle.checked = false;
        }
        
        // Listen for theme toggle changes
        themeToggle.addEventListener('change', function() {
            if (this.checked) {
                document.documentElement.classList.add('dark-theme');
                document.body.classList.add('dark-theme');
                localStorage.setItem('theme', 'dark');
                syncThemeWithServer('dark');
            } else {
                document.documentElement.classList.remove('dark-theme');
                document.body.classList.remove('dark-theme');
                localStorage.setItem('theme', 'light');
                syncThemeWithServer('light');
            }
        });
    }
}); 