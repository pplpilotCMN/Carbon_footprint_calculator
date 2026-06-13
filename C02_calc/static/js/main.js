/**
 * Main JavaScript functionality for Carbon Footprint Calculator
 */

document.addEventListener('DOMContentLoaded', function () {
  // Initialise tooltips
  initTooltips();

  // Initialise form validation
  initFormValidation();

  // Initialise interactive elements
  initInteractiveElements();

  // Load carbon intensity data on dashboard
  if (document.getElementById('carbon-intensity-widget')) {
    loadCarbonIntensity();
  }
});

/**
 * Initialise tooltips using Tippy.js or native title attributes
 */
function initTooltips() {
  // Simple tooltip implementation using native title attributes
  const tooltipElements = document.querySelectorAll('[data-tooltip]');

  tooltipElements.forEach((element) => {
    const tooltipText = element.getAttribute('data-tooltip');
    element.setAttribute('title', tooltipText);
  });
}

/**
 * Initialise form validation
 */
function initFormValidation() {
  const forms = document.querySelectorAll('form');

  forms.forEach((form) => {
    form.addEventListener('submit', function (e) {
      // Basic validation for required fields
      const requiredFields = form.querySelectorAll('[required]');
      let isValid = true;

      requiredFields.forEach((field) => {
        if (!field.value.trim()) {
          isValid = false;
          highlightFieldError(field);
        } else {
          clearFieldError(field);
        }
      });

      // Password confirmation validation
      const password = form.querySelector('#password');
      const confirmPassword = form.querySelector('#confirm_password');

      if (
        password &&
        confirmPassword &&
        password.value !== confirmPassword.value
      ) {
        isValid = false;
        highlightFieldError(confirmPassword, 'Passwords do not match');
      }

      if (!isValid) {
        e.preventDefault();
        showNotification(
          'Please fill in all required fields correctly.',
          'error'
        );
      }
    });
  });
}

/**
 * Highlight field with error
 */
function highlightFieldError(field, message = 'This field is required') {
  field.classList.add('border-red-500');

  // Create or update error message
  let errorElement = field.nextElementSibling;
  if (!errorElement || !errorElement.classList.contains('field-error')) {
    errorElement = document.createElement('p');
    errorElement.className = 'field-error text-red-500 text-xs mt-1';
    field.parentNode.appendChild(errorElement);
  }

  errorElement.textContent = message;
}

/**
 * Clear field error
 */
function clearFieldError(field) {
  field.classList.remove('border-red-500');

  const errorElement = field.nextElementSibling;
  if (errorElement && errorElement.classList.contains('field-error')) {
    errorElement.remove();
  }
}

/**
 * Initialise interactive elements
 */
function initInteractiveElements() {
  // Toggle buttons
  const toggleButtons = document.querySelectorAll('[data-toggle]');
  toggleButtons.forEach((button) => {
    button.addEventListener('click', function () {
      const targetId = this.getAttribute('data-toggle');
      const target = document.getElementById(targetId);
      if (target) {
        target.classList.toggle('hidden');
      }
    });
  });

  // Quantity increment/decrement buttons
  const quantityInputs = document.querySelectorAll('.quantity-input');
  quantityInputs.forEach((input) => {
    const decrementBtn = input.previousElementSibling;
    const incrementBtn = input.nextElementSibling;

    if (decrementBtn && decrementBtn.classList.contains('quantity-btn')) {
      decrementBtn.addEventListener('click', () => {
        input.value = Math.max(parseInt(input.value) - 1, 1);
        input.dispatchEvent(new Event('change'));
      });
    }

    if (incrementBtn && incrementBtn.classList.contains('quantity-btn')) {
      incrementBtn.addEventListener('click', () => {
        input.value = parseInt(input.value) + 1;
        input.dispatchEvent(new Event('change'));
      });
    }
  });
}

/**
 * Load carbon intensity data
 */
function loadCarbonIntensity() {
  fetch('/api/carbon_intensity')
    .then((response) => response.json())
    .then((data) => {
      updateCarbonIntensityWidget(data);
    })
    .catch((error) => {
      console.error('Error loading carbon intensity:', error);
    });
}

/**
 * Update carbon intensity widget with data
 */
function updateCarbonIntensityWidget(data) {
  const widget = document.getElementById('carbon-intensity-widget');
  if (!widget) return;

  const intensity = data.carbon_intensity || 250;
  const level = data.intensity_level || 'Moderate';
  const tips = data.tips || [];

  // Update intensity value
  const intensityElement = widget.querySelector('.intensity-value');
  if (intensityElement) {
    intensityElement.textContent = `${intensity} gCO₂/kWh`;
  }

  // Update intensity level
  const levelElement = widget.querySelector('.intensity-level');
  if (levelElement) {
    levelElement.textContent = level;
    levelElement.className = `intensity-level badge ${
      level.toLowerCase().includes('low')
        ? 'intensity-low'
        : level.toLowerCase().includes('moderate')
        ? 'intensity-moderate'
        : 'intensity-high'
    }`;
  }

  // Update tips
  const tipsElement = widget.querySelector('.intensity-tips');
  if (tipsElement && tips.length > 0) {
    tipsElement.innerHTML = tips.map((tip) => `<li>${tip}</li>`).join('');
  }
}

/**
 * Show notification message
 */
function showNotification(message, type = 'info') {
  // Create notification element
  const notification = document.createElement('div');
  notification.className = `fixed top-4 right-4 p-4 rounded-lg shadow-lg z-50 transform transition-transform duration-300 ${
    type === 'success'
      ? 'bg-green-100 text-green-800 border border-green-400'
      : type === 'error'
      ? 'bg-red-100 text-red-800 border border-red-400'
      : type === 'warning'
      ? 'bg-yellow-100 text-yellow-800 border border-yellow-400'
      : 'bg-blue-100 text-blue-800 border border-blue-400'
  }`;

  notification.innerHTML = `
        <div class="flex items-center">
            <span class="mr-2">${getNotificationIcon(type)}</span>
            <span>${message}</span>
            <button class="ml-4 text-gray-500 hover:text-gray-700" onclick="this.parentElement.parentElement.remove()">
                &times;
            </button>
        </div>
    `;

  // Add to document
  document.body.appendChild(notification);

  // Auto-remove after 5 seconds
  setTimeout(() => {
    if (notification.parentElement) {
      notification.remove();
    }
  }, 5000);
}

/**
 * Get notification icon based on type
 */
function getNotificationIcon(type) {
  const icons = {
    success: '✅',
    error: '❌',
    warning: '⚠️',
    info: 'ℹ️',
  };
  return icons[type] || icons.info;
}

/**
 * Format CO2 values for display
 */
function formatCO2(value) {
  if (value === 0) return '0 kg';
  if (value < 1) return `${(value * 1000).toFixed(0)} g`;
  return `${value.toFixed(1)} kg`;
}

/**
 * Convert distance between miles and km
 */
function convertDistance(value, fromUnit, toUnit) {
  if (fromUnit === toUnit) return value;

  if (fromUnit === 'miles' && toUnit === 'km') {
    return value * 1.60934;
  } else if (fromUnit === 'km' && toUnit === 'miles') {
    return value / 1.60934;
  }

  return value;
}

/**
 * Debounce function for expensive operations
 */
function debounce(func, wait) {
  let timeout;
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout);
      func(...args);
    };
    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
  };
}

/**
 * Format date for display
 */
function formatDate(dateString) {
  const date = new Date(dateString);
  return date.toLocaleDateString('en-GB', {
    weekday: 'short',
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
}

/**
 * Calculate carbon savings percentage
 */
function calculateSavingsPercentage(current, previous) {
  if (previous === 0) return 0;
  return ((previous - current) / previous) * 100;
}

// Export functions for use in other modules
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    formatCO2,
    convertDistance,
    debounce,
    formatDate,
    calculateSavingsPercentage,
  };
}
