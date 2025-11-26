import os
import requests
import time


# Tomar las variables de entorno
TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

# Mensaje de prueba
message = "✅ Bot funcionando correctamente"

# Enviar mensaje
requests.get(f"https://api.telegram.org/bot{TOKEN}/sendMessage?chat_id={CHAT_ID}&text={message}")
# ---------------------------
# CONFIGURACIÓN (Variables de entorno)
# ---------------------------
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
EBAY_CLIENT_ID = os.environ.get("EBAY_CLIENT_ID")
EBAY_CLIENT_SECRET = os.environ.get("EBAY_CLIENT_SECRET")
EBAY_USER_TOKEN = os.environ.get("EBAY_USER_TOKEN")  # opcional, si tienes

USD_TO_LPS = float(os.environ.get("USD_TO_LPS", 26.5))
MIN_PROFIT_PERCENT = float(os.environ.get("MIN_PROFIT_PERCENT", 26.5))
CHECK_INTERVAL = int(os.environ.get("CHECK_INTERVAL", 300))  # cada 5 min

# ---------------------------
# PRODUCTOS Y FILTROS
# ---------------------------
PRODUCTS = [
    {"keywords": ["laptop", "laptop computer"], "min": 50, "max": 200, "weight": 6},
    {"keywords": ["gaming laptop"], "min": 100, "max": 400, "weight": 6},
    {"keywords": ["PC gamer"], "min": 100, "max": 1000, "weight": 15},
    {"keywords": ["playstation 5", "ps5"], "min": 100, "max": 400, "weight": 10},
    {"keywords": ["canon camera", "nikon camera"], "min": 0, "max": 100, "weight": 2}
]

# ---------------------------
# FUNCIONES
# ---------------------------
def send_telegram_message(message, image_url=None):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    if image_url:
        # envía imagen con caption
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
        data = {"chat_id": TELEGRAM_CHAT_ID, "photo": image_url, "caption": message, "parse_mode": "Markdown"}
    else:
        data = {"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "Markdown"}
    try:
        requests.post(url, data=data)
    except Exception as e:
        print(f"⚠️ Error enviando mensaje Telegram: {e}")

def get_ebay_items(query, min_price, max_price):
    """Busca artículos en eBay con Buy Now y Best Offer"""
    url = "https://api.ebay.com/buy/browse/v1/item_summary/search"
    headers = {"Authorization": f"Bearer {EBAY_USER_TOKEN or ''}"}
    params = {
        "q": query,
        "filter": f"price:[{min_price}..{max_price}]",
        "limit": "10",
        "sort": "startTime"
    }
    try:
        res = requests.get(url, headers=headers, params=params, timeout=15)
        res.raise_for_status()
        return res.json().get("itemSummaries", [])
    except Exception as e:
        print(f"⚠️ Error eBay: {e}")
        return []

def calculate_profit(item):
    """Calcula total invertido y % ganancia"""
    price = float(item.get("price", {}).get("value", 0))
    shipping = float(item.get("shippingOptions", [{}])[0].get("cost", {}).get("value", 0))
    tax = 0.07 * (price + shipping)
    weight = item.get("weight", 1)  # en lb
    shipping_to_hn = weight * 3  # $3 por libra
    total_invertido = price + shipping + tax + shipping_to_hn
    suggested_sale_lps = [
        round(total_invertido * 1.15 * USD_TO_LPS),  # conservador
        round(total_invertido * 1.3 * USD_TO_LPS),   # promedio
        round(total_invertido * 1.5 * USD_TO_LPS)    # optimista
    ]
    profit_percent = ((total_invertido * 1.3 - total_invertido) / total_invertido) * 100
    return total_invertido, profit_percent, suggested_sale_lps

def build_message(item, total, profit, suggested_prices):
    title = item.get("title", "Artículo")
    url = item.get("itemWebUrl", "")
    price = float(item.get("price", {}).get("value", 0))
    shipping = float(item.get("shippingOptions", [{}])[0].get("cost", {}).get("value", 0))
    weight = item.get("weight", 1)
    image = item.get("image", {}).get("imageUrl")

    message = (
        f"🔥 ¡POSIBLE GANGA DETECTADA!\n"
        f"🛍 {title}\n"
        f"💵 Precio: ${price} / L {round(price*USD_TO_LPS)}\n"
        f"🚚 Envío USA: ${shipping} / L {round(shipping*USD_TO_LPS)}\n"
        f"📦 Peso estimado: {weight} lb\n"
        f"💰 Ganancia estimada: {round(profit,2)}%\n"
        f"📦 Total invertido: ${round(total,2)} / L {round(total*USD_TO_LPS)}\n"
        f"📈 Precio sugerido (con estudio mercado HN):\n"
        f"  - Conservador: L {suggested_prices[0]}\n"
        f"  - Promedio: L {suggested_prices[1]}\n"
        f"  - Optimista: L {suggested_prices[2]}\n"
        f"🔗 Ver artículo: {url}"
    )
    return message, image

# ---------------------------
# LOOP PRINCIPAL
# ---------------------------
if __name__ == "__main__":
    send_telegram_message("✅ Bot iniciado, monitoreando gangas...")
    while True:
        for product in PRODUCTS:
            for keyword in product["keywords"]:
                items = get_ebay_items(keyword, product["min"], product["max"])
                print(f"🔍 Items encontrados para '{keyword}': {len(items)}")
                for item in items:
                    total, profit, suggested_prices = calculate_profit(item)
                    if profit >= MIN_PROFIT_PERCENT:
                        msg, img = build_message(item, total, profit, suggested_prices)
                        send_telegram_message(msg, img)
        time.sleep(CHECK_INTERVAL)
