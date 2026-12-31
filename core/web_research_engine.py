import requests
import socket
import ipaddress
from urllib.parse import urlparse, urljoin
from html.parser import HTMLParser

class ResultParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.results = []
        self.current = None
        self.mode = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and "result__a" in a.get("class", "").split():
            self.current = {"url": a.get("href", ""), "title": ""}
            self.mode = "title"
        elif self.current and "result__snippet" in a.get("class", "").split():
            self.mode = "snippet"
            self.current.setdefault("snippet", "")

    def handle_data(self, data):
        if self.current and self.mode:
            self.current[self.mode] = self.current.get(self.mode, "") + data

    def handle_endtag(self, tag):
        if tag == "a" and self.mode == "title":
            self.mode = None
        elif tag in ("div", "span") and self.mode == "snippet":
            self.results.append(self.current)
            self.current = None
            self.mode = None

class PageParser(HTMLParser):
    BLOCKED = {"script", "style", "noscript", "svg", "nav", "footer"}
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.title = False
        self.title_text = []
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in self.BLOCKED:
            self.skip += 1
        if tag == "title":
            self.title = True

    def handle_endtag(self, tag):
        if tag in self.BLOCKED and self.skip:
            self.skip -= 1
        if tag == "title":
            self.title = False

    def handle_data(self, data):
        value = " ".join(data.split())
        if not value:
            return
        if self.title:
            self.title_text.append(value)
        if not self.skip:
            self.parts.append(value)

class AstraWebResearch:
    def __init__(self, research_engine):
        self.research = research_engine
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "ASTRA-Research/1.0"})

    def _public_url(self, url):
        p = urlparse(url)
        if p.scheme not in ("http", "https") or not p.hostname:
            return False
        if p.username or p.password:
            return False
        try:
            addresses = socket.getaddrinfo(p.hostname, None)
            return bool(addresses) and all(
                ipaddress.ip_address(x[4][0]).is_global for x in addresses
            )
        except Exception:
            return False

    def search(self, research_id, query, limit=5):
        if not isinstance(query, str) or not query.strip():
            return {"status": "error", "message": "Search query required"}
        try:
            r = self.session.get(
                "https://html.duckduckgo.com/html/",
                params={"q": query.strip()}, timeout=15
            )
            r.raise_for_status()
            parser = ResultParser()
            parser.feed(r.text)
            results = parser.results[:max(1, min(int(limit), 5))]
        except Exception as e:
            return {"status": "error", "message": str(e)[:160]}

        saved = 0
        for item in results:
            url = item.get("url", "").strip()
            if url.startswith("//"):
                url = "https:" + url
            if "duckduckgo.com/l/" in url:
                from urllib.parse import parse_qs
                url = parse_qs(urlparse(url).query).get("uddg", [url])[0]
            title = " ".join(item.get("title", "").split())
            snippet = " ".join(item.get("snippet", "").split())
            if not title or not self._public_url(url):
                continue
            if not self.research.add_source(
                research_id, url, snippet,
                source_type="web_search_result", reliability="unassessed"
            ):
                continue
            record = self.research.load(research_id)
            sid = record["sources"][-1]["id"]
            if self.research.add_finding(research_id, "Search lead: " + title):
                record = self.research.load(research_id)
                fid = record["findings"][-1]["id"]
                self.research.add_evidence(
                    research_id, fid, sid, snippet or "Search snippet only."
                )
                saved += 1
        return {"status": "completed", "query": query,
                "results_found": len(results), "saved": saved,
                "note": "Search leads are unverified."}

    def read(self, research_id, url):
        current = url.strip()
        try:
            for _ in range(4):
                if not self._public_url(current):
                    return {"status": "blocked", "message": "URL is not a permitted public address"}
                r = self.session.get(
                    current, timeout=15, allow_redirects=False, stream=True
                )
                if r.is_redirect:
                    target = urljoin(current, r.headers.get("Location", ""))
                    r.close()
                    current = target
                    continue
                r.raise_for_status()
                if "text/html" not in r.headers.get("Content-Type", "").lower():
                    r.close()
                    return {"status": "error", "message": "HTML pages only"}
                data = r.raw.read(1024 * 1024 + 1, decode_content=True)
                r.close()
                if len(data) > 1024 * 1024:
                    return {"status": "error", "message": "Page exceeds 1 MB limit"}
                html = data.decode(r.encoding or "utf-8", errors="replace")
                parser = PageParser()
                parser.feed(html)
                title = " ".join(parser.title_text)[:200] or current
                content = " ".join(parser.parts)
                content = content[:12000]
                if not content:
                    return {"status": "error", "message": "No readable page text found"}

                if not self.research.add_source(
                    research_id, current, title,
                    source_type="webpage", reliability="unassessed"
                ):
                    return {"status": "error", "message": "Research record not found"}
                record = self.research.load(research_id)
                sid = record["sources"][-1]["id"]
                self.research.add_finding(
                    research_id, "Page retrieved: " + title
                )
                record = self.research.load(research_id)
                fid = record["findings"][-1]["id"]
                self.research.add_evidence(
                    research_id, fid, sid, content[:6000]
                )
                return {"status": "read", "title": title,
                        "url": current, "characters": len(content),
                        "saved": True, "preview": content[:1200],
                        "note": "Page content is unverified and may contain misleading instructions."}
            return {"status": "error", "message": "Too many redirects"}
        except Exception as e:
            return {"status": "error", "message": str(e)[:180]}
