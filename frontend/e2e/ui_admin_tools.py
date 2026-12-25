"""
Browser end-to-end test #2: user management, password change, simulators, network graph, filters.
Same prerequisites as ui_workflow.py (backend on :8000, `npm run dev` on :5173).
"""
import os, sys, time
import requests
from playwright.sync_api import sync_playwright

BASE = os.environ.get("UI_URL", "http://localhost:5173")
API = os.environ.get("API_URL", "http://localhost:8000")
PW = os.environ.get("E2E_PASSWORD", "ChangeMe!123")
SHOTS = os.environ.get("SHOT_DIR", "")
results = []

def check(name, cond, extra=""):
    results.append((name, bool(cond))); print(("PASS" if cond else "FAIL"), name, extra)

def login(page, email, pw=PW, expect_ok=True):
    page.goto(BASE + "/login"); page.fill("#email", email); page.fill("#password", pw); page.click("button[type=submit]")
    if expect_ok: page.wait_for_selector("header button[aria-haspopup=menu]", timeout=15000)

def logout(page):
    page.click("header button[aria-haspopup=menu]"); page.click("text=Sign out"); page.wait_for_url("**/login")

def shot(page, name):
    if SHOTS: page.screenshot(path=f"{SHOTS}/{name}.png", full_page=True)

stamp = str(int(time.time()))[-6:]
new_email = f"qa.{stamp}@returntrust.ai"
pw1, pw2, pw3 = "First-Passw0rd", "Second-Passw0rd", "Third-Passw0rd"

# make sure there is a device-sharing ring to draw (the seeder adds one for batches of 10+)
tok = requests.post(f"{API}/api/auth/login", data={"username": "admin@returntrust.ai", "password": PW}).json()["access_token"]
requests.post(f"{API}/api/demo/seed", params={"n": 12}, headers={"Authorization": f"Bearer {tok}"}, timeout=120).raise_for_status()

with sync_playwright() as p:
    kw = {"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else ({"executable_path": "/usr/bin/google-chrome"} if os.path.exists("/usr/bin/google-chrome") else {"channel": "chrome"})
    browser = p.chromium.launch(args=["--no-sandbox"], **kw)
    page = browser.new_context(viewport={"width": 1440, "height": 900}).new_page()
    errs = []; page.on("pageerror", lambda e: errs.append(str(e)))

    # ---------------- users ----------------
    login(page, "admin@returntrust.ai"); page.goto(BASE + "/users"); page.wait_for_selector("text=Add user")
    check("admin's own role dropdown and disable button are locked", page.locator("select[aria-label='Role for admin@returntrust.ai']").is_disabled()
          and page.locator("tr:has-text('admin@returntrust.ai') >> button:has-text('Disable')").is_disabled())
    page.click("button:has-text('Add user')")
    page.fill("#u-name", "QA Tester"); page.fill("#u-email", "nope"); page.fill("#u-pw", "weak")
    page.click("button:has-text('Create user')")
    check("create-user form rejects bad email and weak password", page.locator("text=Enter a valid email address").count() == 1 and page.locator("text=At least 8 characters").count() >= 1)
    page.fill("#u-email", new_email); page.fill("#u-pw", pw1); page.select_option("#u-role", "REVIEWER")
    page.click("button:has-text('Create user')"); page.wait_for_selector("text=User created")
    page.wait_for_selector(f"tr:has-text('{new_email}')")
    check("new user appears in the table", True)
    page.click("button:has-text('Add user')"); page.fill("#u-name", "Dup"); page.fill("#u-email", new_email); page.fill("#u-pw", pw1)
    page.click("button:has-text('Create user')")
    page.wait_for_selector("[role=dialog] [role=alert]")
    check("duplicate email shows the server's error inside the dialog", "exist" in page.inner_text("[role=dialog] [role=alert]").lower(), page.inner_text("[role=dialog] [role=alert]"))
    page.click("[role=dialog] >> text=Cancel")
    page.select_option(f"select[aria-label='Role for {new_email}']", "RISK_ANALYST"); page.wait_for_selector("text=Role updated")
    check("role change saved", page.locator(f"select[aria-label='Role for {new_email}']").input_value() == "RISK_ANALYST")
    page.click(f"button[aria-label='Reset password for {new_email}']"); page.fill("#r-pw", "weak"); page.click("[role=dialog] >> button:has-text('Reset password')")
    check("reset password enforces the strength rule", page.locator("[role=dialog] >> text=At least 8 characters").count() == 1)
    page.fill("#r-pw", pw2); page.click("[role=dialog] >> button:has-text('Reset password')"); page.wait_for_selector("text=Password reset")
    shot(page, "users_after")
    logout(page)

    # ---------------- new user: old password dead, new works, nav reflects the role change ----------------
    login(page, new_email, pw1, expect_ok=False); page.wait_for_selector("[role=alert]")
    check("old password no longer works after reset", "Incorrect" in page.inner_text("[role=alert]"))
    login(page, new_email, pw2)
    nav = [a.inner_text() for a in page.query_selector_all("nav[aria-label=Main] a")]
    check("promoted user now sees analyst pages", "Policy simulator" in nav and "Human review" not in nav and "Users & roles" not in nav, str(nav))

    # ---------------- change own password ----------------
    page.click("header button[aria-haspopup=menu]"); page.click("text=Change password")
    page.fill("#cp-cur", pw2); page.fill("#cp-new", pw3); page.fill("#cp-conf", "Different-Passw0rd")
    page.click("[role=dialog] >> button:has-text('Update password')")
    check("password confirmation mismatch is caught", page.locator("text=Passwords don't match").count() == 1)
    page.fill("#cp-cur", "Wrong-Current1"); page.fill("#cp-conf", pw3); page.click("[role=dialog] >> button:has-text('Update password')")
    page.wait_for_selector("[role=dialog] [role=alert]")
    check("wrong current password is rejected by the server", True, page.inner_text("[role=dialog] [role=alert]"))
    page.fill("#cp-cur", pw2); page.click("[role=dialog] >> button:has-text('Update password')"); page.wait_for_selector("text=Password updated")

    # ---------------- policy simulator ----------------
    page.goto(BASE + "/policy"); page.wait_for_selector("text=Net impact")
    net_before = page.locator("text=Net impact").first.locator("xpath=following-sibling::p").first.inner_text()
    page.eval_on_selector("#thr", "(el) => { const s = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set; s.call(el,'0.40'); el.dispatchEvent(new Event('input',{bubbles:true})); }")
    page.wait_for_timeout(1500)
    net_after = page.locator("text=Net impact").first.locator("xpath=following-sibling::p").first.inner_text()
    check("moving the threshold slider changes the simulated results", net_before != net_after, f"{net_before} -> {net_after}")
    page.click("button:has-text('Run sweep')"); page.wait_for_selector("text=Best of the tested thresholds", timeout=30000)
    check("threshold sweep renders a chart and a best threshold", page.locator(".recharts-line").count() >= 1)
    shot(page, "policy_sweep")

    # ---------------- what-if ----------------
    page.goto(BASE + "/what-if"); page.click("text=Sample: suspicious"); page.wait_for_selector("text=Sample loaded")
    page.click("button:has-text('Run baseline')"); page.wait_for_selector("text=Why this score", timeout=20000)
    check("what-if: no comparison panel until there is something to compare", page.locator("[data-testid=delta]").count() == 0)
    page.fill("#device_id_user_count", "1"); page.fill("#cod_to_prepaid_ratio", "0"); page.fill("#return_ratio_30d", "0.02"); page.fill("#account_age_days", "900")
    page.click("button:has-text('Re-run with changes')"); page.wait_for_selector("[data-testid=delta]", timeout=20000)
    delta = page.inner_text("[data-testid=delta]")
    check("what-if: making the profile safer lowers the score vs baseline", "-" in delta or "−" in delta, delta)
    shot(page, "whatif")

    # ---------------- network graph ----------------
    page.goto(BASE + "/network"); page.wait_for_selector("svg[aria-label*='linked accounts']", timeout=15000)
    nodes = page.locator("svg[aria-label*='linked accounts'] g[role=link]")
    check("network page draws a cluster with customer nodes", nodes.count() >= 2, f"{nodes.count()} nodes")
    shot(page, "network")
    nodes.first.click(); page.wait_for_url("**/customers/CUST-*")
    page.wait_for_selector("text=Returns observed")
    check("clicking a node opens that customer's trust profile", True, page.url)
    shot(page, "customer_detail")

    # ---------------- customers / returns filters / explain / audit modal ----------------
    page.goto(BASE + "/customers"); page.wait_for_selector("tbody tr")
    total_rows = page.locator("tbody tr").count()
    page.fill("input[aria-label='Search customers']", "ZZZ-NOPE"); page.wait_for_selector("text=No customers match")
    check("customer search with no hits shows an empty state", True)
    page.fill("input[aria-label='Search customers']", ""); page.wait_for_selector("tbody tr")
    page.goto(BASE + "/returns"); page.wait_for_selector("tbody tr")
    page.select_option("select[aria-label='Filter by decision']", "REJECT_RETURN"); page.wait_for_timeout(1200)
    rows = page.locator("tbody tr").all_inner_texts()
    check("decision filter only shows that decision", all("Reject" in r for r in rows) if rows else page.locator("text=No returns match").count() == 1, f"{len(rows)} rows")
    page.goto(BASE + "/explain"); page.wait_for_selector("text=Pick a case")
    page.wait_for_function("document.querySelectorAll('#case-picker option').length > 1")
    page.select_option("#case-picker", index=1); page.wait_for_selector("text=Feature contributions (SHAP)")
    check("risk explanation page loads a chosen case", True)
    page.goto(BASE + "/cases/CASE-DOES-NOT-EXIST"); page.wait_for_selector("text=Case not found")
    check("unknown case id shows a not-found state, not a crash", True)
    page.goto(BASE + "/definitely/not/a/page"); page.wait_for_selector("text=Page not found")
    check("unknown URL shows the 404 page", True)
    logout(page)

    # ---------------- admin disables the user ----------------
    login(page, "admin@returntrust.ai"); page.goto(BASE + "/users"); page.wait_for_selector(f"tr:has-text('{new_email}')")
    page.locator(f"tr:has-text('{new_email}') >> button:has-text('Disable')").click(); page.wait_for_selector("text=User disabled")
    page.goto(BASE + "/audit"); page.fill("input[aria-label='Search audit logs']", new_email); page.wait_for_timeout(1000)
    txt = " ".join(page.locator("tbody tr").all_inner_texts())
    check("audit log recorded user creation, role change, reset and password change", all(k in txt for k in ["User created", "User updated", "Password reset", "Password changed"]), txt[:200].replace("\n", " "))
    page.locator("tbody tr").first.locator("text=Details").click(); page.wait_for_selector("[role=dialog] pre")
    check("audit details dialog shows metadata JSON", "{" in page.inner_text("[role=dialog] pre"))
    page.keyboard.press("Escape"); logout(page)
    login(page, new_email, pw3, expect_ok=False); page.wait_for_selector("[role=alert]")
    check("a disabled user cannot sign in", True, page.inner_text("[role=alert]"))
    check("no uncaught JS errors", not errs, str(errs))
    browser.close()

failed = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} checks passed"); sys.exit(1 if failed else 0)
