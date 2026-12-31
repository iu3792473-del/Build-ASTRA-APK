import requests
from html.parser import HTMLParser
from urllib.parse import urlparse, parse_qs, unquote

class ResultParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.results = []
        self.current = None
        self.mode = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = a.get("class", "").split()
        if tag == "a" and "result__a" in classes:
            self.current = {"url": a.get("href", ""), "title": ""}
            self.mode = "title"
        elif self.current and "result__snippet" in classes:
            self.mode = "snippet"

    def handle_data(self, data):
        if self.current and self.mode:
            self.current[self.mode] = self.current.get(self.mode, "") + data

    def handle_endtag(self, tag):
        if tag == "a" and self.mode == "title" and self.current:
            self.mode = None
        if tag in ("div", "span") and self.mode == "snippet":
            self.mode = None
            self.results.append(self.current)
            self.current = None

class AstraWebResearch:
    def __init__(self, research_engine):
        self.research = research_engine
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "ASTRA-Research/1.0 (public read-only search)"
        })

    def search(self, research_id, query, limit=5):
        if not isinstance(query, str) or not query.strip():
            return {"status": "error", "message": "Search query required"}

        try:
            response = self.session.get(
                "https://html.duckduckgo.com/html/",
                params={"q": query.strip()},
                timeout=15
            )
            response.raise_for_status()
            parser = ResultParser()
            parser.feed(response.text)
            results = parser.results[:max(1, min(int(limit), 5))]
        except Exception as exc:
            return {"status": "error", "message": str(exc)[:180]}

        saved = 0
        for item in results:
            url = item.get("url", "").strip()
            title = " ".join(item.get("title", "").split())
            snippet = " ".join(item.get("snippet", "").split())

            if url.startswith("//"):
                url = "https:" + url
            if "duckduckgo.com/l/" in url:
                target = parse_qs(urlparse(url).query).get("uddg", [])
                if target:
                    url = unquote(target[0])

            parsed = urlparse(url)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                continue
            if not title:
                continue

            if not self.research.add_source(
                research_id, url, snippet,
                source_type="web_search_result",
                reliability="unassessed"
            ):
                continue

            record = self.research.load(research_id)
            source_id = record["sources"][-1]["id"]

            if self.research.add_finding(
                research_id, "Search lead: " + title
            ):
                record = self.research.load(research_id)
                finding_id = record["findings"][-1]["id"]
                self.research.add_evidence(
                    research_id, finding_id, source_id,
                    snippet or "Search result found; page not independently reviewed."
                )
                saved += 1

        return {
            "status": "completed",
            "query": query,
            "results_found": len(results),
            "saved": saved,
            "note": "Search leads are unverified, not confirmed facts."
        }
