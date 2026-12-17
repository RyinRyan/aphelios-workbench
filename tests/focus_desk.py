"""行云 Next 离线原型的浏览器回归检查。每次使用新的本地样例。"""

import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def check_workspace_copy(page):
    for area in ("#side", "#head", "#main", "#modal[open]"):
        expect(page.locator(area).get_by_text(re.compile(r"离线演示|演示|模拟|样例数据|只读快照|本地规则"))).to_have_count(0)


def check(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4000)
    page.goto((Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri() + "#/chat")
    main = page.locator("#main")
    dialog = page.locator("#modal")
    role = page.get_by_label("切换角色", exact=True)
    team = page.get_by_label("切换团队", exact=True)

    def navigate(name):
        page.locator("#side button").filter(has_text=name).first.click()

    def click(name):
        main.get_by_text(name, exact=True).click()

    # 访问原工作区的新对话。页面切换不改变工作台边界或个人配置入口的位置。
    side = page.locator("#side")
    expect(main.locator("#prompt")).to_have_value("")
    check_workspace_copy(page)
    expect(side.get_by_text("今日", exact=True)).to_have_count(0)
    expect(main.locator(".daily, .appGrid")).to_have_count(0)
    settings = ["定时任务", "连接器", "应用中心"]
    expect(side.locator(".bottom > button")).to_have_text(settings)

    def bounds():
        return page.evaluate("""() => {
            const selectors = ['#side', '#surface', '#head', '#side .bottom', '#side .brand'];
            return selectors.map(selector => {
                const {x, y, width, height} = document.querySelector(selector).getBoundingClientRect();
                return [x, y, width, height];
            });
        }""")

    composer = main.locator(".composer")
    prompt = main.locator("#prompt")
    expect(main.locator(".suggestions button")).to_have_count(3)
    for width, height in ((2040, 986), (1440, 960), (1280, 720), (1024, 768)):
        page.set_viewport_size({"width": width, "height": height})
        initial = bounds()
        assert initial[0][0:2] == [0, 0] and initial[0][3] == height
        assert initial[1] == [initial[0][2], 0, width - initial[0][2], height]
        assert initial[0][2] <= 248 and initial[2][3] == 56
        expect(side.locator("button.primary")).to_have_css("font-size", "14px")
        box = composer.bounding_box()
        assert box["width"] <= 680 and 56 <= box["height"] <= 64, box
        prompt.fill("第一行\n第二行\n第三行")
        assert composer.bounding_box()["height"] > box["height"]
        prompt.fill("")
        assert composer.bounding_box()["height"] == box["height"]
        for name in ["个人待办", "团队空间", "版本空间", *settings, "新对话"]:
            navigate(name)
            expect(dialog).to_be_hidden()
            assert bounds() == initial, (name, width, bounds(), initial)
            assert page.evaluate("surface.scrollWidth <= surface.clientWidth")
            if name in settings:
                expect(main.locator("h1")).to_have_text(name)
                expect(side.locator('[aria-current="page"]')).to_have_text(name)

    for width in (320, 390):
        page.set_viewport_size({"width": width, "height": 844})
        for control in (".attach", "#prompt", ".command", ".scope", ".send"):
            expect(composer.locator(control)).to_be_in_viewport(ratio=1)
        assert composer.evaluate("el => el.scrollWidth <= el.clientWidth")
    for name in settings:
        page.get_by_label("展开或收起导航").click()
        expect(side).to_be_visible()
        navigate(name)
        expect(side).to_be_hidden()
        expect(dialog).to_be_hidden()
        expect(main.locator("h1")).to_have_text(name)
        assert page.evaluate("surface.scrollWidth <= surface.clientWidth")
    page.set_viewport_size({"width": 1440, "height": 960})
    expect(main.locator(".appGrid .appBtn")).to_have_count(6)
    click("工作建议")
    expect(dialog).to_contain_text("复核基础模式用例")
    page.keyboard.press("Escape")
    navigate("定时任务")
    click("新建定时任务")
    dialog.get_by_text("保存定时任务", exact=True).click()
    expect(dialog).to_be_hidden()
    expect(main).to_contain_text("已启用")
    click("暂停")
    expect(main).to_contain_text("已暂停")
    click("恢复")
    click("删除")
    expect(main).to_contain_text("还没有定时任务")
    navigate("连接器")
    pipeline = main.locator(".topic").filter(has_text="流水线")
    pipeline.get_by_text("安装", exact=True).click()
    page.keyboard.press("Escape")
    expect(pipeline).to_contain_text("待授权")
    pipeline.get_by_text("卸载", exact=True).click()
    expect(pipeline).to_contain_text("未安装")

    # 团队与版本使用同一组样例回执，GA 日期和完成率分别展示。
    navigate("版本空间")
    # 快照可独立检索，点击编号显示完整详情。
    records = main.locator("#sourceResults")
    expect(records.locator("tbody tr")).to_have_count(4)
    main.get_by_role("button", name="下一页", exact=True).click()
    expect(records).to_contain_text("IR20250105000105")
    main.locator(".sourceTab").filter(has_text="缺陷跟踪").click()
    main.get_by_label("搜索需求和问题单").fill("US20250101000101")
    expect(records.locator("tbody tr")).to_have_count(1)
    records.get_by_text("DTS2025060100101", exact=True).click()
    expect(dialog).to_contain_text("开发人员实施修改")
    expect(dialog).to_contain_text("林溪")
    check_workspace_copy(page)
    page.keyboard.press("Escape")
    main.locator(".sourceTab").filter(has_text="需求E2E追溯").click()
    expect(records).to_contain_text("IR20250101000101")
    expect(main.locator(".versionMetric strong")).to_have_text(["9", "3", "19", "11"])
    expect(main.locator(".releaseTable tbody tr")).to_have_count(3)
    expect(main.locator(".releaseFocus")).to_contain_text("复核基础模式用例")
    click("去复核")
    expect(dialog).to_contain_text("基础模式用例")
    page.keyboard.press("Escape")
    main.locator(".receiptLink").click()
    expect(dialog.locator(".ev")).to_have_count(3)
    page.keyboard.press("Escape")
    click("进入测试团队")
    expect(team).to_have_value("0")
    expect(main.locator(".teamTabs, .routeTools")).to_have_count(0)
    expect(main.locator(".gantt")).to_be_visible()
    expect(main.locator("#issueTests")).to_be_enabled()
    check_workspace_copy(page)
    main.locator("#qualityRows").get_by_text("IR20250105000105", exact=True).click()
    dialog.get_by_text("查看作业", exact=True).click()
    expect(dialog).to_contain_text("AS-27006")
    expect(dialog.get_by_text("接收测试平台回执")).to_have_count(0)
    page.keyboard.press("Escape")

    # 研发团队仍保留任务流转、前置事项与成员筛选。
    team.select_option(label="研发团队")
    expect(main.locator(".routeTools .workTabs span")).to_have_text(["28", "0", "11", "17", "19", "47"])
    expect(main.locator(".flowMap .mapMini")).to_be_visible()
    expect(main.locator(".mapTitle .groupSize")).to_have_text("8 项")
    expect(main.locator(".routeSection").first.locator(".routeRow")).to_have_count(8)
    total = main.locator(".prerequisites h3 span")
    expect(total).to_have_text("10")
    expect(main.locator(".prerequisites .routeLink")).to_have_count(5)
    main.locator(".moreGaps summary").click()
    expect(main.locator(".moreGaps .routeLink:visible")).to_have_count(5)
    expect(total).to_have_text("10")
    main.locator(".prerequisites .routeLink").filter(has_text="基础模式用例").click()
    expect(main.locator('.mapNode[data-key="cause"]')).to_have_attribute("aria-pressed", "true")
    page.keyboard.press("Escape")
    main.locator(".teamProgress .routeLink").filter(has_text="沈墨").click()
    member = page.get_by_label("按团队成员筛选")
    expect(member).to_have_value("7")
    expect(member).to_be_focused()
    expect(member).to_be_in_viewport(ratio=1)
    expect(main.locator(".routeSelect .workName small").first).to_contain_text("沈墨")
    main.locator(".workTabs button").filter(has_text="执行中").click()
    expect(main.locator(".noitems")).to_be_visible()
    page.get_by_label("按团队成员筛选").select_option("-1")
    expect(main.locator(".routeRow")).to_have_count(0)
    team.select_option(label="测试团队")
    expect(main.locator(".teamTabs")).to_have_count(0)
    for title in ("新对话", "团队空间", "版本空间", *settings):
        navigate(title)
        for width in (1360, 1024, 390, 320):
            page.set_viewport_size({"width": width, "height": 765})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (title, width)
            assert page.evaluate("surface.scrollWidth <= surface.clientWidth"), (title, width)
        page.set_viewport_size({"width": 1440, "height": 960})

    navigate("个人待办")
    expect(page.get_by_label("选择版本")).to_have_count(0)
    current = main.locator(".personalRow").filter(has_text="复核基础模式用例")
    panel = main.locator(".taskSteps:visible").first
    expect(main.locator(".workRail")).to_have_count(0)
    expect(page.locator("#side .navCount")).to_have_text("10")
    expect(main.locator(".workTabs button span")).to_have_text(["19", "10", "0", "2", "5", "2", "1"])
    expect(main.locator(".blockTitle span")).to_have_text(["3", "1", "3", "3"])
    expect(main.locator(".personalRow")).to_have_count(10)
    check_workspace_copy(page)
    expect(main.locator(".itemStatus")).to_have_text(["待处理"] * 10)
    expect(current.locator("progress")).to_have_attribute("value", "6")
    expect(current.locator("progress")).to_have_attribute("max", "17")
    expect(panel.locator(".wfCaption span")).to_have_text(
        ["基础模式用例", "缺陷追溯", "基础模式", "测试管理平台", "TSE · 沈墨", "Orbit NetManager V100R025C00"]
    )
    group = main.locator(".blockTitle").filter(has_text="测试执行")
    expect(group).to_have_attribute("aria-expanded", "false")
    group.click()
    expect(main.locator(".personalRow:visible")).to_have_count(10)
    group.click()
    search = page.get_by_label("搜索待办或编号")
    search.fill("IR20250108000108")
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
    expect(panel.locator(".wfNote:visible")).to_contain_text("基础模式的提示信息与实际操作不符，请核对用例与需求基线。")
    panel.locator(".wfPoint").first.click()
    expect(panel.locator(".wfNote:visible")).to_contain_text("保留首轮原始结果")
    expect(panel.locator(".wfControls")).to_be_hidden()
    panel.locator(".wfPoint").nth(2).click()
    expect(panel.locator(".wfNote:visible")).to_contain_text("等待 复核基础模式用例")
    expect(panel.locator(".wfControls")).to_be_hidden()
    panel.get_by_role("button", name="回到当前步骤").click()
    expect(panel.locator(".wfControls")).to_be_visible()
    expect(dialog).to_be_hidden()
    current.click()
    expect(current).to_have_attribute("aria-expanded", "false")
    current.click()
    panel.get_by_text("查看团队线路", exact=True).click()
    expect(main.locator(".hop.now")).to_contain_text("复核基础模式用例")
    tip = page.locator("#workflowTip")
    diagram = main.locator(".flowMap")
    cause = diagram.locator('[data-key="cause"]')
    dev = diagram.locator('[data-key="dev4"]')
    expect(cause).to_have_attribute("aria-pressed", "true")
    expect(diagram.locator(".mapTitle")).to_contain_text("6/17")
    expect(diagram.locator('path[data-to="pack1"]')).to_have_count(2)
    dev.hover()
    expect(tip).to_contain_text("复核基础模式用例")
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
    dialog.get_by_text("确认收到回执", exact=True).click()
    page.keyboard.press("Escape")
    expect(main.locator(".hop.now")).to_contain_text("登记问题单 DTS2025060100101")
    navigate("版本空间")
    expect(main.locator(".releaseFocus")).to_contain_text("登记问题单 DTS2025060100101")
    expect(main.locator(".releaseTable")).to_contain_text("待登记缺陷")
    navigate("应用中心")
    click("工作建议")
    expect(dialog).not_to_contain_text("复核基础模式用例")
    page.keyboard.press("Escape")
    navigate("个人待办")
    expect(main.locator(".workTabs .on span")).to_have_text("9")
    expect(page.locator("#side .navCount")).to_have_text("9")
    expect(main.locator(".blockTitle span")).to_have_text(["2", "1", "3", "3"])
    main.locator(".workTabs button").filter(has_text="他人处理").click()
    expect(main.locator(".personalRow").filter(has_text="登记问题单")).to_have_count(1)
    role.select_option("9")
    expect(main.locator(".personalRow").filter(has_text="登记问题单")).to_have_count(1)

    # TE 通过 AgentSpace 摘要查看 IR20250105000105，收到来源回执后进入失败分析。
    main.locator(".workTabs button").filter(has_text="Agent 执行中").click()
    expect(panel.locator(".wfNote:visible")).to_contain_text("55/100")
    click("查看 AgentSpace 摘要")
    expect(dialog).to_contain_text("AS-27006")
    dialog.get_by_text("接收测试平台回执", exact=True).click()
    page.keyboard.press("Escape")
    role.select_option("7")
    navigate("团队空间")
    for ref in ("IR20250105000105", "IR20250108000108"):
        expect(main.locator("#qualityRows tr").filter(has_text=ref)).to_contain_text("失败用例分析")
    expect(main.locator(".teamTabs")).to_have_count(0)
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
    main.locator(".routeSelect").filter(has_text="汇总 基础模式").first.click()
    expect(main.locator(".hop").first).to_contain_text("缺 1 项")
    dev.click()
    expect(tip).to_contain_text("4 / 11")
    expect(tip.locator(".here")).to_contain_text("调测项对齐")
    expect(tip).to_contain_text("汇总 基础模式 整体转测包")
    page.keyboard.press("Escape")
    main.locator(".hop").first.get_by_text("开发活动 004 开发自验证").click()
    click("查看作业依据")
    dialog.get_by_text("确认收到回执", exact=True).click()
    page.keyboard.press("Escape")
    expect(main.locator(".hop.now")).to_contain_text("汇总 基础模式")
    expect(main.locator(".hop.now")).to_contain_text("待处理")
    expect(main.locator(".hop").last).to_contain_text("等待前置")
    for width in (390, 820, 1280):
        page.set_viewport_size({"width": width, "height": 880})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    assert not errors, errors


def check_test_dispatch(page):
    """在同一浏览器中切换经理、TSE、TE，核对计划范围与收件人。"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4000)
    page.goto((Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri() + "#/team/details")
    main = page.locator("#main")
    role = page.get_by_label("切换角色", exact=True)
    dialog = page.locator("#modal")
    issue = main.get_by_role("button", name="下发测试任务", exact=True)
    rail = main.locator(".iterationRail button")
    bars = main.locator(".period")
    rows = main.locator("#qualityRows tbody tr")
    expect(main.locator(".teamTabs, .routeTools")).to_have_count(0)
    expect(role).to_have_value("7")
    expect(rail).to_have_count(4)
    expect(bars).to_have_count(3)
    expect(issue).to_be_enabled()
    for width in (390, 820, 1280, 1440):
        page.set_viewport_size({"width": width, "height": 960})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        assert page.evaluate("surface.scrollWidth <= surface.clientWidth"), width
        expect(bars.nth(1)).to_be_visible()
        expect(issue).to_be_in_viewport()

    # 默认的 TSE 也可以从页首开始选需求。取消不切换角色、不派单。
    issue.click()
    expect(dialog.locator('input[name="requirement"]')).to_have_count(7)
    dialog.get_by_text("取消", exact=True).click()
    expect(role).to_have_value("7")
    first = main.get_by_label("选择 IR20250101000101", exact=True)
    first.check()
    expect(main.locator("#issueSelected")).to_be_visible()
    bars.nth(2).click()
    expect(first).not_to_be_checked()
    expect(rows).to_have_count(5)
    expect(rows.filter(has_text="IR20250114000114")).to_have_count(0)
    search = main.get_by_placeholder("查需求编号、名称或责任人")
    search.fill("IR20250101000101")
    for i, expected in enumerate([
        ["IR20250104000104", "IR20250107000107"],
        ["IR20250107000107", "IR20250109000109", "IR20250110000110"],
        ["IR20250109000109", "IR20250111000111", "IR20250113000113", "IR20250114000114"],
        ["US20250101000101", "IR20250101000101", "IR20250102000102", "IR20250105000105", "IR20250108000108", "IR20250109000109", "IR20250114000114"],
    ]):
        rail.nth(i).click()
        expect(search).to_have_value("")
        expect(main.locator("#qualityCount")).to_have_text(str(len(expected)))
        expect(rows.locator("td:nth-child(2) button")).to_have_text(expected)
    expect(first).to_be_checked()
    search.fill("IR20250102000102")
    main.locator("#pickVisible").check()
    expect(main.locator("#pickCount")).to_contain_text("含筛选外 1 项")
    main.locator("#issueSelected").click()
    expect(dialog.locator("input:checked")).to_have_count(2)
    dialog.get_by_text("切换为测试经理并继续", exact=True).click()
    expect(role).to_have_value("6")
    expect(dialog.locator("select[data-ref]")).to_have_count(2)
    check_workspace_copy(page)
    dialog.get_by_text("取消", exact=True).click()
    expect(main.locator("#pickCount")).to_contain_text("已选 2 项")
    issue.click()
    dialog.get_by_label("IR20250101000101 测试人员").select_option("7")
    dialog.get_by_label("IR20250102000102 测试人员").select_option("9")
    dialog.get_by_text("确认下发", exact=True).click()
    search.fill("")
    expect(first).to_have_count(0)
    expect(main.locator("#issueSelected")).to_be_hidden()
    expect(main.locator(".planSummary")).to_contain_text("已下发 2 项")
    issue.click()
    expect(dialog.locator('input[name="requirement"]')).to_have_count(5)
    expect(dialog.locator('input[value="IR20250101000101"]')).to_have_count(0)
    dialog.get_by_text("取消", exact=True).click()
    bars.nth(2).click()
    expect(first).not_to_be_checked()
    page.reload()
    expect(main.locator(".planSummary")).to_contain_text("已下发 2 项")
    expect(rows.filter(has_text="已下发")).to_have_count(2)
    expect(main.locator(".teamTabs")).to_have_count(0)

    page.locator("#side button").filter(has_text="个人待办").first.click()
    tasks = main.locator('.taskGroup[data-group="5"]')
    main.locator(".workTabs button").filter(has_text="我发起的").click()
    expect(tasks.locator(".personalRow")).to_have_count(2)
    role.select_option("7")
    expect(tasks.locator(".personalRow")).to_have_count(1)
    expect(tasks).to_contain_text("IR20250101000101")
    role.select_option("9")
    expect(tasks.locator(".personalRow")).to_have_count(1)
    expect(tasks).to_contain_text("IR20250102000102")
    tasks.get_by_text("查看测试计划", exact=True).click()
    expect(main.locator(".issueBar")).to_contain_text("迭代 4 · 次轮")
    expect(rows).to_have_count(1)
    expect(rows).to_contain_text("IR20250102000102")
    page.locator("#side button").filter(has_text="个人待办").first.click()
    tasks.get_by_text("查看当前作业", exact=True).click()
    dialog.get_by_text("开始测试", exact=True).click()
    tasks.get_by_text("查看当前作业", exact=True).click()
    dialog.get_by_text("反馈结果", exact=True).click()
    expect(tasks).to_have_count(0)
    role.select_option("6")
    page.locator("#side button").filter(has_text="团队空间").first.click()
    expect(main.locator(".teamTabs")).to_have_count(0)
    expect(main.locator("#qualityRows")).to_contain_text("梁星河 · 通过")
    expect(main.locator(".planSummary")).to_contain_text("已反馈 1 项")
    assert not errors, errors


def check_continuity(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4000)
    page.goto((Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri() + "#/chat")
    side = page.locator("#side")
    modal = page.locator("#modal")
    prompt = page.locator("#prompt")

    def navigate(name):
        side.locator("button").filter(has_text=name).first.click()
        expect(page).to_have_title("行云 Next · " + name)

    expect(prompt).to_be_focused()
    draft = '核对 <基础模式用例> & "回归"'
    prompt.fill(draft)
    menu = page.locator(".toolbox button").filter(has_text="命令")
    menu.click()
    expect(menu).to_have_attribute("aria-expanded", "true")
    expect(page.locator("#commands button")).to_have_count(7)
    expect(prompt).to_have_value(draft)
    page.keyboard.press("Escape")
    expect(menu).to_have_attribute("aria-expanded", "false")
    expect(page.locator("#commands button")).to_have_count(0)
    expect(prompt).to_have_value(draft)
    menu.click()
    page.locator("#commands button").filter(has_text="/风险").click()
    expect(prompt).to_have_value("/风险 " + draft)
    page.locator("#upload").set_input_files(
        {"name": "note.txt", "mimeType": "text/plain", "buffer": b"draft"}
    )
    expect(page.locator("#attached")).to_contain_text("note.txt")
    navigate("个人待办")
    navigate("新对话")
    expect(prompt).to_be_focused()
    expect(prompt).to_have_value("/风险 " + draft)
    expect(page.locator("#attached")).to_contain_text("note.txt")

    examples = side.locator(".examples button")
    examples.filter(has_text="/待办").click()
    expect(examples).to_have_count(4)
    expect(side.get_by_text("最近对话", exact=True)).to_be_visible()
    expect(page.locator("#attached")).to_be_empty()
    prompt.fill("\n历史对话的草稿")
    navigate("新对话")
    expect(prompt).to_have_value("/风险 " + draft)
    expect(page.locator("#attached")).to_contain_text("note.txt")
    side.locator(".navList > button").filter(has_text="/待办").click()
    expect(prompt).to_have_value("\n历史对话的草稿")

    navigate("个人待办")
    steps = page.locator(".taskSteps:visible").first
    steps.get_by_text("查看当前作业", exact=True).click()
    modal.locator("#handover").fill(draft)
    modal.locator("button").filter(has_text="执行首轮").first.click()
    expect(modal.locator("#handover")).to_have_count(0)
    modal.locator("button").filter(has_text="复核基础模式用例").click()
    expect(modal.locator("#handover")).to_have_value(draft)
    page.keyboard.press("Escape")
    search = page.get_by_label("搜索待办或编号")
    search.fill("复核基础模式用例")
    expect(page.locator(".personalRow")).to_have_count(1)
    expect(page.locator(".personalRow")).to_contain_text("基础模式用例")
    page.locator(".workTabs button").filter(has_text="我参与的").click()
    steps.get_by_text("查看团队线路", exact=True).click()
    navigate("个人待办")
    expect(search).to_have_value("复核基础模式用例")
    expect(page.locator(".workTabs .on")).to_contain_text("我参与的")
    expect(page.locator(".personalRow")).to_have_count(1)

    navigate("新对话")
    page.get_by_role("button", name="搜索工作区", exact=True).click()
    modal.locator("#s").fill("复核基础模式用例")
    for action in ("返回搜索结果", "关闭", "Escape"):
        modal.locator("#hits button").filter(has_text="查看").click()
        expect(modal.locator("#caption")).to_contain_text("基础模式用例")
        if action == "Escape":
            page.keyboard.press(action)
        else:
            modal.locator("button").filter(has_text=action).click()
        expect(modal.locator("#s")).to_have_value("复核基础模式用例")
        expect(modal.locator("#hits")).to_contain_text("基础模式用例")
    page.keyboard.press("Escape")
    expect(modal).to_be_hidden()

    navigate("版本空间")
    assert page.url.endswith("#/release")
    page.reload()
    expect(page.locator(".versionPage")).to_be_visible()
    navigate("应用中心")
    page.go_back()
    expect(page).to_have_title("行云 Next · 版本空间")
    page.go_forward()
    expect(page).to_have_title("行云 Next · 应用中心")
    assert not errors, errors


def check_dialogue(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.clock.install()
    page.set_default_timeout(3000)
    page.goto((Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri() + "#/chat")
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

    first = "基础模式为什么还不能验收？"
    send(first)
    partial = live.locator(".prose").inner_text()
    page.clock.fast_forward(850)
    expect(live.locator(".prose")).not_to_have_text(partial)
    page.locator("#side").get_by_text("新对话", exact=True).click()
    send("我的待办")
    live.get_by_text("停止生成").click()
    page.clock.fast_forward(6500)
    expect(last).to_contain_text("已停止生成")
    expect(last).not_to_contain_text("基础模式用例")
    page.locator("#side button").filter(has_text=first).click()
    expect(last.locator(".conclusion")).to_contain_text("基础模式用例")
    expect(live).to_have_count(0)

    send("帮我查看当前需求交付进展")
    prompt.fill("尚未发送的下一条问题")
    finish()
    expect(prompt).to_have_value("尚未发送的下一条问题")
    last.locator("summary").click()
    expect(last.locator("iframe")).to_be_visible()
    check_workspace_copy(page)
    expect(last.frame_locator("iframe").locator("body")).not_to_contain_text(re.compile("演示|模拟|离线"))
    send("每天9点查看测试进展")
    expect(page.locator("#modal")).to_be_hidden()
    finish()
    last.get_by_text("核对定时设置").click()
    expect(page.locator("#kind")).to_have_value("2")
    page.keyboard.press("Escape")

    send("/跟进 基础模式 请许安然明天前确认回归范围")
    expect(page.locator("#titleInput")).to_have_count(0)
    thread_url = page.url
    page.reload()
    expect(page).to_have_url(thread_url)
    expect(page).to_have_title("行云 Next · 对话")
    finish()
    expect(page.locator("#titleInput")).to_have_value("确认回归范围")
    expect(last).to_contain_text("当前尚未下发")
    last.get_by_text("取消", exact=True).click()
    expect(last).to_contain_text("未创建任务")
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as playwright:
        chrome = os.getenv("CHROME_PATH")
        browser = playwright.chromium.launch(**({"executable_path": chrome} if chrome else {"channel": "chrome"}))
        try:
            check(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_test_dispatch(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_continuity(browser.new_page(viewport={"width": 1280, "height": 800}))
            check_dialogue(browser.new_page(viewport={"width": 1280, "height": 800}))
        finally:
            browser.close()
    print("Focus Desk smoke test passed.")
