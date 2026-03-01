#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
from bs4 import BeautifulSoup
import json
import time
import os
from urllib.parse import urljoin, urlparse
from collections import deque
import random

requests.packages.urllib3.disable_warnings()


class DeepScraper:
    def __init__(self):
        self.base_url = "http://uy.ts.cn"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
            "Referer": "http://uy.ts.cn/",
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)

        self.articles = []
        self.visited_urls = set()
        self.article_urls = set()
        self.output_dir = "output"

        self.stats = {"pages": 0, "articles": 0, "errors": 0}

    def fetch_page(self, url, retry=3):
        for i in range(retry):
            try:
                response = self.session.get(
                    url, timeout=15, verify=False, allow_redirects=True
                )
                if response.status_code == 200 and len(response.text) > 1000:
                    response.encoding = "utf-8"
                    return response.text
                time.sleep(1)
            except Exception as e:
                if i < retry - 1:
                    time.sleep(1)
        self.stats["errors"] += 1
        return None

    def is_article_url(self, url):
        return "/system/" in url and url.endswith(".shtml")

    def extract_links(self, html, base_url):
        soup = BeautifulSoup(html, "html.parser")
        links = []

        for a_tag in soup.find_all("a", href=True):
            href = a_tag.get("href", "")
            if not href or "javascript" in href or href.startswith("mailto"):
                continue

            full_url = urljoin(base_url, href)
            parsed = urlparse(full_url)

            if (
                parsed.netloc
                and "uy.ts.cn" not in parsed.netloc
                and "ts.cn" not in parsed.netloc
            ):
                continue

            if full_url not in self.visited_urls:
                if (
                    full_url.endswith(".shtml")
                    or full_url.endswith(".htm")
                    or full_url.endswith("/")
                ):
                    links.append(full_url)
                    self.visited_urls.add(full_url)

        return links

    def extract_article_content(self, html, url):
        soup = BeautifulSoup(html, "html.parser")

        title = ""
        title_tag = soup.find("h1")
        if title_tag:
            title = title_tag.get_text(strip=True)

        if not title:
            title_tag = soup.find("title")
            if title_tag:
                title = title_tag.get_text(strip=True).split("-")[0].strip()

        content = ""
        article_div = soup.find("div", class_="article-content")
        if article_div:
            for p in article_div.find_all("p"):
                text = p.get_text(strip=True)
                if text and len(text) > 20:
                    content += text + "\n\n"

        if not content:
            col_content = soup.find("div", id="col-content")
            if col_content:
                content = col_content.get_text(strip=True)

        publish_time = ""
        time_tag = soup.find("span", class_="time")
        if time_tag:
            publish_time = time_tag.get_text(strip=True)

        source = ""
        for tag in soup.find_all("span", class_="info-value"):
            text = tag.get_text(strip=True)
            if text and 2 < len(text) < 50:
                source = text
                break

        return {
            "title": title,
            "url": url,
            "content": content.strip(),
            "publish_time": publish_time,
            "source": source,
        }

    def process_article(self, url):
        if url in self.article_urls:
            return
        self.article_urls.add(url)

        html = self.fetch_page(url)
        if not html:
            return

        article = self.extract_article_content(html, url)

        if article["title"] and len(article["content"]) > 50:
            self.articles.append(article)
            self.stats["articles"] += 1

    def save_results(self, force=False):
        if not force and len(self.articles) % 50 != 0:
            return

        os.makedirs(self.output_dir, exist_ok=True)

        unique = []
        seen = set()
        for a in self.articles:
            if a["url"] not in seen:
                seen.add(a["url"])
                unique.append(a)

        with open(
            os.path.join(self.output_dir, "articles.json"), "w", encoding="utf-8"
        ) as f:
            json.dump(unique, f, ensure_ascii=False, indent=2)

        with open(
            os.path.join(self.output_dir, "articles.txt"), "w", encoding="utf-8"
        ) as f:
            for i, a in enumerate(unique, 1):
                f.write("=" * 60 + "\n")
                f.write(f"文章 {i}\n")
                f.write("=" * 60 + "\n")
                f.write(f"标题: {a['title']}\n")
                f.write(f"链接: {a['url']}\n")
                f.write(f"发布时间: {a['publish_time']}\n")
                f.write(f"来源: {a['source']}\n")
                f.write(f"\n内容:\n{a['content']}\n")
                f.write("\n" + "=" * 60 + "\n\n")

        print(f"\n[保存] 共 {len(unique)} 篇文章")

    def crawl(self, max_pages=3000, max_articles=10000):
        print("=" * 60)
        print("天山网(维语版)深度爬虫")
        print("=" * 60)

        queue = deque()
        for url in [
            "http://uy.ts.cn/",
            "http://uy.ts.cn/hewer/muhim/",
            "http://uy.ts.cn/hewer/xinjiang/",
        ]:
            queue.append(url)
            self.visited_urls.add(url)

        start_time = time.time()

        while queue and self.stats["pages"] < max_pages:
            if self.stats["articles"] >= max_articles:
                break

            url = queue.popleft()
            self.stats["pages"] += 1

            if self.stats["pages"] % 20 == 0:
                elapsed = time.time() - start_time
                print(
                    f"进度: 页面 {self.stats['pages']}, 文章 {self.stats['articles']}, 队列 {len(queue)}, 耗时 {elapsed:.0f}s"
                )

            if self.is_article_url(url):
                self.process_article(url)
                continue

            html = self.fetch_page(url)
            if not html or len(html) < 1000:
                continue

            links = self.extract_links(html, url)

            for link in links:
                if link not in self.visited_urls:
                    if self.is_article_url(link):
                        self.article_urls.add(link)
                        self.process_article(link)
                    else:
                        queue.append(link)

            time.sleep(random.uniform(0.1, 0.3))

        self.save_results(force=True)

        print("\n" + "=" * 60)
        print("爬取完成!")
        print(f"总页面: {self.stats['pages']}")
        print(f"总文章: {self.stats['articles']}")
        print(f"总错误: {self.stats['errors']}")
        print("=" * 60)


if __name__ == "__main__":
    scraper = DeepScraper()
    scraper.crawl(max_pages=3000, max_articles=10000)
