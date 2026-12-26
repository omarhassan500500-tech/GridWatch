// General chart settings
Chart.defaults.font.family = "Segoe UI";
Chart.defaults.color = "#64748b";

// Energy Consumption Chart
const energyChart = new Chart(
    document.getElementById("energyChart"),
    {
        type: "bar",

        data: {
            labels: meterLabels,

            datasets: [{
                label: "Energy Consumption (kWh)",
                data: energyValues,

                backgroundColor: [
                    "#0d9488",
                    "#14b8a6",
                    "#3b82f6",
                    "#8b5cf6",
                    "#f59e0b"
                ],

                borderRadius: 8,
                borderSkipped: false,
                maxBarThickness: 60
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            animation: {
                duration: 1000
            },

            plugins: {
                legend: {
                    display: false
                },

                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return context.raw + " kWh";
                        }
                    }
                }
            },

            scales: {
                y: {
                    beginAtZero: true,

                    title: {
                        display: true,
                        text: "Energy (kWh)"
                    },

                    grid: {
                        color: "#f1f5f9"
                    }
                },

                x: {
                    grid: {
                        display: false
                    }
                }
            }
        }
    }
);

// Payment Status Chart
const paymentChart = new Chart(
    document.getElementById("paymentChart"),
    {
        type: "doughnut",

        data: {
            labels: ["Paid", "Unpaid"],

            datasets: [{
                data: [paidBills, unpaidBills],

                backgroundColor: [
                    "#10b981",
                    "#f59e0b"
                ],

                borderWidth: 3,
                borderColor: "#ffffff",
                hoverOffset: 8
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            cutout: "72%",

            animation: {
                duration: 1000
            },

            plugins: {
                legend: {
                    position: "bottom",

                    labels: {
                        padding: 20,
                        usePointStyle: true,

                        font: {
                            size: 14
                        }
                    }
                },

                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return context.label + ": "
                                + context.raw + " bills";
                        }
                    }
                }
            }
        }
    }
);
