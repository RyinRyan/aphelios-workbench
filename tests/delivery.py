"""Playwright coverage for the MAE-CN workspace, using fresh browser storage."""
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


URL = os.getenv("DESK_URL") or (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()


def check(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(5000)
    main, modal = page.locator("#main"), page.locator("#modal")

    def control(cmd, root=None):
        root = root or (modal if modal.is_visible() else page)
        return root.locator(f'button[data-do="{cmd}"]').first

    def click(cmd, root=None):
        control(cmd, root).click()

    def switch(view):
        click("roles")
        click("nav:" + view)

    def comment(cmd, text):
        modal.locator("textarea").fill(text)
        click("reason:" + cmd)

    def expect_text(text):
        expect(main).to_contain_text(text)

    page.goto(URL)
    expect(page).to_have_url(URL + "#/delivery/team")
    expect(main.locator(".d-ir")).to_have_count(3)
    expect_text("缺联调报告")
    click("inbox")
    expect(modal).to_contain_text("协作跟踪 · 3")
    page.keyboard.press("Escape")
    click("expand:1")
    expect_text("认证入口")
    click("tab:1")
    expect_text("44 / 40 h")
    click("tab:2")
    expect_text("业务验收")
    click("tab:0")
    click("filter")
    click("filterBy:有阻塞")
    expect(main.locator(".d-ir")).to_have_count(1)
    click("plan")
    modal.get_by_label("目标批次").select_option("B3")
    modal.get_by_label("联调环境").select_option("LAB-07")
    click("savePlan")
    expect_text("B3 待首测")
    expect_text("B2 回归中")
    click("nav:development", main)
    expect_text("LAB-07")
    click("inbox")
    expect(modal).to_contain_text("待我处理 · 1")
    page.keyboard.press("Escape")
    expect(control("submit")).to_be_disabled()
    switch("acceptance")
    expect(control("approve")).to_be_disabled()
    switch("quality")
    expect(control("receive")).to_be_disabled()
    click("assign")
    modal.get_by_label("Test AR-005 责任人").select_option("2")
    modal.get_by_label("Test AR-006 责任人").select_option("3")
    click("issue")
    expect(main.locator(".d-testrow.focus")).to_contain_text("陆宁")

    # A partial handoff cannot be submitted. A returned receipt has to be regenerated.
    switch("development")
    click("run")
    page.reload()
    expect(control("submit")).to_be_enabled()
    click("submit")
    click("job:1")
    expect(page.locator(".d-role")).to_contain_text("陆宁")
    page.reload()
    expect(page.locator(".d-role")).to_contain_text("陆宁")
    click("return")
    click("reason:return")
    expect(modal.get_by_role("alert")).to_contain_text("请先补齐")
    comment("return", "请补充重试记录")
    switch("development")
    expect_text("请补充重试记录")
    expect(control("submit")).to_be_disabled()
    click("run")
    click("submit")
    click("job:1")
    click("receive")
    click("test:1")
    expect(control("sign:1")).to_have_count(0)
    click("test:1")
    click("sign:1")
    switch("acceptance")
    expect_text("2 项 SR 已验收")
    expect(control("approve")).to_be_disabled()
    click("nav:team", main)
    click("job:0", main)
    expect(page.locator(".d-role")).to_contain_text("方乔")
    click("test:0")
    expect(control("sign:0")).to_have_count(0)
    click("closeDts")
    click("sign:0")
    switch("acceptance")
    expect_text("3 项 SR 已验收")
    click("reject")
    comment("reject", "请附上三项签收记录")
    click("supplement")
    expect(modal).to_contain_text("三项签收记录")
    comment("supplement", "三项记录已齐备")
    switch("acceptance")
    expect_text("三项记录已齐备")
    main.locator("textarea").fill("交付通过")
    click("approve")
    click("writeback")
    click("record")
    page.reload()
    expect_text("已回填至 R27A")
    switch("acceptance")
    with page.expect_download() as download:
        click("export")
    report = download.value.path().read_text(encoding="utf-8-sig")
    for item in ("已回填", "交付通过", "Test AR-006", "B3", "DTS-001", "已关闭"):
        assert item in report, item

    # A separate time point must not overwrite the work just completed.
    click("roles")
    click("points")
    click("point:B3")
    expect(control("approve")).to_be_enabled()
    click("roles")
    click("points")
    click("point:B2")
    expect_text("已回填至 R27A")
    click("config")
    click("points")
    click("reset")
    click("resetNow")
    expect_text("缺联调报告")
    switch("design")
    main.locator('[data-draft="ask"]').fill("<b>回归进度</b>")
    click("send")
    expect_text("<b>回归进度</b>")
    click("invite")
    switch("expert")
    main.locator("textarea").fill("保留原值")
    click("comment")
    switch("design")
    expect_text("保留原值")
    click("revise")
    comment("revise", "旧值不变")
    click("reviewDesign")
    click("designBack")
    comment("designBack", "还需要覆盖空值")
    switch("design")
    expect_text("还需要覆盖空值")
    click("revise")
    comment("revise", "缺失和空值均保留原值")
    click("reviewDesign")
    click("approveDesign")
    click("job:0", main)
    expect_text("0 / 12 条通过")

    # Expert judgement and re-evaluation are both required before publication.
    switch("agent")
    click("request")
    click("nav:expert", main)
    expect(control("approveSkill")).to_be_disabled()
    click("rejectSkill")
    comment("rejectSkill", "补充空值回归")
    switch("agent")
    click("diff")
    click("evaluation")
    click("request")
    click("nav:expert", main)
    click("approveSkill")
    switch("agent")
    click("publish")
    expect_text("已发布")

    click("search")
    page.get_by_label("搜索编号").fill("SR-003")
    click("sr:2")
    expect(modal).to_contain_text("Dev AR-008")
    page.keyboard.press("Escape")
    click("workspaces")
    click("legacy:0")
    expect(page.locator("#prompt")).to_be_visible()
    page.locator("#side").get_by_text("特性交付小队").click()
    expect_text("交付全景")
    page.go_back()
    expect(page.locator("#prompt")).to_be_visible()
    page.go_forward()
    expect_text("交付全景")

    for width, height in ((1586, 992), (1280, 720), (1024, 768), (820, 900), (390, 844), (320, 640)):
        page.set_viewport_size({"width": width, "height": height})
        for view in ("team", "development", "quality", "design", "acceptance", "agent", "expert"):
            switch(view)
            assert page.evaluate("""() => ['html','#head','#main','#surface'].every(sel => {
                const el = document.querySelector(sel);
                return el.scrollWidth <= el.clientWidth + 1;
            })"""), (view, width)
            if view == "team" and width >= 1024:
                expect(page.locator(".d-calendar")).to_be_in_viewport(ratio=0.95)
        if width < 800:
            click("menu")
            click("nav:team", page.locator("#side"))
            expect(page.locator("#side")).to_be_hidden()
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as playwright:
        chrome = os.getenv("CHROME_PATH")
        browser = playwright.chromium.launch(**({"executable_path": chrome} if chrome else {"channel": "chrome"}))
        try:
            check(browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce"))
        finally:
            browser.close()
    print("Role-based delivery smoke test passed.")
