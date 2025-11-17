from flask import Flask, render_template, request
import requests
import pygal
from datetime import datetime

API_KEY = "CQTGP3IZCHMSUM53"
app = Flask(__name__)

# Define series parameters
def series_params(series_pick):
    if series_pick == "intraday":
        return ("TIME_SERIES_INTRADAY", "Time Series (60min)", {"interval": "60min", "outputsize": "full"}, "Intraday (60min)")
    if series_pick == "daily":
        return ("TIME_SERIES_DAILY", "Time Series (Daily)", {"outputsize": "full"}, "Daily")
    if series_pick == "weekly":
        return ("TIME_SERIES_WEEKLY", "Weekly Time Series", {}, "Weekly")
    return ("TIME_SERIES_MONTHLY", "Monthly Time Series", {}, "Monthly")

# Fetch stock data and return pygal chart URI
def fetch_chart(symbol, chart_type, series_type, start_date, end_date):
    func, key, extra, label = series_params(series_type)

    url = "https://www.alphavantage.co/query"
    params = {"function": func, "symbol": symbol, "apikey": API_KEY}
    params.update(extra)

    data = requests.get(url, params=params).json()
    if key not in data:
        return None  # API error
    time_series = data[key]

    dates, open_prices, high_prices, low_prices, close_prices = [], [], [], [], []

    for date_text, values in time_series.items():
        try:
            date_value = datetime.strptime(date_text, "%Y-%m-%d %H:%M:%S").date()
        except ValueError:
            date_value = datetime.strptime(date_text, "%Y-%m-%d").date()

        if start_date <= date_value <= end_date:
            dates.append(date_text)
            open_prices.append(float(values["1. open"]))
            high_prices.append(float(values["2. high"]))
            low_prices.append(float(values["3. low"]))
            close_prices.append(float(values["4. close"]))

    if not dates:
        return None  # no data in range

    dates.reverse()
    open_prices.reverse()
    high_prices.reverse()
    low_prices.reverse()
    close_prices.reverse()

    chart = pygal.Bar() if chart_type == "bar" else pygal.Line()
    chart.title = f"{symbol} Stock Prices ({label})"
    chart.x_labels = dates
    chart.add("Open", open_prices)
    chart.add("High", high_prices)
    chart.add("Low", low_prices)
    chart.add("Close", close_prices)

    return chart.render_data_uri()

# Flask route
@app.route("/", methods=["GET", "POST"])
def index():
    chart_uri = None
    if request.method == "POST":
        symbol = request.form["symbol"].strip().upper()
        chart_type = request.form["chart_type"]
        series_type = request.form["series_type"]
        try:
            start_date = datetime.strptime(request.form["start"], "%Y-%m-%d").date()
            end_date = datetime.strptime(request.form["end"], "%Y-%m-%d").date()
        except ValueError:
            start_date = end_date = datetime.today().date()
        chart_uri = fetch_chart(symbol, chart_type, series_type, start_date, end_date)

    # For demo purposes, you can hardcode some popular symbols
    symbols = ["AAPL", "GOOG", "MSFT", "TSLA", "AMZN"]
    return render_template("index.html", symbols=symbols, chart_uri=chart_uri)

if __name__ == "__main__":
    # Use host 0.0.0.0 for Docker; change port if needed
    app.run(host="0.0.0.0", port=5000, debug=True)
