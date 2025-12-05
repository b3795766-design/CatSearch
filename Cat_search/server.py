from flask import Flask, request, render_template, Response, send_from_directory
import requests
from bs4 import BeautifulSoup
import os

app = Flask(__name__)

# ---------------------------
#  ОПРЕДЕЛЕНИЕ ТИПА УСТРОЙСТВА
# ---------------------------
def is_wap_device(user_agent: str) -> bool:
    if not user_agent:
        return False
    ua = user_agent.lower()

    wap_signatures = [
        "nokia", "sony", "ericsson", "samsung", "lg",
        "wap", "midp", "cldc", "mobile", "mmp",
        "opera mini", "opera mobi", "series40", "symbian"
    ]

    return any(sig in ua for sig in wap_signatures)


# ---------------------------
#  ГЛАВНАЯ СТРАНИЦА
# ---------------------------
@app.route("/")
def home():
    ua = request.headers.get("User-Agent", "")

    if is_wap_device(ua):
        # Возвращаем WML-версию
        return send_from_directory(
            "static",
            "index.wml",
            mimetype="text/vnd.wap.wml"
        )

    # Возвращаем обычную HTML-версию
    return render_template("index.html")


# ---------------------------
#  СТРАНИЦА ПОИСКА
# ---------------------------
@app.route("/search")
def search():
    query = request.args.get("q", "")
    ua = request.headers.get("User-Agent", "")

    # Если устройство — WAP-телефон → отдаём WML-результаты
    if is_wap_device(ua):
        return wap_search(query)

    # Иначе → обычный HTML-поиск
    return html_search(query)


# ---------------------------
#  HTML ПОИСК (для ПК и смартфонов)
# ---------------------------
def html_search(query):
    url = "https://duckduckgo.com/html/"
    params = {"q": query}

    headers = {"User-Agent": "Mozilla/5.0"}

    r = requests.get(url, params=params, headers=headers)
    soup = BeautifulSoup(r.text, "html.parser")

    results = []
    for item in soup.select(".result"):
        title_tag = item.select_one(".result__title a")
        snippet_tag = item.select_one(".result__snippet")

        if title_tag:
            results.append({
                "title": title_tag.get_text(strip=True),
                "url": title_tag.get("href"),
                "description": snippet_tag.get_text(strip=True) if snippet_tag else ""
            })

    return render_template("results.html", query=query, results=results)


# ---------------------------
#  WML ПОИСК (для старых телефонов)
# ---------------------------
def wap_search(query):
    url = "https://duckduckgo.com/html/"
    params = {"q": query}
    headers = {"User-Agent": "Mozilla/5.0"}

    r = requests.get(url, params=params, headers=headers)
    soup = BeautifulSoup(r.text, "html.parser")

    items = []
    for item in soup.select(".result"):
        title_tag = item.select_one(".result__title a")
        snippet_tag = item.select_one(".result__snippet")

        if title_tag:
            items.append({
                "title": title_tag.get_text(strip=True),
                "url": title_tag.get("href"),
                "description": snippet_tag.get_text(strip=True) if snippet_tag else ""
            })

    # Генерируем простой WML
    wml_output = (
        '<?xml version="1.0"?>\n'
        '<!DOCTYPE wml PUBLIC "-//WAPFORUM//DTD WML 1.1//EN"\n'
        ' "http://www.wapforum.org/DTD/wml_1.1.xml">\n'
        '<wml>\n'
        '  <card id="results" title="CatSearch">\n'
        '    <p>Results for: ' + query + '</p>\n'
    )

    for item in items[:10]:
        wml_output += f'<p><a href="{item["url"]}">{item["title"]}</a><br/>{item["description"]}</p>\n'

    wml_output += "  </card>\n</wml>"

    return Response(wml_output, mimetype="text/vnd.wap.wml")


# ---------------------------
#  СТАРТ ПРИ ЗАПУСКЕ
# ---------------------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
