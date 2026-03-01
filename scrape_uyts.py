#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
from bs4 import BeautifulSoup
import json
import time
import os
from urllib.parse import urljoin

requests.packages.urllib3.disable_warnings()


class TianShanScraper:
    def __init__(self):
        self.base_url = "http://uy.ts.cn"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.articles = []
        self.visited_urls = set()
        self.output_dir = "output"

    def fetch_page(self, url, retry=2):
        for i in range(retry):
            try:
                response = self.session.get(url, timeout=10, verify=False)
                response.encoding = "utf-8"
                return response.text
            except:
                if i < retry - 1:
                    time.sleep(1)
        return None

    def get_all_categories(self):
        categories = [
            {"name": "首页", "url": "http://uy.ts.cn/"},
            {"name": "重要新闻", "url": "http://uy.ts.cn/hewer/muhim/index.shtml"},
            {"name": "新疆新闻", "url": "http://uy.ts.cn/hewer/xinjiang/index.shtml"},
            {"name": "国内新闻", "url": "http://uy.ts.cn/hewer/memliket/index.shtml"},
            {"name": "国际新闻", "url": "http://uy.ts.cn/hewer/gj/index.shtml"},
            {"name": "法制新疆", "url": "http://uy.ts.cn/hewer/kanun/index.shtml"},
            {"name": "产业经济", "url": "http://uy.ts.cn/hewer/iqtisad/index.shtml"},
            {"name": "文体旅游", "url": "http://uy.ts.cn/hewer/ly/index.shtml"},
            {"name": "石榴花开", "url": "http://uy.ts.cn/hewer/mztjyjq/index.shtml"},
            {
                "name": "健康生活",
                "url": "http://uy.ts.cn/turmush/turmush_lughut/index.shtml",
            },
            {"name": "和美乡村", "url": "http://uy.ts.cn/hewer/namrat/index.shtml"},
            {"name": "观点评论", "url": "http://uy.ts.cn/oginish/obzor/index.shtml"},
        ]
        return categories

    def extract_article_links(self, html, base_url):
        soup = BeautifulSoup(html, "html.parser")
        links = []
        for a_tag in soup.find_all("a", href=True):
            href = str(a_tag["href"])
            if "system/" in href and href.endswith(".shtml"):
                full_url = urljoin(base_url, href)
                if full_url not in self.visited_urls:
                    links.append(full_url)
        return list(set(links))

    def get_pagination_links(self, html, base_url):
        soup = BeautifulSoup(html, "html.parser")
        pages = []

        pagination = soup.find("div", class_="pages")
        if pagination:
            for a_tag in pagination.find_all("a", href=True):
                href = str(a_tag["href"])
                if href.endswith(".shtml") and "index" in href:
                    full_url = urljoin(base_url, href)
                    if full_url not in pages and full_url != base_url:
                        pages.append(full_url)
        return pages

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
            paragraphs = article_div.find_all("p")
            seen_texts = set()
            for p in paragraphs:
                text = p.get_text(strip=True)
                if text and len(text) > 20 and text not in seen_texts:
                    content += text + "\n\n"
                    seen_texts.add(text)

        if not content:
            col_content = soup.find("div", id="col-content")
            if col_content:
                content = col_content.get_text(strip=True)

        publish_time = ""
        time_tag = soup.find("span", class_="time")
        if time_tag:
            publish_time = time_tag.get_text(strip=True)

        source = ""
        source_tags = soup.find_all("span", class_="info-value")
        for tag in source_tags:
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

    def scrape_article(self, url):
        if url in self.visited_urls:
            return None
        self.visited_urls.add(url)

        html = self.fetch_page(url)
        if not html:
            return None
        return self.extract_article_content(html, url)

    def save_results(self):
        os.makedirs(self.output_dir, exist_ok=True)

        unique_articles = []
        seen_urls = set()
        for article in self.articles:
            if article["url"] not in seen_urls:
                seen_urls.add(article["url"])
                unique_articles.append(article)

        with open(
            os.path.join(self.output_dir, "articles.json"), "w", encoding="utf-8"
        ) as f:
            json.dump(unique_articles, f, ensure_ascii=False, indent=2)

        with open(
            os.path.join(self.output_dir, "articles.txt"), "w", encoding="utf-8"
        ) as f:
            for i, article in enumerate(unique_articles, 1):
                f.write("=" * 60 + "\n")
                f.write(f"文章 {i}\n")
                f.write("=" * 60 + "\n")
                f.write(f"标题: {article['title']}\n")
                f.write(f"链接: {article['url']}\n")
                f.write(f"发布时间: {article['publish_time']}\n")
                f.write(f"来源: {article['source']}\n")
                f.write(f"\n内容:\n{article['content']}\n")
                f.write("\n" + "=" * 60 + "\n\n")

        print(f"\n[保存] 去重后共 {len(unique_articles)} 篇文章")

    def scrape_category(self, category, max_pages=100):
        print(f"\n栏目: {category['name']}")

        url = category["url"]
        page_count = 0
        category_count = 0

        while url and page_count < max_pages:
            page_count += 1

            html = self.fetch_page(url)
            if not html:
                break

            article_links = self.extract_article_links(html, url)

            for link in article_links:
                article = self.scrape_article(link)
                if article and article["title"]:
                    self.articles.append(article)
                    category_count += 1
                    if category_count % 20 == 0:
                        print(f"  已获取 {category_count} 篇...", end="")

            pagination = self.get_pagination_links(html, url)
            if pagination and page_count < max_pages:
                url = pagination[0]
            else:
                break

            time.sleep(0.3)

        print(f"  栏目完成, 共 {category_count} 篇")
        return category_count

    def run(self):
        print("=" * 60)
        print("天山网(维语版)全站文章爬虫")
        print("=" * 60)

        categories = self.get_all_categories()
        print(f"共 {len(categories)} 个栏目")

        total = 0
        for i, category in enumerate(categories, 1):
            print(f"\n[{i}/{len(categories)}]", end=" ")
            count = self.scrape_category(category, max_pages=100)
            total += count
            self.save_results()
            print(f"累计: {total} 篇")

        self.save_results()
        print("\n" + "=" * 60)
        print(f"爬取完成! 共 {len(self.articles)} 篇文章")
        print("=" * 60)


if __name__ == "__main__":
    scraper = TianShanScraper()
    scraper.run()
