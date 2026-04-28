# DMS Manual Testing Checklist
## Document Management System - Comprehensive QA & Security Testing

**Target URL:** https://dms-aug.stg.guyana2030.net/  
**Test Date:** 2026-01-02  
**Tester:** ______________________

---

## 🔐 1. AUTHENTICATION & AUTHORIZATION

### 1.1 Login Functionality
- [ ] **Valid Login** - Login with correct credentials
  - Email: the_superadmin@yopmail.com
  - Password: 1234567890
  - Expected: Redirect to `/api/dashboard/admin/dashboard`
  - Status: ✅ **PASSED** (Automated test confirmed)

- [ ] **Invalid Email** - Try incorrect email
  - Email: invalid@test.com
  - Password: 1234567890
  - Expected: Error message "Invalid credentials" or similar

- [ ] **Invalid Password** - Try incorrect password
  - Email: the_superadmin@yopmail.com
  - Password: wrongpassword
  - Expected: Error message

- [ ] **Empty Fields** - Submit with empty email/password
  - Expected: Validation errors

- [ ] **SQL Injection in Login** - Try SQL injection payloads
  - Email: `admin' OR '1'='1`
  - Email: `' OR '1'='1' --`
  - Expected: Login should fail safely, no SQL errors exposed

-  [ ] **XSS in Login** - Try XSS payloads
  - Email: `<script>alert('XSS')</script>`
  - Expected: Input should be sanitized, no script execution

- [ ] **Remember Me** - Test "Remember Me" functionality (if available)
  - Expected: Session persists after browser close

- [ ] **Password Visibility Toggle** - Test password show/hide (if available)
  - Expected: Password visibility toggles correctly

### 1.2 Session Management
- [ ] **Session Timeout** - Leave logged in for extended period
  - Expected: Session expires and redirects to login

- [ ] **Logout** - Click logout button
  - Expected: Redirects to login, session cleared

- [ ] **Back Button After Logout** - Press back after logout
  - Expected: Redirected to login, cannot access dashboard

- [ ] **Multiple Sessions** - Login from different browsers/devices
  - Expected: Should either allow or prevent based on security policy

### 1.3 Password Reset (if available)
- [ ] **Forgot Password** - Click "Forgot Password" link
  - Expected: Password reset form appears

- [ ] **Valid Email for Reset** - Enter valid email
  - Expected: Reset email sent

- [ ] **Invalid Email for Reset** - Enter invalid email
  - Expected: Appropriate error message

---

## 📊 2. DASHBOARD & NAVIGATION

### 2.1 Dashboard Access
- [ ] **Dashboard Loads** - Check admin dashboard loads
  - URL: `/api/dashboard/admin/dashboard`
  - Expected: Dashboard displays without errors
  - **Found Elements:** 3 forms, 3 input fields, 6 buttons

### 2.2 Navigation Menu
- [ ] **Identify All Features** - Document all menu items
  - Note: Automated test found 0 navigation items (check for SPA/React app)
  - Manual verification needed:
    1. ___________________________
    2. ___________________________
    3. ___________________________
    4. ___________________________
    5. ___________________________

- [ ] **Navigation Links Work** - Click each menu item
  - Expected: Each link navigates to correct page

- [ ] **Breadcrumbs** - Check breadcrumb navigation (if available)
  - Expected: Shows current location, links work

### 2.3 Dashboard Widgets
- [ ] **Statistics/Metrics Display** - Check dashboard widgets
  - Expected: Accurate data displayed

- [ ] **Data Refresh** - Check if data auto-refreshes
  - Expected: Data updates periodically

---

## 📁 3. DOCUMENT MANAGEMENT

### 3.1 Document Upload
- [ ] **Upload Valid Document** - Upload a supported file type
  - Test Files:
    - [ ] PDF (.pdf)
    - [ ] Word (.docx)
    - [ ] Excel (.xlsx)
    - [ ] Text (.txt)
    - [ ] Image (.jpg, .png)
  - Expected: File uploads successfully

- [ ] **Upload Size Limit** - Try uploading large file
  - Test with: 10MB, 50MB, 100MB files
  - Expected: Appropriate size limit enforced

- [ ] **Invalid File Type** - Upload unsupported file
  - Test Files: .exe, .bat, .sh, .php
  - Expected: Rejected with error message

- [ ] **Multiple Files Upload** - Select multiple files
  - Expected: All valid files upload

- [ ] **Upload Progress** - Check upload progress indicator
  - Expected: Progress bar shows upload status

- [ ] **File Name with Special Characters** - Upload file with name: `test'file<script>.pdf`
  - Expected: Filename sanitized, no XSS

### 3.2 Document Viewing
- [ ] **View Document** - Click to view uploaded document
  - Expected: Document renders correctly

- [ ] **Preview Functionality** - Check document preview
  - Expected: Preview displays without downloading

- [ ] **Download Document** - Download a document
  - Expected: File downloads with correct name and content

### 3.3 Document Search & Filter
- [ ] **Search by Name** - Search for document by name
  - Expected: Correct results returned

- [ ] **Search by Type** - Filter documents by type
  - Expected: Only selected type shown

- [ ] **Search by Date** - Filter by upload date
  - Expected: Results match date range

- [ ] **Empty Search** - Search with no results
  - Expected: "No documents found" message

- [ ] **SQL Injection in Search** - Search: `' OR '1'='1`
  - Expected: No SQL errors, safe handling

- [ ] **XSS in Search** - Search: `<script>alert('XSS')</script>`
  - Expected: No script execution, sanitized input

### 3.4 Document Actions
- [ ] **Rename Document** - Rename a document
  - Expected: Name updated successfully

- [ ] **Delete Document** - Delete a document
  - [ ] Deletion confirmation prompt
  - [ ] Document removed from list
  - [ ] Cannot access deleted document

- [ ] **Move Document** - Move to different folder (if available)
  - Expected: Document appears in new location

- [ ] **Copy Document** - Duplicate a document (if available)
  - Expected: Copy created successfully

- [ ] **Share Document** - Share with another user (if available)
  - Expected: Sharing permissions applied

### 3.5 Folder Management
- [ ] **Create Folder** - Create new folder
  - Expected: Folder created successfully

- [ ] **Rename Folder** - Rename existing folder
  - Expected: Name updated

- [ ] **Delete Empty Folder** - Delete folder with no contents
  - Expected: Folder deleted

- [ ] **Delete Folder with Files** - Delete folder containing files
  - Expected: Confirmation prompt, files handled appropriately

- [ ] **Nested Folders** - Create folder inside folder
  - Expected: Nested structure works

- [ ] **Folder Permissions** - Check folder access control (if available)
  - Expected: Permissions enforced correctly

---

## 👥 4. USER MANAGEMENT (If available)

### 4.1 View Users
- [ ] **User List** - Navigate to user management
  - Expected: List of users displayed

- [ ] **User Details** - Click on user to view details
  - Expected: User information shown

### 4.2 Create User
- [ ] **Valid User Creation** - Create new user
  - Expected: User created successfully

- [ ] **Duplicate Email** - Create user with existing email
  - Expected: Error message

- [ ] **Invalid Email Format** - Email: `notanemail`
  - Expected: Validation error

- [ ] **Password Strength** - Try weak password
  - Expected: Password requirements enforced

### 4.3 Edit User
- [ ] **Update User Info** - Edit user details
  - Expected: Changes saved

- [ ] **Change User Role** - Modify user permissions
  - Expected: Role updated, permissions applied

### 4.4 Delete User
- [ ] **Delete User** - Remove a user
  - Expected: Confirmation prompt, user deleted

- [ ] **Delete Active User** - Try deleting currently logged-in user
  - Expected: Prevented or handled gracefully

---

## 🔒 5. SECURITY TESTING

### 5.1 Security Headers (Automated Results)
- ✅ **X-Frame-Options:** SAMEORIGIN (Present)
- ✅ **X-Content-Type-Options:** nosniff (Present)
- ❌ **Strict-Transport-Security:** MISSING (Should implement HSTS)
- ❌ **Content-Security-Policy:** MISSING (Recommended)

**Manual Verification:**
- [ ] **Verify X-Frame-Options** - Try embedding site in iframe
  - Expected: Frame blocked (SAMEORIGIN policy)

- [ ] **Verify HTTPS** - Check SSL certificate
  - Expected: Valid SSL certificate, HTTPS enforced

### 5.2 Authentication Security
- [ ] **Brute Force Protection** - Try 10+ failed logins
  - Expected: Account lockout or CAPTCHA after multiple failures

- [ ] **Session Fixation** - Test session token changes after login
  - Expected: New session ID generated after login

- [ ] **Session Hijacking** - Copy session cookie to different browser
  - Expected: Additional security checks (IP, User-Agent)

### 5.3 Authorization Testing
- [ ] **Horizontal Privilege Escalation** - Access another user's documents
  - Try direct URL: `/api/documents/[other_user_id]`
  - Expected: Access denied

- [ ] **Vertical Privilege Escalation** - Access admin features as regular user
  - Expected: Access denied

- [ ] ** IDOR (Insecure Direct Object Reference)** - Modify document IDs in URL
  - Try: `/api/documents/1`, `/api/documents/2`, etc.
  - Expected: Only authorized documents accessible

### 5.4 Input Validation
- [ ] **SQL Injection - Document Name** 
  - Name: `'; DROP TABLE documents; --`
  - Expected: Input sanitized

- [ ] **SQL Injection - Search Field**
  - Search: `1' UNION SELECT * FROM users--`
  - Expected: No SQL errors exposed

- [ ] **XSS - Document Name**
  - Name: `<img src=x onerror=alert('XSS')>`
  - Expected: HTML encoded, no script execution

- [ ] **XSS - Document Description**
  - Description: `<script>alert(document.cookie)</script>`
  - Expected: Sanitized output

- [ ] **Path Traversal - File Upload**
  - Filename: `../../etc/passwd.txt`
  - Expected: Path normalized, file stored safely

- [ ] **File Upload - Malicious Content**
  - Upload PDF with embedded JavaScript
  - Expected: Content sanitized or sandboxed

### 5.5 API Security
- [ ] **API Endpoints Require Authentication**
  - Try accessing `/api/documents` without login
  - Expected: 401 Unauthorized

- [ ] **CSRF Protection** - Test form submissions
  - Expected: CSRF tokens present and validated

- [ ] **Rate Limiting** - Make 100+ rapid requests
  - Expected: Rate limit enforced

---

## 🎨 6. UI/UX TESTING

### 6.1 Visual Design
- [ ] **Layout Consistency** - Check all pages
  - Expected: Consistent header, footer, navigation

- [ ] **Responsive Design** - Test on different screen sizes
  - [ ] Desktop (1920x1080)
  - [ ] Tablet (768x1024)
  - [ ] Mobile (375x667)
  - Expected: Layout adapts appropriately

- [ ] **Color Contrast** - Check text readability
  - Expected: WCAG 2.1 AA compliance (4.5:1 ratio)

- [ ] **Forms Styling** - Check input fields, buttons
  - Expected: Professional, consistent styling

### 6.2 Usability
- [ ] **Error Messages** - Check error message clarity
  - Expected: Clear, actionable error messages

- [ ] **Success Messages** - Verify success confirmations
  - Expected: Confirmation for important actions

- [ ] **Loading Indicators** - Check for loading states
  - Expected: Spinners/progress bars during async operations

- [ ] **Empty States** - View pages with no data
  - Expected: Helpful "no data" messages

- [ ] **Tooltips/Help Text** - Check for user guidance
  - Expected: Helpful tooltips where needed

### 6.3 Accessibility
- [ ] **Keyboard Navigation** - Use Tab key to navigate
  - Expected: All interactive elements accessible

- [ ] **Focus Indicators** - Check visible focus states
  - Expected: Clear focus indicators on elements

- [ ] **Alt Text** - Check images have alt attributes
  - Expected: Meaningful alt text present

- [ ] **Screen Reader** - Test with screen reader (NVDA/JAWS)
  - Expected: Content reads logically

- [ ] **Form Labels** - Verify all inputs have labels
  - Expected: Labels properly associated with inputs

---

## ⚡ 7. PERFORMANCE TESTING

### 7.1 Page Load Speed
- [ ] **Cold Load** - First visit to site
  - Expected: Loads within 3 seconds

- [ ] **Warm Load** - Revisit with cache
  - Expected: Faster load time

- [ ] **Dashboard with Many Documents** - Load dashboard with 100+ documents
  - Expected: Pagination or lazy loading implemented

### 7.2 File Operations
- [ ] **Large File Upload** - Upload 50MB+ file
  - Expected: Upload completes, no timeout

- [ ] **Large File Download** - Download large file
  - Expected: Download completes successfully

- [ ] **Concurrent Uploads** - Upload multiple files simultaneously
  - Expected: All uploads complete

### 7.3 Browser Compatibility
- [ ] **Chrome** - Test in Chrome
- [ ] **Firefox** - Test in Firefox
- [ ] **Safari** - Test in Safari
- [ ] **Edge** - Test in Edge
- Expected: Consistent functionality across browsers

---

## 📱 8. MOBILE/RESPONSIVE TESTING

### 8.1 Mobile Layout
- [ ] **Navigation Menu** - Check mobile menu (hamburger)
  - Expected: Menu accessible and functional

- [ ] **Touch Interactions** - Test tap, swipe gestures
  - Expected: Responsive to touch

- [ ] **Form Inputs** - Test on mobile keyboard
  - Expected: Appropriate keyboard types (email, number, etc.)

### 8.2 Mobile Features
- [ ] **File Upload on Mobile** - Upload from mobile device
  - Expected: Camera/gallery access works

- [ ] **Responsive Tables** - Check data tables on mobile
  - Expected: Horizontal scroll or responsive layout

---

## 🔄 9. DATA INTEGRITY

### 9.1 Data Validation
- [ ] **File Integrity** - Upload and download file
  - Expected: Downloaded file matches uploaded file (checksum)

- [ ] **Concurrent Edits** - Two users edit same document
  - Expected: Conflict resolution or locking mechanism

- [ ] **Data Persistence** - Create data, logout, login again
  - Expected: Data persists correctly

### 9.2 Backup & Recovery
- [ ] **Data Export** - Export documents/data (if available)
  - Expected: Export completes successfully

- [ ] **Data Import** - Import documents (if available)
  - Expected: Import processes correctly

---

## 🌐 10. BROWSER TESTING

### 10.1 Console Errors
- [ ] **Check Browser Console** - Open DevTools console
  - Expected: No JavaScript errors

- [ ] **Network Tab** - Check failed requests
  - Expected: No 404, 500 errors

### 10.2 Cookies & Storage
- [ ] **Check Cookies** - View cookies in DevTools
  - Expected: HttpOnly, Secure flags set on session cookies

- [ ] **LocalStorage** - Check localStorage contents
  - Expected: No sensitive data stored

---

## 📋 TESTING SUMMARY

### Automated Test Results (Initial Scan)
- ✅ **Login:** PASSED
- ✅ **Page Content:** PASSED (Found: document, upload, file, folder, user, admin, dashboard, settings)
- ✅ **Form Elements:** PASSED (3 forms, 3 inputs, 6 buttons)
- ⚠️  **Security Headers:** PARTIAL (2/4 headers present)
- ⚠️  **Feature Discovery:** NEEDS MANUAL REVIEW (0 nav items found - may be SPA)

### Security Findings
| Severity | Finding | Status |
|----------|---------|--------|
| MEDIUM | Missing Strict-Transport-Security header | ❌ Not Implemented |
| MEDIUM | Missing Content-Security-Policy header | ❌ Not Implemented |
| INFO | X-Frame-Options present | ✅ Implemented |
| INFO | X-Content-Type-Options present | ✅ Implemented |

### Recommendations
1. **Implement HSTS** - Add Strict-Transport-Security header
2. **Add CSP** - Implement Content-Security-Policy
3. **Comprehensive Manual Testing** - Complete all checklist items
4. **Penetration Testing** - Conduct thorough security assessment
5. **Performance Optimization** - Test with large datasets

---

## 📸 Evidence
Screenshots saved to: `/home/ubuntu/Projects/Own-tools/webappscanner/dms_quick_test/`
- `01_login_page.png` - Initial login screen
- `02_credentials_filled.png` - Login form completed
- `03_after_login.png` - Admin dashboard after login
- `04_features_discovered.png` - Feature discovery results

---

**Tester Signature:** ____________________  
**Date Completed:** ____________________  
**Overall Status:** ⬜ PASS  ⬜ FAIL  ⬜ NEEDS REVIEW

---

## 🔗 Additional Resources
- [OWASP Testing Guide](https://owasp.org/www-project-web-security-testing-guide/)
- [WCAG 2.1 Guidelines](https://www.w3.org/WAI/WCAG21/quickref/)
- [Web Security Testing Cheatsheet](https://cheatsheetseries.owasp.org/cheatsheets/Web_Security_Testing_Cheat_Sheet.html)
