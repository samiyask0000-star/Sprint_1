/*
 * Show/Hide password toggle.
 *
 * Runs on every page (included once, from base.html). Finds every
 * <input type="password"> on the page - no matter which template it
 * came from (login, register, reset password, etc.) - wraps it, and
 * adds an eye icon button that flips the input between
 * type="password" and type="text".
 *
 * This does NOT touch form submission, validation, or authentication
 * logic in any way - it only changes the "type" attribute of the
 * input in the browser so the user can see what they typed.
 */
(function () {
  var EYE_ICON =
    '<svg class="icon-eye" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
    '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>' +
    '<circle cx="12" cy="12" r="3"></circle>' +
    '</svg>';

  var EYE_OFF_ICON =
    '<svg class="icon-eye-off" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
    '<path d="M17.94 17.94A10.94 10.94 0 0 1 12 20c-7 0-11-8-11-8a20.3 20.3 0 0 1 5.06-6.06"></path>' +
    '<path d="M9.9 4.24A9.4 9.4 0 0 1 12 4c7 0 11 8 11 8a20.3 20.3 0 0 1-2.16 3.19"></path>' +
    '<path d="M14.12 14.12a3 3 0 1 1-4.24-4.24"></path>' +
    '<line x1="1" y1="1" x2="23" y2="23"></line>' +
    '</svg>';

  function addToggle(input) {
    // Skip inputs that already have a toggle (e.g. re-run after an
    // AJAX partial reload) or that opt out via data-no-toggle.
    if (input.dataset.toggleAdded || input.hasAttribute('data-no-toggle')) {
      return;
    }
    input.dataset.toggleAdded = 'true';

    var wrapper = document.createElement('div');
    wrapper.className = 'password-field-wrapper';
    input.parentNode.insertBefore(wrapper, input);
    wrapper.appendChild(input);

    var button = document.createElement('button');
    button.type = 'button';
    button.className = 'password-toggle-btn';
    button.setAttribute('aria-label', 'Show password');
    button.setAttribute('aria-pressed', 'false');
    button.tabIndex = 0;
    button.innerHTML = EYE_ICON + EYE_OFF_ICON;

    button.addEventListener('click', function () {
      var isHidden = input.type === 'password';
      input.type = isHidden ? 'text' : 'password';
      input.classList.toggle('password-visible', isHidden);
      button.classList.toggle('is-visible', isHidden);
      button.setAttribute('aria-label', isHidden ? 'Hide password' : 'Show password');
      button.setAttribute('aria-pressed', isHidden ? 'true' : 'false');
    });

    wrapper.appendChild(button);
  }

  function init() {
    var inputs = document.querySelectorAll('input[type="password"]');
    inputs.forEach(addToggle);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
