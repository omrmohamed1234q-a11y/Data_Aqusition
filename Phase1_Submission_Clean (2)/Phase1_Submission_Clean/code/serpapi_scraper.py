import serpapi
import pandas as pd

def run_serpapi_scraping(queries=["samsung phones", "iphone", "xiaomi phones", "phones"], min_price=10000, max_price=40000, limit=20):
    all_data = []

    client = serpapi.Client(api_key="265fc6b0ef91deea527a4a72dd5d5709cd254459d757aa68943446a3b05e4387")

    for q in queries:
        if len(all_data) >= limit:
            break
        try:
            search_results = client.search({
                "engine": "amazon",
                "k": q,
                "amazon_domain": "amazon.eg",
            })
        except Exception as e:
            print(f"Error while searching for '{q}': {e}")
            continue

        for product_item in search_results.get("organic_results", []):
            if len(all_data) >= limit:
                break
                
            asin = product_item.get("asin")
            if not asin:
                continue

            try:
                product = client.search({
                    "engine": "amazon_product",
                    "amazon_domain": "amazon.eg",
                    "asin": asin
                })
            except Exception as e:
                print(f"Error fetching product with ASIN {asin}: {e}")
                continue

            product_results = product.get("product_results", {})
            specifications = product.get("item_specifications") or {}

            raw_price = product_results.get("price")
            if not raw_price:
                continue

            price_str = ''.join(c for c in str(raw_price) if c.isdigit() or c == '.')
            if not price_str:
                print("Skipped price:", raw_price)
                continue

            try:
                price_number = int(float(price_str))
            except ValueError:
                print("Invalid price format:", raw_price)
                continue

            if not (min_price <= price_number <= max_price):
                continue

            ram = specifications.get("ram_memory_installed")
            brand_name = specifications.get("brand_name")
            operating_system = specifications.get("operating_system")
            processor = specifications.get("cpu_model")
            memory_storage_capacity = specifications.get("memory_storage_capacity")
            screen_size = specifications.get("screen_size")
            cellular_technology = specifications.get("cellular_technology")

            related_products = product.get("related_products", [])
            related_items = []

            for related_item in related_products:
                related_title = related_item.get("title")
                if related_title:
                    related_items.append(related_title)

            data = {
                "asin": asin,
                "name": product_results.get("title"),
                "price": price_number,
                "brand": brand_name,
                "related_items": related_items,
                "ram": ram,
                "operating_system": operating_system,
                "processor": processor,
                "memory_storage_capacity": memory_storage_capacity,
                "screen_size": screen_size,
                "cellular_technology": cellular_technology,
                "ratings":product_results.get("rating")
            }

            all_data.append(data)

        print(f"Finished query: {q}")
        print("Number of saved products so far:", len(all_data))

    df = pd.DataFrame(all_data)
    import os
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    output_path = os.path.join(BASE_DIR, 'data', 'serpapi_data', 'serpapi_custom_scrape.csv')
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8-sig", sep=";")

    print("CSV file saved successfully.")
    return output_path

if __name__ == "__main__":
    run_serpapi_scraping()