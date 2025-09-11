import pandas as pd
import datetime
import requests
import io
import json
from nsepython import nsefetch, index_history
from flask import Flask, jsonify, render_template_string

# Create a Flask web application
app = Flask(__name__)

# --- Data Fetching Functions (Modified to return data instead of printing) ---

def get_nifty_last_closing_price():
    """
    Fetches the last closing price for the Nifty 50 index.
    Returns the price as a float, or None on failure.
    """
    try:
        symbol = "NIFTY 50"
        index_quote = nsefetch('https://www.nseindia.com/api/allIndices')
        
        if index_quote and 'data' in index_quote:
            for item in index_quote['data']:
                if item['index'] == symbol:
                    return float(item['last'])
        return None
            
    except Exception as e:
        print(f"An error occurred while fetching last closing price: {e}")
        return None

def get_nifty_price_history():
    """
    Fetches the price history data for the Nifty 50 index for the last 45 days.
    Returns a pandas DataFrame, or an empty DataFrame on failure.
    """
    try:
        symbol = "NIFTY 50"
        end_date = datetime.date.today()
        start_date = end_date - datetime.timedelta(days=45)
        
        start_date_str = start_date.strftime('%d-%b-%Y')
        end_date_str = end_date.strftime('%d-%b-%Y')

        df = index_history(symbol, start_date_str, end_date_str)
        return df if not df.empty else pd.DataFrame()

    except Exception as e:
        print(f"An error occurred while fetching historical data: {e}")
        return pd.DataFrame()

# --- Flask Routes ---

@app.route('/')
def home():
    """
    Serves the HTML dashboard page.
    """
    # The HTML content is hardcoded here to keep it in a single Python file for simplicity.
    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Nifty 50 Dashboard</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;700&display=swap');
        body {
            font-family: 'Inter', sans-serif;
            background-color: #f3f4f6;
        }
    </style>
</head>
<body class="bg-gray-100 flex items-center justify-center min-h-screen p-4">

    <div class="bg-white rounded-xl shadow-lg p-8 w-full max-w-4xl space-y-8">
        <header class="flex flex-col items-center justify-center text-center">
            <h1 class="text-4xl font-bold text-gray-800 tracking-tight">Nifty 50 Performance Dashboard</h1>
            <p class="text-gray-500 mt-2 text-lg">Real-time and historical data at your fingertips.</p>
        </header>

        <!-- Current Price Display -->
        <div class="bg-gray-50 p-6 rounded-lg border border-gray-200 shadow-sm">
            <div class="flex justify-between items-center">
                <div>
                    <h2 class="text-2xl font-semibold text-gray-700">Last Closing Price</h2>
                    <p id="last-price" class="text-4xl font-bold text-green-600 mt-2 animate-pulse">Fetching data...</p>
                </div>
                <div class="bg-green-100 text-green-700 px-3 py-1 rounded-full text-sm font-medium">
                    <span class="inline-block w-2 h-2 mr-1 rounded-full bg-green-500 animate-ping"></span> Live
                </div>
            </div>
        </div>

        <!-- Historical Chart Section -->
        <div class="bg-gray-50 p-6 rounded-lg border border-gray-200 shadow-sm">
            <h2 class="text-2xl font-semibold text-gray-700 mb-4">Historical Price Chart (Last 45 Days)</h2>
            <div class="relative h-96">
                <canvas id="priceChart"></canvas>
            </div>
        </div>

        <footer class="text-center text-gray-400 text-sm mt-8">
            <p>&copy; 2025 Nifty 50 Dashboard. All rights reserved.</p>
        </footer>
    </div>

    <script>
        // Use a function to set the closing price
        function setLastPrice(price) {
            const lastPriceElement = document.getElementById('last-price');
            lastPriceElement.textContent = `₹${price}`;
            lastPriceElement.classList.remove('animate-pulse');
        }

        // Use a function to draw the chart with historical data
        function drawChart(dates, prices) {
            const ctx = document.getElementById('priceChart').getContext('2d');
            new Chart(ctx, {
                type: 'line',
                data: {
                    labels: dates,
                    datasets: [{
                        label: 'Closing Price',
                        data: prices,
                        borderColor: 'rgb(34, 197, 94)',
                        backgroundColor: 'rgba(34, 197, 94, 0.1)',
                        tension: 0.3,
                        pointRadius: 3,
                        pointBackgroundColor: 'rgb(34, 197, 94)',
                        fill: true,
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: false
                        },
                        tooltip: {
                            mode: 'index',
                            intersect: false,
                        }
                    },
                    scales: {
                        x: {
                            grid: {
                                display: false
                            }
                        },
                        y: {
                            beginAtZero: false,
                            grid: {
                                color: 'rgba(200, 200, 200, 0.2)'
                            }
                        }
                    }
                }
            });
        }

        // Function to fetch data from the Python backend and render the dashboard
        async function fetchDataAndRender() {
            try {
                const response = await fetch('/api/data');
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                const data = await response.json();

                // Update the last price
                if (data.last_price) {
                    setLastPrice(data.last_price);
                }

                // Update the historical chart
                if (data.historical_data && data.historical_data.dates && data.historical_data.prices) {
                    drawChart(data.historical_data.dates, data.historical_data.prices);
                }

            } catch (error) {
                console.error("Could not fetch data:", error);
                document.getElementById('last-price').textContent = 'Error fetching data';
            }
        }

        // Call the function when the page loads
        window.onload = fetchDataAndRender;
    </script>
</body>
</html>
    """
    return render_template_string(html_content)

@app.route('/api/data')
def get_data():
    """
    Provides Nifty 50 data as a JSON object.
    """
    last_price = get_nifty_last_closing_price()
    history_df = get_nifty_price_history()
    
    # Check if the DataFrame is not empty before attempting to access columns
    if not history_df.empty:
        # The date is the index, so reset it and rename the column
        history_df = history_df.reset_index().rename(columns={'index': 'Date'})
    
    historical_data = {
        'dates': history_df['Date'].tolist() if not history_df.empty else [],
        'prices': history_df['CLOSE'].tolist() if not history_df.empty else []
    }
    
    response_data = {
        'last_price': last_price,
        'historical_data': historical_data
    }
    
    return jsonify(response_data)

if __name__ == '__main__':
    # To run the server, use: python your_script_name.py
    # The server will be accessible at http://127.0.0.1:5000/
    print("Starting Flask server...")
    app.run(debug=True)