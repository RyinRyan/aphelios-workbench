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

    # 三个总览使用同一组样例回执，版本冻结日期和完成率分别展示。
    expect(main.locator(".daily")).to_contain_text("复核 TC-017")
    expect(main.locator(".appGrid .appBtn")).to_have_count(6)
    main.get_by_text("展开工作建议", exact=False).click()
    expect(main.locator(".daily")).to_contain_text("查看全部待办")
    navigate("版本空间")
    expect(main.locator(".versionMetric strong")).to_have_text(["12", "3", "19", "11"])
    expect(main.locator(".releaseTable tbody tr")).to_have_count(3)
    expect(main.locator(".releaseFocus")).to_contain_text("复核 TC-017")
    click("去复核")
    expect(dialog).to_contain_text("TC-017")
    page.keyboard.press("Escape")
    main.locator(".receiptLink").click()
    expect(dialog.locator(".ev")).to_have_count(3)
    page.keyboard.press("Escape")
    click("进入测试团队")
    expect(team).to_have_value("0")
    expect(main.locator(".routeTools .workTabs span")).to_have_text(["31", "1", "16", "14", "8", "39"])
    expect(main.locator(".flowMap .mapMini")).to_be_visible()
    expect(main.locator(".flowMap .mapMini span")).to_have_count(5)
    expect(main.locator(".mapTitle .groupSize")).to_have_text("8 项")
    expect(main.locator(".routeSection").first.locator(".routeRow")).to_have_count(6)
    expect(main.locator(".routeRow").filter(has_text="IR-009")).to_contain_text("30/55")
    expect(main.locator(".prerequisites .routeLink")).to_have_count(5)
    main.locator(".moreGaps summary").click()
    expect(main.locator(".moreGaps .routeLink:visible")).to_have_count(5)
    main.locator(".prerequisites .routeLink").filter(has_text="TC-017").click()
    expect(main.locator('.mapNode[data-key="cause"]')).to_have_attribute("aria-pressed", "true")
    page.keyboard.press("Escape")
    page.get_by_label("按团队成员筛选").select_option("7")
    expect(main.locator(".routeSelect .workName small").first).to_contain_text("陆宁")
    main.locator(".workTabs button").filter(has_text="执行中").click()
    expect(main.locator(".noitems")).to_be_visible()
    page.get_by_label("按团队成员筛选").select_option("-1")
    expect(main.locator(".routeRow")).to_have_count(1)
    main.locator(".routeRow .tiny").click()
    expect(dialog).to_contain_text("AS-27006")
    expect(dialog.get_by_text("模拟接收测试平台回执")).to_have_count(0)
    page.keyboard.press("Escape")
    for title in ("今日", "团队空间", "版本空间"):
        navigate(title)
        for width in (1360, 1024, 390, 320):
            page.set_viewport_size({"width": width, "height": 765})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (title, width)
            assert page.evaluate("surface.scrollWidth <= surface.clientWidth"), (title, width)
        page.set_viewport_size({"width": 1440, "height": 960})

    navigate("个人待办")
    expect(page.get_by_label("选择版本")).to_have_count(0)
    current = main.locator(".personalRow").filter(has_text="复核 TC-017")
    panel = main.locator(".taskSteps:visible").first
    expect(main.locator(".workRail")).to_have_count(0)
    expect(page.locator("#side .navCount")).to_have_text("10")
    expect(main.locator(".workTabs button span")).to_have_text(["19", "10", "0", "2", "5", "2", "1"])
    expect(main.locator(".blockTitle span")).to_have_text(["3", "1", "3", "3"])
    expect(main.locator(".personalRow")).to_have_count(10)
    expect(main.locator(".itemStatus")).to_have_text(["待处理"] * 10)
    expect(current.locator("progress")).to_have_attribute("value", "6")
    expect(current.locator("progress")).to_have_attribute("max", "17")
    expect(panel.locator(".wfCaption span")).to_have_text(
        ["TC-017", "缺陷追溯", "Fur-002", "测试管理平台", "TSE · 陆宁", "示例产品 · R27A"]
    )
    group = main.locator(".blockTitle").filter(has_text="测试执行")
    expect(group).to_have_attribute("aria-expanded", "false")
    group.click()
    expect(main.locator(".personalRow:visible")).to_have_count(10)
    group.click()
    search = page.get_by_label("搜索待办或编号")
    search.fill("IR-009")
    expect(main.locator(".personalRow:visible")).to_have_count(1)
    expect(main.locator(".workTabs .on span")).to_have_text("1")
    search.fill("")
    for width, height in ((390, 844), (820, 900), (1280, 720), (1360, 765), (1440, 900)):
        page.set_viewport_size({"width": width, "height": height})
        if width >= 1280:
            assert group.evaluate("el => el.getBoundingClientRect().bottom <= innerHeight"), width
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        assert page.evaluate("""() => ![...document.querySelectorAll('#side, #main, #main *')].some(el =>
            (el.scrollHeight > el.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(el).overflowY)) ||
            (el.scrollWidth > el.clientWidth + 1 && /auto|scroll/.test(getComputedStyle(el).overflowX)))"""), width
    expect(current).to_have_attribute("aria-expanded", "true")
    expect(panel.locator('[aria-current="step"]')).to_contain_text("失败归因")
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
    panel.get_by_text("查看团队线路", exact=True).click()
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
    navigate("版本空间")
    expect(main.locator(".releaseFocus")).to_contain_text("登记产品问题 DTS-001")
    expect(main.locator(".releaseTable")).to_contain_text("待登记缺陷")
    navigate("今日")
    expect(main.locator(".daily")).not_to_contain_text("复核 TC-017")
    navigate("个人待办")
    expect(main.locator(".workTabs .on span")).to_have_text("9")
    expect(page.locator("#side .navCount")).to_have_text("9")
    expect(main.locator(".blockTitle span")).to_have_text(["2", "1", "3", "3"])
    main.locator(".workTabs button").filter(has_text="他人处理").click()
    expect(main.locator(".personalRow").filter(has_text="登记产品问题")).to_have_count(1)
    role.select_option("9")
    expect(main.locator(".personalRow").filter(has_text="登记产品问题")).to_have_count(1)

    # TE 通过 AgentSpace 摘要查看 IR-006，收到来源回执后进入失败分析。
    main.locator(".workTabs button").filter(has_text="Agent 执行中").click()
    expect(panel.locator(".wfNote:visible")).to_contain_text("55/100")
    click("查看 AgentSpace 摘要")
    expect(dialog).to_contain_text("AS-27006")
    dialog.get_by_text("模拟接收测试平台回执", exact=True).click()
    page.keyboard.press("Escape")
    role.select_option("7")
    navigate("团队空间")
    for ref in ("IR-006", "IR-009"):
        expect(main.locator(".routeRow").filter(has_text=ref)).to_contain_text("失败用例分析")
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
