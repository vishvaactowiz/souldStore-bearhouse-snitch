import scrapy
from sould_store.items import SnitchItem
import json

class SnitchSpider(scrapy.Spider):
    name = "snitch"
    allowed_domains = ["snitch.com"]
    start_urls = ["https://www.snitch.com/men-shirts/luxe-stretch-slim-fit-shirt-4mlx1202-08/8896660766882/buy"]

    def parse(self, response):
        scripts = response.xpath('//script[@type="application/ld+json"]/text()').getall()
        json_data=None
        for script in scripts:
            script  = json.loads(script)
            if script.get("@type") == "Product" : 
                json_data = script
        product_data =[]
        ItemData = SnitchItem()
        if json_data:
            ItemData["productID"] = json_data.get("productID")
            ItemData["name"] = json_data.get("name")
            ItemData["description"] = json_data.get("description")
            ItemData["sku"] = json_data.get("sku")
            ItemData["size"] = json_data.get("size")
            ItemData["color"] = json_data.get("color")
            ItemData["price"] = json_data.get("offers").get("price")
            ItemData["highPrice"] = json_data.get("offers").get("highPrice")
            ItemData["rating"] = json_data.get("aggregateRating").get("ratingValue")
            ItemData["image"] = json_data.get("image")

            yield ItemData
            
        
