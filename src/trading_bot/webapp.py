"""
Lightweight web UI for the trading bot.

This is a thin presentation layer on top of the exact same OrderService /
OrderRequest / client used by the CLI — no business logic is duplicated
here. Run with:

    python -m trading_bot.webapp

Then open http://127.0.0.1:5000
"""

from flask import Flask, render_template_string, request

from trading_bot.client import BinanceFuturesTestnetClient
from trading_bot.config import load_settings
from trading_bot.exceptions import ConfigurationError, ExchangeAPIError, NetworkError
from trading_bot.logging_config import setup_logger
from trading_bot.models import OrderRequest, OrderSide, OrderType
from trading_bot.orders import OrderService

app = Flask(__name__)

PAGE_TEMPLATE = """
<!doctype html>
<html>
<head>
  <title>Trading Bot — Binance Futures Demo</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 480px; margin: 40px auto; background: #0e0e11; color: #eee; }
    h1 { font-size: 1.3rem; }
    label { display: block; margin-top: 14px; font-size: 0.9rem; color: #aaa; }
    input, select { width: 100%; padding: 8px; margin-top: 4px; background: #1b1b20; color: #eee; border: 1px solid #333; border-radius: 6px; box-sizing: border-box; }
    button { margin-top: 20px; width: 100%; padding: 10px; background: #f0b90b; color: #000; font-weight: bold; border: none; border-radius: 6px; cursor: pointer; }
    .result { margin-top: 24px; padding: 14px; border-radius: 8px; }
    .success { background: #113322; border: 1px solid #2a5; }
    .error { background: #331515; border: 1px solid #a33; }
    pre { white-space: pre-wrap; font-size: 0.85rem; }
  </style>
  <script>
    function togglePriceFields() {
      const type = document.getElementById('order_type').value;
      document.getElementById('price_field').style.display =
        (type === 'LIMIT' || type === 'STOP_LIMIT') ? 'block' : 'none';
      document.getElementById('stop_price_field').style.display =
        (type === 'STOP_LIMIT') ? 'block' : 'none';
    }
  </script>
</head>
<body onload="togglePriceFields()">
  <h1>🤖 Trading Bot — Binance Futures Demo</h1>

  <form method="post">
    <label>Symbol</label>
    <input name="symbol" value="{{ form.symbol or 'BTCUSDT' }}" placeholder="BTCUSDT">

    <label>Side</label>
    <select name="side">
      {% for s in sides %}
        <option value="{{ s }}" {% if form.side == s %}selected{% endif %}>{{ s }}</option>
      {% endfor %}
    </select>

    <label>Order Type</label>
    <select name="order_type" id="order_type" onchange="togglePriceFields()">
      {% for t in types %}
        <option value="{{ t }}" {% if form.order_type == t %}selected{% endif %}>{{ t }}</option>
      {% endfor %}
    </select>

    <label>Quantity</label>
    <input name="quantity" value="{{ form.quantity or '' }}" placeholder="0.01">

    <div id="price_field">
      <label>Price</label>
      <input name="price" value="{{ form.price or '' }}" placeholder="Required for LIMIT / STOP_LIMIT">
    </div>

    <div id="stop_price_field">
      <label>Stop Price (trigger)</label>
      <input name="stop_price" value="{{ form.stop_price or '' }}" placeholder="Required for STOP_LIMIT">
    </div>

    <button type="submit">Place Order</button>
  </form>

  {% if error %}
    <div class="result error">
      <strong>❌ {{ error }}</strong>
    </div>
  {% endif %}

  {% if result %}
    <div class="result success">
      <strong>✅ Order placed successfully</strong>
      <pre>Order ID     : {{ result.order_id }}
Status       : {{ result.status }}
Executed Qty : {{ result.executed_qty }}
Avg Price    : {{ result.avg_price }}</pre>
    </div>
  {% endif %}
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def index():
    form_values = {
        "symbol": "BTCUSDT",
        "side": "BUY",
        "order_type": "MARKET",
        "quantity": "",
        "price": "",
        "stop_price": "",
    }
    error = None
    result = None

    if request.method == "POST":
        form_values.update(request.form.to_dict())

        try:
            order_request = OrderRequest(
                symbol=form_values["symbol"],
                side=form_values["side"],
                order_type=form_values["order_type"],
                quantity=form_values["quantity"] or None,
                price=form_values["price"] or None,
                stop_price=form_values["stop_price"] or None,
            )
            settings = load_settings()
            client = BinanceFuturesTestnetClient(settings)
            service = OrderService(client)
            result = service.place_order(order_request)

        except (ConfigurationError, ExchangeAPIError, NetworkError) as e:
            error = str(e)
        except Exception as e:
            error = f"Invalid input: {e}"

    return render_template_string(
        PAGE_TEMPLATE,
        form=form_values,
        sides=[s.value for s in OrderSide],
        types=[t.value for t in OrderType],
        error=error,
        result=result,
    )


def main() -> None:
    settings = load_settings()
    setup_logger(settings)
    app.run(debug=False, port=5000)


if __name__ == "__main__":
    main()
