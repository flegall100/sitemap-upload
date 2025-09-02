import os
import subprocess
import sys
from datetime import datetime

def run_sitemap_scripts():
    # Get the directory of the current script
    current_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Find all sitemap auto python files
    sitemap_files = [f for f in os.listdir(current_dir) 
                     if (f.startswith('sitemap-auto-') or f == 'sitemap-auto.py') 
                     and f.endswith('.py')]
    
    if not sitemap_files:
        print("No sitemap automation files found!")
        return
    
    print(f"Found {len(sitemap_files)} sitemap files to process:")
    for file in sitemap_files:
        print(f"- {file}")
    print("\n")
    
    # Process each file
    for file in sitemap_files:
        print(f"Running {file} at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        try:
            # Use sys.executable to ensure we use the same Python interpreter
            result = subprocess.run([sys.executable, file], 
                                 capture_output=True, 
                                 text=True)
            
            # Print output
            if result.stdout:
                print("Output:")
                print(result.stdout)
            
            # Print any errors
            if result.stderr:
                print("Errors:")
                print(result.stderr)
                
            print(f"Completed {file}\n")
            
        except Exception as e:
            print(f"Error running {file}: {str(e)}\n")

if __name__ == "__main__":
    run_sitemap_scripts() 