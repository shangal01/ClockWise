

/*Design tokens*/
var CW_COLORS = {
  gold:    '#b8973a',
  goldFade:'#b8973a99',
  ink:     '#1a1814',
  muted:   '#7a756d',
  cream:   '#e8e0d4',
  danger:  '#c0392b',
  dangerFade: '#c0392b88',
  success: '#2d7a4f',
  warning: '#a0621a'
};


/*Global Chart.js defaults*/
function initChartDefaults() {
  if (typeof Chart === 'undefined') return;
  Chart.defaults.font.family = "'DM Sans', sans-serif";
  Chart.defaults.font.size   = 13;
  Chart.defaults.color       = CW_COLORS.muted;
}


/* Revenue Bar Chart
   Renders a bar chart showing revenue per time period.

   @param {string} canvasId    - ID of the <canvas> element
   @param {Array}  labels      - X-axis labels, e.g. ["Jan", "Feb", ...]
   @param {Array}  values      - Y-axis values (revenue amounts)
   @returns {Chart}
*/
function renderRevenueChart(canvasId, labels, values) {
  var ctx = document.getElementById(canvasId);
  if (!ctx) return null;

  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label:           'Revenue ($)',
        data:            values,
        backgroundColor: CW_COLORS.goldFade,
        borderColor:     CW_COLORS.gold,
        borderWidth:     1.5,
        borderRadius:    4
      }]
    },
    options: {
      responsive:          true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: function(ctx) {
              return ' $' + ctx.parsed.y.toFixed(2);
            }
          }
        }
      },
      scales: {
        y: {
          grid:  { color: CW_COLORS.cream },
          ticks: { callback: function(v) { return '$' + v; } },
          beginAtZero: true
        },
        x: { grid: { display: false } }
      }
    }
  });
}


/* Booking Status Chart 
   Renders a chart showing appointment
   counts broken down by status.

   @param {string} canvasId - ID of the <canvas> element
   @param {Array}  labels   - Status labels, e.g. ["confirmed","cancelled",...]
   @param {Array}  values   - Counts for each status
   @returns {Chart}
*/
function renderStatusChart(canvasId, labels, values) {
  var ctx = document.getElementById(canvasId);
  if (!ctx) return null;

  return new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: labels,
      datasets: [{
        data:            values,
        backgroundColor: [
          CW_COLORS.success,
          CW_COLORS.gold,
          CW_COLORS.warning,
          CW_COLORS.danger
        ],
        borderWidth:  0,
        hoverOffset:  6
      }]
    },
    options: {
      responsive:          true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: {
            padding:       20,
            usePointStyle: true,
            font:          { size: 13 }
          }
        },
        tooltip: {
          callbacks: {
            label: function(ctx) {
              var total = ctx.dataset.data.reduce(function(a, b) { return a + b; }, 0);
              var pct   = total > 0 ? ((ctx.parsed / total) * 100).toFixed(1) : 0;
              return ' ' + ctx.label + ': ' + ctx.parsed + ' (' + pct + '%)';
            }
          }
        }
      },
      cutout: '68%'
    }
  });
}


/* Cancellation Rate Bar Chart
   Renders a horizontal-style bar chart showing
   cancellation rate per service as a percentage.

   @param {string} canvasId - ID of the <canvas> element
   @param {Array}  labels   - Service names
   @param {Array}  values   - Cancellation rates (0–100)
   @returns {Chart}
*/
function renderCancellationChart(canvasId, labels, values) {
  var ctx = document.getElementById(canvasId);
  if (!ctx) return null;

  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label:           'Cancellation Rate (%)',
        data:            values,
        backgroundColor: CW_COLORS.dangerFade,
        borderColor:     CW_COLORS.danger,
        borderWidth:     1.5,
        borderRadius:    4
      }]
    },
    options: {
      responsive:          true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: function(ctx) {
              return ' ' + ctx.parsed.y.toFixed(1) + '%';
            }
          }
        }
      },
      scales: {
        y: {
          grid:        { color: CW_COLORS.cream },
          min:         0,
          max:         100,
          ticks:       { callback: function(v) { return v + '%'; } }
        },
        x: { grid: { display: false } }
      }
    }
  });
}


/* Auto-init
   Called from analytics.html after the JSON data
   variables have been injected by Flask/Jinja2.

   Usage in analytics.html:
     <script>
       initChartDefaults();
       const revenueData = {{ revenue_over_time_json | safe }};
       const statusData  = {{ status_breakdown_json  | safe }};
       const cancelData  = {{ cancellation_by_service_json | safe }};
       initAnalyticsCharts(revenueData, statusData, cancelData);
     </script>

   @param {Object} revenueData - { labels: [...], values: [...] }
   @param {Object} statusData  - { labels: [...], values: [...] }
   @param {Object} cancelData  - { labels: [...], values: [...] }
*/
function initAnalyticsCharts(revenueData, statusData, cancelData) {
  initChartDefaults();
  renderRevenueChart(     'revenue-chart', revenueData.labels, revenueData.values);
  renderStatusChart(      'status-chart',  statusData.labels,  statusData.values);
  renderCancellationChart('cancel-chart',  cancelData.labels,  cancelData.values);
}
