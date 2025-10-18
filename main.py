import json
import os
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

class PriceScraper:
    def setup_driver(self):
        """راه‌اندازی Chrome WebDriver"""
        chrome_driver_path = os.path.join(os.getcwd(), "chromedriver-mac-arm64", "chromedriver")
        
        options = webdriver.ChromeOptions()
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36')
        
        service = Service(executable_path=chrome_driver_path)
        self.driver = webdriver.Chrome(service=service, options=options)
        self.driver.implicitly_wait(10)
    
    
    def __init__(self, asset_type):
        """
        asset_type: "dollar" or "gold"
        """
        self.asset_type = asset_type
        
        # تنظیمات بر اساس نوع دارایی
        if asset_type == "dollar":
            self.url = "https://www.tgju.org/profile/price_dollar_rl/history"
            self.data_file = "dollar_prices.json"
            self.state_file = "dollar_state.json"
            self.asset_name = "دلار"
        elif asset_type == "gold":
            self.url = "https://www.tgju.org/profile/geram18/history"
            self.data_file = "gold_prices.json"
            self.state_file = "gold_state.json"
            self.asset_name = "طلا"
        else:
            raise ValueError("asset_type باید 'dollar' یا 'gold' باشد")
        
        self.driver = None
        
        
    def load_existing_data(self):
        """بارگذاری داده‌های موجود"""
        if os.path.exists(self.data_file):
            with open(self.data_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def load_state(self):
        """بارگذاری آخرین تاریخ استخراج شده"""
        if os.path.exists(self.state_file):
            with open(self.state_file, 'r', encoding='utf-8') as f:
                state = json.load(f)
                return state.get('last_gregorian_date', None)
        return None
    
    def save_state(self, last_date):
        """ذخیره آخرین تاریخ استخراج شده"""
        with open(self.state_file, 'w', encoding='utf-8') as f:
            json.dump({
                'last_gregorian_date': last_date,
                'asset_type': self.asset_type,
                'last_update': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }, f, ensure_ascii=False, indent=2)
    
    def save_data(self, data):
        """ذخیره داده‌ها در فایل JSON"""
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"💾 {len(data)} رکورد در {self.data_file} ذخیره شد")
    
    def parse_row(self, row):
        """استخراج اطلاعات از یک ردیف جدول"""
        try:
            cells = row.find_elements(By.TAG_NAME, "td")
            if len(cells) < 8:
                return None
            
            # استخراج داده‌ها از سلول‌ها
            opening = cells[0].text.strip().replace(',', '')
            lowest = cells[1].text.strip().replace(',', '')
            highest = cells[2].text.strip().replace(',', '')
            closing = cells[3].text.strip().replace(',', '')
            
            # میزان تغییر (حذف سمبل‌های اضافی)
            change_amount = cells[4].text.strip().replace(',', '').replace('−', '-')
            
            # درصد تغییر (حذف % و سمبل‌های اضافی)
            change_percent = cells[5].text.strip().replace('%', '').replace('−', '-')
            
            gregorian_date = cells[6].text.strip()
            shamsi_date = cells[7].text.strip()
            
            return {
                'opening': opening,
                'lowest': lowest,
                'highest': highest,
                'closing': closing,
                'change_amount': change_amount,
                'change_percent': change_percent,
                'gregorian_date': gregorian_date,
                'shamsi_date': shamsi_date
            }
        except Exception as e:
            print(f"خطا در پردازش ردیف: {e}")
            return None
    
    def scrape_current_page(self):
        """استخراج داده‌های صفحه فعلی"""
        try:
            # انتظار برای بارگذاری جدول
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.ID, "table-list"))
            )
            
            time.sleep(2)  # تاخیر اضافی برای اطمینان از بارگذاری کامل
            
            tbody = self.driver.find_element(By.ID, "table-list")
            rows = tbody.find_elements(By.TAG_NAME, "tr")
            
            page_data = []
            for row in rows:
                data = self.parse_row(row)
                if data:
                    page_data.append(data)
            
            return page_data
        except Exception as e:
            print(f"خطا در استخراج صفحه: {e}")
            return []
    
    def has_next_page(self):
        """بررسی وجود صفحه بعدی"""
        try:
            next_button = self.driver.find_element(By.ID, "DataTables_Table_0_next")
            return "disabled" not in next_button.get_attribute("class")
        except:
            return False
    
    def click_next_page(self):
        """کلیک روی دکمه صفحه بعدی"""
        try:
            next_button = self.driver.find_element(By.ID, "DataTables_Table_0_next")
            self.driver.execute_script("arguments[0].click();", next_button)
            time.sleep(3)  # انتظار برای بارگذاری صفحه جدید
            return True
        except Exception as e:
            print(f"خطا در کلیک روی صفحه بعدی: {e}")
            return False
    
    def should_continue(self, current_date, last_scraped_date):
        """بررسی اینکه آیا باید به استخراج ادامه دهیم یا نه"""
        if not last_scraped_date:
            return True
        
        try:
            # تبدیل تاریخ‌ها به فرمت datetime برای مقایسه
            current = datetime.strptime(current_date, "%Y/%m/%d")
            last = datetime.strptime(last_scraped_date, "%Y/%m/%d")
            return current > last
        except:
            return True
    
    def run(self):
        """اجرای اصلی اسکریپت"""
        print(f"\n{'='*60}")
        print(f"🚀 شروع استخراج داده‌های قیمت {self.asset_name}")
        print(f"{'='*60}")
        print(f"📍 URL: {self.url}")
        print(f"📁 فایل خروجی: {self.data_file}")
        
        success = False
        new_records_count = 0
        
        try:
            # راه‌اندازی درایور
            self.setup_driver()
            
            # بارگذاری داده‌های موجود و آخرین تاریخ
            existing_data = self.load_existing_data()
            last_scraped_date = self.load_state()
            
            if last_scraped_date:
                print(f"📅 آخرین تاریخ استخراج شده: {last_scraped_date}")
            else:
                print("📅 اولین بار استخراج انجام می‌شود")
            
            # باز کردن صفحه
            self.driver.get(self.url)
            time.sleep(5)  # انتظار برای بارگذاری کامل صفحه
            
            all_new_data = []
            page_num = 1
            should_stop = False
            total_new_records = 0
            
            while True:
                print(f"\n📄 در حال پردازش صفحه {page_num}...")
                
                # استخراج داده‌های صفحه فعلی
                page_data = self.scrape_current_page()
                
                if not page_data:
                    print("⚠️  هیچ داده‌ای در این صفحه یافت نشد")
                    break
                
                print(f"✓ {len(page_data)} رکورد استخراج شد")
                
                # بررسی تاریخ‌ها و افزودن داده‌های جدید
                page_new_data = []
                for item in page_data:
                    if not self.should_continue(item['gregorian_date'], last_scraped_date):
                        print(f"🛑 به تاریخ قبلی رسیدیم: {item['gregorian_date']}")
                        should_stop = True
                        break
                    page_new_data.append(item)
                
                # اگر داده جدید در این صفحه داریم، بلافاصله ذخیره کن
                if page_new_data:
                    all_new_data.extend(page_new_data)
                    
                    # حذف تکراری‌ها بر اساس تاریخ میلادی
                    existing_dates = {item['gregorian_date'] for item in existing_data}
                    unique_new_data = [item for item in all_new_data if item['gregorian_date'] not in existing_dates]
                    
                    # افزودن داده‌های جدید به ابتدای لیست
                    combined_data = unique_new_data + existing_data
                    
                    # ذخیره فوری داده‌ها
                    self.save_data(combined_data)
                    total_new_records = len(unique_new_data)
                    
                    # به‌روزرسانی آخرین تاریخ
                    if unique_new_data:
                        latest_date = unique_new_data[0]['gregorian_date']
                        self.save_state(latest_date)
                    
                    print(f"💾 {len(page_new_data)} رکورد جدید ذخیره شد (مجموع: {total_new_records})")
                
                if should_stop:
                    break
                
                # بررسی وجود صفحه بعدی
                if not self.has_next_page():
                    print("✓ به آخرین صفحه رسیدیم")
                    break
                
                # رفتن به صفحه بعدی
                if not self.click_next_page():
                    break
                
                page_num += 1
            
            # گزارش نهایی
            if total_new_records > 0:
                print(f"\n✅ استخراج {self.asset_name} کامل شد! مجموع {total_new_records} رکورد جدید اضافه شد")
                if all_new_data:
                    print(f"📅 آخرین تاریخ: {all_new_data[0]['gregorian_date']}")
                success = True
                new_records_count = total_new_records
            else:
                print(f"\n✅ استخراج {self.asset_name} کامل شد! داده جدیدی برای افزودن وجود ندارد")
                success = True
            
        except Exception as e:
            print(f"\n❌ خطا در استخراج {self.asset_name}: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            if self.driver:
                self.driver.quit()
                print(f"👋 درایور {self.asset_name} بسته شد")
        
        return success, new_records_count


def main():
    """تابع اصلی برای اجرای ترتیبی اسکریپت"""
    print("\n" + "="*60)
    print("🎯 استخراج خودکار قیمت‌ها به ترتیب: طلا → دلار")
    print("="*60)
    
    total_gold = 0
    total_dollar = 0
    
    # مرحله 1: استخراج طلا
    print("\n🥇 مرحله 1: استخراج قیمت طلا")
    gold_scraper = PriceScraper(asset_type="gold")
    gold_success, gold_new = gold_scraper.run()
    total_gold = gold_new
    
    if gold_success:
        print("\n✅ استخراج طلا با موفقیت انجام شد!")
        time.sleep(3)  # تاخیر بین دو استخراج
        
        # مرحله 2: استخراج دلار
        print("\n💵 مرحله 2: استخراج قیمت دلار")
        dollar_scraper = PriceScraper(asset_type="dollar")
        dollar_success, dollar_new = dollar_scraper.run()
        total_dollar = dollar_new
        
        if dollar_success:
            print("\n✅ استخراج دلار با موفقیت انجام شد!")
    else:
        print("\n❌ خطا در استخراج طلا! فرآیند متوقف شد.")
        return
    
    # گزارش نهایی
    print("\n" + "="*60)
    print("📊 گزارش نهایی")
    print("="*60)
    print(f"🥇 طلا: {total_gold} رکورد جدید")
    print(f"💵 دلار: {total_dollar} رکورد جدید")
    print(f"📦 مجموع: {total_gold + total_dollar} رکورد جدید")
    print("="*60)
    print("\n✨ فرآیند کامل شد!")


if __name__ == "__main__":
    main()