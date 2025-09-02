import requests
import pandas as pd
import logging
import os
from datetime import datetime

# Create logs directory if it doesn't exist
if not os.path.exists('logs'):
    os.makedirs('logs')

# Configure logging
logging.basicConfig(
    filename='logs/canadian_products.log',
    level=logging.INFO,
    format='%(asctime)s %(levelname)s:%(message)s',
    filemode='a'
)
logger = logging.getLogger()

def fetch_store_products(store_hash, auth_token, store_name):
    """Fetch products from a specific store"""
    headers = {
        'X-Auth-Token': auth_token,
        'Accept': 'application/json'
    }
    
    all_products = []
    page = 1
    
    while True:
        url = f'https://api.bigcommerce.com/stores/{store_hash}/v3/catalog/products'
        params = {'page': page, 'limit': 250}
        
        logger.info(f"Fetching {store_name} products page {page}")
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        
        data = response.json()
        products = data['data']
        
        # Extract only visible products with their SKU and name
        visible_products = [
            {
                'store': store_name,
                'sku': product['sku'],
                'name': product['name'],
                'is_visible': product['is_visible']
            }
            for product in products
        ]
        all_products.extend(visible_products)
        
        pagination = data['meta']['pagination']
        if pagination['current_page'] >= pagination['total_pages']:
            break
            
        page += 1
    
    return all_products

def main():
    try:
        logger.info("Starting product fetch process")
        
        # Store configurations
        stores = {
            'Signal Boosters CA': {
                'hash': 't0x1nqdnju',
                'token': 'cx5pjk77k6zf02p7pqqi6gr8me0eu5d'
            },
            'Wilson Amplifiers CA': {
                'hash': '69rntoui1q',
                'token': 'nk0euitu817r61svzxwxjo3rfekohw1'
            }
        }
        
        all_products = []
        
        # Fetch products from each store
        for store_name, config in stores.items():
            logger.info(f"Fetching products from {store_name}")
            store_products = fetch_store_products(config['hash'], config['token'], store_name)
            all_products.extend(store_products)
            logger.info(f"Found {len(store_products)} products in {store_name}")
        
        # Convert to DataFrame
        df = pd.DataFrame(all_products)
        
        # Filter visible products only
        df_visible = df[df['is_visible'] == True].copy()
        
        # Drop the is_visible column and sort by store and SKU
        df_visible = df_visible.drop('is_visible', axis=1).sort_values(['store', 'sku'])
        
        # Save to CSV
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'canadian_products_{timestamp}.csv'
        df_visible.to_csv(filename, index=False)
        
        logger.info(f"Successfully saved {len(df_visible)} products to {filename}")
        
        # Print summary
        print("\nProduct Count Summary:")
        print("----------------------")
        for store in df_visible['store'].unique():
            count = len(df_visible[df_visible['store'] == store])
            print(f"{store}: {count} products")
        print(f"Total: {len(df_visible)} products")
        print(f"\nResults saved to: {filename}")
        
    except Exception as e:
        logger.error(f"An error occurred: {str(e)}", exc_info=True)
        print(f"An error occurred. Check logs for details.")

if __name__ == "__main__":
    main() 