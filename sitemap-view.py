import xml.etree.ElementTree as ET

# Load the sitemap
tree = ET.parse('/mnt/data/sitemap.xml')
root = tree.getroot()

# Print the root tag and namespace
print(root.tag, root.attrib)

# Print out the first few entries to understand the structure
for url in root.findall('{http://www.sitemaps.org/schemas/sitemap/0.9}url')[:5]:
    loc = url.find('{http://www.sitemaps.org/schemas/sitemap/0.9}loc').text
    lastmod = url.find('{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod').text if url.find('{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod') is not None else 'N/A'
    changefreq = url.find('{http://www.sitemaps.org/schemas/sitemap/0.9}changefreq').text if url.find('{http://www.sitemaps.org/schemas/sitemap/0.9}changefreq') is not None else 'N/A'
    priority = url.find('{http://www.sitemaps.org/schemas/sitemap/0.9}priority').text if url.find('{http://www.sitemaps.org/schemas/sitemap/0.9}priority') is not None else 'N/A'
    print(f"URL: {loc}, Last Modified: {lastmod}, Change Frequency: {changefreq}, Priority: {priority}")
