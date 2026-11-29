function renderCategoryChart(labels, data) {
    const canvas = document.getElementById('catChart');
    if (!canvas || !labels || !labels.length) return;
    new Chart(canvas.getContext('2d'), {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: ['#1d4ed8','#0284c7','#10b981','#f59e0b','#ef4444','#8b5cf6','#ec4899','#14b8a6']
            }]
        },
        options: { responsive: true, maintainAspectRatio: false }
    });
}