# Test report

Run on Linux in the build environment, not on Windows or Visual Studio.

## Automated tests (final run)
```
test_delivery_workflow (test_app.AppTests.test_delivery_workflow) ... ok
test_dispatch (test_app.AppTests.test_dispatch) ... ok
test_fairmatch (test_app.AppTests.test_fairmatch) ... ok
test_forms_validate_and_edit (test_app.AppTests.test_forms_validate_and_edit) ... ok
test_radar (test_app.AppTests.test_radar) ... ok
test_register_login_logout_and_no_public_admin (test_app.AppTests.test_register_login_logout_and_no_public_admin) ... ok
test_roles_and_pages_render (test_app.AppTests.test_roles_and_pages_render) ... /home/claude/KHIDMAT_LOOP_COMPLETE/tests/test_app.py:44: ResourceWarning: unclosed file <_io.BufferedReader name='/home/claude/KHIDMAT_LOOP_COMPLETE/static/css/style.css'>
ok
Ran 7 tests in 5.435s
OK
```
First run: 6 passed, 1 failed (test_fairmatch expected the wrong allocation order; the test was corrected, the algorithm was unchanged).

## Live server check (init-db, seed, run)
```
Database ready: /home/claude/KHIDMAT_LOOP_COMPLETE/instance/khidmat.db
Demo data added.
Live check passed: CSRF login, admin dashboard, FairMatch, missing token rejected
```
## Not verified
Visual layout in a browser, mobile layout, CDN loading, and concurrent use.

## Known limitations
- No Gemini assistant.
- One dashboard page per role instead of separate list, report and Radar pages.
- Requests and donations must use the same category and unit. Requests cannot be edited.
- Food safety is not checked beyond dates and admin approval.
- Deactivating a volunteer with an active delivery leaves it stuck; there is no reassign or cancel.
- A volunteer who rejects a delivery can be suggested for it again.
- Expired food is excluded from matching but keeps its status; allocations are not cancelled on expiry.
