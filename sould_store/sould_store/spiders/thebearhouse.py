import scrapy
from scrapy import cmdline
import json
from parsel import Selector
from sould_store.items import ECommerceItem


class ThebearhouseSpider(scrapy.Spider):

    name = "thebearhouse"
    allowed_domains = ["thebearhouse.com"]

    def start_requests(self):

        url = 'https://thebearhouse.com/collections/trousers/products/doraha-cr'

        payload = url.split('/')[-1]

        query = f"""
        query productDetails($variantsCursor: String)
        @inContext(country: IN, language: EN) {{

        product(handle: "{payload}") {{

            id
            handle
            title
            vendor
            availableForSale
            onlineStoreUrl
            tags
            publishedAt

            priceRange {{
                maxVariantPrice {{
                    amount
                }}

                minVariantPrice {{
                    amount
                }}
            }}

            featuredImage {{
                id
                url
            }}

            options {{
                id
                name
                values

                optionValues {{
                    id
                    name
                }}
            }}

            images(first: 250) {{
                nodes {{
                    id
                    url
                    altText
                }}
            }}

            variants(first: 250, after: $variantsCursor) {{

                nodes {{

                    id
                    availableForSale

                    compareAtPrice {{
                        currencyCode
                        amount
                    }}

                    selectedOptions {{
                        name
                        value
                    }}

                    currentlyNotInStock

                    featured_image: image {{
                        id
                        src: url
                        altText
                    }}

                    price {{
                        currencyCode
                        amount
                    }}

                    title
                    sku
                }}

                pageInfo {{
                    hasNextPage
                    endCursor
                }}
            }}

            compareAtPriceRange {{

                maxVariantPrice {{
                    amount
                }}

                minVariantPrice {{
                    amount
                }}
            }}
        }}
        }}
        """

        json_data = {
            "query": query,
            "variables": {}
        }

        api = 'https://thebearhouse.com/api/2025-10/graphql.json'

        yield scrapy.Request(
            url=api,
            method="POST",
            body=json.dumps(json_data),
            headers={
                "Content-Type": "application/json"
            },
            callback=self.parse_product
        )

    def parse_product(self, response):

        try:

            response_data = response.json().get('data') or {}

            product = response_data.get('product') or {}

            if not product:
                self.logger.error("No Product Data Found")
                return

            product_id = product.get('id', '')

            if product_id:
                product_id = product_id.split('/')[-1]

            product_title = product.get('title', '')

            url = product.get('onlineStoreUrl', '')

            if not url:
                self.logger.error("Product URL Not Found")
                return

            tags = product.get('tags', [])

            vendor = product.get('vendor', '')

            price_range = product.get('priceRange') or {}

            min_price = float(
                (price_range.get('minVariantPrice') or {}).get('amount', 0)
            )

            max_price = float(
                (price_range.get('maxVariantPrice') or {}).get('amount', 0)
            )

            images = []

            image_nodes = (
                product.get('images') or {}
            ).get('nodes', [])

            for img in image_nodes:

                img_url = img.get('url')

                if img_url:
                    images.append(img_url)

            variants = []

            variant_nodes = (
                product.get('variants') or {}
            ).get('nodes', [])

            for i in variant_nodes:

                compare_price = i.get('compareAtPrice') or {}

                selected_options = i.get('selectedOptions') or []

                variant = {

                    'available_for_sale': i.get('availableForSale', False),

                    'price': float(
                        compare_price.get('amount', 0)
                    ),

                    'selected_option': "".join(
                        option.get('value', '')
                        for option in selected_options
                    ),

                    'out_of_stock': i.get('currentlyNotInStock', False),

                    'sku': i.get('sku', '')
                }

                variants.append(variant)

            temp_data = {
                'product_id': product_id,
                'url': url,
                'product_title': product_title,
                'tags': tags,
                'vendor': vendor,
                'min_price': min_price,
                'max_price': max_price,
                'images': images,
                'variants': variants
            }

            yield scrapy.Request(
                url=url,
                headers={
                    "User-Agent": "Mozilla/5.0",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Referer": url
                },
                callback=self.full_parser,
                cb_kwargs=temp_data
            )

        except Exception as e:

            self.logger.error(f"Parse Product Error: {e}")

    def full_parser(self, response, **temp_data):

        try:

            selector = Selector(response.text)

            main_div = selector.xpath(
                "//div[contains(@class,'product-block--tab')]"
            )

            meta_information = {}

            for i in main_div:

                k = i.xpath(
                    ".//button[contains(@class,'collapsible--auto-height')]/text()"
                ).get()

                if not k:
                    continue

                k = k.replace(":", "").strip()

                if k == 'Description':

                    v = {}

                    for j in i.xpath(
                        ".//div[contains(@class,'collapsible-content__inner')]//li"
                    ):

                        key = j.xpath(".//strong//text()").get()

                        if not key:
                            continue

                        key = key.replace(":", "").strip()

                        all_text = j.xpath(".//text()").getall()

                        all_text = [
                            t.strip()
                            for t in all_text
                            if t.strip()
                        ]

                        val = " ".join(all_text)

                        val = val.replace(
                            key,
                            "",
                            1
                        ).replace(":", "").strip()

                        v[key] = val

                    meta_information[k] = v

                else:

                    v = [
                        " ".join(
                            j.xpath(".//text()").getall()
                        ).strip()

                        for j in i.xpath(
                            ".//div[contains(@class,'collapsible-content__inner')]//p"
                        )

                        if j.xpath(".//text()").get()
                    ]

                    meta_information[k] = v

            temp_data['meta_info'] = meta_information

            item = ECommerceItem()

            item['store'] = 'bear_house'
            item['url'] = temp_data.get('url')
            item['product_id'] = temp_data.get('product_id')
            item['product_title'] = temp_data.get('product_title')
            item['tages'] = temp_data.get('tags')
            item['vendor'] = temp_data.get('vendor')
            item['min_price'] = temp_data.get('min_price')
            item['max_price'] = temp_data.get('max_price')
            item['images'] = temp_data.get('images')
            item['varients'] = temp_data.get('variants')
            item['meta_info'] = temp_data.get('meta_info')

            yield item

        except Exception as e:

            self.logger.error(f"Full Parser Error: {e}")


if __name__ == '__main__':
    cmdline.execute('scrapy crawl thebearhouse'.split())