# 天山网(维语版)文章爬虫

爬取 https://uy.ts.cn 网站的文章数据，包含标题、链接、内容等信息。

## 输出文件

- `output/articles.json` - JSON格式
- `output/articles.txt` - TXT格式

## 数据统计

- 文章数量: 392篇
- 总字数: 约356万字

## 运行依赖

```bash
pip install scrapy requests beautifulsoup4
```

## 运行爬虫

```bash
# 使用Scrapy爬虫
cd uyts
scrapy crawl uyts_full

# 或使用简单爬虫
python scrape_uyts.py
```

## 注意

- 网站有反爬虫机制，需要适当设置爬取速度
- 请遵守网站robots.txt和使用条款
