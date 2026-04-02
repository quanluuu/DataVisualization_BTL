from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as ec
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import time
import pandas as pd

chrome_options = Options()
chrome_options.add_argument("--headless")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument(
    "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.6778.265 Safari/537.36"
)

service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=chrome_options)

homepage_url = "https://jra.jp/JRAEN/AP/common/main"
driver.get(homepage_url)
wait = WebDriverWait(driver, 30)

cookie_btn = wait.until(ec.element_to_be_clickable((By.CLASS_NAME, "cc-allow")))
cookie_btn.click()

time.sleep(3)

try:

    iframe = driver.find_element(By.TAG_NAME, "iframe")
    driver.switch_to.frame(iframe)

    driver.switch_to.frame("search")
    select_box = wait.until(ec.presence_of_element_located((By.NAME, "raceYear")))

    print("Đã tìm thấy thẻ chọn năm!")

    year = '2001'
    dropdown = Select(select_box)
    dropdown.select_by_visible_text(year)

    submit_button = wait.until(ec.presence_of_element_located((By.XPATH, "//input[@type='submit']")))
    #submit_button = driver.find_element(By.XPATH, "//input[@type='submit']")
    submit_button.click()

    driver.switch_to.default_content()
    driver.switch_to.frame(iframe)

    frame_result = wait.until(ec.presence_of_element_located((By.NAME, "result")))
    driver.switch_to.frame(frame_result)

    html_res = driver.page_source
    soup = BeautifulSoup(html_res, 'html.parser')

    form_res = soup.find('form')

    if form_res:
        print("Đã tìm thấy form!")

        a_tags = soup.select('tr a')
        dates = [a.text.strip() for a in a_tags if a.text.strip() and "/" in a.text]
        races = []

        # print(f"Có {len(dates)} ngày đua trong năm {year}")
        # for race_date in dates:
        #     print("-", race_date)

        for tr in soup.find_all('tr'):
            tds = tr.find_all(['td', 'th'])

            if len(tds) >= 2:
                raceDate = tds[0].text.strip()
                raceName = tds[1].text.strip()

                if raceDate and "/" in raceDate:
                    raceDate.sort()
                    races.append({
                        "Date": raceDate,
                        "Principal Race": raceName
                    })

        df = pd.DataFrame(races)
        print(df.head(50))

    else:
        print("Không tìm thấy form!")

except Exception as e:
    print(e)