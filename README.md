# 📈 PriceScraper: Gold and Dollar Price Scraper from TGJU

This project is a Python script that uses **Selenium** to extract historical price data for **18-Karat Gram Gold** and the **US Dollar (Rial/Toman)** from the Iranian financial data website, [**TGJU** (www.tgju.org)](https://www.tgju.org/).

The script is designed to be **resumable**, ensuring it only retrieves *new* records since its last execution and appends them to the existing data files.

## 🌟 Features

* **Historical Data Extraction:** Capable of navigating and extracting past daily price records.
* **Resumable Scraping:** By saving the last extracted date in state files (`*_state.json`), it prevents redundant scraping of existing data.
* **Incremental Storage:** Data is saved periodically and immediately after scraping each page, minimizing data loss in case of an error.
* **Structured Output:** Extracted data is stored in **JSON** format.
* **Headless Execution:** Uses Chrome in headless mode (without a UI), which is suitable for servers or background execution.

## 🛠️ Prerequisites

To run this script, you need the following:

1.  **Python 3** (3.8 or higher is recommended).
2.  **Chrome Browser** installed on your system.
3.  **Chrome WebDriver** compatible with your browser version.

### Python Library Installation

Install all Python dependencies using `pip`:

```bash
pip install selenium
Chrome WebDriver SetupThe script expects the chromedriver executable to be present in a specific path.Download ChromeDriver: Download the appropriate version for your operating system and Chrome version from the official ChromeDriver testing dashboard.Place the File: Place the downloaded chromedriver file within the following structure next to main.py (this path is the default for macOS ARM64 systems as configured in the code):/
├── main.py
└── chromedriver-mac-arm64/
    └── chromedriver
Note: If you are using a different OS or architecture, you must correctly modify the path in the setup_driver method:Python# Inside the setup_driver method
chrome_driver_path = os.path.join(os.getcwd(), "your-driver-folder-name", "chromedriver-file-name") 
🚀 How to RunExecute the script from the command line:Bashpython main.py
Output FilesUpon successful execution, four files will be created in the same directory:FileDescriptiondollar_prices.jsonHistorical price data for the Dollar.gold_prices.jsonHistorical price data for 18-karat gram Gold.dollar_state.jsonStores the last Gregorian date successfully scraped for the Dollar.gold_state.jsonStores the last Gregorian date successfully scraped for Gold.⚙️ Data Structure (JSON)Each record in the JSON files has the following 
structure:
JSON{
  "opening": "Opening price",
  "lowest": "Lowest price of the day",
  "highest": "Highest price of the day",
  "closing": "Closing price",
  "change_amount": "Change amount compared to the previous day",
  "change_percent": "Percentage change compared to the previous day",
  "gregorian_date": "Gregorian date (YYYY/MM/DD)",
  "shamsi_date": "Shamsi (Jalali) date"
}
Note: All price and change values are stored as Strings and are comma-free. You must convert them to a numeric type (like float or int) for any calculations.⚠️ Error Handling and StabilityThe script includes mechanisms to handle common scraping issues:Timeout: If a page fails to load within the defined time, a TimeoutException will be raised.Parsing Errors: If the HTML table structure changes on the source website, the parse_row method may fail, requiring an update to the script.Driver Shutdown: The Chrome driver is guaranteed to quit in the finally block of the run method, preventing lingering background processes.