// Main JavaScript for Lung Cancer Prediction App

document.addEventListener('DOMContentLoaded', function() {
    // Initialize all tooltips
    initTooltips();
    
    // Initialize form validation
    initFormValidation();
    
    // Initialize animations
    initAnimations();
    
    // Initialize charts if on result page
    if (document.getElementById('probabilityChart')) {
        initCharts();
    }
    
    // Add smooth scrolling for anchor links
    initSmoothScrolling();
    
    // Initialize theme toggler (if needed)
    initThemeToggler();
});

function initTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl, {
            trigger: 'hover focus'
        });
    });
}

function initFormValidation() {
    const forms = document.querySelectorAll('.needs-validation');
    
    Array.from(forms).forEach(form => {
        form.addEventListener('submit', event => {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
                showValidationError();
            }
            
            form.classList.add('was-validated');
        }, false);
    });
}

function showValidationError() {
    // Create and show toast notification
    const toast = document.createElement('div');
    toast.className = 'position-fixed bottom-0 end-0 p-3';
    toast.innerHTML = `
        <div class="toast show" role="alert">
            <div class="toast-header bg-danger text-white">
                <i class="bi bi-exclamation-triangle-fill me-2"></i>
                <strong class="me-auto">Validation Error</strong>
                <button type="button" class="btn-close btn-close-white" data-bs-dismiss="toast"></button>
            </div>
            <div class="toast-body">
                Silakan lengkapi semua field yang diperlukan sebelum melanjutkan.
            </div>
        </div>
    `;
    
    document.body.appendChild(toast);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        toast.remove();
    }, 5000);
}

function initAnimations() {
    // Add animation classes to elements on scroll
    const observerOptions = {
        root: null,
        rootMargin: '0px',
        threshold: 0.1
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('animate__animated', 'animate__fadeInUp');
                observer.unobserve(entry.target);
            }
        });
    }, observerOptions);

    // Observe elements with animate-on-scroll class
    document.querySelectorAll('.animate-on-scroll').forEach(el => {
        observer.observe(el);
    });
}

function initCharts() {
    // Charts are initialized in the result.html template
    console.log('Charts initialized');
}

function initSmoothScrolling() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            
            const targetId = this.getAttribute('href');
            if (targetId === '#') return;
            
            const targetElement = document.querySelector(targetId);
            if (targetElement) {
                window.scrollTo({
                    top: targetElement.offsetTop - 80,
                    behavior: 'smooth'
                });
            }
        });
    });
}

function initThemeToggler() {
    // Theme toggler for future use
    const themeToggle = document.getElementById('themeToggle');
    if (themeToggle) {
        themeToggle.addEventListener('click', () => {
            const html = document.documentElement;
            const currentTheme = html.getAttribute('data-bs-theme');
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            
            html.setAttribute('data-bs-theme', newTheme);
            localStorage.setItem('theme', newTheme);
            
            // Update icon
            const icon = themeToggle.querySelector('i');
            if (newTheme === 'dark') {
                icon.className = 'bi bi-moon-fill';
            } else {
                icon.className = 'bi bi-sun-fill';
            }
        });
    }
}

// Utility function to show loading spinner
function showLoading(container) {
    const spinner = document.createElement('div');
    spinner.className = 'loading-spinner';
    spinner.id = 'loading-spinner';
    
    if (container) {
        container.innerHTML = '';
        container.appendChild(spinner);
    } else {
        document.body.appendChild(spinner);
    }
}

// Utility function to hide loading spinner
function hideLoading() {
    const spinner = document.getElementById('loading-spinner');
    if (spinner) {
        spinner.remove();
    }
}

// Export functionality
function exportResults(format) {
    showLoading();
    
    setTimeout(() => {
        let message = '';
        
        switch(format) {
            case 'pdf':
                message = 'Hasil berhasil diexport sebagai PDF';
                break;
            case 'json':
                message = 'Hasil berhasil diexport sebagai JSON';
                break;
            case 'csv':
                message = 'Hasil berhasil diexport sebagai CSV';
                break;
        }
        
        hideLoading();
        showToast(message, 'success');
    }, 1500);
}

// Toast notification system
function showToast(message, type = 'info') {
    const toastContainer = document.getElementById('toast-container');
    if (!toastContainer) {
        createToastContainer();
    }
    
    const toastId = 'toast-' + Date.now();
    const toast = document.createElement('div');
    toast.id = toastId;
    toast.className = `toast align-items-center text-bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    
    document.getElementById('toast-container').appendChild(toast);
    
    const bsToast = new bootstrap.Toast(toast, {
        delay: 3000
    });
    
    bsToast.show();
    
    toast.addEventListener('hidden.bs.toast', () => {
        toast.remove();
    });
}

function createToastContainer() {
    const container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'toast-container position-fixed top-0 end-0 p-3';
    document.body.appendChild(container);
}

// Risk assessment calculation
function calculateRiskScore(symptoms) {
    // This is a simplified version - the actual calculation is done in the backend
    const riskFactors = {
        'YELLOW_FINGERS': 15,
        'CHEST_PAIN': 20,
        'COUGHING': 15,
        'SWALLOWING_DIFFICULTY': 20,
        'ANXIETY': 10,
        'FATIGUE': 10,
        'WHEEZING': 10
    };
    
    let score = 0;
    symptoms.forEach(symptom => {
        if (riskFactors[symptom]) {
            score += riskFactors[symptom];
        }
    });
    
    return Math.min(score, 100);
}

// Form Progress Tracking System
function initializeFormProgress() {
    const form = document.getElementById('predictionForm');
    if (!form) return;
    
    // Get all radio buttons
    const radioButtons = form.querySelectorAll('input[type="radio"]');
    
    // Group by feature name
    const featureGroups = {};
    radioButtons.forEach(radio => {
        const name = radio.name;
        if (!featureGroups[name]) {
            featureGroups[name] = [];
        }
        featureGroups[name].push(radio);
    });
    
    const totalQuestions = Object.keys(featureGroups).length;
    
    // Update progress function
    function updateProgress() {
        let answered = 0;
        
        // Count answered groups
        Object.keys(featureGroups).forEach(featureName => {
            const groupRadios = featureGroups[featureName];
            let groupAnswered = false;
            
            groupRadios.forEach(radio => {
                if (radio.checked) {
                    groupAnswered = true;
                }
            });
            
            if (groupAnswered) {
                answered++;
                
                // Highlight the answered feature card
                const featureCard = groupRadios[0].closest('.feature-card');
                if (featureCard) {
                    featureCard.classList.add('answered');
                    featureCard.classList.remove('unanswered-highlight');
                }
            } else {
                // Remove highlight from unanswered feature cards
                const featureCard = groupRadios[0].closest('.feature-card');
                if (featureCard) {
                    featureCard.classList.remove('answered');
                }
            }
        });
        
        // Update progress bar
        const progress = totalQuestions > 0 ? (answered / totalQuestions) * 100 : 0;
        const progressBar = document.getElementById('formProgress');
        const progressPercentage = document.getElementById('progressPercentage');
        const answeredCount = document.getElementById('answeredCount');
        const totalCount = document.getElementById('totalCount');
        
        if (progressBar) {
            progressBar.style.width = progress + '%';
            
            // Update progress text inside bar
            const progressText = progressBar.querySelector('.progress-text');
            if (progressText) {
                progressText.textContent = `${Math.round(progress)}% Complete`;
            }
        }
        
        if (progressPercentage) {
            progressPercentage.textContent = Math.round(progress) + '%';
        }
        
        if (answeredCount) {
            answeredCount.textContent = answered;
        }
        
        if (totalCount) {
            totalCount.textContent = totalQuestions;
        }
        
        // Update submit button state
        const submitBtn = document.getElementById('submitBtn');
        if (submitBtn) {
            if (progress === 100) {
                submitBtn.innerHTML = '<i class="bi bi-rocket-takeoff me-2"></i>Analisis Sekarang';
                submitBtn.classList.remove('btn-primary');
                submitBtn.classList.add('btn-success');
                
                // Show completion message
                showCompletionMessage();
            } else {
                submitBtn.innerHTML = '<i class="bi bi-play-circle me-2"></i>Mulai Analisis AI';
                submitBtn.classList.remove('btn-success');
                submitBtn.classList.add('btn-primary');
                
                // Hide completion message
                hideCompletionMessage();
            }
        }
        
        // Save progress to localStorage
        saveFormProgress(answered, totalQuestions);
    }
    
    // Add event listeners to all radio buttons
    radioButtons.forEach(radio => {
        radio.addEventListener('change', updateProgress);
    });
    
    // Initialize progress on page load
    updateProgress();
    
    // Form submission handling
    form.addEventListener('submit', function(e) {
        // Validate all questions are answered
        let allAnswered = true;
        const unansweredGroups = [];
        
        Object.keys(featureGroups).forEach(featureName => {
            const groupRadios = featureGroups[featureName];
            let groupAnswered = false;
            
            groupRadios.forEach(radio => {
                if (radio.checked) {
                    groupAnswered = true;
                }
            });
            
            if (!groupAnswered) {
                allAnswered = false;
                unansweredGroups.push(featureName);
            }
        });
        
        if (!allAnswered) {
            e.preventDefault();
            
            // Highlight unanswered questions
            unansweredGroups.forEach(featureName => {
                const radio = document.querySelector(`input[name="${featureName}"]`);
                if (radio) {
                    const featureCard = radio.closest('.feature-card');
                    if (featureCard) {
                        featureCard.classList.add('unanswered-highlight');
                        
                        // Remove highlight after animation
                        setTimeout(() => {
                            featureCard.classList.remove('unanswered-highlight');
                        }, 3000);
                    }
                }
            });
            
            // Show error message
            showToast(`Masih ada ${unansweredGroups.length} pertanyaan yang belum dijawab.`, 'warning');
            
            // Scroll to first unanswered question
            if (unansweredGroups.length > 0) {
                const firstUnanswered = document.querySelector(`input[name="${unansweredGroups[0]}"]`);
                if (firstUnanswered) {
                    const featureCard = firstUnanswered.closest('.feature-card');
                    if (featureCard) {
                        featureCard.scrollIntoView({
                            behavior: 'smooth',
                            block: 'center'
                        });
                    }
                }
            }
        } else {
            // Show loading state
            const submitBtn = document.getElementById('submitBtn');
            if (submitBtn) {
                const originalHTML = submitBtn.innerHTML;
                submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Memproses...';
                submitBtn.disabled = true;
                
                // Allow form to submit
                setTimeout(() => {
                    submitBtn.innerHTML = originalHTML;
                    submitBtn.disabled = false;
                }, 100);
            }
            
            // Clear saved progress
            localStorage.removeItem('lungCancerFormProgress');
        }
    });
}

// Save progress to localStorage
function saveFormProgress(answered, total) {
    const progress = {
        answered: answered,
        total: total,
        timestamp: new Date().toISOString()
    };
    localStorage.setItem('lungCancerFormProgress', JSON.stringify(progress));
}

// Load progress from localStorage
function loadFormProgress() {
    const savedProgress = localStorage.getItem('lungCancerFormProgress');
    if (savedProgress) {
        const progress = JSON.parse(savedProgress);
        const savedTime = new Date(progress.timestamp);
        const now = new Date();
        const hoursDiff = Math.abs(now - savedTime) / 36e5;
        
        // Only load if saved within 24 hours
        if (hoursDiff < 24) {
            return progress;
        } else {
            localStorage.removeItem('lungCancerFormProgress');
        }
    }
    return null;
}

// Show completion message
function showCompletionMessage() {
    let messageContainer = document.getElementById('completionMessage');
    if (!messageContainer) {
        messageContainer = document.createElement('div');
        messageContainer.id = 'completionMessage';
        messageContainer.className = 'mt-3';
        
        const form = document.getElementById('predictionForm');
        if (form) {
            form.parentNode.insertBefore(messageContainer, form.nextSibling);
        }
    }
    
    messageContainer.innerHTML = `
        <div class="alert alert-success animate__animated animate__fadeIn" role="alert">
            <div class="d-flex align-items-center">
                <i class="bi bi-check-circle-fill fs-4 me-3"></i>
                <div>
                    <h6 class="alert-heading mb-1">Form Lengkap!</h6>
                    <p class="mb-0">Semua pertanyaan telah terjawab. Klik "Analisis Sekarang" untuk melanjutkan.</p>
                </div>
            </div>
        </div>
    `;
}

// Hide completion message
function hideCompletionMessage() {
    const messageContainer = document.getElementById('completionMessage');
    if (messageContainer) {
        messageContainer.innerHTML = '';
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    initializeFormProgress();
    
    // Load saved progress
    const savedProgress = loadFormProgress();
    if (savedProgress) {
        console.log('Loaded saved progress:', savedProgress);
    }
});

// Theme Integration
function initializeThemeSystem() {
    // Update current theme display
    function updateThemeDisplay() {
        const currentTheme = document.documentElement.getAttribute('data-bs-theme') || 'light';
        const themeDisplay = document.getElementById('currentTheme');
        
        if (themeDisplay) {
            themeDisplay.textContent = currentTheme.charAt(0).toUpperCase() + currentTheme.slice(1);
        }
        
        // Update active theme buttons
        document.querySelectorAll('[data-theme]').forEach(btn => {
            if (btn.getAttribute('data-theme') === currentTheme) {
                btn.classList.add('active');
            } else {
                btn.classList.remove('active');
            }
        });
    }
    
    // Listen for theme changes
    document.addEventListener('themechange', function(e) {
        updateThemeDisplay();
        updateComponentsForTheme(e.detail.actualTheme);
    });
    
    // Initial update
    updateThemeDisplay();
    
    // Add theme class to body for CSS targeting
    const currentTheme = document.documentElement.getAttribute('data-bs-theme') || 'light';
    document.body.classList.add(`theme-${currentTheme}`);
}

// Update components based on theme
function updateComponentsForTheme(theme) {
    const isDark = theme === 'dark';
    
    // Update body class
    document.body.classList.remove('theme-light', 'theme-dark');
    document.body.classList.add(`theme-${theme}`);
    
    // Update chart colors if charts exist
    if (typeof Chart !== 'undefined') {
        updateChartThemes(theme);
    }
    
    // Update any theme-specific components
    updateThemeSpecificComponents(theme);
}

function updateChartThemes(theme) {
    const isDark = theme === 'dark';
    
    // Update all Chart.js instances
    Chart.instances.forEach(chart => {
        // Update grid lines
        if (chart.options.scales) {
            Object.keys(chart.options.scales).forEach(scaleKey => {
                const scale = chart.options.scales[scaleKey];
                if (scale.grid) {
                    scale.grid.color = isDark ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)';
                }
                if (scale.ticks) {
                    scale.ticks.color = isDark ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)';
                }
            });
        }
        
        // Update legend
        if (chart.options.plugins && chart.options.plugins.legend) {
            chart.options.plugins.legend.labels.color = isDark ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)';
        }
        
        chart.update('none'); // Update without animation
    });
}

function updateThemeSpecificComponents(theme) {
    // Update custom components here
    const cards = document.querySelectorAll('.card');
    cards.forEach(card => {
        if (theme === 'dark') {
            card.classList.add('bg-dark', 'text-light');
            card.classList.remove('bg-light', 'text-dark');
        } else {
            card.classList.add('bg-light', 'text-dark');
            card.classList.remove('bg-dark', 'text-light');
        }
    });
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', function() {
    initializeThemeSystem();
    
    // Add smooth theme transition
    document.documentElement.classList.add('theme-transition-wrapper');
});