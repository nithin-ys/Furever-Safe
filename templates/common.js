// Theme management script
document.addEventListener('DOMContentLoaded', function() {
    // Check for saved theme preference or get from OS setting
    const currentTheme = localStorage.getItem('theme');
    const prefersDarkScheme = window.matchMedia('(prefers-color-scheme: dark)').matches;
    
    // If the preference exists, set the theme accordingly
    if (currentTheme === 'dark') {
        document.body.classList.add('dark-theme');
    } else if (currentTheme === 'light') {
        document.body.classList.remove('dark-theme');
    } else if (prefersDarkScheme) {
        // If no preference, use OS setting
        document.body.classList.add('dark-theme');
        localStorage.setItem('theme', 'dark');
    }
}); 