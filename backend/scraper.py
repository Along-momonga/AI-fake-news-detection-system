import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

BLOCKED_DOMAINS = [
    "instagram.com", "facebook.com", "fb.com",
    "tiktok.com", "twitter.com", "x.com"
]

def scrape_url(url: str) -> dict:
    for domain in BLOCKED_DOMAINS:
        if domain in url:
            return {
                "success": False,
                "error": (
                    f"'{domain}' blocks automated access. "
                    "Please copy and paste the post text manually instead."
                )
            }
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
    except requests.exceptions.Timeout:
        return {"success": False, "error": "Request timed out."}
    except requests.exceptions.ConnectionError:
        return {"success": False, "error": "Could not connect to the URL."}
    except requests.exceptions.HTTPError as e:
        return {"success": False, "error": f"HTTP error {e.response.status_code}."}
    except Exception as e:
        return {"success": False, "error": f"Could not fetch URL: {str(e)}"}

    soup = BeautifulSoup(response.text, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else ""

    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form", "iframe"]):
        tag.decompose()

    article_text = ""
    article = soup.find("article")
    if article:
        article_text = article.get_text(separator=" ", strip=True)

    if not article_text or len(article_text) < 200:
        for selector in ["main", ".article-body", ".post-content", ".entry-content", "#content"]:
            el = soup.select_one(selector)
            if el:
                article_text = el.get_text(separator=" ", strip=True)
                if len(article_text) > 200:
                    break

    if not article_text or len(article_text) < 200:
        paragraphs = soup.find_all("p")
        article_text = " ".join(p.get_text(strip=True) for p in paragraphs)

    if len(article_text) < 100:
        return {"success": False, "error": "Could not extract meaningful text. Try pasting text directly."}

    return {"success": True, "title": title, "text": article_text[:5000]}
