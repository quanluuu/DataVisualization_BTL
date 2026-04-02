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
#chrome_options.add_argument("--headless")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument(
    "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.6778.265 Safari/537.36"
)

service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=chrome_options)

homepage_url = "https://www.jbis.jp/race/grade/03/"
driver.get(homepage_url)
time.sleep(5)
wait = WebDriverWait(driver, 30)

races_2023 = []
horses_2023 = []
headers = []

def time_convert(value):
    if isinstance(value, str) and ":" in value:
        m1 = int(value[0])
        s1 = float(value[2:])
        return m1*60 + s1
    else:
        return None

try:
    
    soup_home = BeautifulSoup(driver.page_source, 'html.parser')
    content_main = soup_home.find('div', class_="content")

    if content_main:

        for a in content_main.find_all('a'):
            href = a.get('href')
            race = a.text.strip()

            if href and race and '/race/' in href:

                if len(race) > 4:

                    if href.startswith("/"):
                        url = "https://www.jbis.jp/" + href
                    else:
                        url = href

                    races_2023.append({
                        "Tên giải": race,
                        "Đường link chi tiết": url
                    })

        df_races2023 = pd.DataFrame(races_2023)
        df_races2023.drop_duplicates(inplace=True)
        links_2023 = df_races2023['Đường link chi tiết'].to_numpy()

        for index, link in enumerate(links_2023[:5]):
            print(f"Đang xử lý giải đua {index + 1}/{len(links_2023[:5])}...")

            try:
                driver.get(link)
                time.sleep(5)
                soup_race = BeautifulSoup(driver.page_source, 'html.parser')

                table_container = soup_race.find('div', class_='data-6-11')
                if not table_container:
                    print(f"Không tìm thấy 'data-6-11' tại {link}!")
                    continue

                direct_children = table_container.find_all('div', recursive=False)
                print(f"Số div con trực tiếp của table_container: {len(direct_children)}")

                for i, child in enumerate(direct_children):
                    grandchildren = child.find_all('div', recursive=False)
                    print(f"\n  Child {i}: class={child.get('class')}, số div con={len(grandchildren)}")
                    print(f"  HTML: {str(child)[:200]}")
                    
                    for j, gc in enumerate(grandchildren[:3]):  # Xem 3 cháu đầu
                        ggc = gc.find_all('div', recursive=False)
                        print(f"    Grandchild {j}: class={gc.get('class')}, số div con={len(ggc)}, text='{gc.get_text(strip=True)[:50]}'")
                    
            #Xử lý tiêu đề
                all_rows = table_container.find_all('div', recursive=False)
                header_row = all_rows[0]
                horse_rows = all_rows[1:]
                print(f"Tổng row {len(all_rows)}    Headers {len(header_row)}   Tổng ngựa {len(horse_rows)}")

                if horse_rows:
                    first_horse = horse_rows[0]
                    cols = first_horse.find_all('div', recursive=False)
                    print(f"  Số cols của ngựa đầu tiên: {len(cols)}")
                    print(f"  Headers hiện tại ({len(headers)} cột): {headers}")
                    # print(f"\n  --- Chi tiết từng col ---")
                    # for i, col in enumerate(cols):
                    #     has_small = col.find('div', class_='data-6__small')
                    #     print(f"  Col {i}: has_small={bool(has_small)}, text='{col.get_text(strip=True)[:40]}'")
                    #     print(f"         HTML: {str(col)[:150]}")

                if not headers:
                    headers = []
                    for col in header_row.find_all('div', recursive=False):
                        headers.append(col.get_text(separator=" ", strip=True))

                    if "Horse Name" in headers:
                        idx = headers.index("Horse Name")
                        headers.insert(idx + 1, "Sire")
                        headers.insert(idx + 2, "Dam")
                    
                    headers.insert(0, "Race Link")
                    print(f"  Headers ({len(headers)} cột): {headers}")

                print(f"  Số ngựa: {len(horse_rows)}")

                for row in horse_rows:
                    cols = row.find_all('div', recursive=False)
                    row_data = [link]

                    for col in cols:
                        if col.find('div', class_='data-6__small'):
                            horse_name_tag = col.find('a', class_='txt-link')
                            horse_name = horse_name_tag.text.strip() if horse_name_tag else "N/A"

                            small_div = col.find('div', class_='data-6__small')
                            sub_links = small_div.find_all('a', class_='txt-link')
                            sire = sub_links[0].text.strip() if len(sub_links) >= 1 else "N/A"
                            dam  = sub_links[1].text.strip() if len(sub_links) >= 2 else "N/A"

                            row_data.extend([horse_name, sire, dam])

                        else:
                            texts = list(col.stripped_strings)
                            texts_clean = [t for t in texts if t != "-"]
                            if len(texts_clean) == 0:
                                final_text = "N/A"
                            else:
                                final_text = " - ".join(texts_clean)

                            row_data.append(final_text)
                    
                    if len(row_data) == len(headers):
                        horses_2023.append(row_data)
                    else:
                        print(f"  ⚠️ Dòng lệch: có {len(row_data)} cột, cần {len(headers)}")

            except Exception as e:
                print(e)

        errors = []
        for row in horses_2023:
            if len(row) != len(headers):
                errors.append(row)

        print(f"Có {len(errors)} dòng bị lỗi!")
        for error in errors[:5]:
            print(error)

finally:
    driver.quit()

df_2023 = pd.DataFrame(horses_2023, columns=headers)
df_2023['Time'] = df_2023['Time'].map(time_convert)
df_2023 = df_2023.to_csv("horses2023(test).csv", index=False, encoding='utf-8-sig')
print(f"Tổng số bản ghi ngựa thu được: {df_2023.count()}")
print(df_2023.head())