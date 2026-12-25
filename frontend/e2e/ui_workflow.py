"""
Browser end-to-end test: drives the real React UI in headless Chrome against a live backend.

    pip install playwright           # uses your installed Chrome/Edge (no browser download needed)
    python e2e/ui_workflow.py        # needs: backend on :8000, `npm run dev` on :5173

Env: UI_URL (default http://localhost:5173), E2E_PASSWORD (default ChangeMe!123), CHROME_PATH (optional)
"""
import os, re, sys
from playwright.sync_api import sync_playwright, expect

BASE = os.environ.get("UI_URL", "http://localhost:5173")
PW = os.environ.get("E2E_PASSWORD", "ChangeMe!123")
SHOTS = os.environ.get("SHOT_DIR", "")
results = []

def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

def login(page, email):
    page.goto(BASE + "/login")
    page.fill("#email", email); page.fill("#password", PW)
    page.click("button[type=submit]")
    page.wait_for_selector("header button[aria-haspopup=menu]", timeout=15000)

def logout(page):
    page.click("button[aria-haspopup=menu]"); page.click("text=Sign out"); page.wait_for_url("**/login")

def shot(page, name):
    if SHOTS: page.screenshot(path=f"{SHOTS}/{name}.png", full_page=True)

with sync_playwright() as p:
    kw = {"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else {"channel": "chrome"}
    if not os.environ.get("CHROME_PATH") and os.path.exists("/usr/bin/google-chrome"): kw = {"executable_path": "/usr/bin/google-chrome"}
    browser = p.chromium.launch(args=["--no-sandbox"], **kw)
    page = browser.new_context(viewport={"width": 1440, "height": 900}).new_page()
    js_errors = []
    page.on("pageerror", lambda e: js_errors.append(str(e)))

    # --- route protection -------------------------------------------------
    page.goto(BASE + "/cases"); page.wait_for_url("**/login")
    check("unauthenticated visit to /cases redirects to login", "/login" in page.url)

    # --- form validation (client side) -----------------------------------
    page.click("button[type=submit]")
    check("empty login shows field errors", page.locator("text=Enter a valid email").count() + page.locator("text=Enter an email").count() > 0 and page.locator("text=Enter your password").count() == 1)
    page.fill("#email", "not-an-email"); page.click("button[type=submit]")
    check("invalid email format is caught before any request", page.locator("text=Enter a valid email address").count() == 1)

    # --- analyst: submit a return ---------------------------------------
    login(page, "analyst@returntrust.ai")
    nav = [a.inner_text() for a in page.query_selector_all("nav[aria-label=Main] a")]
    check("analyst sees Audit + Policy but NOT Users or Human review", "Audit logs" in nav and "Policy simulator" in nav and "Users & roles" not in nav and "Human review" not in nav, str(nav[1:]))
    page.goto(BASE + "/users")
    page.wait_for_selector("text=Access denied", timeout=8000)
    check("typing /users as analyst shows Access denied (and no user data loaded)", page.locator("text=Add user").count() == 0)

    page.goto(BASE + "/assess")
    page.click("text=Sample: suspicious")
    page.wait_for_selector("text=Sample loaded")
    cid = f"CUST-UI-{os.getpid()}"
    page.fill("#customer_id", cid)
    page.fill("#order_value", "-5"); page.click("text=Score this return")
    check("negative order value is rejected by the form", page.locator("text=Must be greater than 0").count() == 1)
    page.fill("#order_value", "18500")
    page.click("text=Score this return")
    page.wait_for_selector("text=Why this score", timeout=20000)
    check("result shows SHAP drivers", page.locator("ul[aria-label='SHAP feature contributions'] li").count() >= 4)
    check("result shows a decision badge and a case link", page.locator("a:has-text('Open case CASE-')").count() == 1)
    case_id = re.search(r"CASE-[0-9a-f]+", page.locator("a:has-text('Open case CASE-')").inner_text()).group(0)
    shot(page, "assess_result")
    page.click(f"a:has-text('Open case {case_id}')"); page.wait_for_selector(f"h1:has-text('{case_id}')")
    check("analyst can open the case", True)
    check("analyst has no decision form (no review:decide)", page.locator("text=Record your decision").count() == 0)
    logout(page)

    # --- reviewer: claim + decide ---------------------------------------
    login(page, "reviewer@returntrust.ai")
    nav = [a.inner_text() for a in page.query_selector_all("nav[aria-label=Main] a")]
    check("reviewer does NOT see Audit, Users, Policy, What-if, Assess", not any(x in nav for x in ["Audit logs", "Users & roles", "Policy simulator", "What-if simulator", "Risk assessment"]), str(nav[1:]))
    page.goto(BASE + "/audit"); page.wait_for_selector("text=Access denied", timeout=8000)
    check("reviewer typing /audit sees Access denied (and no log rows)", page.locator("tbody tr").count() == 0)
    page.goto(BASE + "/review"); page.wait_for_selector("h1:has-text('Human review')")
    page.wait_for_selector(f"text={case_id}")
    page.locator(f"tr:has-text('{case_id}') >> text=Claim").click()
    page.wait_for_selector("text=Case claimed")
    page.click("button[role=tab]:has-text('My cases')")
    check("claimed case appears under My cases", page.locator(f"a:has-text('{case_id}')").count() == 1)
    page.click(f"a:has-text('{case_id}')"); page.wait_for_selector("text=Record your decision")
    page.click("text=Record decision")
    check("submitting without a decision shows a validation error", page.locator("text=Choose a decision").count() == 1)
    page.select_option("#rv-decision", "MARK_CONFIRMED_ABUSE"); page.fill("#rv-notes", "UI e2e: coordinated device use")
    page.click("text=Record decision")
    page.wait_for_selector("text=Decision recorded"); page.wait_for_selector("text=Case resolved")
    check("case shows Resolved and the decision history", page.locator("text=Confirm abuse").count() + page.locator("text=Mark confirmed abuse").count() >= 1 and page.locator("text=UI e2e: coordinated device use").count() == 1)
    shot(page, "case_resolved")
    page.goto(BASE + "/"); page.wait_for_selector("text=Top open cases")
    check("dashboard no longer lists the resolved case as open", page.locator(f"a:has-text('{case_id}')").count() == 0)
    logout(page)

    # --- admin: audit + users -------------------------------------------
    login(page, "admin@returntrust.ai")
    page.goto(BASE + "/audit"); page.wait_for_selector("h1:has-text('Audit logs')")
    page.fill("input[aria-label='Search audit logs']", case_id); page.wait_for_timeout(900)
    rows = page.locator("tbody tr").all_inner_texts()
    txt = " ".join(rows)
    check("audit log shows scoring, assignment and reviewer decision for the case", all(k in txt for k in ["Model scored", "Case assigned", "Reviewer decision"]) and "reviewer@returntrust.ai" in txt, f"{len(rows)} rows")
    shot(page, "audit")
    page.goto(BASE + "/network"); page.wait_for_selector("h1:has-text('Network intelligence')")
    page.goto(BASE + "/users"); page.wait_for_selector("text=Add user")
    check("admin sees user management with all three seeded users", page.locator("tbody tr").count() >= 3)
    shot(page, "users")

    # --- mobile layout ---------------------------------------------------
    m = browser.new_context(viewport={"width": 390, "height": 800}).new_page()
    m.on("pageerror", lambda e: js_errors.append(str(e)))
    login(m, "admin@returntrust.ai")
    check("mobile: sidebar hidden behind a menu button", m.locator("aside").first.is_hidden() and m.locator("button[aria-label='Open menu']").is_visible())
    m.click("button[aria-label='Open menu']"); m.click("nav[aria-label=Main]:visible >> text=Return requests")
    m.wait_for_selector("h1:has-text('Return requests')")
    overflow = m.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
    check("mobile: no horizontal page overflow on Return requests", not overflow)
    for path in ["/", "/assess", "/cases", "/policy"]:
        m.goto(BASE + path); m.wait_for_timeout(1200)
        check(f"mobile: no horizontal page overflow on {path}", not m.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"))
    shot(m, "mobile_dashboard")

    # --- session expiry --------------------------------------------------
    m.evaluate("localStorage.setItem('returntrust.token','garbage')"); m.goto(BASE + "/cases")
    m.wait_for_url("**/login", timeout=10000)
    check("a bad/expired stored token sends you back to login", "/login" in m.url)

    check("no uncaught JS errors", not js_errors, str(js_errors))
    browser.close()

failed = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
sys.exit(1 if failed else 0)
