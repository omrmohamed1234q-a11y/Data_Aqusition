import csv
import time
import requests
from bs4 import BeautifulSoup
from serpapi import GoogleSearch

import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def get_models(csv_path):
    with open(csv_path, "r", encoding="utf-8") as file:
        # Some CSVs from SerpApi use ';' as separator
        # Peek at first line to determine separator
        first_line = file.readline()
        file.seek(0)
        delimiter = ';' if ';' in first_line else ','
        reader = csv.DictReader(file, delimiter=delimiter)

        models = []
        for row in reader:
            if "specifications" in row:
                spec = row["specifications"]
                for line in spec.split("\n"):
                    if "Model Name" in line:
                        model_name = line.split(":")[1].strip()
                        if model_name not in models:
                            models.append(model_name)
            elif "name" in row:
                model_name = row["name"].split('(')[0].strip() # Simplify the long Amazon names
                if model_name and model_name not in models:
                    models.append(model_name)
    return models
def get_link(phone):
    params = {
        "engine": "google",
        "q": f"{phone} + Mobizil",
        "api_key": ""
    }

    search = GoogleSearch(params)
    results = search.get_dict()
    organic =results.get('organic_results', [])
    if organic:
        for x in results['organic_results']:
            link = x['link']
            if 'mobizil.com' in link:
                print(link)
                return link


    return None

def get_review(link):
    if link:
        response = requests.get(link)
        print(response)
        organised = BeautifulSoup(response.content, 'html5lib')
        try:
            pros_container = organised.find('ul', class_="bs-shortcode-list list-style-check")
            pros = pros_container.find_all('li')
            pros = [x.text for x in pros]
            pros = '\n'.join(pros)
        except:
            pros = "Not found"

        try:
            cons_container = organised.find('ul', class_="bs-shortcode-list list-style-asterisk")
            cons = cons_container.find_all('li')
            cons = [x.text for x in cons]
            cons = '\n'.join(cons)
        except:
            cons = "Not found"
        review = [pros, cons]
        return review
    else:
        return ['unable to get the link','unable to get the link']


def write_review(csv_path, output_path):
    with open(output_path, "w", newline="", encoding="utf-8") as file:
        fieldnames = ["model_name", "pros" , "cons" , "review_link"]
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for x in get_models(csv_path):
            link=get_link(x)
            time.sleep(2)
            review=get_review(link)
            rev_dict={"model_name":x,"pros":review[0],"cons":review[1],"review_link":link}
            writer.writerow(rev_dict)

def run_mobizil_scraping(csv_path=None):
    if csv_path is None:
        csv_path = os.path.join(BASE_DIR, 'data', 'noon_data', "third_category.csv")
    
    output_path = csv_path.replace(".csv", "_reviews.csv")
    write_review(csv_path, output_path)
    return output_path

if __name__ == "__main__":
    run_mobizil_scraping()
