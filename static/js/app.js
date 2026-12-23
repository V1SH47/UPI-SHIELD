(() => {
  const toggle = document.querySelector('[data-menu-toggle]');
  const sidebar = document.getElementById('sidebar');
  if (toggle && sidebar) toggle.addEventListener('click', () => sidebar.classList.toggle('open'));

  const chartData = document.getElementById('upi-shield-charts');
  const data = chartData ? JSON.parse(chartData.textContent) : null;
  if (!data || typeof Chart === 'undefined') return;
  const palette = ['#42a9ff', '#8a72ff', '#31c99a', '#f1b84e', '#ff6888'];
  const trendCanvas = document.getElementById('trendChart');
  if (trendCanvas) {
    new Chart(trendCanvas, {
      type: 'line',
      data: {
        labels: data.trend.map(item => item.day),
        datasets: [
          { label: 'All transactions', data: data.trend.map(item => item.total), borderColor: '#4caaff', backgroundColor: '#4caaff1a', fill: true, tension: .35, pointRadius: 2 },
          { label: 'Suspicious', data: data.trend.map(item => item.suspicious), borderColor: '#ff718c', backgroundColor: '#ff718c12', fill: false, tension: .35, pointRadius: 2 }
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { labels: { color: '#9aa8c0', usePointStyle: true, boxWidth: 7, font: { size: 9 } } } },
        scales: { x: { ticks: { color: '#73819a', maxTicksLimit: 7, font: { size: 8 } }, grid: { color: '#ffffff08' } }, y: { beginAtZero: true, ticks: { color: '#73819a', precision: 0, font: { size: 8 } }, grid: { color: '#ffffff0c' } } }
      }
    });
  }
  const typeCanvas = document.getElementById('typeChart');
  if (typeCanvas) {
    new Chart(typeCanvas, {
      type: 'doughnut',
      data: { labels: data.distribution.map(item => item.type), datasets: [{ data: data.distribution.map(item => item.count), backgroundColor: palette, borderColor: '#111827', borderWidth: 3, hoverOffset: 5 }] },
      options: { responsive: true, maintainAspectRatio: false, cutout: '69%', plugins: { legend: { position: 'bottom', labels: { color: '#9aa8c0', usePointStyle: true, pointStyle: 'circle', boxWidth: 7, padding: 13, font: { size: 9 } } } } }
    });
  }
})();
