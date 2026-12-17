"""行云 Next 离线原型的浏览器回归检查。每次使用新的本地样例。"""

from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def check(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4000)
    page.goto((Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri())
    main = page.locator("#main")
    dialog = page.locator("#modal")
    role = page.get_by_label("切换角色", exact=True)
    team = page.get_by_label("切换团队", exact=True)

    def navigate(name):
        page.locator("#side button").filter(has_text=name).first.click()

    def click(name):
        main.get_by_text(name, exact=True).click()

    navigate("个人待办")
    expect(page.get_by_label("选择版本")).to_have_count(0)
    current = main.locator(".personalRow").filter(has_text="复核 TC-017")
    panel = main.locator(".taskSteps:visible").first
    assert current.bounding_box()["height"] <= 44
    assert panel.bounding_box()["height"] < 210
    assert main.locator(".trackItem").first.bounding_box()["height"] <= 72
    assert main.locator(".personalRow").last.bounding_box()["y"] < 860
    expect(current).to_have_attribute("aria-expanded", "true")
    expect(panel.locator(".wfPoint")).to_have_count(6)
    expect(panel.locator(".wfNote:visible")).to_contain_text("CRITICAL")
    panel.locator(".wfPoint").first.click()
    expect(panel.locator(".wfNote:visible")).to_contain_text("保留 B1 原始结果")
    expect(panel.locator(".wfControls")).to_be_hidden()
    panel.locator(".wfPoint").nth(2).click()
    expect(panel.locator(".wfNote:visible")).to_contain_text("等待 复核 TC-017")
    expect(panel.locator(".wfControls")).to_be_hidden()
    panel.get_by_role("button", name="回到当前步骤").click()
    expect(panel.locator(".wfControls")).to_be_visible()
    expect(dialog).to_be_hidden()
    current.click()
    expect(current).to_have_attribute("aria-expanded", "false")
    current.click()
    main.locator(".trackItem").filter(has_text="复核 TC-017").click()
    expect(main.locator(".hop.now")).to_contain_text("复核 TC-017")
    tip = page.locator("#workflowTip")
    diagram = main.locator(".flowMap")
    cause = diagram.locator('[data-key="cause"]')
    dev = diagram.locator('[data-key="dev4"]')
    expect(cause).to_have_attribute("aria-pressed", "true")
    expect(diagram.locator(".mapTitle")).to_contain_text("6/17")
    expect(diagram.locator('path[data-to="pack1"]')).to_have_count(2)
    dev.hover()
    expect(tip).to_contain_text("复核 TC-017")
    page.keyboard.press("Escape")
    expect(tip).to_be_hidden()
    dev.focus()
    expect(tip).to_contain_text("TSDD")
    expect(tip.locator(".wfChips span")).to_have_count(11)
    dev.click()
    expect(dev).to_have_attribute("aria-pressed", "true")
    tip.get_by_role("button", name="关闭工作流详情").click()
    expect(tip).to_be_hidden()
    diagram.locator("summary").click()
    expect(diagram.locator(".mapCanvas")).to_be_hidden()
    expect(diagram.locator(".mapMini")).to_be_visible()
    diagram.locator("summary").click()
    expect(cause).to_be_visible()
    cause.click()
    cause.click()
    expect(tip).to_be_hidden()
    click("查看作业依据")
    dialog.get_by_text("模拟收到回执", exact=True).click()
    page.keyboard.press("Escape")
    expect(main.locator(".hop.now")).to_contain_text("登记产品问题 DTS-001")
    navigate("个人待办")
    main.locator(".workTabs button").filter(has_text="他人处理").click()
    expect(main.locator(".personalRow").filter(has_text="登记产品问题")).to_have_count(1)
    role.select_option("9")
    expect(main.locator(".personalRow").filter(has_text="登记产品问题")).to_have_count(1)

    # 执行中只查看 AgentSpace 摘要。收到测试平台回执后才推进到失败分析。
    role.select_option("7")
    main.locator(".workTabs button").filter(has_text="Agent 执行中").click()
    expect(panel.locator(".wfNote:visible")).to_contain_text("55/100")
    click("查看 AgentSpace 摘要")
    expect(dialog).to_contain_text("AS-27009")
    dialog.get_by_text("模拟接收测试平台回执", exact=True).click()
    page.keyboard.press("Escape")
    navigate("团队空间")
    expect(main.locator(".routeRow").filter(has_text="IR-009")).to_contain_text("失败用例分析")
    click("计划与质量")
    expect(main.locator(".gantt")).to_be_visible()
    expect(main.get_by_text("创建测试计划")).to_have_count(0)

    # 切换至转测前。两项前置齐套后，仅出现转测待办。
    team.select_option(label="研发团队")
    click("需求交付")
    click("切换时点")
    dialog.get_by_text("转测前", exact=False).click()
    click("任务流转")
    expect(team.locator("option")).to_have_text(["研发团队"])
    expect(page.locator("#side")).not_to_contain_text("测试团队")
    main.locator(".routeSelect").filter(has_text="汇总 Fur-002").first.click()
    expect(main.locator(".hop").first).to_contain_text("缺 1 项")
    dev.click()
    expect(tip).to_contain_text("4 / 11")
    expect(tip.locator(".here")).to_contain_text("调测项对齐")
    expect(tip).to_contain_text("汇总 Fur-002 整体转测包")
    page.keyboard.press("Escape")
    main.locator(".hop").first.get_by_text("Dev AR-004 开发自验证").click()
    click("查看作业依据")
    dialog.get_by_text("模拟收到回执", exact=True).click()
    page.keyboard.press("Escape")
    expect(main.locator(".hop.now")).to_contain_text("汇总 Fur-002")
    expect(main.locator(".hop.now")).to_contain_text("待处理")
    expect(main.locator(".hop").last).to_contain_text("等待前置")
    for width in (390, 820, 1280):
        page.set_viewport_size({"width": width, "height": 880})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    assert not errors, errors


def check_dialogue(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.clock.install()
    page.set_default_timeout(3000)
    page.goto((Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri())
    prompt = page.locator("#prompt")
    live = page.locator("#liveReply")
    last = page.locator(".chat > .reply").last

    def send(text):
        prompt.fill(text)
        prompt.press("Enter")
        expect(live).to_be_visible()
        expect(live.locator(".conclusion, form, iframe")).to_have_count(0)

    def finish():
        page.clock.fast_forward(6500)
        expect(live).to_have_count(0)
        expect(last.locator(".conclusion")).to_be_visible()

    first = "Fur-002 为什么还不能验收？"
    send(first)
    partial = live.locator(".prose").inner_text()
    page.clock.fast_forward(850)
    expect(live.locator(".prose")).not_to_have_text(partial)
    page.locator("#side").get_by_text("新对话", exact=True).click()
    send("我的待办")
    live.get_by_text("停止生成").click()
    page.clock.fast_forward(6500)
    expect(last).to_contain_text("已停止生成")
    expect(last).not_to_contain_text("TC-017")
    page.locator("#side button").filter(has_text=first).click()
    expect(last.locator(".conclusion")).to_contain_text("TC-017")
    expect(live).to_have_count(0)

    send("帮我查看当前需求交付进展")
    prompt.fill("尚未发送的下一条问题")
    finish()
    expect(prompt).to_have_value("尚未发送的下一条问题")
    last.locator("summary").click()
    expect(last.locator("iframe")).to_be_visible()
    send("每天9点查看测试进展")
    expect(page.locator("#modal")).to_be_hidden()
    finish()
    last.get_by_text("核对定时设置").click()
    expect(page.locator("#kind")).to_have_value("2")
    page.keyboard.press("Escape")

    send("/跟进 Fur-002 请陈清明天前确认回归范围")
    expect(page.locator("#titleInput")).to_have_count(0)
    page.reload()
    page.locator("#side button").filter(has_text=first).click()
    finish()
    expect(page.locator("#titleInput")).to_have_value("确认回归范围")
    expect(last).to_contain_text("当前尚未下发")
    last.get_by_text("取消", exact=True).click()
    expect(last).to_contain_text("未创建任务")
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        try:
            check(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_dialogue(browser.new_page(viewport={"width": 1280, "height": 800}))
        finally:
            browser.close()
    print("Focus Desk smoke test passed.")
