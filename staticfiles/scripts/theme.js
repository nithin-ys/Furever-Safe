// Simple theme switcher for debugging
console.log("Theme script loaded successfully!");

document.addEventListener('DOMContentLoaded', function() {
    console.log("DOM loaded - applying theme");
    
    // Apply theme from localStorage
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'dark') {
        document.documentElement.classList.add('dark-theme');
        document.body.classList.add('dark-theme');
    }
    
    // Find any theme toggle switches
    const themeToggle = document.getElementById('themeToggle');
    if (themeToggle) {
        console.log("Theme toggle found");
        
        // Set toggle state based on current theme
        themeToggle.checked = savedTheme === 'dark';
        
        // Listen for theme toggle changes
        themeToggle.addEventListener('change', function() {
            console.log("Theme toggle changed to:", this.checked ? 'dark' : 'light');
            
            if (this.checked) {
                document.documentElement.classList.add('dark-theme');
                document.body.classList.add('dark-theme');
                localStorage.setItem('theme', 'dark');
            } else {
                document.documentElement.classList.remove('dark-theme');
                document.body.classList.remove('dark-theme');
                localStorage.setItem('theme', 'light');
            }
            
            try {
                // Save theme to session
                fetch('/save-theme/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/x-www-form-urlencoded',
                        'X-CSRFToken': document.querySelector('meta[name="csrf-token"]')?.getAttribute('content')
                    },
                    body: `theme=${this.checked ? 'dark' : 'light'}`
                })
                .then(response => {
                    console.log("Theme saved to session", response.ok);
                });
            } catch (error) {
                console.error("Error saving theme:", error);
            }
        });
    }
}); 