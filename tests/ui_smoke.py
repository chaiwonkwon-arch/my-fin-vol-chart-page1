"""Optional local browser smoke test (playwright + Chromium)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1050})
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((root/'index.html').as_uri())
    page.wait_for_selector('#metrics .metric')
    assert '501' in page.locator('#coverage').inner_text()
    assert '제한 검증본' in page.locator('#notice').inner_text()
    assert page.locator('#historyChart').evaluate('(el)=>el.width>500')
    page.locator('[data-y="1"]').click()
    assert '501 거래일' not in page.locator('#freq').inner_text()
    page.locator('#selectedDate').select_option('0')
    assert '판정 보류' in page.locator('#regime').inner_text()
    page.locator('#latest').click()
    page.locator('[data-edit="vix"]').click()
    page.locator('#threshold0').fill('19')
    page.locator('#apply').click()
    assert '19 / 26 / 32' in page.locator('[data-edit="vix"]').inner_text()
    page.locator('#indicator').select_option('putCall')
    page.locator('#theme').click()
    assert page.locator('body').evaluate("el=>el.classList.contains('dark')")
    page.locator('#theme').click()
    page.locator('[data-y="0"]').click()
    page.screenshot(path=str(root.parent/'barbell_v4_test.png'),full_page=True)
    assert not errors,errors
    browser.close();print('UI smoke test passed (file://, date, period, threshold, missing chart, theme)')
