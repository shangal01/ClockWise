

// Flash message auto-dismiss
document.querySelectorAll('.flash').forEach(function(flash) {
  setTimeout(function() {
    flash.style.transition  = 'opacity 0.4s ease, transform 0.4s ease';
    flash.style.opacity     = '0';
    flash.style.transform   = 'translateY(-8px)';
    setTimeout(function() { flash.remove(); }, 400);
  }, 4000);
});

// Highlight active nav link
const currentPath = window.location.pathname;
document.querySelectorAll('.nav__link').forEach(function(link) {
  if (link.getAttribute('href') === currentPath) {
    link.style.background = 'var(--cream)';
    link.style.color      = 'var(--ink)';
    link.style.fontWeight = '500';
  }
});

// Confirm before delete/cancel forms
// Any form with data-confirm attribute shows a dialog
document.querySelectorAll('form[data-confirm]').forEach(function(form) {
  form.addEventListener('submit', function(e) {
    const msg = form.dataset.confirm || 'Are you sure?';
    if (!confirm(msg)) {
      e.preventDefault();
    }
  });
});

// Input focus ring enhancement
document.querySelectorAll('.form-input, .form-select, .form-textarea').forEach(function(el) {
  el.addEventListener('focus', function() {
    this.closest('.form-group') && this.closest('.form-group').classList.add('focused');
  });
  el.addEventListener('blur', function() {
    this.closest('.form-group') && this.closest('.form-group').classList.remove('focused');
  });
});
