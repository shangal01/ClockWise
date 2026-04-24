

/* Password Match Validation
   Attaches live validation to a password confirmation field.
   Shows an error message if the two fields don't match,
   and blocks form submission until they do.

   @param {string} formId          - ID of the <form> element
   @param {string} passwordId      - ID of the "new password" input
   @param {string} confirmId       - ID of the "confirm password" input
   @param {string} errorId         - ID of the error <p> element to show/hide
*/
function initPasswordMatch(formId, passwordId, confirmId, errorId) {
  var form    = document.getElementById(formId);
  var pw      = document.getElementById(passwordId);
  var confirm = document.getElementById(confirmId);
  var err     = document.getElementById(errorId);

  if (!form || !pw || !confirm || !err) return;

  // Live check as user types in the confirm field
  confirm.addEventListener('input', function() {
    err.style.display = (pw.value !== confirm.value) ? 'block' : 'none';
  });

  // Block submission if passwords don't match
  form.addEventListener('submit', function(e) {
    if (pw.value !== confirm.value) {
      e.preventDefault();
      err.style.display = 'block';
      confirm.focus();
    }
  });
}


/* Auto End-Time Calculator
   When a staff member selects a service on the
   appointment form, this calculates the end time
   automatically based on the service duration.

   @param {string} startId   - ID of the start datetime-local input
   @param {string} endId     - ID of the end datetime-local input
   @param {string} serviceId - ID of the service <select> element
                               Each <option> must have data-duration="<minutes>"
*/
function initEndTimeCalc(startId, endId, serviceId) {
  var startEl   = document.getElementById(startId);
  var endEl     = document.getElementById(endId);
  var serviceEl = document.getElementById(serviceId);

  if (!startEl || !endEl || !serviceEl) return;

  function calc() {
    var start    = startEl.value;
    var selected = serviceEl.options[serviceEl.selectedIndex];
    var duration = parseInt(selected.dataset.duration || 0, 10);

    if (!start || !duration) return;

    var startDate = new Date(start);
    var endDate   = new Date(startDate.getTime() + duration * 60000);

    // Format as yyyy-MM-ddTHH:mm for datetime-local input
    var pad = function(n) { return n.toString().padStart(2, '0'); };
    endEl.value = endDate.getFullYear()
                + '-' + pad(endDate.getMonth() + 1)
                + '-' + pad(endDate.getDate())
                + 'T' + pad(endDate.getHours())
                + ':' + pad(endDate.getMinutes());
  }

  startEl.addEventListener('change',   calc);
  serviceEl.addEventListener('change', calc);
}


/* Availability: Toggle Day Hours
   Shows or grays out the start/end time inputs
   for a given weekday depending on whether the
   "Open" checkbox is checked.

   @param {string}  day    - Lowercase day name, e.g. "monday"
   @param {boolean} isOpen - Whether the day is being opened or closed
*/
function toggleDay(day, isOpen) {
  var wrap = document.getElementById('times-' + day);
  if (!wrap) return;
  wrap.style.opacity       = isOpen ? '1'    : '0.4';
  wrap.style.pointerEvents = isOpen ? 'auto' : 'none';
}


/* Availability: Toggle Full Day Block
   Hides the start/end time inputs when the
   "Block entire day" checkbox is checked.

   @param {boolean} isFullDay - Whether the full-day option is selected
*/
function toggleFullDay(isFullDay) {
  var wrap = document.getElementById('time-range-inputs');
  if (!wrap) return;
  wrap.style.display = isFullDay ? 'none' : 'block';
}


/* Modal Helpers
   Open and close modal overlays by ID.
   Also pre-fills the edit service modal fields.

   @param {string} id - ID of the .modal-overlay element
*/
function openModal(id) {
  var el = document.getElementById(id);
  if (el) el.classList.add('active');
}

function closeModal(id) {
  var el = document.getElementById(id);
  if (el) el.classList.remove('active');
}

/**
 * Opens the edit service modal and pre-fills its fields.
 *
 * @param {number} serviceId - Database ID of the service
 * @param {string} name      - Current service name
 * @param {number} price     - Current price
 * @param {number} duration  - Current duration in minutes
 */
function openEditModal(serviceId, name, price, duration) {
  var nameEl     = document.getElementById('edit-name');
  var priceEl    = document.getElementById('edit-price');
  var durationEl = document.getElementById('edit-duration');
  var formEl     = document.getElementById('edit-form');

  if (nameEl)     nameEl.value     = name;
  if (priceEl)    priceEl.value    = price;
  if (durationEl) durationEl.value = duration;
  if (formEl)     formEl.action    = '/business/services/' + serviceId + '/edit';

  openModal('edit-modal');
}


/* Close Modal on Overlay Click
   Any .modal-overlay clicked outside its .modal
   child will dismiss itself.
   Call once after the DOM is ready.
*/
function initModalDismiss() {
  document.querySelectorAll('.modal-overlay').forEach(function(overlay) {
    overlay.addEventListener('click', function(e) {
      if (e.target === overlay) {
        overlay.classList.remove('active');
      }
    });
  });
}


/* Client Search Filter
   Live text filter for the customer database table.
   Hides rows whose data-search attribute doesn't
   contain the query string.

   @param {string} query - The search string typed by the user
*/
function filterClients(query) {
  var rows = document.querySelectorAll('#clients-table tbody tr');
  var q    = query.toLowerCase();
  rows.forEach(function(row) {
    var text = (row.dataset.search || '').toLowerCase();
    row.style.display = text.includes(q) ? '' : 'none';
  });
}


/* Service Card Selection 
   Highlights the selected service card on the
   booking page when the user clicks one.
   Called on page load to highlight the default selection.
*/
function initServiceCards() {
  var radios = document.querySelectorAll('.service-radio');

  function highlight(radio) {
    document.querySelectorAll('.service-option').forEach(function(el) {
      el.style.borderColor = 'var(--cream-mid)';
      el.style.background  = 'var(--white)';
    });
    var option = radio.closest('.service-option');
    if (option) {
      option.style.borderColor = 'var(--gold)';
      option.style.background  = 'var(--gold-pale)';
    }
  }

  radios.forEach(function(radio) {
    radio.addEventListener('change', function() { highlight(this); });
    if (radio.checked) highlight(radio);  // highlight default on load
  });
}


/*Booking Summary Updater
   Updates the booking summary card on the
   booking page when a service and time are selected.

   @param {Array}  services     - Array of service objects {id, name, price}
   @param {string} selectedDate - Currently selected date string
*/
function updateBookingSummary(services, selectedDate) {
  var serviceRadio = document.querySelector('.service-radio:checked');
  var startTime    = document.getElementById('start_time');

  if (!serviceRadio || !startTime || !startTime.value) return;

  var svc  = services.find(function(s) { return s.id == serviceRadio.value; });
  var date = new Date(startTime.value);

  var sumService = document.getElementById('sum-service');
  var sumDate    = document.getElementById('sum-date');
  var sumTime    = document.getElementById('sum-time');
  var sumPrice   = document.getElementById('sum-price');
  var summary    = document.getElementById('booking-summary');

  if (sumService) sumService.textContent = svc ? svc.name  : '—';
  if (sumDate)    sumDate.textContent    = selectedDate     || '—';
  if (sumTime)    sumTime.textContent    = date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  if (sumPrice)   sumPrice.textContent  = svc ? '$' + svc.price.toFixed(2) : '—';
  if (summary)    summary.style.display = 'block';
}


/* Auto-init on DOMContentLoaded
   Automatically attaches behaviors that are
   safe to apply on every page load.
*/
document.addEventListener('DOMContentLoaded', function() {

  // Password match: register page
  initPasswordMatch('register-form', 'password', 'confirm_password', 'pw-mismatch');

  // Password match: profile page
  initPasswordMatch('pw-form', 'new_password', 'confirm_new', 'pw-err');

  // End time auto-calc: business appointment form
  initEndTimeCalc('start_time', 'end_time', 'service_id');

  // Modal dismiss on overlay click
  initModalDismiss();

  // Service card highlight: booking page
  initServiceCards();

  // Availability full day toggle — set initial state if checkbox already checked
  var fullDayCheckbox = document.getElementById('block-full-day');
  if (fullDayCheckbox) {
    toggleFullDay(fullDayCheckbox.checked);
  }
});
