/**
 * HTMX Configuration
 *
 * HTMX のカスタム設定と拡張機能
 */

// HTMX Configuration
document.addEventListener('DOMContentLoaded', function() {
    // HTMX configuration
    htmx.config.defaultSwapStyle = 'innerHTML';
    htmx.config.defaultSwapDelay = 0;
    htmx.config.defaultSettleDelay = 20;
    htmx.config.historyCacheSize = 10;
    htmx.config.useTemplateFragments = true;

    // Include CSRF token in all HTMX requests
    document.body.addEventListener('htmx:configRequest', function(event) {
        const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;
        if (csrfToken) {
            event.detail.headers['X-CSRF-Token'] = csrfToken;
        }
    });

    // Handle errors globally
    document.body.addEventListener('htmx:responseError', function(event) {
        console.error('HTMX Response Error:', event.detail);

        // Show error message
        const response = event.detail.xhr.response;
        try {
            const error = JSON.parse(response);
            showNotification(error.error?.message || 'エラーが発生しました', 'error');
        } catch (e) {
            showNotification('エラーが発生しました', 'error');
        }
    });

    // Handle 401 Unauthorized - redirect to login
    document.body.addEventListener('htmx:beforeOnLoad', function(event) {
        if (event.detail.xhr.status === 401) {
            window.location.href = '/auth/login';
        }
    });

    // Loading indicator management
    document.body.addEventListener('htmx:beforeRequest', function(event) {
        const target = event.detail.elt;
        target.classList.add('htmx-request');
    });

    document.body.addEventListener('htmx:afterRequest', function(event) {
        const target = event.detail.elt;
        target.classList.remove('htmx-request');
    });
});

/**
 * Show notification message
 * @param {string} message - Message to display
 * @param {string} type - Notification type: 'success', 'error', 'warning', 'info'
 */
function showNotification(message, type = 'info') {
    const container = document.getElementById('notification-container') || createNotificationContainer();

    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <span class="notification-message">${message}</span>
        <button class="notification-close" onclick="this.parentElement.remove()">×</button>
    `;

    container.appendChild(notification);

    // Auto-remove after 5 seconds
    setTimeout(() => {
        notification.remove();
    }, 5000);
}

/**
 * Create notification container if it doesn't exist
 * @returns {HTMLElement} Notification container element
 */
function createNotificationContainer() {
    const container = document.createElement('div');
    container.id = 'notification-container';
    container.className = 'fixed top-4 right-4 z-50 space-y-2';
    document.body.appendChild(container);
    return container;
}

/**
 * Confirm action with dialog
 * @param {string} message - Confirmation message
 * @returns {boolean} User's choice
 */
function confirmAction(message) {
    return confirm(message);
}

/**
 * Handle form validation before HTMX request
 * @param {HTMLFormElement} form - Form element to validate
 * @returns {boolean} Whether the form is valid
 */
function validateForm(form) {
    if (!form.checkValidity()) {
        form.reportValidity();
        return false;
    }
    return true;
}
