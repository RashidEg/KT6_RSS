from email.utils import parsedate_to_datetime
from html import escape
import xml.etree.ElementTree as ET

import requests
from bs4 import BeautifulSoup


RSS_URL = "https://www.vedomosti.ru/rss/articles.xml"


def local_name(tag):
    """Убирает пространство имён из имени XML-тега, если оно есть."""
    return tag.rsplit("}", 1)[-1]


def child_text(element, name):
    """Возвращает текст дочернего элемента с заданным именем."""
    for child in element:
        if local_name(child.tag) == name:
            return child.text or ""
    return ""


response = requests.get(RSS_URL, timeout=20)
response.raise_for_status()

root = ET.fromstring(response.content)

channel = next(
    (element for element in root if local_name(element.tag) == "channel"),
    None,
)
if channel is None:
    raise ValueError("В RSS-ленте не найден элемент <channel>")

news = []

for item in channel:
    if local_name(item.tag) != "item":
        continue

    title = child_text(item, "title").strip()
    link = child_text(item, "link").strip()
    date = child_text(item, "pubDate").strip() or child_text(item, "date").strip()
    description = child_text(item, "description").strip()

    # В описании RSS иногда встречается HTML-разметка.
    description = BeautifulSoup(description, "html.parser").get_text(" ", strip=True)

    try:
        timestamp = parsedate_to_datetime(date).timestamp()
    except (TypeError, ValueError, OverflowError):
        timestamp = float("-inf")

    news.append({
        "title": title,
        "link": link,
        "date": date,
        "description": description,
        "timestamp": timestamp,
    })

# Сначала самые новые новости. При отсутствии или ошибке в дате
# сохраняется исходный порядок элементов ленты.
news.sort(key=lambda article: article["timestamp"], reverse=True)
news = news[:5]

if not news:
    raise ValueError("В RSS-ленте не найдено новостей")

html_lines = [
    "<!DOCTYPE html>",
    '<html lang="ru">',
    "<head>",
    '  <meta charset="UTF-8">',
    "  <title>Последние новости</title>",
    "</head>",
    "<body>",
    "  <h1>Последние новости</h1>",
    "  <dl>",
]

for article in news:
    title = escape(article["title"])
    link = escape(article["link"], quote=True)
    date = escape(article["date"])
    description = escape(article["description"])

    html_lines.extend([
        "    <dt>",
        f"      <a href='{link}'>{title}</a>",
        f"      ({date})",
        "    </dt>",
        f"    <dd>{description}</dd>",
    ])

html_lines.extend([
    "  </dl>",
    "</body>",
    "</html>",
])

with open("news.html", "w", encoding="utf-8") as file:
    file.write("\n".join(html_lines))

print("Файл news.html создан")