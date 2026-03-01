# -*- coding: utf-8 -*-
import scrapy
import json
import os
from urllib.parse import urljoin


class UytsSpider(scrapy.Spider):
    name = "uyts_full"
    allowed_domains = ["uy.ts.cn", "www.uy.ts.cn"]

    start_urls = [
        "http://uy.ts.cn/",
        "http://uy.ts.cn/hewer/muhim/",
        "http://uy.ts.cn/hewer/xinjiang/",
        "http://uy.ts.cn/hewer/memliket/",
        "http://uy.ts.cn/hewer/gj/",
        "http://uy.ts.cn/hewer/kanun/",
        "http://uy.ts.cn/hewer/iqtisad/",
        "http://uy.ts.cn/hewer/ly/",
        "http://uy.ts.cn/hewer/mztjyjq/",
        "http://uy.ts.cn/turmush/turmush_lughut/",
        "http://uy.ts.cn/hewer/namrat/",
        "http://uy.ts.cn/oginish/obzor/",
        "http://uy.ts.cn/hewer/xjrb/",
        "http://uy.ts.cn/hewer/ttxx/",
        "http://uy.ts.cn/hewer/yuanjiang/",
        "http://uy.ts.cn/photo/",
        "http://uy.ts.cn/video/",
        "http://uy.ts.cn/hewer/zhibo/",
        "http://uy.ts.cn/hewer/notice/",
    ]

    custom_settings = {
        "DOWNLOAD_DELAY": 0.15,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 5,
        "ROBOTSTXT_OBEY": False,
        "USER_AGENT": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "AUTOTHROTTLE_ENABLED": True,
        "AUTOTHROTTLE_TARGET_CONCURRENCY": 5.0,
        "DEPTH_LIMIT": 4,
    }

    articles = []
    article_urls = set()
    count = 0

    def parse(self, response):
        self.count += 1
        if self.count % 100 == 0:
            self.logger.info(
                f"Processed {self.count} pages, {len(self.articles)} articles"
            )

        if "/system/" in response.url and response.url.endswith(".shtml"):
            yield self.parse_article(response)
            return

        links = response.css("a::attr(href)").getall()
        for href in links:
            if not href or "javascript" in href or href.startswith("mailto"):
                continue

            url = urljoin(response.url, href)

            if "uy.ts.cn" not in url:
                continue

            if url.endswith(".shtml") or url.endswith("/"):
                if "/system/" in url and url.endswith(".shtml"):
                    if url not in self.article_urls:
                        self.article_urls.add(url)
                        yield scrapy.Request(url, callback=self.parse_article)
                else:
                    yield scrapy.Request(url, callback=self.parse)

    def parse_article(self, response):
        title = response.css("h1::text").get()
        if not title:
            title = response.css("title::text").get()
            if title:
                title = title.split("-")[0].strip()

        content_parts = response.css(
            ".article-content p::text, .article-content div::text, #col-content p::text"
        ).getall()
        content = "\n\n".join(
            [p.strip() for p in content_parts if p.strip() and len(p.strip()) > 20]
        )

        publish_time = response.css(".time::text").get()
        source = response.css(".info-value::text").get()

        if title and content:
            article = {
                "title": title.strip(),
                "url": response.url,
                "content": content.strip(),
                "publish_time": publish_time.strip() if publish_time else "",
                "source": source.strip() if source else "",
            }
            self.articles.append(article)

            if len(self.articles) % 100 == 0:
                self.save_results()

            return article

    def save_results(self):
        os.makedirs("output", exist_ok=True)

        unique = []
        seen = set()
        for a in self.articles:
            if a["url"] not in seen:
                seen.add(a["url"])
                unique.append(a)

        with open("output/articles.json", "w", encoding="utf-8") as f:
            json.dump(unique, f, ensure_ascii=False, indent=2)

        with open("output/articles.txt", "w", encoding="utf-8") as f:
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

        self.logger.info(f"Saved {len(unique)} articles")

    def closed(self, reason):
        self.save_results()
        self.logger.info(
            f"Spider closed: {reason}. Total articles: {len(self.articles)}"
        )
