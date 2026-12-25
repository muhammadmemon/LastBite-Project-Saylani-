const el = document.getElementById("chart");
if (el && window.Chart) {
  const rows = JSON.parse(el.dataset.rows);
  new Chart(el, {type: "bar", data: {labels: rows.map(r => r[0]), datasets: [{label: "Donations", data: rows.map(r => r[1]), backgroundColor: "#1f4d36"}]},
    options: {scales: {y: {beginAtZero: true, ticks: {precision: 0}}}}});
}
