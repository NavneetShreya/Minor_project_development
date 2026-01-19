!pip install requests beautifulsoup4 pandas openpyxl

import requests
from bs4 import BeautifulSoup
import re
import pandas as pd
import time
from urllib.parse import urljoin, urlparse
from google.colab import files

WEBSITES = [
    "https://www.openai.com",
    "https://www.stanford.edu",
    "https://www.berkshirehathaway.com",
    "https://www.redcross.org",
    "https://www.who.int",
    "https://www.khanacademy.org",
    "https://www.mozilla.org",
    "https://www.eff.org",
    "https://www.un.org",
    "https://www.yale.edu"
]

# Headers of Chrome browser
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Accept-Language': 'en-US,en;q=0.9',
}


def get_soup(url):
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        if response.status_code == 200:
            return BeautifulSoup(response.text, 'html.parser')
    except Exception as e:
        print(f"Error accessing {url}: {e}")
    return None

def extract_emails(text):

    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    return list(set(re.findall(email_pattern, text)))

def extract_phone_numbers(text):
    phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
    matches = re.findall(phone_pattern, text)
    # Filter: must have at least 10 digits
    valid_phones = [m for m in matches if len(re.sub(r'\D', '', m)) >= 10]
    return list(set(valid_phones))

def extract_social_links(soup):
    """Extracts social media profile links from <a> tags."""
    socials = {
        "Twitter/X": [],
        "LinkedIn": [],
        "Facebook": [],
        "Instagram": []
    }

    if not soup:
        return socials

    for link in soup.find_all('a', href=True):
        href = link['href'].lower()
        if "twitter.com" in href or "x.com" in href:
            socials["Twitter/X"].append(link['href'])
        elif "linkedin.com" in href:
            socials["LinkedIn"].append(link['href'])
        elif "facebook.com" in href:
            socials["Facebook"].append(link['href'])
        elif "instagram.com" in href:
            socials["Instagram"].append(link['href'])

    for key in socials:
        socials[key] = list(set(socials[key]))

    return socials

def extract_address(text):
    """Heuristic to find address-like patterns."""
    address_pattern = r'\d+\s[A-Za-z0-9\s,.-]+(?:Street|St|Avenue|Ave|Road|Rd|Lane|Ln|Boulevard|Blvd|Way|Dr|Drive|Plaza|Square)[A-Za-z0-9\s,.-]+(?:\d{5}|\d{4})?'
    match = re.search(address_pattern, text, re.IGNORECASE)
    if match:
        return match.group(0).strip()
    return "Not Found"

def find_contact_link(soup, base_url):
    """Finds the 'Contact Us' or 'About' page URL."""
    if not soup: return base_url

    keywords = ['contact', 'about', 'reach us', 'support', 'help', 'location']

    for link in soup.find_all('a', href=True):
        href = link['href']
        text = link.get_text().lower()

        if any(k in text or k in href.lower() for k in keywords):
            return urljoin(base_url, href)

    return base_url

data_list = []

print("🚀 Starting Crawl for 10 Websites...\n")

for site in WEBSITES:
    print(f"🔎 Processing: {site}")

    home_soup = get_soup(site)

    contact_url = find_contact_link(home_soup, site)

    if contact_url != site:
        print(f"   ↳ Switching to sub-page: {contact_url}")
        target_soup = get_soup(contact_url)
    else:
        target_soup = home_soup

    emails = "N/A"
    phones = "N/A"
    address = "N/A"
    social_text = {"Twitter/X": "N/A", "LinkedIn": "N/A", "Facebook": "N/A", "Instagram": "N/A"}

    if target_soup:
      
        text_content = target_soup.get_text(" ", strip=True)

        email_list = extract_emails(text_content)
        phone_list = extract_phone_numbers(text_content)
        if email_list: emails = ", ".join(email_list)
        if phone_list: phones = ", ".join(phone_list)

     
        address = extract_address(text_content)

    
        socials = extract_social_links(target_soup)
        for key, links in socials.items():
            if links:
                social_text[key] = ", ".join(links)


    data_list.append({
        "Website": site,
        "Contact URL": contact_url,
        "Emails": emails,
        "Phone Numbers": phones,
        "Address": address,
        "Twitter": social_text["Twitter/X"],
        "LinkedIn": social_text["LinkedIn"],
        "Facebook": social_text["Facebook"],
        "Instagram": social_text["Instagram"]
    })

    time.sleep(1.5)

print("\n saving data...")
df = pd.DataFrame(data_list)
filename = "enhanced_contact_data.xlsx"
df.to_excel(filename, index=False)
