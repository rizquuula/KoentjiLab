let subscriptionChart = null;
let rateLimitChart = null;
let trendChart = null;

function initCharts(stats) {
    // Destroy existing charts if they exist
    if (subscriptionChart) subscriptionChart.destroy();
    if (rateLimitChart) rateLimitChart.destroy();
    if (trendChart) trendChart.destroy();

    // Keys by Subscription (Pie Chart)
    const subscriptionCtx = document.getElementById('subscriptionChart');
    if (subscriptionCtx) {
        const subscriptionData = stats.keys_by_subscription || {};
        const labels = Object.keys(subscriptionData);
        const data = Object.values(subscriptionData);
        const colors = generateColors(labels.length);

        subscriptionChart = new Chart(subscriptionCtx, {
            type: 'pie',
            data: {
                labels: labels,
                datasets: [{
                    data: data,
                    backgroundColor: colors,
                    borderWidth: 2,
                    borderColor: '#ffffff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: {
                    legend: {
                        position: 'bottom',
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const label = context.label || '';
                                const value = context.parsed || 0;
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = ((value / total) * 100).toFixed(1);
                                return `${label}: ${value} (${percentage}%)`;
                            }
                        }
                    }
                }
            }
        });
    }

    // Rate Limit Usage (Bar Chart)
    const rateLimitCtx = document.getElementById('rateLimitChart');
    if (rateLimitCtx) {
        const rateLimitData = stats.rate_limit_usage || {};
        const labels = Object.keys(rateLimitData);
        const data = Object.values(rateLimitData);

        rateLimitChart = new Chart(rateLimitCtx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Number of Keys',
                    data: data,
                    backgroundColor: [
                        'rgba(34, 197, 94, 0.8)',   // green for 0-25%
                        'rgba(59, 130, 246, 0.8)',  // blue for 25-50%
                        'rgba(251, 146, 60, 0.8)',  // orange for 50-75%
                        'rgba(239, 68, 68, 0.8)'    // red for 75-100%
                    ],
                    borderColor: [
                        'rgb(34, 197, 94)',
                        'rgb(59, 130, 246)',
                        'rgb(251, 146, 60)',
                        'rgb(239, 68, 68)'
                    ],
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            precision: 0
                        }
                    }
                },
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            title: function(context) {
                                return 'Usage: ' + context[0].label;
                            },
                            label: function(context) {
                                return 'Keys: ' + context.parsed.y;
                            }
                        }
                    }
                }
            }
        });
    }

    // Daily Creation Trend (Line Chart)
    const trendCtx = document.getElementById('trendChart');
    if (trendCtx) {
        const trendData = stats.daily_creation_trend || [];
        const labels = trendData.map(item => item.date);
        const data = trendData.map(item => item.count);

        trendChart = new Chart(trendCtx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Keys Created',
                    data: data,
                    borderColor: 'rgb(59, 130, 246)',
                    backgroundColor: 'rgba(59, 130, 246, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4,
                    pointRadius: 4,
                    pointHoverRadius: 6,
                    pointBackgroundColor: 'rgb(59, 130, 246)',
                    pointBorderColor: '#ffffff',
                    pointBorderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            precision: 0
                        }
                    },
                    x: {
                        ticks: {
                            maxRotation: 45,
                            minRotation: 45
                        }
                    }
                },
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false,
                        callbacks: {
                            title: function(context) {
                                return 'Date: ' + context[0].label;
                            },
                            label: function(context) {
                                return 'Created: ' + context.parsed.y + ' keys';
                            }
                        }
                    }
                },
                interaction: {
                    mode: 'nearest',
                    axis: 'x',
                    intersect: false
                }
            }
        });
    }
}

function generateColors(count) {
    const colors = [
        'rgba(59, 130, 246, 0.8)',   // blue
        'rgba(139, 92, 246, 0.8)',   // purple
        'rgba(236, 72, 153, 0.8)',   // pink
        'rgba(34, 197, 94, 0.8)',    // green
        'rgba(251, 146, 60, 0.8)',   // orange
        'rgba(239, 68, 68, 0.8)',    // red
        'rgba(14, 165, 233, 0.8)',   // sky
        'rgba(168, 85, 247, 0.8)',   // violet
        'rgba(234, 179, 8, 0.8)',    // yellow
        'rgba(6, 182, 212, 0.8)',    // cyan
    ];

    const result = [];
    for (let i = 0; i < count; i++) {
        result.push(colors[i % colors.length]);
    }
    return result;
}

// Listen for stats updates
document.addEventListener('statsUpdated', function(evt) {
    if (evt.detail) {
        initCharts(evt.detail);
    }
});
