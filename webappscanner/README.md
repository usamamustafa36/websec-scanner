# DMS Comprehensive Testing Framework

A professional-grade testing framework for Document Management Systems (DMS) featuring automated QA, security testing, and comprehensive reporting.

## 🚀 Features

### 🔐 Authentication Testing
- Valid/invalid credential testing
- Session management
- Login flow validation

### 🔍 Feature Discovery
- Automatic discovery of all DMS features
- Navigation menu analysis
- URL mapping

### 🧭 Navigation Testing
- Test navigation to all discovered features
- URL change validation
- Content loading verification

### 📁 Document Management Testing
- Document upload functionality
- File type validation
- Storage verification

### 🔒 Security Testing

#### Security Headers
- X-Frame-Options
- X-Content-Type-Options
- Strict-Transport-Security (HSTS)
- Content-Security-Policy (CSP)
- X-XSS-Protection

#### Vulnerability Assessment
- **SQL Injection Testing**: Tests for SQL injection vulnerabilities using common payloads
- **Cross-Site Scripting (XSS)**: Tests for reflected and stored XSS vulnerabilities
- **Input Validation**: Tests various input fields for security issues

### 📊 Comprehensive Reporting

The framework generates three types of reports:

1. **HTML Report** (`dms_scan_report_*.html`)
   - Beautiful, interactive web-based report
   - Filterable results by status and category
   - Visual statistics and charts
   - Embedded screenshots as evidence

2. **JSON Report** (`dms_scan_report_*.json`)
   - Machine-readable format
   - Complete test data
   - Suitable for CI/CD integration

3. **CSV Report** (`dms_scan_report_*.csv`)
   - Spreadsheet-compatible format
   - Easy data analysis
   - Import into Excel/Google Sheets

## 📦 Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Ensure Chrome/Chromium is installed
sudo apt-get install chromium-browser  # For Ubuntu/Debian
```

## 🎯 Usage

### Basic Usage

```bash
python3 dms_scanner.py \
  --url "https://dms-aug.stg.guyana2030.net/" \
  --email "your_email@example.com" \
  --password "your_password"
```

### Advanced Usage

```bash
python3 dms_scanner.py \
  --url "https://your-dms-url.com/" \
  --email "admin@example.com" \
  --password "SecurePass123" \
  --output "custom_output_directory"
```

### Command-Line Arguments

- `--url`: (Required) Base URL of the DMS application
- `--email`: (Required) Login email address
- `--password`: (Required) Login password
- `--output`: (Optional) Output directory for reports (default: `dms_test_results`)

## 📁 Output Structure

```
dms_test_results/
├── screenshots/                    # Screenshots for evidence
│   ├── 01_login_page_*.png
│   ├── 02_login_credentials_filled_*.png
│   ├── 03_after_login_*.png
│   └── ...
├── evidence/                       # Test files and artifacts
│   └── test_document.txt
├── dms_scan_report_*.html         # HTML report
├── dms_scan_report_*.json         # JSON report
└── dms_scan_report_*.csv          # CSV report
```

## 🧪 Test Categories

### 1. Authentication (AUTH-*)
- Login validation
- Session handling
- Logout functionality

### 2. Discovery (DISC-*)
- Feature enumeration
- Menu structure analysis

### 3. Navigation (NAV-*)
- Link validation
- Page loading
- URL routing

### 4. Document Management (DOC-*)
- Upload testing
- Download testing
- File operations

### 5. Security (SEC-*)
- Security headers validation
- SQL injection testing
- XSS vulnerability testing
- CSRF protection
- Authentication bypass attempts

## 📋 Test Result Status

- ✅ **PASS**: Test completed successfully
- ❌ **FAIL**: Test failed, issue detected
- ⚠️ **WARNING**: Potential issue detected
- 🔥 **ERROR**: Test encountered an error
- ⏭️ **SKIP**: Test was skipped

## 🎨 Severity Levels

- 🔴 **CRITICAL**: Must be fixed immediately
- 🟠 **HIGH**: Should be fixed soon
- 🟡 **MEDIUM**: Should be addressed
- 🟢 **LOW**: Minor issue
- ℹ️ **INFO**: Informational only

## 📊 Sample Report Statistics

The HTML report includes:
- **Executive Summary**: High-level overview of test results
- **Statistics Dashboard**: Visual representation of pass/fail rates
- **Detailed Results**: Complete test breakdown with evidence
- **Severity Analysis**: Critical vs high vs medium issues
- **Recommendations**: Actionable remediation steps

## 🔧 Customization

### Adding New Tests

To add custom tests, extend the `DMSScanner` class:

```python
def test_custom_feature(self):
    """Test custom feature"""
    test_start = time.time()
    
    try:
        # Your test logic here
        
        self.add_result(TestResult(
            test_id="CUSTOM-001",
            category="Custom Tests",
            feature="Custom Feature",
            test_name="Custom Test Name",
            status="PASS",  # PASS, FAIL, WARNING, ERROR, SKIP
            severity="HIGH",  # CRITICAL, HIGH, MEDIUM, LOW, INFO
            description="Description of the test",
            expected="What you expect to happen",
            actual="What actually happened",
            evidence=[screenshot],
            duration=time.time() - test_start
        ))
    except Exception as e:
        # Handle errors
        pass
```

### Modifying the Scan Workflow

Edit the `run_all_tests()` method to customize which tests run and in what order.

## 🛡️ Security Considerations

This tool performs security testing including:
- Injection attacks (SQL, XSS)
- Authentication testing
- Header analysis

⚠️ **Important**: 
- Only test applications you have permission to test
- Testing against unauthorized systems may be illegal
- Some tests may trigger security alerts or WAFs
- Use in staging/testing environments when possible

## 🐛 Troubleshooting

### Chrome Driver Issues
```bash
# Update webdriver-manager
pip install --upgrade webdriver-manager

# Or manually install ChromeDriver
# Download from: https://chromedriver.chromium.org/
```

### Permission Errors
```bash
# Give execute permission
chmod +x dms_scanner.py
```

### Timeout Issues
Adjust wait times in the `initialize_driver()` method:
```python
self.wait = WebDriverWait(self.driver, 20)  # Increase from 10 to 20
```

## 📝 License

This tool is for educational and authorized testing purposes only.

## 🤝 Contributing

Feel free to extend this framework with additional test cases:
- Performance testing
- Accessibility testing (WCAG)
- Mobile responsiveness
- API testing
- Load testing

## 📞 Support

For issues or questions:
1. Check the HTML report for detailed error messages
2. Review screenshot evidence in the `screenshots/` directory
3. Check the JSON report for complete test data

## 🎯 Roadmap

Future enhancements:
- [ ] API endpoint testing
- [ ] Performance benchmarking
- [ ] Accessibility (WCAG 2.1) compliance
- [ ] Mobile/responsive testing
- [ ] PDF report generation
- [ ] Integration with CI/CD pipelines
- [ ] Custom test configuration files
- [ ] Multi-user concurrent testing
- [ ] Advanced VAPT (Vulnerability Assessment & Penetration Testing)

## 📚 Example Output

### Console Output
```
🚀 Starting DMS Comprehensive Testing...
🎯 Target: https://dms-aug.stg.guyana2030.net

================================================================================
🔐 AUTHENTICATION TESTS
================================================================================
✅ [Authentication] Valid Credentials Login: PASS

================================================================================
🔍 FEATURE DISCOVERY
================================================================================
✅ [Discovery] Discover DMS Features: PASS

================================================================================
🧭 NAVIGATION TESTS
================================================================================
✅ [Navigation] Navigate to Dashboard: PASS
✅ [Navigation] Navigate to Documents: PASS
...

================================================================================
📊 GENERATING REPORTS
================================================================================
📄 JSON report: dms_test_results/dms_scan_report_20260102_142700.json
📊 CSV report: dms_test_results/dms_scan_report_20260102_142700.csv
🌐 HTML report: dms_test_results/dms_scan_report_20260102_142700.html

================================================================================
📋 SCAN SUMMARY
================================================================================
✅ Passed: 15
❌ Failed: 2
⚠️  Warnings: 1
🔥 Errors: 0
⏭️  Skipped: 1

🚨 Critical Issues: 1
   - Security Headers Missing

================================================================================
✅ SCAN COMPLETE!
================================================================================
```

---

**Built with ❤️ for comprehensive DMS testing**
