from bs4 import BeautifulSoup
import pandas as pd
import os
import re

YEARS = [3, 2, 1, 0]

def parse_stakes_table(soup, link, race_name, year):
    """Parse bảng kết quả ngựa đua"""
    horses = []
    headers = []

    table_container = soup.find('div', class_='data-6-11')
    if not table_container:
        return headers, horses

    all_rows = table_container.find_all('div', recursive=False)
    header_row = all_rows[0]
    horse_rows = all_rows[1:]

    # Headers
    for col in header_row.find_all('div', recursive=False):
        headers.append(col.get_text(separator=" ", strip=True))
    if "Horse Name" in headers:
        idx = headers.index("Horse Name")

        headers[idx] = "Horse Name"
        headers.insert(idx + 1, "Sire")
        headers.insert(idx + 2, "Dam")

    headers = ["Race Link", "Race Name", "Year"] + headers

    # Rows
    for row in horse_rows:
        cols = row.find_all('div', recursive=False)
        row_data = [link, race_name, year]
        row_data[2] = f"202{6-year}"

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
                final_text = "N/A" if not texts_clean else " - ".join(texts_clean)
                row_data.append(final_text)

        if len(row_data) == len(headers):
            horses.append(row_data)

    return headers, horses

def parse_race_details(soup, link, year):
    details = {}

    details['Race Link'] = link
    details['Year'] = f"202{6-year}"
    race_number = link[:-1][-2:]

    # Tên giải
    hdg2 = soup.find('div', class_='hdg2-l-1')
    details['Race Name'] = hdg2.get_text(strip=True) if hdg2 else "N/A"

    # Ngày, trường đua, số hiệu
    hdg1 = soup.find('div', class_='hdg1-search')
    if hdg1:
        raw = hdg1.get_text(separator="", strip=True)
        # "Sunday, Dec 31,2023, 15th OI 6-day"
        parts = [p.strip() for p in raw.split(",") if p.strip()]

        details['Day of Week'] = parts[0] if len(parts) > 0 else "N/A"
        details['Date'] = parts[1] + " " + parts[2] if len(parts) > 0 else "N/A"
        race_info = parts[3] if len(parts) > 0 else "N/A"
        race_parts = race_info.split()
        # "15th, OI, 6-day"
        meeting_number_cond = ("st", "nd", "rd", "th")
        if race_parts[0].endswith(meeting_number_cond):
            meeting_number = race_parts[0].strip("stndrdth")
        course = race_parts[1]
        meeting_day = race_parts[2].replace("-day","")

        details['Meeting No'] = meeting_number
        details['Course'] = course
        details['Meeting Day'] = meeting_day
        details['Race No'] = race_number
        
    else:
        details['Day of Week'] = "N/A"
        details['Date']        = "N/A"
        details['Race No']     = "N/A"

    # Loại đường, cự ly, điều kiện, thời tiết
    box_race = soup.find('div', class_='box-race__text')

    if box_race:
        paragraphs = box_race.find_all('p')

    # Đoạn 1: "DIRT,1700M"
    if len(paragraphs) > 0:
        line1 = paragraphs[0].get_text(strip=True)
        parts = line1.split(",")
        details['Surface']  = parts[0].strip() if len(parts) > 0 else "N/A"
        details['Distance'] = parts[1].strip() if len(parts) > 1 else "N/A"

    # Đoạn 2: "THREE-YEAR-OLD   Weather : RAIN   DIRT : GOOD"
    if len(paragraphs) > 1:
        line2 = paragraphs[1].get_text(separator=" ", strip=True)

        # Lấy conditions (tất cả text trước "Weather")
        details['Conditions'] = line2.split("Weather")[0].strip()

        # Lấy tất cả cặp "KEY : VALUE" trong chuỗi
        # [('Weather', 'RAIN'), ('DIRT', 'GOOD'), ...]
        pairs = re.findall(r'(\w+)\s*:\s*(\w+)', line2)
        for key, value in pairs:
            if key == details['Surface']:
                key = "Track Condition"
            details[key] = value 

    else:
        details['Surface']   = "N/A"
        details['Distance']  = "N/A"
        details['Conditions'] = "N/A"
        details['Weather']   = "N/A"
        details['Conditions'] = "N/A"
        details['Track Condition'] = "N/A"

    # Vị trí tại từng góc
    # corner_names = ['First Corner', 'Second Corner', 'Third Corner', 'Fourth Corner']
    # corner_items = soup.find_all('div', class_='data-4__item')
    # for i, item in enumerate(corner_items):
    #     raw = item.get_text(strip=True)
    #     key = corner_names[i] if i < len(corner_names) else f"Corner {i+1}"
    #     "First Corner 10,11,2,7..." → bỏ phần tên góc ở đầu
    #     details[key] = raw.replace(key, "").strip()

    return details

# ── Main ──────────────────────────────────────────
os.makedirs("processed_data", exist_ok=True)

for year in YEARS:
    print(f"\n===== PARSE NĂM 202{6-year} =====")

    df_links = pd.read_csv(f"raw_data/links_202{6-year}.csv")
    link_map = dict(zip(df_links['filename'], df_links['link']))
    name_map = dict(zip(df_links['filename'], df_links['race_name']))

    stakes_headers = []
    stakes_rows = []
    details_rows = []
    jockey_rows = []

    html_files = [f for f in os.listdir(f"raw_html/202{6-year}") if f.endswith(".html")]

    for filename in html_files:
        filepath = os.path.join(f"raw_html/202{6-year}", filename)
        link = link_map.get(filename, filename)
        race_name = name_map.get(filename, "N/A")

        with open(filepath, "r", encoding="utf-8") as f:
            soup = BeautifulSoup(f.read(), 'html.parser')

        # print("=== CÁC BLOCK CHÍNH ===")
        # for tag in soup.find_all(['h1', 'h2', 'h3']):
        #     print(f"<{tag.name}>: {tag.get_text(strip=True)[:60]}")

        # print("\n=== CÁC DIV CÓ CLASS ===")
        # for div in soup.find_all('div', class_=True):
        #     classes = " ".join(div.get('class', []))
        #     text = div.get_text(strip=True)[:50]
        #     if any(kw in classes for kw in ['race', 'info', 'detail', 'data', 'hdg', 'result']):
        #         print(f"class='{classes}': {text}")

        # Parse bảng stakes
        headers, horses = parse_stakes_table(soup, link, race_name, year)
        if headers and not stakes_headers:
            stakes_headers = headers
        stakes_rows.extend(horses)

        # Parse bảng details
        detail = parse_race_details(soup, link, year)
        details_rows.append(detail)

        print(f"  ✅ {filename}: {len(horses)} ngựa")

    # Lưu CSV theo từng năm
    df_stakes = pd.DataFrame(stakes_rows, columns=stakes_headers)
    df_stakes.to_csv(f"processed_data/stakes_202{6-year}.csv", index=False, encoding="utf-8-sig")

    df_details = pd.DataFrame(details_rows)
    df_details.to_csv(f"processed_data/details_202{6-year}.csv", index=False, encoding="utf-8-sig")

    print(f"  → stakes_202{6-year}.csv: {len(df_stakes)} bản ghi")
    print(f"  → details_202{6-year}.csv: {len(df_details)} bản ghi")

print("\n✅ Parse hoàn tất!")