

/**
 * Renders clickable time slot buttons into a container element.
 *
 * @param {string}   date          - ISO date string, e.g. "2026-04-10"
 * @param {Object}   availableSlots - Map of date string -> array of slot objects
 *                                    Each slot: { start, end, label, available }
 * @param {string}   wrapId        - ID of the container element to render into
 * @param {Function} onSelect      - Callback called with (el, start, end, label) when a slot is chosen
 */
function renderTimeSlots(date, availableSlots, wrapId, onSelect) {
  var wrap  = document.getElementById(wrapId);
  var slots = availableSlots[date] || [];

  if (!slots.length) {
    wrap.innerHTML = '<p style="color:var(--ink-muted); font-size:0.9rem;">No availability on this date.</p>';
    return;
  }

  var html = '<div class="time-slots">';
  slots.forEach(function(s) {
    var cls = s.available ? '' : 'unavailable';
    html += '<div class="time-slot ' + cls + '" '
          + 'data-start="' + s.start + '" '
          + 'data-end="'   + s.end   + '" '
          + 'data-label="' + s.label + '" '
          + 'data-available="' + s.available + '">'
          + s.label
          + '</div>';
  });
  html += '</div>';
  wrap.innerHTML = html;

  // Attach click listeners after rendering
  wrap.querySelectorAll('.time-slot').forEach(function(el) {
    el.addEventListener('click', function() {
      var available = el.dataset.available === 'true';
      if (!available) return;

      // Deselect all other slots
      wrap.querySelectorAll('.time-slot').forEach(function(s) {
        s.classList.remove('selected');
      });
      el.classList.add('selected');

      if (typeof onSelect === 'function') {
        onSelect(el, el.dataset.start, el.dataset.end, el.dataset.label);
      }
    });
  });
}

/**
 * Initializes a FullCalendar month-view calendar.
 *
 * @param {string}   calendarElId  - ID of the DOM element to render the calendar into
 * @param {Function} onDateClick   - Callback called with (dateStr, dayEl) when a date is clicked
 * @returns {FullCalendar.Calendar} The initialized calendar instance
 */
function initBookingCalendar(calendarElId, onDateClick) {
  var el       = document.getElementById(calendarElId);
  var today    = new Date().toISOString().split('T')[0];
  var calendar = new FullCalendar.Calendar(el, {
    initialView:   'dayGridMonth',
    headerToolbar: { left: 'prev,next', center: 'title', right: '' },
    height:        'auto',
    selectable:    true,
    validRange:    { start: today },
    dateClick: function(info) {
      // Clear all day highlights, highlight selected
      el.querySelectorAll('.fc-daygrid-day').forEach(function(d) {
        d.style.background = '';
      });
      info.dayEl.style.background = 'var(--gold-pale)';

      if (typeof onDateClick === 'function') {
        onDateClick(info.dateStr, info.dayEl);
      }
    }
  });
  calendar.render();
  return calendar;
}

/**
 * Initializes a FullCalendar week/month/day-view calendar for the business portal.
 *
 *
 * @param {string} calendarElId  - ID of the DOM element to render into
 * @param {Array}  events        - Array of FullCalendar event objects with extendedProps.status
 * @param {Function} onEventClick - Callback called with the event object when an event is clicked
 * @returns {FullCalendar.Calendar}
 */
function initBusinessCalendar(calendarElId, events, onEventClick) {
  var el       = document.getElementById(calendarElId);
  var calendar = new FullCalendar.Calendar(el, {
    initialView:   'timeGridWeek',
    headerToolbar: {
      left:   'prev,next today',
      center: 'title',
      right:  'dayGridMonth,timeGridWeek,timeGridDay'
    },
    height:  600,
    events:  events,
    eventClassNames: function(arg) {
      return ['status-' + arg.event.extendedProps.status];
    },
    eventClick: function(info) {
      if (typeof onEventClick === 'function') {
        onEventClick(info.event);
      }
    }
  });
  calendar.render();
  return calendar;
}
