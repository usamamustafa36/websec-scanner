#!/usr/bin/env python3
"""
Quick DMS Testing Script
Simplified version for immediate testing
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
import time
import json
from pathlib import Path
import datetime

def test_dms_quick():
    """Quick DMS test"""
    
    print("🚀 Starting Quick DMS Test...")
    print("=" * 80)
    
    # Setup
    output_dir = Path("dms_quick_test")
    output_dir.mkdir(exist_ok=True)
    
    options = webdriver.ChromeOptions()
    options.add_argument('--start-maximized')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    
    print("📝 Initializing Chrome driver...")
    
    try:
        driver = webdriver.Chrome(options=options)
        wait = WebDriverWait(driver, 10)
        
        results = []
        
        # Test 1: Login
        print("\n🔐 TEST 1: Login")
        print("-" * 80)
        try:
            driver.get("https://dms-aug.stg.guyana2030.net/")
            driver.save_screenshot(str(output_dir / "01_login_page.png"))
            print("✅ Loaded login page")
            
            email_field = wait.until(EC.presence_of_element_located((By.NAME, "email")))
            email_field.send_keys("the_superadmin@yopmail.com")
            print("✅ Entered email")
            
            password_field = driver.find_element(By.NAME, "password")
            password_field.send_keys("1234567890")
            print("✅ Entered password")
            
            driver.save_screenshot(str(output_dir / "02_credentials_filled.png"))
            
            password_field.send_keys(Keys.RETURN)
            time.sleep(3)
            
            driver.save_screenshot(str(output_dir / "03_after_login.png"))
            
            current_url = driver.current_url
            print(f"✅ Current URL: {current_url}")
            
            if "dashboard" in current_url.lower():
                print("✅ LOGIN SUCCESS - Redirected to dashboard")
                results.append({"test": "Login", "status": "PASS"})
            else:
                print("⚠️  Login might have issues - URL doesn't contain 'dashboard'")
                results.append({"test": "Login", "status": "WARNING"})
                
        except Exception as e:
            print(f"❌ LOGIN ERROR: {e}")
            results.append({"test": "Login", "status": "FAIL", "error": str(e)})
            driver.save_screenshot(str(output_dir / "error_login.png"))
            
        # Test 2: Discover Features
        print("\n🔍 TEST 2: Feature Discovery")
        print("-" * 80)
        try:
            # Try to find navigation elements
            nav_items = driver.find_elements(By.CSS_SELECTOR, "nav a, .sidebar a, .menu a, [role='navigation'] a")
            
            features = []
            for item in nav_items:
                try:
                    text = item.text.strip()
                    href = item.get_attribute('href')
                    if text and href:
                        features.append({"name": text, "url": href})
                except:
                    continue
                    
            print(f"✅ Found {len(features)} features:")
            for f in features:
                print(f"   - {f['name']}: {f['url']}")
                
            driver.save_screenshot(str(output_dir / "04_features_discovered.png"))
            results.append({"test": "Feature Discovery", "status": "PASS", "features_count": len(features)})
            
        except Exception as e:
            print(f"❌ DISCOVERY ERROR: {e}")
            results.append({"test": "Feature Discovery", "status": "FAIL", "error": str(e)})
            
        # Test 3: Check Page Source
        print("\n📄 TEST 3: Page Content Analysis")
        print("-" * 80)
        try:
            page_source = driver.page_source
            
            # Look for common DMS elements
            keywords = ["document", "upload", "file", "folder", "user", "admin", "dashboard", "settings"]
            found_keywords = [kw for kw in keywords if kw.lower() in page_source.lower()]
            
            print(f"✅ Found keywords in page: {', '.join(found_keywords)}")
            results.append({"test": "Page Content", "status": "PASS", "keywords": found_keywords})
            
        except Exception as e:
            print(f"❌ CONTENT ANALYSIS ERROR: {e}")
            results.append({"test": "Page Content", "status": "FAIL", "error": str(e)})
            
        # Test 4: Check Forms
        print("\n📝 TEST 4: Form Elements")
        print("-" * 80)
        try:
            forms = driver.find_elements(By.TAG_NAME, "form")
            inputs = driver.find_elements(By.TAG_NAME, "input")
            buttons = driver.find_elements(By.TAG_NAME, "button")
            
            print(f"✅ Found {len(forms)} forms")
            print(f"✅ Found {len(inputs)} input fields")
            print(f"✅ Found {len(buttons)} buttons")
            
            results.append({
                "test": "Form Elements",
                "status": "PASS",
                "forms": len(forms),
                "inputs": len(inputs),
                "buttons": len(buttons)
            })
            
        except Exception as e:
            print(f"❌ FORM ANALYSIS ERROR: {e}")
            results.append({"test": "Form Elements", "status": "FAIL", "error": str(e)})
            
        # Test 5: Network Security Headers
        print("\n🔒 TEST 5: Security Headers")
        print("-" * 80)
        try:
            import requests
            response = requests.get("https://dms-aug.stg.guyana2030.net/")
            headers = response.headers
            
            security_headers = {
                'X-Frame-Options': headers.get('X-Frame-Options', 'MISSING'),
                'X-Content-Type-Options': headers.get('X-Content-Type-Options', 'MISSING'),
                'Strict-Transport-Security': headers.get('Strict-Transport-Security', 'MISSING'),
                'Content-Security-Policy': headers.get('Content-Security-Policy', 'MISSING'),
            }
            
            for header, value in security_headers.items():
                if value == 'MISSING':
                    print(f"❌ {header}: MISSING")
                else:
                    print(f"✅ {header}: {value}")
                    
            results.append({"test": "Security Headers", "status": "PASS", "headers": security_headers})
            
        except Exception as e:
            print(f"❌ SECURITY HEADERS ERROR: {e}")
            results.append({"test": "Security Headers", "status": "FAIL", "error": str(e)})
            
        # Save results
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = output_dir / f"test_results_{timestamp}.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
            
        # Summary
        print("\n" + "=" * 80)
        print("📊 TEST SUMMARY")
        print("=" * 80)
        
        passed = len([r for r in results if r.get('status') == 'PASS'])
        failed = len([r for r in results if r.get('status') == 'FAIL'])
        warnings = len([r for r in results if r.get('status') == 'WARNING'])
        
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(f"⚠️  Warnings: {warnings}")
        print(f"\n📁 Results saved to: {results_file}")
        print(f"📸 Screenshots saved to: {output_dir}")
        
        print("\n" + "=" * 80)
        print("✅ QUICK TEST COMPLETE!")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        try:
            driver.quit()
        except:
            pass

if __name__ == '__main__':
    test_dms_quick()
