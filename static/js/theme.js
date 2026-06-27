// Theme Management System
class ThemeManager {
    constructor() {
        this.themeKey = 'lungcancerai_theme';
        this.systemThemeKey = 'lungcancerai_system_theme';
        this.init();
    }
    
    init() {
        // Load saved theme or detect system preference
        this.loadTheme();
        
        // Listen for system theme changes
        this.watchSystemTheme();
        
        // Update theme icon
        this.updateThemeIcon();
    }
    
    getSystemTheme() {
        if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
            return 'dark';
        }
        return 'light';
    }
    
    getSavedTheme() {
        return localStorage.getItem(this.themeKey);
    }
    
    getCurrentTheme() {
        const saved = this.getSavedTheme();
        if (saved === 'auto') {
            return this.getSystemTheme();
        }
        return saved || 'light';
    }
    
    setTheme(theme) {
        const html = document.documentElement;
        
        // Save preference
        localStorage.setItem(this.themeKey, theme);
        
        // Apply theme
        if (theme === 'auto') {
            const systemTheme = this.getSystemTheme();
            html.setAttribute('data-bs-theme', systemTheme);
            localStorage.setItem(this.systemThemeKey, systemTheme);
        } else {
            html.setAttribute('data-bs-theme', theme);
        }
        
        // Update icon and UI
        this.updateThemeIcon();
        this.updateUIForTheme(theme);
        
        // Dispatch event for other components
        this.dispatchThemeChange(theme);
    }
    
    loadTheme() {
        const savedTheme = this.getSavedTheme();
        
        if (savedTheme) {
            this.setTheme(savedTheme);
        } else {
            // No saved preference, use system theme
            const systemTheme = this.getSystemTheme();
            this.setTheme('auto');
            html.setAttribute('data-bs-theme', systemTheme);
        }
    }
    
    watchSystemTheme() {
        const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
        
        mediaQuery.addEventListener('change', (e) => {
            const savedTheme = this.getSavedTheme();
            
            if (savedTheme === 'auto') {
                const newTheme = e.matches ? 'dark' : 'light';
                document.documentElement.setAttribute('data-bs-theme', newTheme);
                localStorage.setItem(this.systemThemeKey, newTheme);
                this.updateThemeIcon();
                this.updateUIForTheme(newTheme);
                this.dispatchThemeChange('auto');
            }
        });
    }
    
    updateThemeIcon() {
        const currentTheme = this.getCurrentTheme();
        const icon = document.getElementById('themeIcon');
        const themeText = document.getElementById('themeText');
        
        if (icon) {
            if (currentTheme === 'dark') {
                icon.className = 'bi bi-moon-stars-fill';
            } else {
                icon.className = 'bi bi-sun-fill';
            }
        }
        
        if (themeText) {
            themeText.textContent = currentTheme === 'dark' ? 'Dark' : 'Light';
        }
        
        // Update dropdown checkmarks
        this.updateDropdownChecks();
    }
    
    updateDropdownChecks() {
        const savedTheme = this.getSavedTheme() || 'auto';
        const dropdownItems = document.querySelectorAll('.theme-dropdown-item');
        
        dropdownItems.forEach(item => {
            const theme = item.getAttribute('data-theme');
            const checkIcon = item.querySelector('.theme-check');
            
            if (checkIcon) {
                if (theme === savedTheme) {
                    checkIcon.classList.remove('d-none');
                } else {
                    checkIcon.classList.add('d-none');
                }
            }
        });
    }
    
    updateUIForTheme(theme) {
        // Update meta theme-color
        const metaThemeColor = document.querySelector('meta[name="theme-color"]');
        if (metaThemeColor) {
            metaThemeColor.content = theme === 'dark' ? '#121212' : '#ffffff';
        }
        
        // Update CSS variables
        this.updateCSSVariables(theme);
        
        // Update charts if they exist
        this.updateChartsForTheme(theme);
    }
    
    updateCSSVariables(theme) {
        const root = document.documentElement;
        
        if (theme === 'dark') {
            root.style.setProperty('--shadow-intensity', '0.3');
            root.style.setProperty('--glass-opacity', '0.9');
        } else {
            root.style.setProperty('--shadow-intensity', '0.1');
            root.style.setProperty('--glass-opacity', '0.8');
        }
    }
    
    updateChartsForTheme(theme) {
        // This function would update chart colors based on theme
        // Implementation depends on your chart library
        console.log('Update charts for theme:', theme);
        
        // Example for Chart.js
        const charts = Chart.instances || [];
        charts.forEach(chart => {
            // Update chart colors based on theme
            this.updateChartColors(chart, theme);
        });
    }
    
    updateChartColors(chart, theme) {
        // Update chart colors based on theme
        const isDark = theme === 'dark';
        
        // Update grid lines
        chart.options.scales.x.grid.color = isDark ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)';
        chart.options.scales.y.grid.color = isDark ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)';
        
        // Update tick colors
        chart.options.scales.x.ticks.color = isDark ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)';
        chart.options.scales.y.ticks.color = isDark ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)';
        
        // Update legend colors
        if (chart.options.plugins.legend) {
            chart.options.plugins.legend.labels.color = isDark ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)';
        }
        
        chart.update();
    }
    
    dispatchThemeChange(theme) {
        const event = new CustomEvent('themechange', {
            detail: { theme: theme, actualTheme: this.getCurrentTheme() }
        });
        document.dispatchEvent(event);
    }
    
    toggleTheme() {
        const current = this.getCurrentTheme();
        const newTheme = current === 'dark' ? 'light' : 'dark';
        this.setTheme(newTheme);
    }
    
    // Public methods
    static setLight() {
        themeManager.setTheme('light');
    }
    
    static setDark() {
        themeManager.setTheme('dark');
    }
    
    static setAuto() {
        themeManager.setTheme('auto');
    }
    
    static toggle() {
        themeManager.toggleTheme();
    }
}

// Initialize Theme Manager
let themeManager;

document.addEventListener('DOMContentLoaded', function() {
    themeManager = new ThemeManager();
    
    // Add event listeners for theme buttons
    document.querySelectorAll('[data-theme-action]').forEach(button => {
        button.addEventListener('click', function() {
            const action = this.getAttribute('data-theme-action');
            
            switch(action) {
                case 'light':
                    themeManager.setTheme('light');
                    break;
                case 'dark':
                    themeManager.setTheme('dark');
                    break;
                case 'auto':
                    themeManager.setTheme('auto');
                    break;
                case 'toggle':
                    themeManager.toggleTheme();
                    break;
            }
        });
    });
    
    // Global theme toggle button
    const globalToggle = document.getElementById('globalThemeToggle');
    if (globalToggle) {
        globalToggle.addEventListener('click', () => themeManager.toggleTheme());
    }
    
    // Listen for theme changes to update UI
    document.addEventListener('themechange', function(e) {
        console.log('Theme changed to:', e.detail.theme, 'Actual theme:', e.detail.actualTheme);
        
        // Update any dynamic content here
        updateDynamicContentForTheme(e.detail.actualTheme);
    });
});

// Helper function to update dynamic content
function updateDynamicContentForTheme(theme) {
    const isDark = theme === 'dark';
    
    // Update any theme-specific content here
    const elements = document.querySelectorAll('[data-theme-sensitive]');
    
    elements.forEach(el => {
        if (isDark) {
            el.classList.add('theme-dark');
            el.classList.remove('theme-light');
        } else {
            el.classList.add('theme-light');
            el.classList.remove('theme-dark');
        }
    });
    
    // Update images based on theme
    updateImagesForTheme(theme);
}

function updateImagesForTheme(theme) {
    const images = document.querySelectorAll('img[data-theme-src]');
    
    images.forEach(img => {
        const darkSrc = img.getAttribute('data-theme-dark');
        const lightSrc = img.getAttribute('data-theme-light');
        
        if (theme === 'dark' && darkSrc) {
            img.src = darkSrc;
        } else if (theme === 'light' && lightSrc) {
            img.src = lightSrc;
        }
    });
}

// Global functions for HTML onclick
function setTheme(theme) {
    if (themeManager) {
        themeManager.setTheme(theme);
    }
}

function toggleTheme() {
    if (themeManager) {
        themeManager.toggleTheme();
    }
}

// Export for use in other modules
window.ThemeManager = ThemeManager;
window.setTheme = setTheme;
window.toggleTheme = toggleTheme;