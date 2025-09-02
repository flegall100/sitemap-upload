import requests
import pandas as pd
import logging
from datetime import datetime
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom.minidom import parseString
from requests.auth import HTTPDigestAuth
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import re
import os

# Create logs directory if it doesn't exist
if not os.path.exists('logs'):
    os.makedirs('logs')

# Configure logging
logging.basicConfig(
    filename='logs/sitemap_auto_wa.log',
    level=logging.INFO,
    format='%(asctime)s %(levelname)s:%(message)s',
    filemode='a'
)
logger = logging.getLogger()

def get_google_sheet_data(sheet_url, json_keyfile_path):
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = ServiceAccountCredentials.from_json_keyfile_name(json_keyfile_path, scope)
    client = gspread.authorize(creds)
    
    sheet = client.open_by_url(sheet_url).sheet1
    data = sheet.get_all_records()
    df = pd.DataFrame(data)
    return df

def is_non_canonical(url):
    non_canonical_patterns = [
        r"-BL/?$", r"-LPDA/?$", r"-IK/?$", r"-12/?$", r"-t/?$", r"-M/?$", r"-K/?$", r"-B/?$", r"-K2/?$", r"-K1/?$", 
        r"-50N/?$", r"-75F/?$", r"-475021-t/?$", r"-470144r/?$", r"-470101r/?$", r"-470135r/?$", r"-471410r/?$", 
        r"-470154-t/?$", r"-470145r/?$", r"-475021r/?$", r"-470154r/?$", r"-bl1/?$", r"-bl2/?$"
    ]
    
    for pattern in non_canonical_patterns:
        if re.search(pattern, url, re.IGNORECASE):
            logger.info(f"Filtering out non-canonical URL: {url} due to pattern: {pattern}")
            return True
    return False

def filter_out_non_canonical(items):
    filtered_items = []
    for item in items:
        url = item.get('custom_url', {}).get('url', item.get('url', ''))
        if is_non_canonical(url):
            logger.info(f"Excluding URL: {url}")
            continue
        filtered_items.append(item)
    return filtered_items

try:
    logger.info('Script started')

    headers = {
        'X-Auth-Token': 'bgbjbq669gwhyc7v7ass7hha1epbvfi',
        'Accept': 'application/json'
    }
    store_hash = 'bf3bb'

    def fetch_all_data(endpoint, extra_params=None):
        all_data = []
        page = 1
        params = {'page': page, 'limit': 250}
        if extra_params:
            params.update(extra_params)

        while True:
            url = f'https://api.bigcommerce.com/stores/{store_hash}{endpoint}'
            logger.info(f"Fetching data from: {url} with params: {params}")
            response = requests.get(url, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
            all_data.extend(data['data'])
            pagination = data['meta']['pagination']
            logger.info(f"Fetched page {page} of {pagination['total_pages']}")
            if pagination['current_page'] >= pagination['total_pages']:
                break
            page += 1
            params['page'] = page
        return all_data

    def fetch_all_data_v2(endpoint):
        all_data = []
        page = 1
        while True:
            url = f'https://api.bigcommerce.com/stores/{store_hash}{endpoint}?page={page}&limit=250'
            logger.info(f"Fetching data from: {url}")
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            data = response.json()
            if isinstance(data, list):
                logger.info(f"Fetched {len(data)} items from page {page}")
                all_data.extend(data)
                if len(data) < 250:
                    break
            else:
                logger.error(f"Unexpected response format: {data}")
                break
            page += 1
        return all_data

    def fetch_products():
        products = fetch_all_data('/v3/catalog/products')
        visible_products = [product for product in products if product.get('is_visible', True)]
        for product in visible_products:
            product['type'] = 'Product'
        logger.info(f"Fetched {len(visible_products)} visible products")
        return visible_products

    def fetch_categories():
        categories = fetch_all_data('/v3/catalog/categories')
        visible_categories = [category for category in categories if category.get('is_visible', True)]
        for category in visible_categories:
            category['type'] = 'Category'
        logger.info(f"Fetched {len(visible_categories)} visible categories")
        return visible_categories

    def fetch_pages():
        pages = fetch_all_data('/v3/content/pages')
        visible_pages = [page for page in pages if page.get('is_visible', True)]
        for page in visible_pages:
            page['type'] = 'Page'
        logger.info(f"Fetched {len(visible_pages)} visible pages")
        return visible_pages

    def fetch_blog_posts():
        blog_posts = fetch_all_data_v2('/v2/blog/posts')
        published_blog_posts = [post for post in blog_posts if post.get('is_published', True)]
        for post in published_blog_posts:
            post['type'] = 'Blog'
        logger.info(f"Fetched {len(published_blog_posts)} published blog posts")
        return published_blog_posts

    def fetch_brands():
        brands = fetch_all_data('/v3/catalog/brands')
        visible_brands = [brand for brand in brands if brand.get('is_visible', True)]
        for brand in visible_brands:
            brand['type'] = 'Brand'
        logger.info(f"Fetched {len(visible_brands)} visible brands")
        return visible_brands

    products = fetch_products()
    categories = fetch_categories()
    pages = fetch_pages()
    blog_posts = fetch_blog_posts()
    brands = fetch_brands()

    def extract_fields(items, columns, default_date):
        extracted_items = []
        for item in items:
            extracted_item = {}
            for col in columns:
                keys = col.split('.')
                value = item
                for key in keys:
                    value = value.get(key, '')
                    if not value:
                        break
                extracted_item[keys[-1]] = value
            # Format the date
            date_modified = item.get('date_modified', '')
            if item.get('type') == 'Blog':
                date_modified = item.get('published_date', {}).get('date', '')
            if not date_modified:
                date_modified = default_date
            else:
                # Handle different date formats
                try:
                    date_modified = datetime.strptime(date_modified.split('T')[0], '%Y-%m-%d').strftime('%Y-%m-%d')
                except ValueError:
                    date_modified = datetime.strptime(date_modified.split(' ')[0], '%Y-%m-%d').strftime('%Y-%m-%d')
            extracted_item['date_modified'] = date_modified
            extracted_item['type'] = item.get('type', '')
            extracted_items.append(extracted_item)
        return extracted_items

    product_columns = ['id', 'name', 'custom_url.url', 'sku']
    category_columns = ['id', 'name', 'custom_url.url']
    page_columns = ['id', 'name', 'url']
    blog_columns = ['id', 'title', 'url']
    brand_columns = ['id', 'name', 'custom_url.url']

    # Get the default date (current date)
    default_date = datetime.now().strftime('%Y-%m-%d')

    products_extracted = extract_fields(products, product_columns, default_date)
    categories_extracted = extract_fields(categories, category_columns, default_date)
    pages_extracted = extract_fields(pages, page_columns, default_date)
    blog_posts_extracted = extract_fields(blog_posts, blog_columns, default_date)
    brands_extracted = extract_fields(brands, brand_columns, default_date)

    all_items = products_extracted + categories_extracted + pages_extracted + blog_posts_extracted + brands_extracted

    logger.info(f"Total items to process: {len(all_items)}")

    # Fetch the mapping data from the Google Sheet
    sheet_url = 'https://docs.google.com/spreadsheets/d/1xlpfkU2tlMPX3q3yAYwBx5fFMauS_PfakhtSGGGZ3ec/edit#gid=0'
    json_keyfile_path = '/Users/fitzherbert/sitemap-automation-folder/sitemap-automation.json'  # Path to the JSON key file
    mapping_df = get_google_sheet_data(sheet_url, json_keyfile_path)

    # Create a dictionary for quick lookup
    us_to_ca_dict = {row['US URL']: row['CANADA URL'] for _, row in mapping_df.iterrows() if pd.notna(row['CANADA URL']) and row['CANADA URL'] != '#N/A'}

    # Perform final filtering to remove non-canonical URLs
    all_items = filter_out_non_canonical(all_items)

    def create_sitemap(items, default_date):
        base_url = 'https://www.wilsonamplifiers.com'
        urlset = Element('urlset', xmlns="http://www.sitemaps.org/schemas/sitemap/0.9", attrib={'xmlns:xhtml': "http://www.w3.org/1999/xhtml"})
        
        # Add homepage and its alternate link
        homepage_url = 'https://www.wilsonamplifiers.com/'
        url = SubElement(urlset, 'url')
        loc = SubElement(url, 'loc')
        loc.text = homepage_url
        lastmod = SubElement(url, 'lastmod')
        lastmod.text = default_date
        changefreq = SubElement(url, 'changefreq')
        changefreq.text = 'always'
        priority = SubElement(url, 'priority')
        priority.text = '1.0'
        SubElement(url, '{http://www.w3.org/1999/xhtml}link', rel='alternate', hreflang='en', href=homepage_url)
        SubElement(url, '{http://www.w3.org/1999/xhtml}link', rel='alternate', hreflang='en-ca', href='https://wilsonamplifiers.ca/')

        for item in items:
            us_url = f"{base_url}{item['url']}"
            
            url = SubElement(urlset, 'url')
            loc = SubElement(url, 'loc')
            loc.text = us_url
            lastmod = SubElement(url, 'lastmod')
            lastmod.text = item.get('date_modified', default_date)
            changefreq = SubElement(url, 'changefreq')
            changefreq.text = 'daily'
            priority = SubElement(url, 'priority')
            
            if item['type'] == 'Category':
                priority.text = '0.9'
            elif item['type'] == 'Product':
                priority.text = '0.8'
            elif item['type'] == 'Blog':
                priority.text = '0.7'
            elif item['type'] == 'Page' or item['type'] == 'Brand':
                priority.text = '0.6'
            else:
                priority.text = '0.5'

            # Add the US alternate link
            SubElement(url, '{http://www.w3.org/1999/xhtml}link', rel='alternate', hreflang='en', href=us_url)

            # Add the corresponding Canadian URL if available
            ca_url = us_to_ca_dict.get(us_url)
            if ca_url:
                SubElement(url, '{http://www.w3.org/1999/xhtml}link', rel='alternate', hreflang='en-ca', href=ca_url)

        xml_str = tostring(urlset, 'utf-8')
        pretty_xml_str = parseString(xml_str).toprettyxml(indent="  ")
        with open('/Users/fitzherbert/sitemap-automation-folder/sitemap.xml', 'w') as f:
            f.write(pretty_xml_str)
        logger.info("Sitemap created successfully")

    create_sitemap(all_items, default_date)
    logger.info("Sitemap creation process completed")

    # Convert to DataFrame
    df = pd.DataFrame(all_items)

    # Save to CSV
    csv_file_path = 'visible_pages.csv'
    df.to_csv(csv_file_path, index=False)

    # Save to Excel
    excel_file_path = 'visible_pages.xlsx'
    df.to_excel(excel_file_path, index=False)

    logger.info("CSV and Excel files created successfully")

    # Upload the sitemap to Cyberduck
    def upload_to_webdav(file_path, webdav_url, username, password):
        with open(file_path, 'rb') as file:
            response = requests.put(webdav_url, data=file, auth=HTTPDigestAuth(username, password))
            return response.status_code

    try:
        logger.info('Starting upload process')

        file_path = '/Users/fitzherbert/sitemap-automation-folder/sitemap.xml'
        webdav_url = 'https://store-bf3bb.mybigcommerce.com/dav/content/sitemaps/sitemap.xml'

        status_code = upload_to_webdav(file_path, webdav_url, 'fitzherbert.legall@silkworldwide.com', '3a79d8f1e44228f699a9a9ddf597758261bbd172')
        if status_code == 201 or status_code == 204:
            logger.info(f"Uploaded sitemap.xml successfully")
        else:
            logger.error(f"Failed to upload sitemap.xml with status code: {status_code}")

    except Exception as e:
        logger.error("An error occurred during the upload process", exc_info=True)

except Exception as e:
    logger.exception(f'An error occurred: {e}')