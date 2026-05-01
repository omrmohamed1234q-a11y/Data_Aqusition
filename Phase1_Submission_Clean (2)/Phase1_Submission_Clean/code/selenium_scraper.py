import time
import csv

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

driver = None

def init_driver():
    global driver
    if driver is None:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service)

def get_products(min_price, max_price, search_term, limit):
    init_driver()
    driver.get(
        "https://www.noon.com/egypt-en/?utm_source=C1000088L&utm_medium=cpc&utm_campaign=C1000151355N_eg_en_web_searchxxexactandphrasexxbrandpurexx08082022_noon_web_c1000088l_acquisition_sembranded_&gad_source=1&gad_campaignid=17997274048&gbraid=0AAAAADH71hgTJM9EuEuItcj1OfOkPs1bb&gclid=Cj0KCQjwpv7NBhCzARIsADkIfWwDLsh3Qs-AxdpktfmDbTjteJ-ny_B_eU5MXmb9euAvOxu89fLiGsEaAs-MEALw_wcB")
    driver.implicitly_wait(5)
    search_bar = driver.find_element(By.ID, "search-input")
    driver.implicitly_wait(2)
    search_bar.send_keys(search_term + Keys.ENTER)
    price = driver.find_element(By.CSS_SELECTOR, "div[data-qa='Price']")
    driver.implicitly_wait(10)
    price.click()
    time.sleep(2)
    price_min_input = driver.find_element(By.CSS_SELECTOR, "input[aria-label='min']")
    price_min_input.clear()
    price_min_input.send_keys(str(min_price))
    time.sleep(2)
    price_max_input = driver.find_element(By.CSS_SELECTOR, "input[aria-label='max']")
    price_max_input.clear()
    price_max_input.send_keys(str(max_price) + Keys.ENTER)
    time.sleep(5)
    products_links = driver.find_elements(By.CSS_SELECTOR,
                                          "a[class*='PBoxLinkHandler-module-scss-module__WvRpgq__productBoxLink']")
    products_links = [x.get_attribute("href") for x in products_links]
    
    # Apply limit
    products_links = products_links[:limit]
    
    n = 1
    for x in products_links:
        print(n, '.', x)
        n += 1
    return products_links


def product_details(products_links, file_name):
    with open(f"{file_name}.csv", "w", newline="", encoding="utf-8") as file:
        fieldnames = ["title", "price" , "specifications" , "highlights" , "rating" , "seller" , "link" , "recommendations"]

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        init_driver()
        for x in products_links:
            try:
                driver.get(x)
                time.sleep(3)
                for _ in range(7):
                    driver.execute_script("window.scrollBy(0, 1000);")
                    time.sleep(1)
                time.sleep(2)
                
                # Wait for h1 to be sure the page has loaded
                product_title = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.TAG_NAME, 'h1'))).text
                
                rating = driver.find_element(By.CSS_SELECTOR, "a[href='#ReviewArea'] span").text
                product_price = driver.find_element(By.CLASS_NAME,
                                                    "PriceOfferV2-module-scss-module__dHtRPW__priceNowText").text
                seller = driver.find_element(By.CLASS_NAME, "PartnerRatingsV2-module-scss-module__1CV-Aa__soldBy").text
                spec_name = driver.find_elements(By.CLASS_NAME, "SpecificationsTab-module-scss-module__xe5LJa__specName")
                spec_value = driver.find_elements(By.CLASS_NAME, "SpecificationsTab-module-scss-module__xe5LJa__specValue")
                spec_name = [x.text for x in spec_name]
                spec_value = [x.text for x in spec_value]

                specs = ''
                for i in range(len(spec_name)):
                    specs = specs + f'{spec_name[i]}: {spec_value[i]}\n'
                highlights = driver.find_elements(By.CSS_SELECTOR,
                                                  "div[class*='OverviewTab-module-scss-module__NTeOuq__highlightsCtr'] li")
                highlights_list = "\n".join([item.text for item in highlights])

                try:
                    section = WebDriverWait(driver, 5).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "[data-qa='widget_recommendedProducts']"))
                    )
                    products = section.find_elements(By.CSS_SELECTOR, "[data-qa='product-box-name']")
                    rec_titles = [p.text.strip() for p in products]
                except TimeoutException:
                    rec_titles = ["No recommendations"]

                print(rating)
                print(product_price)
                print(seller)
                print(specs)
                print(highlights_list)
                print(rec_titles)
                print("----------------------------")
                product_data = {
                    "title": product_title,
                    "price": product_price,
                    "specifications": specs,
                    "highlights": highlights_list,
                    "rating": rating,
                    "seller": seller,
                    "link": x,
                    "recommendations": rec_titles
                }

                writer.writerow(product_data)
            except Exception as e:
                print(f"Skipping product {x} due to error: {e}")
                continue


import os
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def run_noon_scraping(min_price=10000, max_price=25000, search_term="mobile phones", limit=5):
    links = get_products(min_price, max_price, search_term, limit)
    output_name = 'noon_custom_scrape'
    output_path = os.path.join(BASE_DIR, 'data', 'noon_data', output_name)
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    product_details(links, output_path)
    return f"{output_path}.csv"

if __name__ == "__main__":
    run_noon_scraping(10000, 25000, "mobile phones", 5)
