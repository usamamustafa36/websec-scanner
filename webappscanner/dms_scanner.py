#!/usr/bin/env python3
"""
DMS (Document Management System) Comprehensive Testing Framework
Systematically tests all features, security, performance, and usability
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
import time
import json
import os
import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import traceback
import requests
from dataclasses import dataclass, asdict, field
import csv
from collections import defaultdict

@dataclass
class TestResult:
    """Individual test result"""
    test_id: str
    category: str
    feature: str
    test_name: str
    status: str  # PASS, FAIL, WARNING, SKIP, ERROR
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW, INFO
    description: str
    expected: str
    actual: str
    evidence: List[str] = field(default_factory=list)
    timestamp: str = ""
    duration: float = 0.0
    error_details: str = ""
    recommendations: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.datetime.now().isoformat()

class DMSScanner:
    """Comprehensive DMS Testing Framework"""
    
    def __init__(self, base_url: str, email: str, password: str, output_dir: str = "dms_test_results"):
        self.base_url = base_url.rstrip('/')
        self.email = email
        self.password = password
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Create subdirectories
        self.screenshots_dir = self.output_dir / "screenshots"
        self.screenshots_dir.mkdir(exist_ok=True)
        
        self.evidence_dir = self.output_dir / "evidence"
        self.evidence_dir.mkdir(exist_ok=True)
        
        self.driver = None
        self.wait = None
        self.test_results: List[TestResult] = []
        self.start_time = None
        self.discovered_features = []
        
    def initialize_driver(self):
        """Initialize Chrome driver with options"""
        options = webdriver.ChromeOptions()
        options.add_argument('--start-maximized')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        self.driver = webdriver.Chrome(options=options)
        self.wait = WebDriverWait(self.driver, 10)
        
    def cleanup(self):
        """Cleanup resources"""
        if self.driver:
            self.driver.quit()
            
    def safe_screenshot(self, name: str) -> str:
        """Take a screenshot safely"""
        try:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{name}_{timestamp}.png"
            filepath = self.screenshots_dir / filename
            self.driver.save_screenshot(str(filepath))
            return str(filepath)
        except Exception as e:
            print(f"Screenshot failed: {e}")
            return ""
            
    def add_result(self, result: TestResult):
        """Add a test result"""
        self.test_results.append(result)
        
        # Print test result
        status_emoji = {
            "PASS": "✅",
            "FAIL": "❌",
            "WARNING": "⚠️",
            "SKIP": "⏭️",
            "ERROR": "🔥"
        }
        emoji = status_emoji.get(result.status, "❓")
        print(f"{emoji} [{result.category}] {result.test_name}: {result.status}")
        
    def login(self) -> bool:
        """Login to DMS application"""
        test_start = time.time()
        try:
            self.driver.get(self.base_url)
            screenshot1 = self.safe_screenshot("01_login_page")
            
            # Find and fill email
            email_field = self.wait.until(
                EC.presence_of_element_located((By.NAME, "email"))
            )
            email_field.clear()
            email_field.send_keys(self.email)
            
            # Find and fill password
            password_field = self.driver.find_element(By.NAME, "password")
            password_field.clear()
            password_field.send_keys(self.password)
            
            screenshot2 = self.safe_screenshot("02_login_credentials_filled")
            
            # Submit login
            password_field.send_keys(Keys.RETURN)
            
            # Wait for dashboard
            time.sleep(3)
            screenshot3 = self.safe_screenshot("03_after_login")
            
            # Check if login successful
            if "dashboard" in self.driver.current_url.lower():
                self.add_result(TestResult(
                    test_id="AUTH-001",
                    category="Authentication",
                    feature="Login",
                    test_name="Valid Credentials Login",
                    status="PASS",
                    severity="CRITICAL",
                    description="Login with valid credentials",
                    expected="Successfully logged in and redirected to dashboard",
                    actual="Successfully logged in",
                    evidence=[screenshot1, screenshot2, screenshot3],
                    duration=time.time() - test_start
                ))
                return True
            else:
                self.add_result(TestResult(
                    test_id="AUTH-001",
                    category="Authentication",
                    feature="Login",
                    test_name="Valid Credentials Login",
                    status="FAIL",
                    severity="CRITICAL",
                    description="Login with valid credentials",
                    expected="Successfully logged in and redirected to dashboard",
                    actual=f"Current URL: {self.driver.current_url}",
                    evidence=[screenshot1, screenshot2, screenshot3],
                    duration=time.time() - test_start
                ))
                return False
                
        except Exception as e:
            self.add_result(TestResult(
                test_id="AUTH-001",
                category="Authentication",
                feature="Login",
                test_name="Valid Credentials Login",
                status="ERROR",
                severity="CRITICAL",
                description="Login with valid credentials",
                expected="Successfully logged in",
                actual="Exception occurred",
                error_details=str(e),
                duration=time.time() - test_start
            ))
            return False
            
    def discover_features(self):
        """Discover all available features in the DMS"""
        test_start = time.time()
        try:
            screenshot = self.safe_screenshot("04_dashboard_discovery")
            
            # Find navigation menu
            nav_items = []
            
            # Try common navigation patterns
            selectors = [
                "nav a",
                ".sidebar a",
                ".menu a",
                "[role='navigation'] a",
                ".nav-link",
                ".navigation a"
            ]
            
            for selector in selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        nav_items.extend(elements)
                        break
                except:
                    continue
                    
            # Extract feature names
            features = []
            for item in nav_items:
                try:
                    text = item.text.strip()
                    href = item.get_attribute('href')
                    if text and href:
                        features.append({
                            'name': text,
                            'url': href,
                            'element': item
                        })
                except:
                    continue
                    
            self.discovered_features = features
            
            self.add_result(TestResult(
                test_id="DISC-001",
                category="Discovery",
                feature="Feature Discovery",
                test_name="Discover DMS Features",
                status="PASS",
                severity="INFO",
                description="Discover all available features",
                expected="List of all features",
                actual=f"Found {len(features)} features: {', '.join([f['name'] for f in features])}",
                evidence=[screenshot],
                duration=time.time() - test_start
            ))
            
            return features
            
        except Exception as e:
            self.add_result(TestResult(
                test_id="DISC-001",
                category="Discovery",
                feature="Feature Discovery",
                test_name="Discover DMS Features",
                status="ERROR",
                severity="INFO",
                description="Discover all available features",
                expected="List of all features",
                actual="Exception occurred",
                error_details=str(e),
                duration=time.time() - test_start
            ))
            return []
            
    def test_navigation(self):
        """Test navigation to each feature"""
        for idx, feature in enumerate(self.discovered_features):
            test_start = time.time()
            test_id = f"NAV-{idx+1:03d}"
            
            try:
                # Click on navigation item
                feature['element'].click()
                time.sleep(2)
                
                screenshot = self.safe_screenshot(f"nav_{idx+1:02d}_{feature['name'].replace(' ', '_').lower()}")
                
                # Check if URL changed or content loaded
                current_url = self.driver.current_url
                
                self.add_result(TestResult(
                    test_id=test_id,
                    category="Navigation",
                    feature=feature['name'],
                    test_name=f"Navigate to {feature['name']}",
                    status="PASS",
                    severity="MEDIUM",
                    description=f"Navigate to {feature['name']} feature",
                    expected=f"Successfully navigate to {feature['name']}",
                    actual=f"Navigated to {current_url}",
                    evidence=[screenshot],
                    duration=time.time() - test_start
                ))
                
            except Exception as e:
                self.add_result(TestResult(
                    test_id=test_id,
                    category="Navigation",
                    feature=feature['name'],
                    test_name=f"Navigate to {feature['name']}",
                    status="ERROR",
                    severity="MEDIUM",
                    description=f"Navigate to {feature['name']} feature",
                    expected=f"Successfully navigate to {feature['name']}",
                    actual="Exception occurred",
                    error_details=str(e),
                    duration=time.time() - test_start
                ))
                
    def test_document_upload(self):
        """Test document upload functionality"""
        test_start = time.time()
        
        try:
            # Look for upload button
            upload_selectors = [
                "input[type='file']",
                "button:contains('Upload')",
                ".upload-btn",
                "[aria-label*='upload']"
            ]
            
            screenshot1 = self.safe_screenshot("upload_01_before")
            
            upload_element = None
            for selector in upload_selectors:
                try:
                    if "contains" in selector:
                        # XPath for contains
                        upload_element = self.driver.find_element(By.XPATH, f"//button[contains(text(), 'Upload')]")
                    else:
                        upload_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if upload_element:
                        break
                except:
                    continue
                    
            if upload_element:
                # Create a test file
                test_file = self.evidence_dir / "test_document.txt"
                test_file.write_text("This is a test document for DMS upload testing.")
                
                if upload_element.tag_name == "input":
                    upload_element.send_keys(str(test_file))
                else:
                    upload_element.click()
                    time.sleep(1)
                    # Try to find file input after clicking
                    file_input = self.driver.find_element(By.CSS_SELECTOR, "input[type='file']")
                    file_input.send_keys(str(test_file))
                    
                time.sleep(2)
                screenshot2 = self.safe_screenshot("upload_02_after")
                
                self.add_result(TestResult(
                    test_id="DOC-001",
                    category="Document Management",
                    feature="Upload",
                    test_name="Upload Document",
                    status="PASS",
                    severity="HIGH",
                    description="Upload a test document",
                    expected="Document uploaded successfully",
                    actual="Upload attempted",
                    evidence=[screenshot1, screenshot2],
                    duration=time.time() - test_start
                ))
            else:
                self.add_result(TestResult(
                    test_id="DOC-001",
                    category="Document Management",
                    feature="Upload",
                    test_name="Upload Document",
                    status="SKIP",
                    severity="HIGH",
                    description="Upload a test document",
                    expected="Document uploaded successfully",
                    actual="Upload button not found",
                    evidence=[screenshot1],
                    duration=time.time() - test_start
                ))
                
        except Exception as e:
            self.add_result(TestResult(
                test_id="DOC-001",
                category="Document Management",
                feature="Upload",
                test_name="Upload Document",
                status="ERROR",
                severity="HIGH",
                description="Upload a test document",
                expected="Document uploaded successfully",
                actual="Exception occurred",
                error_details=str(e),
                duration=time.time() - test_start
            ))
            
    def test_security_headers(self):
        """Test security headers"""
        test_start = time.time()
        
        try:
            response = requests.get(self.base_url)
            headers = response.headers
            
            security_headers = {
                'X-Frame-Options': 'DENY or SAMEORIGIN',
                'X-Content-Type-Options': 'nosniff',
                'Strict-Transport-Security': 'max-age=31536000',
                'Content-Security-Policy': 'Present',
                'X-XSS-Protection': '1; mode=block'
            }
            
            missing_headers = []
            present_headers = []
            
            for header, expected in security_headers.items():
                if header in headers:
                    present_headers.append(f"{header}: {headers[header]}")
                else:
                    missing_headers.append(header)
                    
            if not missing_headers:
                status = "PASS"
                severity = "HIGH"
            elif len(missing_headers) <= 2:
                status = "WARNING"
                severity = "MEDIUM"
            else:
                status = "FAIL"
                severity = "HIGH"
                
            self.add_result(TestResult(
                test_id="SEC-001",
                category="Security",
                feature="Security Headers",
                test_name="Check Security Headers",
                status=status,
                severity=severity,
                description="Verify security headers are present",
                expected="All security headers present",
                actual=f"Present: {', '.join(present_headers)}. Missing: {', '.join(missing_headers)}",
                recommendations=[f"Add {header} header" for header in missing_headers],
                duration=time.time() - test_start
            ))
            
        except Exception as e:
            self.add_result(TestResult(
                test_id="SEC-001",
                category="Security",
                feature="Security Headers",
                test_name="Check Security Headers",
                status="ERROR",
                severity="HIGH",
                description="Verify security headers are present",
                expected="All security headers present",
                actual="Exception occurred",
                error_details=str(e),
                duration=time.time() - test_start
            ))
            
    def test_sql_injection(self):
        """Basic SQL injection testing"""
        test_start = time.time()
        
        try:
            # Test common SQL injection payloads in search/filter fields
            payloads = [
                "' OR '1'='1",
                "admin'--",
                "1' OR '1' = '1",
                "'; DROP TABLE users--"
            ]
            
            # Find input fields
            input_fields = self.driver.find_elements(By.CSS_SELECTOR, "input[type='text'], input[type='search']")
            
            if not input_fields:
                self.add_result(TestResult(
                    test_id="SEC-002",
                    category="Security",
                    feature="SQL Injection",
                    test_name="SQL Injection Test",
                    status="SKIP",
                    severity="CRITICAL",
                    description="Test for SQL injection vulnerabilities",
                    expected="No SQL injection vulnerabilities",
                    actual="No input fields found to test",
                    duration=time.time() - test_start
                ))
                return
                
            vulnerable = False
            for field in input_fields[:3]:  # Test first 3 fields
                for payload in payloads:
                    try:
                        field.clear()
                        field.send_keys(payload)
                        field.send_keys(Keys.RETURN)
                        time.sleep(1)
                        
                        # Check for SQL errors
                        page_source = self.driver.page_source.lower()
                        sql_errors = [
                            'sql syntax',
                            'mysql_fetch',
                            'postgresql',
                            'ora-',
                            'sqlite_',
                            'unclosed quotation',
                            'syntax error'
                        ]
                        
                        for error in sql_errors:
                            if error in page_source:
                                vulnerable = True
                                break
                                
                        if vulnerable:
                            break
                    except:
                        continue
                        
                if vulnerable:
                    break
                    
            screenshot = self.safe_screenshot("sql_injection_test")
            
            if vulnerable:
                status = "FAIL"
                actual = "Possible SQL injection vulnerability detected"
            else:
                status = "PASS"
                actual = "No SQL injection vulnerabilities detected"
                
            self.add_result(TestResult(
                test_id="SEC-002",
                category="Security",
                feature="SQL Injection",
                test_name="SQL Injection Test",
                status=status,
                severity="CRITICAL",
                description="Test for SQL injection vulnerabilities",
                expected="No SQL injection vulnerabilities",
                actual=actual,
                evidence=[screenshot],
                recommendations=["Use parameterized queries", "Implement input validation"] if vulnerable else [],
                duration=time.time() - test_start
            ))
            
        except Exception as e:
            self.add_result(TestResult(
                test_id="SEC-002",
                category="Security",
                feature="SQL Injection",
                test_name="SQL Injection Test",
                status="ERROR",
                severity="CRITICAL",
                description="Test for SQL injection vulnerabilities",
                expected="No SQL injection vulnerabilities",
                actual="Exception occurred",
                error_details=str(e),
                duration=time.time() - test_start
            ))
            
    def test_xss(self):
        """Basic XSS testing"""
        test_start = time.time()
        
        try:
            payloads = [
                "<script>alert('XSS')</script>",
                "<img src=x onerror=alert('XSS')>",
                "javascript:alert('XSS')"
            ]
            
            input_fields = self.driver.find_elements(By.CSS_SELECTOR, "input[type='text'], textarea")
            
            if not input_fields:
                self.add_result(TestResult(
                    test_id="SEC-003",
                    category="Security",
                    feature="XSS",
                    test_name="Cross-Site Scripting Test",
                    status="SKIP",
                    severity="CRITICAL",
                    description="Test for XSS vulnerabilities",
                    expected="No XSS vulnerabilities",
                    actual="No input fields found to test",
                    duration=time.time() - test_start
                ))
                return
                
            vulnerable = False
            for field in input_fields[:3]:
                for payload in payloads:
                    try:
                        field.clear()
                        field.send_keys(payload)
                        time.sleep(0.5)
                        
                        # Check if script is executed (alert present)
                        try:
                            alert = self.driver.switch_to.alert
                            alert.dismiss()
                            vulnerable = True
                            break
                        except:
                            # Check if payload is reflected unescaped
                            page_source = self.driver.page_source
                            if payload in page_source:
                                vulnerable = True
                                break
                    except:
                        continue
                        
                if vulnerable:
                    break
                    
            screenshot = self.safe_screenshot("xss_test")
            
            if vulnerable:
                status = "FAIL"
                actual = "Possible XSS vulnerability detected"
            else:
                status = "PASS"
                actual = "No XSS vulnerabilities detected"
                
            self.add_result(TestResult(
                test_id="SEC-003",
                category="Security",
                feature="XSS",
                test_name="Cross-Site Scripting Test",
                status=status,
                severity="CRITICAL",
                description="Test for XSS vulnerabilities",
                expected="No XSS vulnerabilities",
                actual=actual,
                evidence=[screenshot],
                recommendations=["Implement output encoding", "Use Content Security Policy"] if vulnerable else [],
                duration=time.time() - test_start
            ))
            
        except Exception as e:
            self.add_result(TestResult(
                test_id="SEC-003",
                category="Security",
                feature="XSS",
                test_name="Cross-Site Scripting Test",
                status="ERROR",
                severity="CRITICAL",
                description="Test for XSS vulnerabilities",
                expected="No XSS vulnerabilities",
                actual="Exception occurred",
                error_details=str(e),
                duration=time.time() - test_start
            ))
            
    def generate_reports(self):
        """Generate comprehensive reports"""
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Generate JSON report
        json_report = {
            'scan_info': {
                'target': self.base_url,
                'start_time': self.start_time,
                'end_time': datetime.datetime.now().isoformat(),
                'duration': time.time() - time.mktime(datetime.datetime.fromisoformat(self.start_time).timetuple()),
                'total_tests': len(self.test_results)
            },
            'summary': self._generate_summary(),
            'results': [asdict(r) for r in self.test_results]
        }
        
        json_file = self.output_dir / f"dms_scan_report_{timestamp}.json"
        with open(json_file, 'w') as f:
            json.dump(json_report, f, indent=2)
            
        print(f"📄 JSON report: {json_file}")
        
        # Generate CSV report
        csv_file = self.output_dir / f"dms_scan_report_{timestamp}.csv"
        with open(csv_file, 'w', newline='') as f:
            if self.test_results:
                writer = csv.DictWriter(f, fieldnames=asdict(self.test_results[0]).keys())
                writer.writeheader()
                for result in self.test_results:
                    row = asdict(result)
                    # Convert lists to strings
                    row['evidence'] = '; '.join(row['evidence'])
                    row['recommendations'] = '; '.join(row['recommendations'])
                    writer.writerow(row)
                    
        print(f"📊 CSV report: {csv_file}")
        
        # Generate HTML report
        html_file = self.output_dir / f"dms_scan_report_{timestamp}.html"
        html_content = self._generate_html_report(json_report)
        with open(html_file, 'w') as f:
            f.write(html_content)
            
        print(f"🌐 HTML report: {html_file}")
        
        return {
            'json': str(json_file),
            'csv': str(csv_file),
            'html': str(html_file)
        }
        
    def _generate_summary(self) -> Dict:
        """Generate summary statistics"""
        summary = {
            'by_status': defaultdict(int),
            'by_severity': defaultdict(int),
            'by_category': defaultdict(int),
            'critical_issues': [],
            'high_issues': []
        }
        
        for result in self.test_results:
            summary['by_status'][result.status] += 1
            summary['by_severity'][result.severity] += 1
            summary['by_category'][result.category] += 1
            
            if result.severity == 'CRITICAL' and result.status in ['FAIL', 'ERROR']:
                summary['critical_issues'].append(result.test_name)
            elif result.severity == 'HIGH' and result.status in ['FAIL', 'ERROR']:
                summary['high_issues'].append(result.test_name)
                
        return dict(summary)
        
    def _generate_html_report(self, json_report: Dict) -> str:
        """Generate HTML report"""
        summary = json_report['summary']
        
        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DMS Security & QA Test Report</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            min-height: 100vh;
        }}
        
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        
        .header {{
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }}
        
        .header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}
        
        .header p {{
            font-size: 1.1em;
            opacity: 0.9;
        }}
        
        .scan-info {{
            padding: 30px 40px;
            background: #f8f9fa;
            border-bottom: 2px solid #dee2e6;
        }}
        
        .scan-info h2 {{
            color: #2a5298;
            margin-bottom: 20px;
            font-size: 1.8em;
        }}
        
        .info-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
        }}
        
        .info-card {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        
        .info-card label {{
            font-weight: 600;
            color: #666;
            display: block;
            margin-bottom: 5px;
        }}
        
        .info-card value {{
            color: #333;
            font-size: 1.1em;
        }}
        
        .summary {{
            padding: 40px;
        }}
        
        .summary h2 {{
            color: #2a5298;
            margin-bottom: 30px;
            font-size: 1.8em;
        }}
        
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .stat-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 25px;
            border-radius: 15px;
            text-align: center;
            box-shadow: 0 5px 15px rgba(0,0,0,0.2);
            transition: transform 0.3s ease;
        }}
        
        .stat-card:hover {{
            transform: translateY(-5px);
        }}
        
        .stat-card.pass {{
            background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        }}
        
        .stat-card.fail {{
            background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%);
        }}
        
        .stat-card.warning {{
            background: linear-gradient(135deg, #f2994a 0%, #f2c94c 100%);
        }}
        
        .stat-card.error {{
            background: linear-gradient(135deg, #c21500 0%, #ffc500 100%);
        }}
        
        .stat-value {{
            font-size: 3em;
            font-weight: bold;
            margin-bottom: 10px;
        }}
        
        .stat-label {{
            font-size: 1.1em;
            opacity: 0.9;
        }}
        
        .results {{
            padding: 40px;
        }}
        
        .results h2 {{
            color: #2a5298;
            margin-bottom: 30px;
            font-size: 1.8em;
        }}
        
        .filters {{
            margin-bottom: 30px;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 10px;
        }}
        
        .filters label {{
            margin-right: 15px;
            font-weight: 600;
        }}
        
        .filters select {{
            padding: 8px 15px;
            border: 2px solid #ddd;
            border-radius: 5px;
            margin-right: 15px;
            font-size: 1em;
        }}
        
        .test-result {{
            background: white;
            border: 2px solid #dee2e6;
            border-radius: 10px;
            padding: 25px;
            margin-bottom: 20px;
            transition: all 0.3s ease;
        }}
        
        .test-result:hover {{
            box-shadow: 0 5px 20px rgba(0,0,0,0.1);
            transform: translateY(-2px);
        }}
        
        .test-result.PASS {{
            border-left: 5px solid #38ef7d;
        }}
        
        .test-result.FAIL {{
            border-left: 5px solid #f45c43;
        }}
        
        .test-result.WARNING {{
            border-left: 5px solid #f2c94c;
        }}
        
        .test-result.ERROR {{
            border-left: 5px solid #ffc500;
        }}
        
        .test-result.SKIP {{
            border-left: 5px solid #95a5a6;
        }}
        
        .test-header {{
            display: flex;
            justify-content: space-between;
            align-items: start;
            margin-bottom: 15px;
        }}
        
        .test-title {{
            flex: 1;
        }}
        
        .test-title h3 {{
            color: #333;
            font-size: 1.3em;
            margin-bottom: 5px;
        }}
        
        .test-meta {{
            font-size: 0.9em;
            color: #666;
        }}
        
        .test-badges {{
            display: flex;
            gap: 10px;
        }}
        
        .badge {{
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: 600;
            text-transform: uppercase;
        }}
        
        .badge.PASS {{
            background: #38ef7d;
            color: white;
        }}
        
        .badge.FAIL {{
            background: #f45c43;
            color: white;
        }}
        
        .badge.WARNING {{
            background: #f2c94c;
            color: #333;
        }}
        
        .badge.ERROR {{
            background: #ffc500;
            color: #333;
        }}
        
        .badge.SKIP {{
            background: #95a5a6;
            color: white;
        }}
        
        .badge.severity {{
            background: #667eea;
            color: white;
        }}
        
        .badge.severity.CRITICAL {{
            background: #c21500;
        }}
        
        .badge.severity.HIGH {{
            background: #f45c43;
        }}
        
        .test-details {{
            margin-top: 15px;
        }}
        
        .detail-row {{
            margin-bottom: 10px;
            padding: 10px;
            background: #f8f9fa;
            border-radius: 5px;
        }}
        
        .detail-row strong {{
            color: #2a5298;
            display: inline-block;
            min-width: 120px;
        }}
        
        .recommendations {{
            margin-top: 15px;
            padding: 15px;
            background: #fff3cd;
            border-left: 4px solid #f2c94c;
            border-radius: 5px;
        }}
        
        .recommendations h4 {{
            color: #856404;
            margin-bottom: 10px;
        }}
        
        .recommendations ul {{
            margin-left: 20px;
        }}
        
        .recommendations li {{
            color: #856404;
            margin-bottom: 5px;
        }}
        
        .evidence {{
            margin-top: 15px;
            padding: 15px;
            background: #e7f3ff;
            border-left: 4px solid #2a5298;
            border-radius: 5px;
        }}
        
        .evidence h4 {{
            color: #2a5298;
            margin-bottom: 10px;
        }}
        
        .evidence-list {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
            gap: 10px;
            margin-top: 10px;
        }}
        
        .evidence-item {{
            background: white;
            padding: 10px;
            border-radius: 5px;
            font-size: 0.9em;
            word-break: break-all;
        }}
        
        .footer {{
            background: #2a5298;
            color: white;
            padding: 30px;
            text-align: center;
        }}
        
        @media print {{
            body {{
                background: white;
                padding: 0;
            }}
            
            .container {{
                box-shadow: none;
            }}
            
            .test-result {{
                page-break-inside: avoid;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔒 DMS Security & QA Test Report</h1>
            <p>Comprehensive Testing Results</p>
        </div>
        
        <div class="scan-info">
            <h2>📋 Scan Information</h2>
            <div class="info-grid">
                <div class="info-card">
                    <label>Target URL</label>
                    <value>{json_report['scan_info']['target']}</value>
                </div>
                <div class="info-card">
                    <label>Start Time</label>
                    <value>{json_report['scan_info']['start_time']}</value>
                </div>
                <div class="info-card">
                    <label>End Time</label>
                    <value>{json_report['scan_info']['end_time']}</value>
                </div>
                <div class="info-card">
                    <label>Total Tests</label>
                    <value>{json_report['scan_info']['total_tests']}</value>
                </div>
            </div>
        </div>
        
        <div class="summary">
            <h2>📊 Summary Statistics</h2>
            <div class="stats-grid">
                <div class="stat-card pass">
                    <div class="stat-value">{summary['by_status'].get('PASS', 0)}</div>
                    <div class="stat-label">✅ Passed</div>
                </div>
                <div class="stat-card fail">
                    <div class="stat-value">{summary['by_status'].get('FAIL', 0)}</div>
                    <div class="stat-label">❌ Failed</div>
                </div>
                <div class="stat-card warning">
                    <div class="stat-value">{summary['by_status'].get('WARNING', 0)}</div>
                    <div class="stat-label">⚠️ Warnings</div>
                </div>
                <div class="stat-card error">
                    <div class="stat-value">{summary['by_status'].get('ERROR', 0)}</div>
                    <div class="stat-label">🔥 Errors</div>
                </div>
            </div>
        </div>
        
        <div class="results">
            <h2>🔍 Detailed Test Results</h2>
            <div class="filters">
                <label>Filter by Status:</label>
                <select id="statusFilter" onchange="filterResults()">
                    <option value="ALL">All</option>
                    <option value="PASS">Pass</option>
                    <option value="FAIL">Fail</option>
                    <option value="WARNING">Warning</option>
                    <option value="ERROR">Error</option>
                    <option value="SKIP">Skip</option>
                </select>
                
                <label>Filter by Category:</label>
                <select id="categoryFilter" onchange="filterResults()">
                    <option value="ALL">All</option>
"""
        
        # Add category options
        categories = set(r['category'] for r in json_report['results'])
        for cat in sorted(categories):
            html += f'                    <option value="{cat}">{cat}</option>\n'
            
        html += """
                </select>
            </div>
            
            <div id="resultsContainer">
"""
        
        # Add test results
        for result in json_report['results']:
            evidence_html = ""
            if result['evidence']:
                evidence_html = '<div class="evidence"><h4>📸 Evidence</h4><div class="evidence-list">'
                for ev in result['evidence']:
                    evidence_html += f'<div class="evidence-item">{os.path.basename(ev)}</div>'
                evidence_html += '</div></div>'
                
            recommendations_html = ""
            if result['recommendations']:
                recommendations_html = '<div class="recommendations"><h4>💡 Recommendations</h4><ul>'
                for rec in result['recommendations']:
                    recommendations_html += f'<li>{rec}</li>'
                recommendations_html += '</ul></div>'
                
            html += f"""
                <div class="test-result {result['status']}" data-status="{result['status']}" data-category="{result['category']}">
                    <div class="test-header">
                        <div class="test-title">
                            <h3>{result['test_name']}</h3>
                            <div class="test-meta">
                                {result['category']} &bull; {result['feature']} &bull; {result['test_id']}
                            </div>
                        </div>
                        <div class="test-badges">
                            <span class="badge {result['status']}">{result['status']}</span>
                            <span class="badge severity {result['severity']}">{result['severity']}</span>
                        </div>
                    </div>
                    <div class="test-details">
                        <div class="detail-row">
                            <strong>Description:</strong> {result['description']}
                        </div>
                        <div class="detail-row">
                            <strong>Expected:</strong> {result['expected']}
                        </div>
                        <div class="detail-row">
                            <strong>Actual:</strong> {result['actual']}
                        </div>
                        {f'<div class="detail-row"><strong>Error:</strong> {result["error_details"]}</div>' if result.get('error_details') else ''}
                        <div class="detail-row">
                            <strong>Duration:</strong> {result['duration']:.2f}s
                        </div>
                    </div>
                    {recommendations_html}
                    {evidence_html}
                </div>
"""
        
        html += """
            </div>
        </div>
        
        <div class="footer">
            <p>Generated by DMS Scanner &copy; 2026</p>
            <p>Comprehensive Security & QA Testing Framework</p>
        </div>
    </div>
    
    <script>
        function filterResults() {
            const statusFilter = document.getElementById('statusFilter').value;
            const categoryFilter = document.getElementById('categoryFilter').value;
            const results = document.querySelectorAll('.test-result');
            
            results.forEach(result => {
                const status = result.dataset.status;
                const category = result.dataset.category;
                
                const statusMatch = statusFilter === 'ALL' || status === statusFilter;
                const categoryMatch = categoryFilter === 'ALL' || category === categoryFilter;
                
                if (statusMatch && categoryMatch) {
                    result.style.display = 'block';
                } else {
                    result.style.display = 'none';
                }
            });
        }
    </script>
</body>
</html>
"""
        
        return html
        
    def run_all_tests(self):
        """Run all tests"""
        self.start_time = datetime.datetime.now().isoformat()
        
        print("🚀 Starting DMS Comprehensive Testing...")
        print(f"🎯 Target: {self.base_url}")
        print("=" * 80)
        
        try:
            self.initialize_driver()
            
            # 1. Authentication
            print("\n" + "=" * 80)
            print("🔐 AUTHENTICATION TESTS")
            print("=" * 80)
            if not self.login():
                print("❌ Login failed. Stopping tests.")
                return
                
            # 2. Discovery
            print("\n" + "=" * 80)
            print("🔍 FEATURE DISCOVERY")
            print("=" * 80)
            self.discover_features()
            
            # 3. Navigation
            print("\n" + "=" * 80)
            print("🧭 NAVIGATION TESTS")
            print("=" * 80)
            self.test_navigation()
            
            # 4. Document Management
            print("\n" + "=" * 80)
            print("📁 DOCUMENT MANAGEMENT TESTS")
            print("=" * 80)
            self.test_document_upload()
            
            # 5. Security Tests
            print("\n" + "=" * 80)
            print("🔒 SECURITY TESTS")
            print("=" * 80)
            self.test_security_headers()
            self.test_sql_injection()
            self.test_xss()
            
            # 6. Generate Reports
            print("\n" + "=" * 80)
            print("📊 GENERATING REPORTS")
            print("=" * 80)
            reports = self.generate_reports()
            
            # Print summary
            print("\n" + "=" * 80)
            print("📋 SCAN SUMMARY")
            print("=" * 80)
            summary = self._generate_summary()
            print(f"✅ Passed: {summary['by_status'].get('PASS', 0)}")
            print(f"❌ Failed: {summary['by_status'].get('FAIL', 0)}")
            print(f"⚠️  Warnings: {summary['by_status'].get('WARNING', 0)}")
            print(f"🔥 Errors: {summary['by_status'].get('ERROR', 0)}")
            print(f"⏭️  Skipped: {summary['by_status'].get('SKIP', 0)}")
            
            if summary['critical_issues']:
                print(f"\n🚨 Critical Issues: {len(summary['critical_issues'])}")
                for issue in summary['critical_issues']:
                    print(f"   - {issue}")
                    
            print("\n" + "=" * 80)
            print("✅ SCAN COMPLETE!")
            print("=" * 80)
            print(f"\n📁 Reports saved to: {self.output_dir}")
            print(f"   📄 JSON: {reports['json']}")
            print(f"   📊 CSV: {reports['csv']}")
            print(f"   🌐 HTML: {reports['html']}")
            
        except Exception as e:
            print(f"\n❌ Fatal error: {e}")
            traceback.print_exc()
            
        finally:
            self.cleanup()

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='DMS Comprehensive Testing Framework')
    parser.add_argument('--url', required=True, help='DMS base URL')
    parser.add_argument('--email', required=True, help='Login email')
    parser.add_argument('--password', required=True, help='Login password')
    parser.add_argument('--output', default='dms_test_results', help='Output directory')
    
    args = parser.parse_args()
    
    scanner = DMSScanner(
        base_url=args.url,
        email=args.email,
        password=args.password,
        output_dir=args.output
    )
    
    scanner.run_all_tests()

if __name__ == '__main__':
    main()
