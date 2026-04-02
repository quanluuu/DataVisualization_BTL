from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import time
import os
import pandas as pd

chrome_options = Options()
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("user-agent=Mozilla/5.0 ...")

service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=chrome_options)

YEARS = [3, 2, 1, 0]
BASE_URL = "https://www.jbis.jp/race/grade/0{year}/"

try:
    for year in YEARS[3:4]:
        print(f"\n===== NĂM 202{6-year} =====")

        # Tạo thư mục cho từng năm
        os.makedirs(f"raw_html/202{6-year}", exist_ok=True)
        os.makedirs("raw_data", exist_ok=True)

        # Lấy danh sách links
        url = BASE_URL.format(year=year)
        driver.get(url)
        time.sleep(5)

        soup = BeautifulSoup(driver.page_source, 'html.parser')
        content_main = soup.find('div', class_="content")

        races = []
        if content_main:
            for a in content_main.find_all('a'):
                href = a.get('href')
                race = a.text.strip()
                if href and race and '/race/' in href and len(race) > 4:
                    full_url = "https://www.jbis.jp" + href if href.startswith("/") else href
                    races.append({
                        "race_name": race,
                        "link": full_url,
                        "year": 6-year,
                        "filename": f"race_{len(races)+1}.html"
                    })

        df_links = pd.DataFrame(races).drop_duplicates()
        df_links.to_csv(f"raw_data/links_202{6-year}.csv", index=False, encoding="utf-8-sig")
        print(f"Tìm thấy {len(df_links)} giải đua năm 202{6-year}")

        # Crawl từng trang
        for i, row in df_links.iterrows():
            print(f"  Crawling {i+1}/{len(df_links)}: {row['race_name']}")
            try:
                driver.get(row['link'])
                time.sleep(4)

                filepath = f"raw_html/202{6-year}/{row['filename']}"
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(driver.page_source)

            except Exception as e:
                print(f"  ❌ Lỗi: {e}")

finally:
    driver.quit()

print("\n✅ Scraping hoàn tất!")