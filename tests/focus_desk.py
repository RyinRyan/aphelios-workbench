"""行云 Next 离线原型的浏览器回归检查。每次使用新的本地样例。"""

import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def open_specialty(page):
    expect(page.locator(".deliveryTable")).to_be_visible()
    page.get_by_role("button", name="专项视图", exact=True).click()


def open_delivery_flow(page):
    expect(page.locator(".roomThread")).to_be_visible()
    page.locator("#roomProgress").get_by_role("button", name="完整流程", exact=True).click()


def check_workspace_copy(page):
    for area in ("#side", "#head", "#main", "#modal[open]", "#workflowTip", "#vsWorkflowCard"):
        expect(page.locator(area).get_by_text(re.compile(r"离线演示|演示|模拟|样例数据|只读快照|本地规则|悬浮或点击|价值流 ·|编排|平台边界|观测与审核|查看团队线路|团队中定位|查看测试计划|新建(?:个人|团队)?跟进|发起(?:个人)?跟进"))).to_have_count(0)


def set_test_role(page, person):
    """为跨人交接用例设置当前处理人，个人待办不提供岗位切换控件。"""
    person = int(person)
    page.evaluate("person => changeRole(person)", person)
    assert page.evaluate("[db.role, root.role]") == [person, person]


def check_inbox_filters(page):
    toolbar = page.locator("#main .inboxToolbar")
    expect(toolbar.locator(".workTabs")).to_be_visible()
    expect(toolbar.locator(".catFilterBar")).to_be_visible()
    expect(toolbar.get_by_text("开发协同", exact=True)).to_have_count(0)
    expect(page.get_by_label("岗位视角", exact=True)).to_have_count(0)
    expect(toolbar.locator("select")).to_have_count(0)


def check(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4000)
    page.goto((Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri())
    main = page.locator("#main")
    dialog = page.locator("#modal")
    team = page.get_by_label("切换团队", exact=True)

    def navigate(name):
        page.locator("#side button").filter(has_text=name).first.click()

    def click(name):
        main.get_by_text(name, exact=True).click()

    # 打开即新对话。页面切换不改变工作台边界或个人配置入口的位置。
    side = page.locator("#side")
    expect(main.locator("#prompt")).to_have_value("")
    check_workspace_copy(page)
    expect(side.get_by_text("今日", exact=True)).to_have_count(0)
    expect(main.locator(".daily, .appGrid")).to_have_count(0)
    settings = ["定时任务", "连接器", "应用中心"]
    expect(side.locator(".bottom > button")).to_have_text(settings)
    expect(side.locator(".utilities button")).to_have_text(["工作记忆", "数据与授权"])
    navigate("数据与授权")
    expect(dialog).to_contain_text("管理连接器")
    expect(dialog).not_to_contain_text("操作记录")
    page.keyboard.press("Escape")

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
    expect(main.locator(".appGrid .appBtn")).to_have_count(5)
    expect(main).not_to_contain_text("发起跟进")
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
    assert page.evaluate("!('events' in db)")
    pipeline.get_by_text("卸载", exact=True).click()
    expect(pipeline).to_contain_text("未安装")

    # 团队与版本使用同一组样例回执，GA 日期和完成率分别展示。
    navigate("版本空间")
    expect(main.locator(".versionTitle h1")).to_have_text("版本空间")
    expect(main.locator(".versionTitle .tag")).to_be_visible()
    expect(main.locator(".versionTitle button")).to_have_count(0)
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
    click("在 AgentSpace 审核")
    expect(dialog).to_contain_text("基础模式用例")
    page.keyboard.press("Escape")
    main.locator(".receiptLink").click()
    expect(dialog.locator(".ev")).to_have_count(3)
    page.keyboard.press("Escape")
    main.locator(".teamShortcut").filter(has_text="测试团队").click()
    expect(team).to_have_value("0")
    expect(main.locator(".teamTabs, .routeTools")).to_have_count(0)
    expect(main.locator(".gantt")).to_be_visible()
    expect(main.locator("#issueTests, #issueSelected, #pickVisible")).to_have_count(0)
    check_workspace_copy(page)
    main.locator("#qualityRows").get_by_text("IR20250105000105", exact=True).click()
    dialog.get_by_text("查看作业", exact=True).click()
    expect(dialog).to_contain_text("AS-27006")
    expect(dialog.get_by_text("接收测试平台回执")).to_have_count(0)
    page.keyboard.press("Escape")

    # 开发团队按「设计、开发、测试」大类分组，保留任务流转、前置事项与成员筛选。
    page.locator(".teamSwitch").get_by_text("开发团队", exact=True).click()
    expect(main.locator(".routeTools .workTabs span")).to_have_text(["52", "3", "22", "9", "18", "20", "72"])
    expect(main.locator(".flowMap, .routePreview")).to_have_count(0)
    expect(main.locator(".routeHeading b")).to_have_text(["设计", "开发", "测试"])
    main.locator(".routeTools .catFilterBar button").filter(has_text="开发").click()
    expect(main.locator(".routeHeading b")).to_have_text(["开发"])
    main.locator(".routeTools .catFilterBar button").filter(has_text="全部大类").click()
    expect(main.locator(".routeHeading b")).to_have_text(["设计", "开发", "测试"])
    expect(main.locator(".teamProgress .routeLink")).to_have_count(6)
    total = main.locator(".prerequisites h3 span")
    expect(total).to_have_text("10")
    expect(main.locator(".prerequisites .routeLink")).to_have_count(5)
    main.locator(".moreGaps summary").click()
    expect(main.locator(".moreGaps .routeLink:visible")).to_have_count(5)
    expect(total).to_have_text("10")
    main.locator(".prerequisites .routeLink").filter(has_text="基础模式用例").click()
    expect(dialog.locator('.mapNode[data-key="cause"]')).to_have_attribute("aria-pressed", "true")
    page.keyboard.press("Escape")
    expect(dialog).to_be_visible()
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    main.locator(".teamProgress .routeLink").filter(has_text="阴若岩").click()
    member = page.get_by_label("按团队成员筛选")
    expect(member).to_have_value("7")
    expect(member).to_be_focused()
    expect(member).to_be_in_viewport(ratio=1)
    expect(main.locator(".routeSelect .workName small").first).to_contain_text("阴若岩")
    main.locator(".workTabs button").filter(has_text="正在进行").click()
    expect(main.locator(".routeRow")).to_have_count(4)
    expect(main.locator('.routeRow:not([data-owner="7"])')).to_have_count(0)
    main.locator(".workTabs button").filter(has_text="执行失败").click()
    expect(main.locator(".noitems")).to_be_visible()
    member.select_option("-1")
    expect(main.locator(".routeRow")).to_have_count(3)
    page.locator(".teamSwitch").get_by_text("测试团队", exact=True).click()
    expect(main.locator(".teamTabs")).to_have_count(0)
    for title in ("新对话", "团队空间", "版本空间", *settings):
        navigate(title)
        for width in (1360, 1024, 390, 320):
            page.set_viewport_size({"width": width, "height": 765})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (title, width)
            assert page.evaluate("surface.scrollWidth <= surface.clientWidth"), (title, width)
        page.set_viewport_size({"width": 1440, "height": 960})

    navigate("个人待办")
    check_inbox_filters(page)
    expect(page.get_by_label("选择版本")).to_have_count(0)
    expect(main.locator(".taskSteps")).to_have_count(0)
    expect(main.locator(".catFilterBar button")).to_have_text([re.compile("^全部大类"), re.compile("^设计"), re.compile("^开发"), re.compile("^测试")])
    current = main.locator(".todoCard").filter(has_text="复核基础模式用例")
    expect(main.locator(".workRail")).to_have_count(0)
    # 已规划但尚未转测的 5 项任务归入「未开始」，仍计入全部任务。
    expect(page.locator("#side .navCount")).to_have_text("9")
    expect(main.locator(".workTabs button span")).to_have_text(["9", "0", "7", "1", "3", "11", "22"])
    expect(main.locator(".blockTitle .catCount")).to_have_text(["2", "2", "5"])
    expect(main.locator(".personalRow")).to_have_count(9)
    check_workspace_copy(page)
    expect(main.locator('[data-cat="test"] .itemStatus')).to_have_text(["待审核"] * 5)
    expect(current.locator("progress")).to_have_attribute("value", "6")
    expect(current.locator("progress")).to_have_attribute("max", "17")
    for width, height in ((1440, 960), (1280, 720)):
        page.set_viewport_size({"width": width, "height": height})
        xs = main.locator(".personalRow progress").evaluate_all("els => els.map(el => { const r = el.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.width)]; })")
        assert len(xs) == 9 and len(set(map(tuple, xs))) == 1, (width, xs)
    page.set_viewport_size({"width": 1440, "height": 960})
    group = main.locator(".blockTitle").filter(has_text="测试")
    expect(group).to_have_attribute("aria-expanded", "true")
    group.click()
    expect(main.locator(".personalRow:visible")).to_have_count(4)
    group.click()
    expect(main.locator(".personalRow:visible")).to_have_count(9)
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
    page.set_viewport_size({"width": 1440, "height": 960})
    current.locator(".personalRow").click()
    panel = dialog.locator(".taskSteps")
    expect(dialog).to_be_visible()
    expect(panel.locator(".wfCaption span")).to_have_text(["阴若岩", "基础模式", "Orbit NetManager V100R025C00"])
    expect(panel.locator('[aria-current="step"]')).to_contain_text("失败归因")
    expect(panel.locator(".wfPoint")).to_have_count(6)
    card = page.locator("#vsWorkflowCard")
    for i, steps in enumerate([5, 4, 3, 6, 5, 2]):
        point = panel.locator(".wfPoint").nth(i)
        point.hover()
        expect(card.locator(".flowTimeline li")).to_have_count(steps)
        expect(card.locator(".vswc-title")).to_have_text(point.locator("strong").inner_text())
        check_workspace_copy(page)
    panel.locator(".wfPoint").first.click()
    expect(card.locator('li[data-ws="failed"]')).to_have_count(1)
    expect(card).to_contain_text("提示文案")
    panel.locator(".wfPoint").nth(2).click()
    expect(card).to_contain_text("等待 复核基础模式用例")
    page.keyboard.press("Escape")
    expect(card).to_be_hidden()
    expect(dialog).to_be_visible()
    expect(panel.locator(".wfControls")).to_be_visible()
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(main.locator('[onclick*="openTeam"], [onclick*="jumpWork"], [onclick*="locate("]')).to_have_count(0)
    navigate("团队空间")
    open_specialty(page)
    page.locator(".teamSwitch").get_by_text("开发团队", exact=True).click()
    task = main.locator('[data-task="cause"] .routeSelect')
    task.scroll_into_view_if_needed()
    scroll = page.locator("#surface").evaluate("el => el.scrollTop")
    task.click()
    open_delivery_flow(page)
    expect(page.locator(".roomMeter")).to_contain_text("交付回执 6/17")
    expect(dialog.locator(".hop.now")).to_contain_text("复核基础模式用例")
    tip = page.locator("#workflowTip")
    diagram = dialog.locator(".flowMap")
    cause = diagram.locator('[data-key="cause"]')
    dev = diagram.locator('[data-key="dev4"]')
    cause.click()
    expect(cause).to_have_attribute("aria-pressed", "true")
    expect(diagram.locator(".mapTitle")).to_contain_text("6/17")
    expect(diagram.locator('path[data-to="pack1"]')).to_have_count(2)
    dev.hover()
    expect(tip).to_contain_text("复核基础模式用例")
    page.keyboard.press("Escape")
    expect(tip).to_be_hidden()
    dev.focus()
    expect(tip.locator(".flowTimeline").first.locator("li")).to_have_count(5)
    expect(tip.locator(".flowTimeline").last.locator("li")).to_have_count(3)
    expect(tip).to_contain_text("入库审核")
    expect(tip).to_contain_text("wf-dev-merge-review")
    dev.click()
    expect(dev).to_have_attribute("aria-pressed", "true")
    expect(tip.locator(".stageOpen")).to_have_count(5)
    assert tip.evaluate("el => el.getBoundingClientRect().bottom <= innerHeight")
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
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    page.locator(".roomBack").click()
    assert page.locator("#surface").evaluate("el => el.scrollTop") == scroll
    task.click()
    open_delivery_flow(page)
    dialog.get_by_text("状态详情", exact=True).click()
    dialog.get_by_text("交接记录", exact=True).click()
    dialog.get_by_text("同步状态", exact=True).click()
    expect(dialog).to_contain_text("登记问题单 DTS2025060100101")
    page.keyboard.press("Escape")
    navigate("版本空间")
    expect(main.locator(".releaseFocus")).to_contain_text("登记问题单 DTS2025060100101")
    expect(main.locator(".releaseTable")).to_contain_text("待登记缺陷")
    navigate("应用中心")
    click("工作建议")
    expect(dialog).not_to_contain_text("复核基础模式用例")
    page.keyboard.press("Escape")
    navigate("个人待办")
    expect(main.locator(".workTabs .on span")).to_have_text("8")
    expect(page.locator("#side .navCount")).to_have_text("8")
    expect(main.locator(".blockTitle .catCount")).to_have_text(["2", "2", "4"])
    main.locator(".workTabs button").filter(has_text="全部任务").click()
    expect(main.locator(".personalRow").filter(has_text="登记问题单")).to_have_count(0)
    expect(main.locator('.todoCard:not([data-owner="7"])')).to_have_count(0)
    set_test_role(page, 9)
    expect(main.locator(".personalRow").filter(has_text="登记问题单")).to_have_count(1)
    main.locator(".workTabs button").filter(has_text="正在进行").click()
    main.locator(".personalRow").first.click()
    expect(dialog.locator(".wfMetrics")).to_contain_text("55/100")
    dialog.get_by_text("质量追踪", exact=True).click()
    check_workspace_copy(page)
    dialog.get_by_text("查看作业", exact=True).click()
    expect(dialog).to_contain_text("AS-27006")
    dialog.get_by_text("同步进展", exact=True).click()
    dialog.get_by_text("同步状态", exact=True).click()
    page.keyboard.press("Escape")
    set_test_role(page, 7)
    navigate("团队空间")
    open_specialty(page)
    page.locator(".teamSwitch").get_by_text("测试团队", exact=True).click()
    for ref in ("IR20250105000105", "IR20250108000108"):
        expect(main.locator("#qualityRows tr").filter(has_text=ref)).to_contain_text("失败用例分析")
    expect(main.locator(".teamTabs")).to_have_count(0)
    expect(main.locator(".gantt")).to_be_visible()
    expect(main.get_by_text("创建测试计划")).to_have_count(0)

    # 切换至转测前。两项前置齐套后，仅出现转测待办。
    page.locator(".teamSwitch").get_by_text("开发团队", exact=True).click()
    click("需求交付")
    click("切换时点")
    dialog.get_by_text("转测前", exact=False).click()
    click("任务流转")
    expect(team.locator("option")).to_have_text(["开发团队", "测试团队", "设计团队"])
    expect(page.locator("#head .inboxRole")).to_have_text("阴若岩")
    expect(page.locator("#side")).not_to_contain_text("测试团队")
    main.locator(".routeSelect").filter(has_text="汇总 基础模式").first.click()
    open_delivery_flow(page)
    expect(dialog.locator(".hop").first).to_contain_text("缺 1 项")
    dev.click()
    expect(tip).to_contain_text("1 / 5")
    expect(tip.locator(".flowTimeline").first.locator(".here")).to_contain_text("实现设计")
    expect(tip.locator(".flowTimeline").last.locator(".here")).to_contain_text("调测项对齐")
    expect(tip).to_contain_text("汇总 基础模式 整体转测包")
    page.keyboard.press("Escape")
    dialog.locator(".hop").first.get_by_text("开发活动 004 开发自验证").click()
    dialog.get_by_text("状态详情", exact=True).click()
    dialog.get_by_text("交接记录", exact=True).click()
    dialog.get_by_text("同步状态", exact=True).click()
    expect(dialog).to_contain_text("汇总 基础模式")
    page.keyboard.press("Escape")
    page.locator(".roomBack").click()
    main.locator(".routeSelect").filter(has_text="汇总 基础模式").first.click()
    open_delivery_flow(page)
    expect(dialog.locator(".hop.now")).to_contain_text("待审核")
    expect(dialog.locator(".hop").last).to_contain_text("等待前置")
    for width in (390, 820, 1280):
        page.set_viewport_size({"width": width, "height": 880})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        assert dialog.evaluate("el=>el.scrollWidth<=el.clientWidth"), width
    assert not errors, errors


def check_unified_inbox(page):
    """旧岗位与开发场景下，打开本人待办仍可操作三类工作。"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(5000)
    url = (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()
    page.goto(url + "#/inbox")
    main = page.locator("#main")

    def check_groups():
        check_inbox_filters(page)
        assert page.evaluate("db.role === accountId")
        expect(main.locator('.todoCard:not([data-owner="7"])')).to_have_count(0)
        for cat, name in (("design", "光纤路由优化需求分析"), ("dev", "优化采集进程启停时延"), ("test", "移动端设备清单")):
            rows = main.locator(f'[data-cat="{cat}"] .personalRow')
            expect(rows.first).to_be_in_viewport()
            expect(rows.filter(has_text=name)).to_be_visible()

    check_groups()
    set_test_role(page, 1)
    page.evaluate("() => { root.unifiedInbox = true; save(); }")
    page.reload()
    check_groups()
    page.goto(url + "#/development")
    expect(main.locator('[data-task="dev4"]')).to_be_visible()
    check_inbox_filters(page)
    set_test_role(page, 6)
    page.evaluate("""() => {
        delete root.unifiedInbox;
        db.sourceOwners = {"VS-DEV-002": 9};
        save();
    }""")
    page.reload()
    check_groups()
    assert page.evaluate('devMode() && sourceOwner("VS-DEV-002", 8) === 9')
    dev = main.locator('[data-task="VS-DEV-005"]')
    dialog = page.locator("#modal")
    dev.locator(".personalRow").click()
    expect(dialog.locator(".wfPoint")).to_have_count(5)
    dialog.get_by_text("进入调测环境", exact=True).click()
    dialog.locator("#debugLab").select_option("Docker")
    for label in ("预约环境", "部署本地包", "执行调测用例"):
        dialog.get_by_role("button", name=label, exact=True).click()
    page.reload()
    dev.locator(".personalRow").click()
    dialog.get_by_text("进入调测环境", exact=True).click()
    expect(dialog).to_contain_text("第 1 轮 · 15/15 通过")
    dialog.get_by_role("button", name="确认报告并提交 MR").click()
    page.keyboard.press("Escape")
    dev.locator(".personalRow").click()
    expect(dialog.locator("[aria-current=step] strong")).to_have_text("入库审核")
    page.keyboard.press("Escape")
    main.locator(".catFilterBar button").filter(has_text="设计").click()
    expect(main.locator(".workTabs button span")).to_have_text(["3", "1", "1", "1"])
    design = main.locator('[data-task="VS-DES-004"]')
    design.locator(".personalRow").click()
    dialog.get_by_text("启动分析", exact=True).click()
    expect(dialog.get_by_role("checkbox")).to_have_count(11)
    dialog.get_by_text("全选", exact=True).click()
    dialog.get_by_text("执行设计", exact=True).click()
    expect(dialog.locator(".itemStatus")).to_have_text("分析中")
    page.keyboard.press("Escape")
    set_test_role(page, 8)
    page.locator("#side button").filter(has_text="个人待办").first.click()
    check_groups()
    page.reload()
    check_groups()
    expect(dev.locator(".itemStep")).to_contain_text("入库审核")
    expect(design.locator(".itemStatus")).to_have_text("分析中")
    assert not errors, errors


def check_team_switching(page):
    """三种内置团队与岗位选择独立。验证入口、任务范围、旧状态和自定义团队。"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4000)
    url = (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()
    page.goto(url)
    account = page.locator("#head .inboxRole")
    team = page.get_by_label("切换团队", exact=True)
    title = page.locator(".teamHead h1")
    main = page.locator("#main")
    dialog = page.locator("#modal")

    def navigate(name):
        page.locator("#side button").filter(has_text=name).first.click()

    def switch(name):
        before = page.evaluate("[db.role, root.role, idx]")
        if team.is_visible():
            team.select_option(label=name)
        elif name == "接口评审组":
            page.get_by_label("自定义团队", exact=True).select_option(label=name)
        else:
            shortcut = page.locator(".teamSwitch").get_by_role("button", name=name, exact=True)
            shortcut.click()
            expect(shortcut).to_have_attribute("aria-pressed", "true")
        expect(title).to_have_text(name)
        expect(account).to_have_text("阴若岩")
        expect(page.locator("#head .inboxRole select, #head [aria-label=切换角色]")).to_have_count(0)
        assert page.evaluate("[db.role, root.role, idx]") == before
        check_workspace_copy(page)

    expect(account).to_have_text("阴若岩")
    expect(main.locator(".welcome h1")).to_contain_text("阴若岩")
    expect(page.locator("#head select")).to_have_count(0)
    navigate("团队空间")
    open_specialty(page)
    expect(team.locator("option")).to_have_text(["开发团队", "测试团队", "设计团队"])
    expect(page.locator(".teamSwitch button")).to_have_text(["开发团队", "测试团队", "设计团队"])
    switch("开发团队")
    expect(main.locator(".routeHeading b")).to_have_text(["设计", "开发", "测试"])
    main.get_by_text("需求交付", exact=True).click()
    expect(main.locator(".deliveryIRCard").first).to_be_visible()
    expect(main.locator(".deliveryMore")).to_have_count(0)
    main.locator(".deliveryFurRow").first.click()
    expect(dialog.locator(".deliveryStory")).to_have_count(2)
    page.keyboard.press("Escape")
    switch("设计团队")
    expect(main.locator(".routeRow")).to_have_count(5)
    expect(main.locator(".gantt, .deliveryIRCard, .deliveryFurRow, .arMatrix")).to_have_count(0)
    expect(main.locator('[data-task="VS-DES-002"]')).to_be_visible()
    main.locator('[data-task="VS-DES-002"] .routeSelect').click()
    open_delivery_flow(page)
    expect(dialog.locator(".mapNode")).to_have_count(11)
    page.keyboard.press("Escape")
    page.locator(".roomBack").click()
    main.get_by_label("按团队成员筛选").select_option("7")
    expect(main.locator(".routeRow")).to_have_count(2)
    for key in ("VS-DES-004", "VS-DES-005"):
        expect(main.locator(f'[data-task="{key}"]')).to_be_visible()
    main.get_by_label("按团队成员筛选").select_option("8")
    expect(main.locator(".noitems")).to_be_visible()
    switch("测试团队")
    expect(main.locator(".gantt")).to_be_visible()
    switch("设计团队")
    expect(main.get_by_label("按团队成员筛选")).to_have_value("-1")
    page.reload()
    expect(title).to_have_text("设计团队")
    expect(account).to_have_text("阴若岩")
    expect(page).to_have_url(url + "#/team/work")
    page.get_by_role("button", name="交付总览").click()
    expect(page).to_have_url(url + "#/team")
    open_specialty(page)
    for width in (320, 390, 820, 1024, 1100, 1280, 1440):
        page.set_viewport_size({"width":width, "height":900})
        assert team.is_visible() == (width < 1100)
        for name in ("开发团队", "测试团队", "设计团队"):
            switch(name)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth && surface.scrollWidth<=surface.clientWidth"), (width,name)
    navigate("个人待办")
    check_inbox_filters(page)
    assert page.evaluate("db.role") == 7
    expect(main.locator(".inboxToolbar")).not_to_contain_text("阴若岩")
    set_test_role(page, 1)  # SE
    navigate("新对话")
    expect(main.locator(".welcome h1")).to_contain_text("阴若岩")
    navigate("团队空间")
    open_specialty(page)
    switch("测试团队")
    switch("开发团队")
    switch("设计团队")
    main.get_by_text("管理成员", exact=True).click()
    expect(dialog.locator("#teamName")).to_have_value("设计团队")
    dialog.get_by_text("保存修改", exact=True).click()
    expect(title).to_have_text("设计团队")
    main.get_by_text("新建团队", exact=True).click()
    dialog.locator("#teamName").fill("接口评审组")
    dialog.get_by_text("创建团队", exact=True).click()
    expect(title).to_have_text("接口评审组")
    expect(team).to_have_value("2")
    switch("设计团队")
    page.reload()
    switch("接口评审组")
    navigate("个人待办")
    set_test_role(page, 8)  # SWE
    navigate("团队空间")
    open_specialty(page)
    expect(team.locator("option")).to_have_text(["开发团队", "测试团队", "设计团队"])
    switch("测试团队")
    switch("设计团队")
    navigate("版本空间")
    expect(main.locator(".teamShortcut b")).to_have_text(["开发团队", "测试团队", "设计团队"])
    main.locator(".teamShortcut").filter(has_text="设计团队").click()
    expect(title).to_have_text("设计团队")
    assert not errors, errors


def check_test_plans(page):
    """测试计划只展示来源记录，切换批次和迭代时重新计算范围。"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4000)
    page.goto((Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri() + "#/team/details")
    main = page.locator("#main")
    dialog = page.locator("#modal")
    issue = main.get_by_role("button", name="下发测试任务", exact=True)
    rail = main.locator(".iterationRail button")
    bars = main.locator(".period")
    rows = main.locator("#qualityRows tbody tr")
    expect(main.locator(".teamTabs, .routeTools")).to_have_count(0)
    expect(page.locator("#head .scopeName")).to_have_count(0)
    expect(main.locator(".planGrid")).not_to_contain_text("V100R025C00")
    main.get_by_role("button", name="新建团队", exact=True).click()
    expect(dialog.locator("#teamForm")).not_to_contain_text("V100R025C00")
    page.keyboard.press("Escape")
    expect(page.locator("#head .inboxRole")).to_have_text("阴若岩")
    assert page.evaluate("db.role") == 7
    expect(rail).to_have_count(4)
    expect(bars).to_have_count(3)
    expect(issue).to_have_count(0)
    for width in (390, 820, 1280, 1440):
        page.set_viewport_size({"width": width, "height": 960})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        assert page.evaluate("surface.scrollWidth <= surface.clientWidth"), width
        expect(bars.nth(1)).to_be_visible()
        expect(main.locator('#qualityRows input, #issueSelected')).to_have_count(0)
    bars.nth(2).click()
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
        expect(rows.locator("td:first-child button")).to_have_text(expected)
    search.fill("IR20250102000102")
    expect(rows).to_have_count(1)
    rows.locator("td:first-child button").click()
    expect(dialog).to_contain_text("IR20250102000102")
    page.keyboard.press("Escape")
    expect(main.locator("button").filter(has_text=re.compile("指派|下发|改派"))).to_have_count(0)
    expect(page.locator('meta[name="focus-desk-owner-url"]')).to_have_count(0)
    assert page.evaluate("typeof writeOwners === 'undefined' && typeof issueTests === 'undefined'")
    assert not errors, errors


def check_requirement_rooms(page):
    """一条需求一个会话，任务只控制进度明细和操作卡片。"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4000)
    url = (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()
    page.goto(url + "#/team")
    open_specialty(page)
    page.locator(".teamSwitch").get_by_text("开发团队", exact=True).click()
    page.locator('[data-task="VS-DEV-005"] .routeSelect').click()
    route = url + "#/team/requirement/4/1/IR20250103000103"
    expect(page).to_have_url(route)
    expect(page.locator("#modal")).to_be_hidden()
    expect(page.locator(".roomTitle h1")).to_have_text("进程启停时延优化")
    expect(page.locator("#roomTimeline")).to_be_visible()
    expect(page.locator("#roomTasks")).to_be_hidden()
    expect(page.locator("#roomTimeline")).not_to_contain_text("测试设计")
    expect(page.locator(".hubRail .passed")).to_have_count(4)
    expect(page.locator(".hubRail .future")).to_have_count(3)
    page.locator("#tasksTab").click()
    expect(page.locator(".workFocus")).to_have_text("优化采集进程启停时延")
    expect(page.locator(".requirementOverview .hubRail span")).to_have_text(
        ["RR","IR","SR","US","开发","测试","签收","验收"])
    expect(page.locator(".deliveryBand summary b")).to_have_text(["开发","测试"])
    expect(page.locator(".deliveryItem")).to_have_count(2)
    expect(page.locator(".roomMeter")).to_contain_text("阶段 4/5")
    meter = page.locator(".roomMeter progress")
    expect(meter).to_have_attribute("value", "4")
    expect(meter).to_have_attribute("max", "5")
    step = page.locator(".roomStep")
    expect(step).to_have_count(5)
    expect(page.locator('.roomStep[aria-current="step"]')).to_contain_text("本地构建调测")
    step.first.click()
    expect(page.locator("#vsWorkflowCard")).to_contain_text("实现设计")
    page.keyboard.press("Escape")
    step.nth(3).click()
    expect(page.locator("#debugDesk")).to_be_visible()
    page.keyboard.press("Escape")
    check_workspace_copy(page)

    log = page.locator("#roomLog")
    editor = page.locator("#roomText")
    log.locator(".taskMsg").filter(has_text="这轮请分别记录").locator(".roomBy button").first.click()
    editor.fill("@")
    page.locator("#roomMentions").get_by_text("秦明月", exact=True).click()
    expect(editor).to_have_value("@秦明月 ")
    editor.press("End")
    editor.press("Shift+Enter")
    editor.press_sequentially("<b>case-42</b>")
    editor.press("Enter")
    expect(log.locator("blockquote").last).to_contain_text("采集进程")
    expect(log.locator(".helpCard")).to_contain_text("<b>case-42</b>")
    expect(log.locator(".taskMsg p b")).to_have_count(0)
    page.locator(".roomAsks").get_by_text("总结讨论").click()
    expect(log.locator(".taskMsg").last).to_contain_text("行云助手")
    expect(log.locator(".taskMsg").last).to_contain_text("case-42")
    editor.fill("只留在启停需求的草稿")
    page.get_by_role("button", name="查找需求会话").click()
    page.locator("#roomSearch").fill("告警配置升级接口基线澄清")
    expect(page.locator(".taskChoice:visible")).to_have_count(1)
    page.locator('.taskChoice[data-room="IR20250109000109"]').click()
    expect(editor).to_have_value("")
    expect(step).to_have_count(11)
    expect(log).not_to_contain_text("case-42")
    page.go_back()
    expect(page).to_have_url(route)
    expect(editor).to_have_value("只留在启停需求的草稿")
    expect(log).to_contain_text("case-42")
    page.reload()
    expect(log).to_contain_text("case-42")
    expect(page.locator(".taskChoice[aria-current]")).to_have_count(1)

    for width in (2040, 1440, 1360, 1280, 1024, 820, 390, 320):
        page.set_viewport_size({"width": width, "height": 844})
        expect(editor).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth && surface.scrollWidth<=surface.clientWidth && main.scrollWidth<=main.clientWidth"), width
        toggle = page.locator("#progressToggle")
        if width <= 980:
            toggle.click()
            expect(editor).to_be_hidden()
        page.locator("#tasksTab").click()
        expect(meter).to_be_visible()
        assert page.locator("#roomProgress").evaluate("el => el.scrollWidth <= el.clientWidth"), width
        if width <= 980:
            page.locator(".closeRoomSide").click()
            expect(editor).to_be_visible()
    page.set_viewport_size({"width": 1440, "height": 960})
    page.locator(".roomBack").click()
    open_specialty(page)
    page.locator(".teamSwitch").get_by_text("开发团队", exact=True).click()
    expect(page.locator('[data-task="VS-DEV-005"] .roomExcerpt')).to_contain_text("case-42")
    page.locator(".teamSwitch").get_by_text("设计团队", exact=True).click()
    page.locator('[data-task="VS-DES-002"] .routeSelect').click()
    expect(page).to_have_url(url + "#/team/requirement/4/1/IR20250109000109")
    expect(step).to_have_count(11)
    page.goto(url + "#/team/task/4/-1/VS-DEV-005")
    expect(page.locator(".roomThread")).to_have_count(0)
    expect(page).to_have_url(url + "#/team")

    # 两个测试批次保留不同的作业详情，共用同一条需求讨论。
    ids = page.evaluate("""() => {
      const [first, second] = allPlans().filter(p => p.refs.includes("IR20250101000101"));
      const ids = [first,second].map(p => planTaskKey(p,"IR20250101000101"));
      db.sourceOwners ||= {};
      for (const id of ids) db.sourceOwners[id] = 7;
      openTeam(0);
      return ids;
    }""")
    page.locator(".planSummary").get_by_text("需求会话").click()
    ref = "IR20250101000101"
    choice = page.locator(f'.taskChoice[data-room="{ref}"]')
    expect(choice).to_have_count(1)
    choice.click()
    batch_route = url+"#/team/requirement/4/1/"+ref
    expect(page).to_have_url(batch_route)
    def select_batch(key):
        page.locator("#tasksTab").click()
        page.locator('[data-band="测试"] summary').click()
        page.locator(f'.deliveryItem[data-item="{key}"]').click()
    select_batch(ids[0])
    first = page.locator(".workFocus").inner_text()
    editor.fill("第一批验证的发现")
    editor.press("Enter")
    editor.fill("继续核对第二批")
    select_batch(ids[1])
    expect(page.locator(".workFocus")).not_to_have_text(first)
    expect(page).to_have_url(batch_route)
    expect(log).to_contain_text("第一批验证的发现")
    expect(editor).to_have_value("继续核对第二批")
    editor.press("Enter")
    select_batch(ids[0])
    expect(log).to_contain_text("继续核对第二批")
    page.reload()
    expect(log).to_contain_text("第一批验证的发现")
    expect(log).to_contain_text("继续核对第二批")
    assert not errors, errors


def check_shared_requirement(page):
    """旧链接、跨角色消息和多个并行回执只在对应需求中出现一次。"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4200)
    url = (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()
    page.goto(url+"#/team")
    page.evaluate("""() => {
      for(const [key,author,text,time] of [
        ["-1/VS-DES-001",1,"交互规范已确认","10:04"],
        ["1/VS-DEV-003",8,"开发保留兼容逻辑","10:06"],
        ["0/cause",9,"失败截图已上传","10:07"],
        ["1/VS-DEV-005",7,"其他需求不应出现","10:05"]
      ])localStorage.setItem(storageKey+".task/4/"+key,JSON.stringify([{author,text,time}]));
    }""")
    ref = "IR20250117000117"
    route = url+"#/team/requirement/4/1/"+ref
    page.locator('.hubRow[data-ref="'+ref+'"] .hubTitle').click()
    expect(page).to_have_url(route)
    log = page.locator("#roomLog")
    editor = page.locator("#roomText")
    expect(page.locator(".roomTitle h1")).to_have_text("客户端用户管理")
    expect(page.locator(".taskChoice[aria-current]")).to_have_attribute("data-room",ref)
    page.locator("#tasksTab").click()
    expect(page.locator(".deliveryBand summary b")).to_have_text(["交付计划","设计","开发","测试","签收","验收"])
    expect(page.locator(".deliveryItem")).to_have_count(page.evaluate("hubGroups[0].rows.length"))
    expect(page.locator(".roomPeople")).to_contain_text("林溪")
    expect(page.locator(".roomPeople")).to_contain_text("叶知夏")
    expect(page.locator(".roomPeople")).to_contain_text("梁星河")
    expect(log.get_by_text("交互规范已确认",exact=True)).to_have_count(1)
    expect(log).to_contain_text("开发保留兼容逻辑")
    expect(log).to_contain_text("失败截图已上传")
    expect(log).not_to_contain_text("其他需求不应出现")
    log.locator(".taskMsg").filter(has_text="交互规范已确认").locator(".roomBy button").first.click()
    editor.fill("请一起核对")
    for band,key in [("设计","VS-DES-001"),("开发","VS-DEV-003"),("测试","cause")]:
        page.locator(f'[data-band="{band}"] summary').click()
        page.locator(f'[data-item="{key}"]').click()
        expect(page).to_have_url(route)
        expect(page.locator(".liveStatus")).to_have_attribute("data-current",key)
        expect(editor).to_have_value("请一起核对")
        expect(page.locator("#roomQuote")).to_contain_text("交互规范已确认")
        expect(log.locator(".helpCard")).to_have_count(1)
    editor.press("Enter")
    expect(log.locator("blockquote")).to_contain_text("交互规范已确认")
    page.get_by_label("协作视角").select_option("8")
    editor.fill("开发已复核")
    editor.press("Enter")
    expect(log.locator(".taskMsg").last).to_contain_text("林溪")
    for path in ["task/4/-1/VS-DES-001","task/4/0/cause","flow/4/1/VS-DEV-003"]:
        page.goto(url+"#/team/"+path)
        expect(page).to_have_url(route)
        expect(log.get_by_text("开发已复核",exact=True)).to_have_count(1)
        expect(log.get_by_text("请一起核对",exact=True)).to_have_count(1)
        expect(log.get_by_text("失败截图已上传",exact=True)).to_have_count(1)
    page.get_by_label("协作视角").select_option("7")
    page.locator(".roomAsks").get_by_text("分析阻塞").click()
    expect(log.locator(".taskMsg").last).to_contain_text("开发 · 客户端提示性能自验证")
    expect(log.locator(".taskMsg").last).to_contain_text("测试 · 执行首轮")
    page.reload()
    expect(log.get_by_text("开发已复核",exact=True)).to_have_count(1)
    assert page.evaluate("""()=>Object.keys(localStorage).filter(k=>k.startsWith(roomPrefix())).length""")==1
    assert not errors,errors



def check_task_chat_source(page):
    """正式消息由服务端推送，拒绝跨需求的迟到回调，发送失败保留草稿。"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4000)
    page.add_init_script("""window.events = [];
      window.focusDeskSource={taskChat:{
        subscribe(scope, apply) {
          const key=scope.key;
          window.events.push({key,apply});
          apply([{author:7,text:'收到 '+key,time:'14:00'}]);
          return () => { window.off=key };
        },
        async send(scope,message) {
          if (!window.connected) throw new Error('offline');
          window.sent = [scope.key,message.text];
        }
      }}""")
    page.goto((Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri() + "#/team/task/4/1/VS-DEV-005")
    log = page.locator("#roomLog")
    expect(log).to_contain_text("收到 IR20250103000103")
    expect(log).not_to_contain_text("补测高负载")
    page.locator("#tasksTab").click()
    page.locator('[data-band="测试"] summary').click()
    page.locator('[data-item="IR20250103000103"]').click()
    assert page.evaluate("window.events.length") == 1
    expect(log).to_contain_text("收到 IR20250103000103")
    page.locator('.taskChoice[data-room="IR20250109000109"]').click()
    assert page.evaluate("window.off") == "IR20250103000103"
    page.evaluate("window.events[0].apply([{author:7,text:'迟到消息',time:'14:01'}])")
    expect(log).to_contain_text("收到 IR20250109000109")
    expect(log).not_to_contain_text("迟到消息")
    editor = page.locator("#roomText")
    editor.fill("@行云助手 谁负责")
    editor.press("Enter")
    expect(page.locator("#roomNotice")).to_contain_text("发送失败")
    expect(editor).to_have_value("@行云助手 谁负责")
    page.evaluate("window.connected=true")
    editor.press("Enter")
    expect(editor).to_have_value("")
    assert page.evaluate("window.sent") == ["IR20250109000109", "@行云助手 谁负责"]
    page.evaluate("window.events.at(-1).apply([{author:'ai',time:'14:02',text:'已核对任务分工'}])")
    expect(log).to_contain_text("已核对任务分工")
    page.locator(".roomBack").click()
    assert page.evaluate("window.off") == "IR20250109000109"
    assert not errors, errors



def check_personal_fork(page, url=None):
    """从指定消息分出个人讨论，主会话只接收确认的结论和交接产物。"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(5000)
    url = url or (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()
    page.goto(url + "#/team")
    expect(page.locator("#head .breadcrumbs")).to_have_text("团队空间")
    expect(page.locator(".hubHead")).not_to_contain_text("V100R")
    page.locator(".helpTodo").first.click()
    parent = page.url
    log = page.locator("#roomLog")
    source = log.locator(".taskMsg").filter(has_text="空输入也返回了格式错误").first
    draft = page.locator("#roomText")
    draft.fill("只在主会话里的草稿")
    source.hover()
    source.get_by_role("button", name="在个人会话继续").click()
    branch = page.url
    assert branch.startswith(parent + "/fork/")
    expect(page.locator("#head .scopeName, #roomProgress, #roomLog")).to_have_count(0)
    expect(page.locator(".privateMark")).to_have_text("仅自己可见")
    expect(page.locator(".forkSource")).to_contain_text("空输入也返回了格式错误")
    expect(page.locator("#forkLog")).not_to_contain_text("实际提示与预期不一致")
    page.locator(".forkSource summary").click()
    expect(page.locator(".forkSource details")).to_contain_text("提示规范已更新")
    page.locator(".forkSource summary").click()
    editor = page.locator("#forkText")
    private = "个人备注 <b>keep-private</b> @叶知夏"
    editor.fill(private)
    editor.press("Enter")
    expect(page.locator("#forkMessages")).to_contain_text(private)
    expect(page.locator("#forkMessages .roomRobot")).to_have_count(1)
    expect(page.locator("#forkMessages p b")).to_have_count(0)
    editor.fill("仅在个人会话的草稿")
    page.locator(".forkSource .blue").click()
    expect(page).to_have_url(parent)
    expect(source).to_have_class(re.compile("traceTarget"))
    expect(draft).to_have_value("只在主会话里的草稿")
    expect(log).not_to_contain_text("keep-private")
    expect(log.locator(".helpCard")).to_have_count(1)
    page.go_back()
    expect(page).to_have_url(branch)
    expect(editor).to_have_value("仅在个人会话的草稿")
    editor.fill("空输入先触发了格式校验，已复现。")
    editor.press("Enter")
    page.locator(".saveOutput").last.click()
    page.locator("#outputName").fill("排查结果")
    page.locator("#outputBody").fill("修复校验顺序")
    page.get_by_role("button", name="保存产物").click()
    expect(page.locator("#forkFiles")).to_contain_text("排查结果.md")
    page.locator("#forkUpload").set_input_files({"name":"private.txt","mimeType":"text/plain","buffer":b"not for team"})
    expect(page.locator("#forkFiles")).to_contain_text("private.txt")
    page.reload()
    expect(page.locator("#forkMessages")).to_contain_text(private)
    expect(page.locator("#forkFiles")).to_contain_text("排查结果.md")
    merge = page.get_by_role("button", name="合并到主会话", exact=True)
    merge.click()
    dialog = page.locator("#modal")
    expect(dialog).to_contain_text("交接产物")
    expect(dialog).not_to_contain_text(re.compile("附上依据|下一步"))
    expect(dialog.locator("#mergeFiles input:checked")).to_have_count(0)
    for width in (2040, 1440, 1360, 1280, 1024, 820, 390, 320):
        page.set_viewport_size({"width":width, "height":844})
        assert page.evaluate("""() => document.documentElement.scrollWidth<=innerWidth &&
            [surface,main,document.querySelector('#modal'),forkLog].every(el=>el.scrollWidth<=el.clientWidth)"""), width
    page.set_viewport_size({"width":1440,"height":960})
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    peer = page.context.new_page()
    peer.on("pageerror", lambda error: errors.append(str(error)))
    peer.goto(parent)
    peer.get_by_label("协作视角").select_option("8")
    peer.goto(branch)
    expect(peer).to_have_url(parent)
    expect(peer.locator("#forkText, #histRows [data-fork]")).to_have_count(0)
    expect(peer.locator("#roomLog")).not_to_contain_text("keep-private")
    merge.click()
    conclusion = "归因完成，已确认校验顺序异常。"
    dialog.locator("#mergeText").fill(conclusion)
    dialog.get_by_label("排查结果.md").check()
    csv = "输入,预期\n空,不能为空\n".encode()
    dialog.locator("#mergeUpload").set_input_files({"name":"回归.csv","mimeType":"text/csv","buffer":csv})
    expect(dialog.locator("#mergeFiles input:checked")).to_have_count(2)
    peer.locator("#roomText").fill("已在主会话补充一条验证记录")
    peer.locator("#roomText").press("Enter")
    confirm = dialog.get_by_role("button", name="确认合并")
    confirm.click()
    expect(dialog.locator("#mergeUpdates")).to_contain_text("已在主会话补充一条验证记录")
    expect(dialog.locator("#mergeText")).to_have_value(conclusion)
    confirm.click()
    expect(page).to_have_url(parent)
    expect(draft).to_have_value("只在主会话里的草稿")
    expect(log.locator(".mergedPost")).to_have_count(1)
    expect(page.locator("#roomTimeline .trackEvent").first).to_contain_text("合并了结论")
    expect(log.locator(".helpCard")).to_contain_text("待响应")
    shared = peer.locator("#roomLog .mergedPost")
    expect(shared).to_contain_text(conclusion)
    expect(shared).not_to_contain_text(re.compile("private|下一步|附上依据"))
    for name, content in [("回归.csv", csv), ("排查结果.md", "修复校验顺序".encode())]:
        with peer.expect_download() as data:
            shared.get_by_role("button", name=name).click()
        assert data.value.suggested_filename == name and data.value.path().read_bytes() == content
    peer.close()
    page.reload()
    log.locator(".mergedPost").get_by_role("button", name="定位原消息").click()
    expect(source).to_have_class(re.compile("traceTarget"))
    page.locator("#histRows [data-fork]").click()
    expect(page).to_have_url(branch)
    expect(editor).to_have_count(0)
    page.get_by_role("button", name="已合并 · 查看结论").click()
    expect(log.locator(".mergedPost")).to_have_count(1)
    draft.fill("@行云助手 查看合并结论")
    draft.press("Enter")
    expect(log.locator(".taskMsg").last).to_contain_text(conclusion)
    expect(log.locator(".taskMsg").last).to_contain_text("回归.csv")
    check_workspace_copy(page)
    assert not errors, errors


def check_delivery_team(page):
    """同一张表查看跨阶段交付，直接在会话中求助，保留已有需求会话。"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(5000)
    url = (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()
    page.goto(url + "#/team")
    main = page.locator("#main")
    dialog = page.locator("#modal")
    log = page.locator("#roomLog")
    actor = page.get_by_label("协作视角")
    rows = page.locator(".hubRow")
    def requirement(ref):
        return page.locator('.hubRow[data-ref="'+ref+'"]')
    def click(text, root=main):
        root.get_by_role("button", name=text, exact=True).click()

    expect(main.locator("h1")).to_have_text("需求交付")
    expect(page.locator(".teamSwitch, .routeSection, .teamTabs")).to_have_count(0)
    expect(rows).to_have_count(11)
    check_workspace_copy(page)
    for width in (2040,1440,1360,1280,1024,820,390,320):
        page.set_viewport_size({"width":width,"height":844})
        assert page.evaluate("""()=> document.documentElement.scrollWidth<=innerWidth &&
          surface.scrollWidth<=surface.clientWidth && main.scrollWidth<=main.clientWidth &&
          [...document.querySelectorAll('.journeyRail')].every(el=>el.getBoundingClientRect().right<=innerWidth)"""), width
    page.set_viewport_size({"width":1440,"height":960})
    expect(main.locator(".journeyHead span")).to_have_text(["需求分析与设计","软件实现","测试","完成"])
    expect(rows.first.locator(".journeyRail span b")).to_have_text(["需求分析与设计","软件实现","测试","完成"])
    expect(rows.first.locator('[aria-current="step"]')).to_have_attribute("data-stage","测试")
    assert page.evaluate("""() => admittedGroups().every(g=>
        journeyNames.reduce((n,label,i)=>n+journeyStage(g,i).total,0)===g.rows.length &&
        (journeyStage(g,3).state==="done")===!g.pending.length)""")
    expect(main.locator(".hubExpand, .hubItems, .hubRow details")).to_have_count(0)
    expect(main.locator("button").filter(has_text=re.compile("指派|下发|改派"))).to_have_count(0)
    for key in ("done","running","review","failed","waiting"):
        dot = main.locator(f'.hubRow .stageDot[data-state="{key}"]').first
        expect(dot).to_be_visible()
        expect(dot).to_have_css("animation-name","journeyPulse" if key=="running" else "none")
    expect(rows.first.locator(".hubMembers")).to_have_text("")
    assert rows.first.locator(".hubMembers .portrait").count() > 1
    expect(main.locator(".helpInbox")).to_contain_text("梁星河")
    click("纳入需求")
    ref = "IR20250112000112"
    box = dialog.locator('input[name="ref"][value="'+ref+'"]')
    box.check()
    click("确认纳入",dialog)
    expect(rows).to_have_count(12)
    row = requirement(ref)
    expect(row).to_be_visible()
    expect(row.locator(".hubMembers .portrait")).to_have_count(1)
    page.reload()
    expect(row.locator(".hubMembers .portrait")).to_have_count(1)
    main.get_by_label("搜索需求、编号或参与人").fill(ref)
    expect(rows).to_have_count(1)
    row.locator(".journeyRail").click()
    expect(page).to_have_url(url + "#/team/requirement/4/1/" + ref)
    expect(main.locator("button").filter(has_text=re.compile("指派|下发|改派"))).to_have_count(0)
    page.locator("#roomText").fill("@叶知夏 请核对异常输入覆盖范围 <b>AB12</b>")
    page.locator("#roomText").press("Enter")
    expect(log.locator(".helpCard")).to_contain_text("待响应")
    expect(log.locator("p b")).to_have_count(0)
    click("返回团队")
    expect(rows).to_have_count(1)
    actor.select_option("1")
    page.reload()
    expect(page.locator("#helpBadge")).to_contain_text("求助 1")
    expect(main.get_by_text("纳入需求")).to_have_count(0)
    expect(main.get_by_text("指派",exact=True)).to_have_count(0)
    main.locator(".helpTodo").click()
    expect(log).to_contain_text("请核对异常输入覆盖范围")
    click("接受协助")
    log.get_by_label("协助答复").fill("AB12 已补齐")
    click("提交答复")
    expect(page.locator("#helpBadge")).to_be_hidden()
    click("返回团队")
    actor.select_option("7")
    main.locator(".helpTodo").filter(has_text="确认结果").click()
    expect(log.locator(".helpCard")).to_contain_text("AB12 已补齐")
    click("确认解决")
    page.reload()
    expect(log.locator(".helpCard")).to_contain_text("已解决")
    trace = page.locator("#roomTimeline")
    expect(trace.locator(".trackEvent").first).to_contain_text("阴若岩完成协助")
    expect(trace.locator(".trackEvent").first).to_contain_text("确认叶知夏的答复已解决问题")
    expect(trace).to_contain_text("接手阴若岩的求助")
    expect(trace).to_contain_text("叶知夏提交答复")
    expect(trace).to_contain_text("AB12 已补齐")
    trace.locator(".trackEvent").first.click()
    click("追溯协助",dialog.locator(".traceEntry").first)
    expect(dialog.locator(".traceEntry")).to_have_count(4)
    expect(dialog.locator(".traceEntry > div > span")).to_have_text(
        ["完成协助", "提交答复", "已接手协助", "请求协助"])
    expect(dialog.locator(".traceEntry").last).to_contain_text("叶知夏")
    page.keyboard.press("Escape")
    click("完整追溯",page.locator("#roomProgress"))
    dialog.locator(".traceTools select").select_option("help")
    dialog.locator(".traceTools input").fill("AB12")
    entry = dialog.locator(".traceEntry:visible")
    expect(entry).to_have_count(1)
    expect(entry).to_contain_text("叶知夏")
    click("定位消息",entry)
    expect(log.locator(".traceTarget")).to_be_visible()
    click("返回团队")
    expect(row.locator(".hubMembers .portrait")).to_have_count(1)
    expect(main.locator(".helpTodo")).to_have_count(1)
    assert not errors, errors


def check_delivery_path(page):
    """两条轨道遵守相同顺序，工具按钮不打开抽屉，轨迹还原失败步骤和调测申请。"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4500)
    url = (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()
    page.goto(url + "#/team")
    page.evaluate("()=>{db.scene=0;db.paths[0]=initialState(0);render()}")
    rows = page.locator(".hubRow")
    states = rows.evaluate_all("""rows=>rows.map(row=>
        [...row.querySelectorAll('.journeyRail [data-status]')].map(s=>s.dataset.status))""")
    assert states[:3] == [["done","failed","waiting","waiting"],
                          ["done","review","waiting","waiting"],
                          ["failed","waiting","waiting","waiting"]]
    for row in states:
        active = next((i for i,s in enumerate(row) if s != "done"), len(row))
        assert all(s=="waiting" for s in row[active+1:]), row
    assert page.evaluate("""()=>admittedGroups().every(g=>{
      const {nodes,phase,stages,journey}=deliveryPath(g);
      return nodes.slice(0,phase).every(s=>s==="done") &&
        nodes[phase]===stages[journey] && nodes.slice(phase+1).every(s=>s==="waiting");
    })""")
    rows.first.click()
    dialog = page.locator("#modal")
    card = page.locator(".liveStatus")
    history = page.locator("#roomTimeline")
    expect(page.locator(".roomTop [onclick*='showTrace'], .roomTop [aria-label='操作记录']")).to_have_count(0)
    expect(page.locator(".roomTop")).not_to_contain_text("操作记录")
    expect(page.get_by_role("button",name="完整追溯",exact=True)).to_have_count(1)
    expect(page.locator(".hubRail .passed")).to_have_text(["RR","IR","SR","US"])
    expect(page.locator(".hubRail .current")).to_have_text("开发")
    expect(page.locator(".hubRail .future")).to_have_text(["测试","签收","验收"])
    expect(card).not_to_contain_text("查看当前环节")
    expect(card.locator(".executionButton")).to_be_hidden()
    card.locator(".executionMore > summary").click()
    card.get_by_role("button",name="在 AgentSpace 查看执行详情").click()
    expect(page.locator("#toast")).to_contain_text("AS-VS-DEV-003-3")
    expect(dialog).to_be_hidden()
    assert history.evaluate("e=>{e.scrollTop=e.scrollHeight;return e.scrollTop>0}")
    history.locator(".trackEvent").first.click()
    expect(dialog.locator(".roomRun[open]")).to_contain_text("UT 一致性校验")
    expect(dialog.locator(".roomRun[open]")).to_contain_text("AS-VS-DEV-003-3")
    expect(dialog.locator('.traceEntry:has(.roomRun[open]) > div > span')).to_have_css("color","rgb(186, 45, 65)")
    dialog.locator(".traceEntry").first.get_by_text("定位消息").click()
    expect(card).to_have_class(re.compile("traceTarget"))
    for width in (320,390,820,1024,1280,1360,1440,2040):
        page.set_viewport_size({"width":width,"height":844})
        if width<=980:
            page.locator("#progressToggle").click()
        expect(history).to_be_visible()
        page.locator("#expandTrace").click()
        assert page.evaluate("""()=>['html','#surface','#roomProgress','#roomTimeline','#modal','.traceList']
            .every(s=>{const e=document.querySelector(s);return e.scrollWidth<=e.clientWidth})"""),width
        page.keyboard.press("Escape")
        if width<=980:
            page.locator(".closeRoomSide").click()
    page.locator('.taskChoice[data-room="IR20250103000103"]').click()
    expect(card.locator(".executionButton")).to_be_hidden()
    card.locator(".executionMore > summary").click()
    card.get_by_role("button",name="在磐石查看环境申请").click()
    expect(page.locator("#toast")).to_contain_text("磐石")
    expect(dialog).to_be_hidden()
    assert len(page.context.pages)==1
    page.locator("#tasksTab").click()
    expect(page.locator("#expandTrace")).to_be_hidden()
    page.locator('[data-band="测试"] summary').click()
    page.locator('[data-item="IR20250103000103"]').click()
    expect(card).to_contain_text("等待转测")
    expect(card.locator(".executionButton")).to_have_count(0)
    card.get_by_text("查看前置任务").click()
    page.locator("#timelineTab").click()
    expect(page.locator("#expandTrace")).to_be_visible()
    card.locator(".executionMore > summary").click()
    card.locator("#roomDebugLab").select_option("Docker")
    card.get_by_text("预约环境").click()
    expect(history).to_contain_text("磐石 · 调测环境申请 · Docker")
    expect(history).to_contain_text("通过磐石预约环境 Docker")
    page.reload()
    expect(history.get_by_text("通过磐石预约环境 Docker")).to_have_count(1)
    check_workspace_copy(page)
    assert not errors, errors


def check_delivery_actions(page):
    """从对话直接处理决策，校验原始回执、异步节点、进度与历史去重。"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(5000)
    url = (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()
    page.goto(url + "#/team")
    log = page.locator("#roomLog")
    card = log.locator(".liveStatus")
    dialog = page.locator("#modal")
    def click(text):
        card.get_by_role("button", name=text, exact=True).click()
        expect(dialog).to_be_hidden()
    page.locator(".helpTodo").first.click()
    expect(card).to_contain_text("阻塞 · 待决策")
    click("确认产品问题")
    assert page.evaluate("has('cause') && can(byKey('dts'))")
    expect(card).to_have_attribute("data-current","dts")
    expect(log).to_contain_text("任务完成")
    expect(log).to_contain_text("阻塞 · 待决策")
    count = log.locator(".taskMsg").count()
    page.reload()
    expect(log.locator(".taskMsg")).to_have_count(count)
    expect(log).to_contain_text("任务完成")
    expect(card).to_contain_text("登记问题单")
    receipt = log.locator('.historyCard[data-kind="result"] .roomRun').first
    receipt.locator("xpath=ancestor::details[@class='receiptArchive']/summary").click()
    receipt.locator("summary").click()
    expect(receipt.locator(".runMeta")).to_contain_text("AS-RUN-")
    expect(log.locator('.historyCard[data-kind="result"]').first).to_contain_text("AgentSpace")
    page.locator("#roomProgress").get_by_role("button", name="完整追溯", exact=True).click()
    dialog.locator(".traceTools select").select_option("action")
    expect(dialog.locator(".traceEntry:visible").first).to_contain_text("确认产品问题")
    page.keyboard.press("Escape")
    page.locator("#tasksTab").click()
    page.locator('[data-band="测试"] summary').click()
    page.locator('[data-item="cause"]').click()
    click("继续处理 · 登记问题单")
    expect(page).to_have_url(url+"#/team/requirement/4/1/IR20250117000117")
    expect(log).to_contain_text("已处理 · 确认产品问题")
    expect(log.locator(".helpCard")).to_have_count(1)
    expect(card.get_by_role("button",name="登记问题单",exact=True)).to_have_count(0)
    page.get_by_label("协作视角").select_option("9")
    click("登记问题单")
    assert page.evaluate("has('dts')")
    page.get_by_label("协作视角").select_option("7")
    page.locator(".roomBack").click()
    page.locator('.hubRow[data-ref="IR20250102000102"] .hubTitle').click()
    expect(card).to_contain_text("功能分析")
    click("确认本步结果")
    expect(card).to_contain_text("执行进展")
    expect(card).to_contain_text("待人工决策",timeout=6000)
    expect(page.locator(".roomMeter")).to_contain_text("已确认 6/11")
    expect(log.locator(".liveStatus")).to_have_count(1)
    page.locator(".roomBack").click()
    expect(page.locator('.hubRow[data-ref="IR20250102000102"]')).to_contain_text("已确认 6/11")
    page.locator('.hubRow[data-ref="IR20250103000103"] .hubTitle').click()
    card.locator(".executionMore > summary").click()
    card.locator("#roomDebugLab").select_option("Docker")
    click("预约环境")
    expect(log.locator('.historyCard[data-kind="native"]').first).to_contain_text("行云")
    click("部署本地包")
    click("执行调测用例")
    expect(card).to_contain_text("15/15 通过",timeout=6000)
    click("确认报告并提交 MR")
    expect(page.locator(".roomMeter")).to_contain_text("入库审核")
    # 在另一个会话中等待分析结果，原任务应收到人工决策卡片且无重复。
    page.locator('.taskChoice[data-room="IR20250101000101"]').click()
    click("启动分析")
    page.locator('.taskChoice[data-room="IR20250103000103"]').click()
    page.wait_for_function("""() => loadRoomLog('4/1/IR20250101000101').some(
        m=>m.pulse && m.text.includes('待人工决策'))""", timeout=7000)
    expect(page.locator(".roomMeter")).to_contain_text("入库审核")
    page.locator('.taskChoice[data-room="IR20250101000101"]').click()
    expect(card).to_contain_text("待人工决策")
    expect(log.locator(".liveStatus")).to_have_count(1)
    assert not errors, errors




def check_value_stream_binding(page):
    """两页签分别操作主会话和个人工作流，设计交接到开发，调测、入库后转测。"""
    errors = []
    url = (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()
    peer = page.context.new_page()
    for tab in (page, peer):
        tab.on("pageerror", lambda e: errors.append(str(e)))
        tab.set_default_timeout(5000)
    page.goto(url + "#/inbox")
    # 只有来源计划指定了设计入口的需求才会在纳入时启动设计。
    peer.goto(url + "#/team")
    assert page.evaluate("!personalWork(1)[6].some(r=>r.key==='VS-DES-007')")
    peer.get_by_role("button",name="纳入需求").click()
    peer.locator('[name="ref"][value="IR20250111000111"]').check()
    peer.get_by_role("button",name="确认纳入").click()
    peer.locator('.hubRow[data-ref="IR20250111000111"]').click()
    expect(peer.locator(".liveStatus .cardOwner")).to_have_text("叶知夏")
    page.wait_for_function("personalWork(1)[0].some(r=>r.key==='VS-DES-007' && r.workflow.design)")
    assert page.evaluate("!personalWork(9)[0].some(r=>r.key==='IR20250111000111')")
    peer.get_by_label("协作视角").select_option("1")
    peer.locator(".liveStatus").get_by_role("button",name="个人任务").click()
    expect(peer.locator(".inboxDialog .wfPoint")).to_have_count(11)
    peer.keyboard.press("Escape")
    set_test_role(peer, 7)
    row = page.locator('#main [data-task="VS-DES-004"]')
    row.locator(".taskChatLink").click()
    expect(page).to_have_url(url+"#/team/requirement/4/1/IR20250101000101")
    live = page.locator(".liveStatus")
    expect(live).to_contain_text("设计任务")
    expect(live.locator(".cardOwner")).to_have_text("阴若岩")
    page.locator("#roomText").fill("主会话草稿保留")
    peer.goto(url+"#/inbox")
    peer.locator('#main [data-task="VS-DES-004"] .personalRow').click()
    dialog = peer.locator("#modal")
    def act(label):
        dialog.get_by_role("button", name=label, exact=True).click()
    act("启动分析")
    act("清空")
    dialog.get_by_role("checkbox").last.check()
    act("执行设计")
    expect(live.locator(".workMeter")).to_contain_text("已确认 0/1")
    act("确认无误，完成分析")
    expect(live).to_have_attribute("data-current","DEV-VS-DES-004")
    expect(live.locator(".cardOwner")).to_have_text("林溪")
    expect(page.locator('#roomText')).to_have_value("主会话草稿保留")
    expect(page.locator(".valueEntry").filter(has_text="设计任务").first).to_contain_text("已确认 1/1")
    peer.keyboard.press("Escape")
    set_test_role(peer, 8)
    impl = peer.locator('#main [data-task="DEV-VS-DES-004"]')
    impl.locator(".personalRow").click()
    for step in ("编码与DT","门禁检查与代码检视","本地构建调测"):
        act("同步阶段结果")
        expect(live.locator(".workMeter")).to_contain_text(step)
    act("主会话")
    peer.locator(".liveStatus .executionMore > summary").click()
    peer.locator("#roomDebugLab").select_option("Docker")
    for action in ("预约环境","部署本地包","执行调测用例","确认报告并提交 MR"):
        peer.locator(".liveStatus").get_by_role("button",name=action,exact=True).click(timeout=9000)
    expect(live.locator(".workMeter")).to_contain_text("入库审核")
    peer.locator(".liveStatus").get_by_role("button",name="个人任务").click()
    act("确认入库并转测")
    expect(live).to_have_attribute("data-current","IR20250101000101")
    expect(live).to_contain_text("测试任务")
    expect(live.locator(".cardOwner")).to_have_text("阴若岩")
    expect(page.locator(".valueEntry")).to_have_count(3)
    page.reload()
    expect(live).to_have_attribute("data-current","IR20250101000101")
    expect(page.locator(".valueEntry")).to_have_count(3)
    live.get_by_role("button",name="个人任务").click()
    expect(page.locator("#modal .inboxDialog")).to_have_attribute("data-task","IR20250101000101")
    assert not errors, errors


def check_room_assistant(page):
    """按需定位主会话、授权 Fork 与工具原文。未授权的分支和其他需求始终隔离。"""
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(5000)
    url = (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()
    parent = url+"#/team/requirement/4/1/IR20250117000117"
    page.goto(parent)
    ball = page.locator(".assistantBubble")
    panel = page.locator("#roomAssistant")
    def drag(handle, dx, dy):
        rect = handle.bounding_box()
        x, y = rect["x"] + rect["width"]/2, rect["y"] + rect["height"]/2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + dx, y + dy, steps=8)
        page.mouse.up()
    for width in (320,390,820,1024,1280,1360,1440,2040):
        page.set_viewport_size({"width":width,"height":844})
        page.wait_for_function("""()=> {
          const box = s=>document.querySelector(s).getBoundingClientRect();
          const b=box(".assistantBubble"), c=box(".roomComposer"), h=box(".requestHelp");
          return b.width>=44 && b.bottom<c.top && b.left>h.right && b.right<=c.right && b.right>=c.right-6;
        }""")
    page.set_viewport_size({"width":1440,"height":960})
    page.wait_for_function("""()=>Math.abs(document.querySelector(".assistantBubble").getBoundingClientRect().right
      - document.querySelector(".roomComposer").getBoundingClientRect().right)<5""")
    old = ball.bounding_box()
    drag(ball, -145, -230)
    moved = ball.bounding_box()
    assert abs(moved["x"]-old["x"]+145)<2 and abs(moved["y"]-old["y"]+230)<2
    expect(panel).to_be_hidden()
    page.reload()
    assert abs(ball.bounding_box()["y"]-moved["y"])<2
    rail = page.locator("#roomProgress").bounding_box()
    thread = page.locator(".roomThread").bounding_box()
    ball.click()
    expect(panel).to_be_visible()
    assert page.locator("#roomProgress").bounding_box()==rail and page.locator(".roomThread").bounding_box()==thread
    pos = panel.bounding_box()
    drag(panel.locator(".assistantHead"), -120, 80)
    assert abs(panel.bounding_box()["x"]-pos["x"])>80
    page.locator("#assistantText").fill("助手里的草稿")
    page.keyboard.press("Escape")
    expect(panel).to_be_hidden()
    ball.press("Home")
    ball.press("Enter")
    expect(page.locator("#assistantText")).to_have_value("助手里的草稿")
    page.locator("#assistantText").fill("")
    expect(page.locator("#roomAssistant")).to_be_visible()
    expect(page.locator("#roomProgress")).to_be_visible()
    expect(page.locator(".roomThread")).to_be_visible()
    page.locator(".assistantQuestions").get_by_text("最大并发为什么从 200 调到 100？").click()
    answer = page.locator(".assistantAnswer").last
    for text in ("逐请求权限校验","480 ms","220 ms","300 ms","主会话","Fork · 接口并发上限评审","叶知夏","AgentSpace"):
        expect(answer).to_contain_text(text)
    answer.get_by_text("AgentSpace · 对比并发压测结果").click()
    expect(page.locator(".assistantEvidence")).to_contain_text("AS-PERF-117")
    page.keyboard.press("Escape")
    for width in (320,390,820,1024,1280,1360,1440,2040):
        page.set_viewport_size({"width":width,"height":850})
        assert page.evaluate("""()=>[document.documentElement,surface,main,roomAssistant,assistantLog]
            .every(el=>el.scrollWidth<=el.clientWidth)"""),width
    page.set_viewport_size({"width":1440,"height":960})
    page.locator("#assistantText").fill("那调用了哪些工具？")
    page.locator("#assistantText").press("Enter")
    expect(page.locator(".assistantQuery")).to_have_count(2)
    expect(answer).to_contain_text("发布接口规格")
    expect(answer).to_contain_text("对比并发压测结果")
    panel.get_by_role("button",name="关闭助手").click()
    expect(panel).to_be_hidden()
    ball.click()
    expect(page.locator(".assistantQuery")).to_have_count(2)
    answer.get_by_text("主会话",exact=True).click()
    page.get_by_role("button",name="定位主会话原文").click()
    expect(page.locator(".traceTarget")).to_contain_text("单实例最大并发为 100")
    expect(page.locator("#roomLog")).not_to_contain_text("480 ms")
    source = page.locator("#roomLog .taskMsg").filter(has_text="空输入也返回了格式错误").first
    source.hover()
    source.get_by_role("button",name="在个人会话继续").click()
    drag(ball,-120,-105)
    expect(panel).to_be_hidden()
    ball.press("Home")
    page.locator("#forkText").fill("接入链路已复测，记录编号 ZX-743")
    page.locator("#forkText").press("Enter")
    page.get_by_role("button",name="查询任务进展",exact=True).click()
    page.locator(".assistantBubble").click()
    page.locator(".assistantQuestions").get_by_text("梳理全部会话").click()
    expect(answer).to_contain_text("ZX-743")
    def ask(q):
        page.locator("#assistantText").fill(q)
        page.locator("#assistantText").press("Enter")
    ask("Fork 调用了哪些工具")
    expect(answer).to_contain_text("行云 Next · 查询任务进展")
    answer.get_by_text("行云 Next · 查询任务进展").click()
    expect(page.locator(".assistantEvidence")).to_contain_text("IR20250117000117")
    page.keyboard.press("Escape")
    peer = page.context.new_page()
    peer.on("pageerror", lambda e: errors.append(str(e)))
    peer.goto(parent)
    peer.get_by_label("协作视角").select_option("8")
    peer.locator(".assistantBubble").click()
    peer.locator("#assistantText").fill("ZX-743")
    peer.locator("#assistantText").press("Enter")
    reply = peer.locator(".assistantAnswer").last
    expect(reply).to_contain_text("没有找到")
    page.locator("#shareFork").check()
    expect(reply).to_contain_text("接入链路已复测")
    page.locator("#shareFork").uncheck()
    expect(reply).to_contain_text("没有找到")
    expect(peer.locator("#roomLog")).not_to_contain_text("ZX-743")
    page.locator(".roomBack").click()
    page.locator('.taskChoice[data-room="IR20250102000102"]').click()
    page.locator(".assistantBubble").click()
    ask("为什么最大并发是100，上一版是200？")
    expect(answer).not_to_contain_text("480 ms")
    expect(answer).not_to_contain_text("ZX-743")
    assert not errors, errors

def check_assistant_touch(page):
    """手机上拖动不唤起对话，紧接着轻点一次应打开，并可继续输入。"""
    url = (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()
    page.goto(url+"#/team/requirement/4/1/IR20250117000117")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    ball = page.locator(".assistantBubble")
    panel = page.locator("#roomAssistant")
    rect = ball.bounding_box()
    x, y = rect["x"]+rect["width"]/2, rect["y"]+rect["height"]/2
    cdp = page.context.new_cdp_session(page)
    for i in range(12):
        cdp.send("Input.dispatchTouchEvent", {
            "type": "touchStart" if not i else "touchEnd" if i==11 else "touchMove",
            "touchPoints": [] if i==11 else [{"x": x-20*i, "y": y-24*i}],
        })
    expect(panel).to_be_hidden()
    assert abs(ball.bounding_box()["x"]-rect["x"]+200)<2
    ball.tap()
    expect(panel).to_be_visible()
    page.locator("#assistantText").fill("最大并发为什么是100？")
    page.get_by_role("button",name="发送助手提问").tap()
    expect(panel.locator(".assistantAnswer")).to_contain_text("220 ms")
    page.get_by_role("button",name="关闭助手").tap()
    expect(panel).to_be_hidden()
    ball.tap()
    expect(panel.locator(".assistantAnswer")).to_contain_text("220 ms")
    assert not errors, errors


def check_source_owners(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4000)
    page.goto((Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri() + "#/team")
    open_specialty(page)
    page.locator(".teamSwitch").get_by_text("开发团队", exact=True).click()
    dialog = page.locator("#modal")
    for key, member, count in (("VS-DES-002", "1", 11), ("VS-DEV-002", "8", 5), ("cause", "7", 6)):
        row = page.locator(f'#main [data-task="{key}"]')
        expect(row).to_have_attribute("data-owner", member)
        row.locator(".routeSelect").click()
        page.locator("#roomText").fill("交接记录 "+key)
        page.locator("#roomText").press("Enter")
        open_delivery_flow(page)
        expect(dialog.locator(".flowMap")).to_be_visible()
        if key != "cause":
            expect(dialog.locator(".mapNode")).to_have_count(count)
            dialog.locator(".mapNode").first.hover()
            expect(dialog.locator(".flowTimeline li").first).to_be_visible()
        check_workspace_copy(page)
        expect(dialog.locator("button").filter(has_text=re.compile("指派|下发|改派"))).to_have_count(0)
        page.keyboard.press("Escape")
        expect(page.locator("#roomLog")).to_contain_text("交接记录 "+key)
        page.locator(".roomBack").click()
        expect(row).to_have_attribute("data-owner",member)
        page.reload()
        expect(row).to_have_attribute("data-owner",member)
    page.locator("#side button").filter(has_text="个人待办").first.click()
    for key, member, count in (("VS-DES-002","1",11), ("VS-DEV-002","8",5), ("cause","7",6)):
        set_test_role(page, member)
        page.get_by_role("button", name=re.compile("^全部任务")).click()
        row = page.locator(f'#main [data-task="{key}"]')
        row.locator(".personalRow").click()
        expect(dialog.locator(".wfPoint")).to_have_count(count)
        for node in dialog.locator(".wfPoint").all():
            node.hover()
            expect(page.locator("#vsWorkflowCard .flowTimeline li").first).to_be_visible()
            check_workspace_copy(page)
        page.keyboard.press("Escape")
    assert not errors, errors


def check_conversation_schedule(page):
    """保存当前请求，手动触发与自动触发都将快照追加至原会话。"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.clock.install()
    page.set_default_timeout(4000)
    page.goto((Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri())
    prompt = page.locator("#prompt")
    q = "执行交付检查，生成需求全景看板"
    prompt.fill(q)
    prompt.press("Enter")
    page.clock.fast_forward(6500)
    last = page.locator(".chat > .reply").last
    expect(last).to_contain_text("行云 Connector")
    expect(last).to_contain_text("已执行团队交付检查")
    expect(last.locator("iframe")).to_be_visible()
    original = page.evaluate("sid")
    last.get_by_text("设为定时任务",exact=True).click()
    expect(page.locator("#modal")).to_contain_text(q)
    page.get_by_text("保存定时任务",exact=True).click()
    expect(page.locator("#main")).to_contain_text(q)
    page.get_by_text("立即执行",exact=True).click()
    expect(page.locator(".chat > .reply")).to_have_count(2)
    expect(page.locator(".chat .me").last).to_contain_text("定时执行")
    assert page.evaluate("sid") == original
    assert page.evaluate("active()[0].id !== active()[1].id && active()[1].snapshot.audit")
    page.reload()
    prompt.fill("尚未发送的草稿")
    page.clock.fast_forward(130000)
    expect(page.locator(".chat > .reply")).to_have_count(3)
    expect(prompt).to_have_value("尚未发送的草稿")
    assert page.evaluate("sid") == original
    assert not errors, errors


def check_continuity(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4000)
    page.goto((Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri())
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
    expect(page.locator("#commands button")).to_have_count(6)
    expect(page.locator("#commands")).not_to_contain_text("/跟进")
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
    page.locator(".personalRow").filter(has_text="复核基础模式用例").click()
    modal.locator(".taskSteps").get_by_text("作业详情", exact=True).click()
    modal.get_by_text("交接记录", exact=True).click()
    modal.locator("#handover").fill(draft)
    modal.locator("button").filter(has_text="执行首轮").first.click()
    expect(modal.locator("#handover")).to_have_count(0)
    modal.locator("button").filter(has_text="复核基础模式用例").click()
    modal.get_by_text("交接记录", exact=True).click()
    expect(modal.locator("#handover")).to_have_value(draft)
    page.keyboard.press("Escape")
    search = page.get_by_label("搜索待办或编号")
    search.fill("复核基础模式用例")
    expect(page.locator(".personalRow")).to_have_count(1)
    expect(page.locator(".personalRow")).to_contain_text("基础模式用例")
    page.locator(".workTabs button").filter(has_text="全部任务").click()
    navigate("团队空间")
    navigate("个人待办")
    expect(search).to_have_value("复核基础模式用例")
    expect(page.locator(".workTabs .on")).to_contain_text("全部任务")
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


def check_development(page):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(4000)
    url = (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()
    page.goto(url + "#/inbox")
    main = page.locator("#main")
    set_test_role(page, 2)
    row = main.locator('[data-task="W-107"]')
    expect(row.locator(".itemTitle")).to_have_text("IR20250103000103 采集进程启动和停止耗时")
    expect(page.locator("#head")).not_to_contain_text("新建跟进")
    check_workspace_copy(page)
    labels = ["实现设计", "编码与DT", "门禁检查与代码检视", "本地构建调测", "入库审核"]
    ids = ["wf-dev-implementation-design","wf-dev-coding-dt","wf-dev-gate-review",None,"wf-dev-merge-review"]
    row.locator(".personalRow").click()
    dialog = page.locator("#modal")
    expect(dialog.locator(".wfCaption span").first).to_have_text("陆嘉言")
    expect(dialog.locator(".wfPoint strong")).to_have_text(labels)
    assert dialog.locator(".wfPoint").evaluate_all("els=>els.map(x=>x.dataset.workflow)") == ids
    dialog.locator('[data-platform="xingyun"]').click()
    expect(page.locator("#debugDesk")).to_contain_text("采集进程启动和停止耗时")
    expect(page.locator("#debugDesk")).not_to_contain_text("AgentSpace")
    page.locator("#debugDesk").get_by_text("预约环境", exact=True).click()
    page.keyboard.press("Escape")
    page.goto(url + "#/development")
    ar_row = main.locator('[data-task="dev4"]')
    ref = ar_row.locator(".objectCode").inner_text()
    assert ref.startswith("US")
    card = page.locator("#vsWorkflowCard")
    ar_row.locator(".personalRow").click()
    ar = dialog.locator(".inboxDialog")
    expect(ar.locator(".arPoint span")).to_have_text(labels)
    for index, count in enumerate([4, 1, 2, 4, 3]):
        point = ar.locator(".arPoint").nth(index)
        if index == 3:
            expect(point).to_have_attribute("data-platform","xingyun")
            point.hover()
            expect(card.locator(".flowTimeline li")).to_have_count(count)
            expect(card).not_to_contain_text("AgentSpace")
            point.click()
            expect(page.locator("#debugDesk .debugStrip span")).to_have_count(4)
            expect(page.locator("#debugLab")).to_have_value("Docker")
            expect(page.locator("#debugLab")).to_contain_text("W-107 占用")
            expect(ar.locator(".agentLink")).to_have_count(0)
            page.keyboard.press("Escape")
            ar_row.locator(".personalRow").click()
            continue
        expect(point).to_have_attribute("data-workflow", ids[index])
        point.click()
        expect(card.locator(".flowTimeline li")).to_have_count(count)
        expect(card.locator(".vswc-title")).to_have_text(labels[index])
        expect(ar.locator(".arFiles > div")).to_have_count(count)
        expect(ar.locator("a.agentLink")).to_have_attribute("href", re.compile("/"+ids[index]+"/runs/.+ref="+ref))
        page.keyboard.press("Escape")
    page.keyboard.press("Escape")
    page.locator("#side button").filter(has_text="团队空间").first.click()
    open_specialty(page)
    main.get_by_text("需求交付", exact=True).click()
    expect(main.locator(".deliveryMore, .deliveryStory")).to_have_count(0)
    root = main.locator(".deliveryIRCard").first
    expect(root.locator(".deliveryIRHead")).to_contain_text("FUR 已交付 0/3")
    features = root.locator(".deliveryFurRow")
    expect(features).to_have_count(3)
    for feature in features.all():
        expect(feature.locator(".phaseCount span")).to_have_text(labels)
    expect(features.nth(1).locator(".phaseCount b")).to_have_text(["0","0","0","1","0"])
    features.first.click()
    expect(dialog.locator(".deliveryStory")).to_have_count(2)
    page.keyboard.press("Escape")
    features.nth(1).click()
    story = dialog.locator(f'[data-id="{ref}"]')
    expect(story.locator(".storyPerson b")).to_have_text("林溪")
    story.locator(".arPoint").nth(3).click()
    expect(page.locator("#debugDesk")).to_contain_text("AR-004")
    expect(page.locator("#debugDesk")).to_contain_text("执行历史 4")
    expect(page.locator("#modal .agentLink")).to_have_count(0)
    page.keyboard.press("Escape")
    # A rejected review reopens coding, while the other US remains in design.
    features.first.click()
    dialog.locator(".storyState").nth(1).click()
    dialog.get_by_role("button", name="切换为 开发工程师 处理").click()
    dialog.locator("#arReason").fill("补充兼容用例")
    dialog.get_by_text("退回修改", exact=True).click()
    page.keyboard.press("Escape")
    page.locator("#side button").filter(has_text="团队空间").first.click()
    open_specialty(page)
    main.get_by_text("需求交付", exact=True).click()
    expect(features.first.locator(".phaseCount b")).to_have_text(["1","1","0","0","0"])
    expect(root.locator(".deliveryIRHead")).to_contain_text("阻塞 2")
    for width in (2040,1440,1360,1280,1024,820,390,320):
        page.set_viewport_size({"width":width,"height":900})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth && surface.scrollWidth<=surface.clientWidth"), width
    check_workspace_copy(page)
    assert not errors, errors


def check_debug(page):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(5500)
    url = (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()
    dialog = page.locator("#modal")
    desk = page.locator("#debugDesk")
    item = page.locator('#main [data-task="dev4"]')

    def open_dev_debug():
        item.locator(".personalRow").click()
        dialog.locator('[data-platform="xingyun"]').click()

    def click(label):
        dialog.get_by_role("button", name=label, exact=True).click()

    def run():
        click("预约环境")
        click("部署本地包")
        click("执行调测用例")

    def widths():
        for width in (1440, 820, 390, 320, 1440):
            page.set_viewport_size({"width":width, "height":844})
            assert dialog.evaluate("el=>el.scrollWidth<=el.clientWidth"), width

    page.goto(url+"#/development")
    open_dev_debug()
    expect(desk).not_to_contain_text("AgentSpace")
    click("执行历史 4")
    expect(desk).to_contain_text("B120 → B121")
    expect(desk).to_contain_text("新增失败　TC-15")
    desk.locator("#debug-left").select_option("0")
    expect(desk).to_contain_text("恢复通过　TC-01、TC-02")
    widths()
    click("调测现场")
    desk.locator(".debugSource").first.click()
    expect(desk.locator(".debugCase")).to_have_count(3)
    click("DT")
    expect(desk.locator(".debugCase")).to_have_count(12)
    click("用例明细")
    expect(desk.locator(".debugCase").filter(has_text="设计文档")).to_have_count(3)
    expect(desk.locator(".debugCase").filter(has_text="DT")).to_have_count(12)
    click("调测现场")
    click("预约环境")
    click("释放环境")
    expect(desk).to_contain_text("调测 4 轮")
    run()
    page.reload()
    open_dev_debug()
    expect(desk).to_contain_text("第 5 轮 · 13/15 通过")
    expect(desk).not_to_contain_text("提交 MR")
    click("用例明细")
    click("失败")
    expect(desk.locator(".debugCase")).to_have_count(2)
    click("执行日志")
    expect(desk).to_contain_text("已释放 LAB-02")
    click("调测现场")
    widths()
    click("确认回退")
    expect(desk.locator("#debugWarning")).to_contain_text("请选择回退阶段")
    desk.locator("#debugTarget").select_option("repair")
    click("确认回退")
    expect(desk.locator("#debugWarning")).to_contain_text("请填写回退原因")
    desk.locator("#debugReason").fill("修复设备应答超时")
    click("确认回退")
    expect(dialog).to_contain_text("修复设备应答超时")
    click("提交修订并重跑")
    click("切换为 开发工程师 处理")
    click("检视通过")
    expect(desk).to_contain_text("调测 5 轮")
    expect(desk).to_contain_text("回退 1 次")
    expect(desk).not_to_contain_text("预约环境")
    click("切换为 SWE 处理")
    expect(desk).to_contain_text("C04")
    desk.locator("#debugLab").select_option("Docker")
    run()
    expect(desk).to_contain_text("第 6 轮 · 15/15 通过")
    click("执行历史 6")
    expect(desk).to_contain_text("恢复通过　TC-03、TC-15")
    expect(desk).to_contain_text("LAB-02 → Docker")
    desk.locator("#debug-right").select_option("4")
    expect(desk).to_contain_text("林溪 退回编码与DT")
    expect(desk).to_contain_text("修复设备应答超时")
    click("调测现场")
    click("确认报告并提交 MR")
    expect(dialog).to_contain_text("MR 入库审核")
    page.keyboard.press("Escape")
    page.locator("#main .workTabs button").filter(has_text="等待协作").click()
    item.locator(".personalRow").click()
    expect(dialog.locator("[aria-current=step] span")).to_have_text("入库审核")

    # Independently verify the design branch and propagation to the FUR.
    page.evaluate("localStorage.clear()")
    page.reload()
    page.goto(url+"#/development")
    open_dev_debug()
    run()
    desk.locator("#debugTarget").select_option("design")
    desk.locator("#debugReason").fill("重新定义设备超时上限")
    click("确认回退")
    expect(dialog).to_contain_text("重新定义设备超时上限")
    page.keyboard.press("Escape")
    item.locator(".personalRow").click()
    expect(dialog.locator("[aria-current=step] span")).to_have_text("实现设计")
    page.keyboard.press("Escape")
    page.locator("#side button").filter(has_text="团队空间").first.click()
    open_specialty(page)
    page.locator("#main").get_by_text("需求交付", exact=True).click()
    feature = page.locator(".deliveryIRCard").first.locator(".deliveryFurRow").nth(1)
    expect(feature.locator(".phaseCount b")).to_have_text(["1","0","0","0","0"])
    feature.click()
    dialog.locator(".deliveryStory").nth(1).locator("[data-platform]").click()
    click("执行历史 5")
    expect(desk).to_contain_text("林溪 退回实现设计")
    expect(desk).to_contain_text("重新定义设备超时上限")
    assert not errors, errors


def check_design(page):
    """设计工作从范围选择、逐项确认到按人评审、完成回看。"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4500)
    url = (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()
    page.goto(url + "#/inbox")
    main = page.locator("#main")
    dialog = page.locator("#modal")
    set_test_role(page, 1)

    def open_row(key):
        main.locator(f'[data-task="{key}"] .personalRow').click()
        return dialog

    def click(parent, name):
        parent.get_by_role("button", name=name, exact=True).click()

    def design_filter():
        main.locator(".catFilterBar button").filter(has_text="设计").click()

    design_filter()
    expect(main.locator(".workTabs button span")).to_have_text(["9","1","3","5"])
    main.locator(".workTabs button").filter(has_text="待分析").click()
    row = open_row("W-102")
    labels = ["IR整理","特性影响分析","场景分析","用例分析","UCD设计","功能分析",
              "安全功能规范分析","可靠性分析","可服务性分析","定义分解SR","需求分析说明书"]
    expect(row.locator(".wfPoint strong")).to_have_text(labels)
    click(row,"启动分析")
    boxes = row.get_by_role("checkbox")
    expect(boxes).to_have_count(11)
    click(row,"清空")
    expect(row.get_by_text("执行设计", exact=True)).to_be_disabled()
    click(row,"全选")
    expect(row.locator("input:checked")).to_have_count(11)
    click(row,"清空")
    for i in (0,9,10):
        boxes.nth(i).check()
    click(row,"执行设计")
    expect(row.locator(".itemStatus")).to_have_text("分析中")
    expect(row.locator(".designFields")).to_contain_text("Who")
    expect(row.locator("[data-skipped]")).to_have_count(8)
    expect(row.locator(".itemCount")).to_have_text("0/3 已确认")
    expect(main.locator(".workTabs .on")).to_contain_text("分析中")
    check_workspace_copy(page)
    for width in (320,390,820,1024,1280,1360,1440,2040):
        page.set_viewport_size({"width":width, "height":900})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth && surface.scrollWidth<=surface.clientWidth"), width
        assert dialog.evaluate("el=>el.scrollWidth<=el.clientWidth"), width
    page.set_viewport_size({"width":1440, "height":960})
    row.get_by_label("选择评审人").select_option("2")
    click(row,"添加并发送")
    page.keyboard.press("Escape")
    set_test_role(page, 2)
    invitation = open_row("review-W-102")
    click(invitation,"查看结果")
    expect(invitation.get_by_text("确认无误，继续下一步")).to_have_count(0)
    invitation.get_by_label("评审意见").fill("补充异常路径 <链路中断>")
    click(invitation,"发送")
    expect(invitation.locator(".designComment")).to_contain_text("<链路中断>")
    page.keyboard.press("Escape")
    set_test_role(page, 1)
    row = open_row("W-102")
    click(row,"查看结果")
    expect(row.locator(".designComment")).to_contain_text("陆嘉言")
    click(row,"确认无误，继续下一步")
    expect(row.locator(".designFields")).to_contain_text("SR-")
    page.reload()
    row = open_row("W-102")
    click(row,"查看结果")
    expect(row.locator(".designBody")).to_have_attribute("data-step","9")
    expect(row.locator(".designComment")).to_have_count(0)
    row.locator(".wfPoint").first.click()
    expect(row.locator(".designComment")).to_contain_text("补充异常路径")
    click(row,"返回当前步骤")
    click(row,"确认无误，继续下一步")
    expect(row.locator(".designReport details")).to_have_count(2)
    click(row,"确认无误，完成分析")
    expect(row.locator(".itemStatus")).to_have_text("已分析")
    expect(row.locator(".itemCount")).to_have_text("3/3 已确认")
    page.keyboard.press("Escape")
    page.reload()
    row = open_row("W-102")
    click(row,"查看结果")
    expect(row.locator(".designReport")).to_contain_text("需求分析说明书")
    expect(row.locator(".designBody input")).to_have_count(0)
    page.keyboard.press("Escape")
    design_filter()
    failed = open_row("VS-DES-002")
    click(failed,"查看原因")
    click(failed,"重新执行")
    expect(failed.locator(".designBody")).to_contain_text("影响类型")
    assert not errors, errors


def check_progress_links(page):
    """拦截跳转，验证点击进度不会再打开作业抽屉。"""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4000)
    inbox_url = (Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri()+"#/inbox"
    page.goto(inbox_url)
    set_test_role(page, 8)
    dialog = page.locator("#modal")
    page.locator('#main [data-task="VS-DEV-002"] .personalRow').click()
    progress = "在 AgentSpace 中查看进度"
    dialog.get_by_role("button",name=progress).click()
    expect(page.locator("#toast")).to_contain_text("执行中")
    expect(dialog).to_be_visible()
    dialog.locator('[aria-current="step"]').click()
    page.locator("#vsWorkflowCard").get_by_role("button",name=progress).click()
    expect(page.locator("#vsWorkflowCard")).to_be_hidden()
    expect(dialog).to_be_visible()
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(page).to_have_url(inbox_url)
    assert len(page.context.pages)==1
    page.context.route("https://progress.example.test/**", lambda route: route.fulfill(body="progress"))
    page.add_init_script("""window.focusDeskSource={agentSpaceUrl:({wfId,runId,mode,runtime,ref})=>
        'https://progress.example.test/'+wfId+'/runs/'+runId+'?action='+mode+'&runtime='+runtime+'&ref='+ref}""")
    page.reload()
    for person, key in [("1","VS-DES-003"),("8","VS-DEV-002"),("9","IR20250105000105")]:
        set_test_role(page, person)
        page.locator(f'#main [data-task="{key}"] .personalRow').click()
        link = dialog.get_by_role("link", name="在 AgentSpace 中查看进度")
        expect(link).to_have_attribute("href", re.compile(r"^https://progress.example.test/wf-.+/runs/.+action=observe&runtime=.+&ref=.+"))
        expected = link.get_attribute("href")
        with page.expect_popup() as opened:
            link.click()
        expect(opened.value).to_have_url(expected)
        opened.value.close()
        expect(dialog).to_be_visible()
        if person=="8":
            dialog.locator('[aria-current="step"]').click()
            card = page.locator("#vsWorkflowCard")
            expect(card.get_by_role("link")).to_have_attribute("href", expected)
            with page.expect_popup() as opened:
                card.get_by_role("link").click()
            expect(opened.value).to_have_url(expected)
            opened.value.close()
            expect(dialog).to_be_visible()
            page.keyboard.press("Escape")
        page.keyboard.press("Escape")
    assert not errors, errors


def check_recent_conversations(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.clock.install()
    page.set_default_timeout(4000)
    page.goto((Path(__file__).resolve().parents[1] / "focus-desk/index.html").as_uri())
    side = page.locator("#side")
    modal = page.locator("#modal")
    prompt = page.locator("#prompt")
    recent = side.locator("#histRows")
    rows = recent.locator("button:visible")
    search = side.get_by_label("搜索对话", exact=True)
    toggle = side.get_by_role("button", name="最近对话")
    new_chat = side.get_by_role("button", name="新建对话")
    expect(side).not_to_contain_text("全部历史")
    expect(recent).to_contain_text("暂无对话")
    bottom = side.locator(".bottom").bounding_box()
    first = '核对 DTS 回归结果与验收范围 <基础模式> & "版本计划"'
    for i in range(12):
        new_chat.click()
        prompt.fill(f"第{i}轮测试进展" if i else first)
        prompt.press("Enter")
        expect(rows.first.locator(".replyProgress")).to_be_visible()
        page.clock.fast_forward(6500)
    expect(rows).to_have_count(12)
    expect(recent.locator(".replyProgress")).to_have_count(0)
    assert recent.evaluate("el => el.scrollHeight > el.clientHeight && el.scrollWidth <= el.clientWidth")
    rows.last.click()
    expect(rows.last).to_have_attribute("aria-current", "page")
    expect(page.locator(".groupTitle h2")).to_have_text(first)
    expect(page.locator(".groupTitle").get_by_role("button", name="新对话")).to_have_count(0)
    expect(modal).to_be_hidden()
    assert recent.evaluate("el => el.scrollTop > 0")
    page.reload()
    expect(rows.last).to_be_in_viewport(ratio=1)
    prompt.fill("继续核对回归范围")
    toggle.click()
    expect(recent).to_be_hidden()
    side.get_by_role("button", name="筛选对话").click()
    expect(recent).to_be_visible()
    expect(search).to_be_focused()
    search.fill("不存在的对话")
    expect(recent.get_by_text("没有匹配的对话")).to_be_visible()
    search.fill("dts")
    expect(rows).to_have_count(1)
    expect(rows.locator("small")).to_be_visible()
    expect(modal).to_be_hidden()
    search.press("Escape")
    expect(search).to_be_hidden()
    expect(rows).to_have_count(12)
    expect(rows.last).to_be_in_viewport(ratio=1)
    expect(prompt).to_have_value("继续核对回归范围")
    prompt.press("Enter")
    expect(rows.first.locator(".clip")).to_have_text(first)
    assert side.locator(".bottom").bounding_box() == bottom
    page.clock.fast_forward(6500)
    page.reload()
    expect(rows.first).to_have_attribute("aria-current", "page")
    expect(rows).to_have_count(12)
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

    # Legacy commands and restored sessions must not recreate the removed form.
    before = page.evaluate("db.tasks.length")
    send("/跟进 基础模式 请许安然明天前确认回归范围")
    expect(page.locator("#titleInput")).to_have_count(0)
    thread_url = page.url
    page.reload()
    expect(page).to_have_url(thread_url)
    expect(page).to_have_title("行云 Next · 对话")
    finish()
    expect(page.locator("#titleInput")).to_have_count(0)
    expect(last).not_to_contain_text("授权创建")
    assert page.evaluate("db.tasks.length") == before
    page.locator(".command").click()
    expect(page.locator("#main")).not_to_contain_text("创建一条跟进")
    page.keyboard.press("Escape")
    expect(prompt).to_be_editable()

    send("我的待办")
    finish()
    expect(last).to_contain_text("设计 2 项，开发 2 项，测试 5 项")
    last.get_by_text("查看当前待办明细", exact=True).click()
    for title in ("光纤路由优化需求分析", "优化采集进程启停时延", "复核基础模式用例"):
        expect(last.locator(".ev").filter(has_text=title)).to_be_visible()
    last.locator(".ev").filter(has_text="优化采集进程启停时延").click()
    expect(page.locator('#modal .inboxDialog[data-task="VS-DEV-005"] .taskSteps')).to_be_visible()
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as playwright:
        executable = os.getenv("CHROME_BIN")
        options = {"executable_path": executable} if executable else {"channel": "chrome"}
        browser = playwright.chromium.launch(**options, headless=True)
        try:
            check(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_unified_inbox(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_team_switching(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_test_plans(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_requirement_rooms(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_shared_requirement(browser.new_page(viewport={"width":1440,"height":960}))
            check_task_chat_source(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_delivery_team(browser.new_page(viewport={"width":1440,"height":960}))
            with browser.new_context(viewport={"width":1440,"height":960}) as context:
                check_personal_fork(context.new_page())
            check_delivery_path(browser.new_page(viewport={"width":1440,"height":960}))
            check_delivery_actions(browser.new_page(viewport={"width":1440,"height":960}))
            with browser.new_context(viewport={"width":1440,"height":960}) as context:
                check_value_stream_binding(context.new_page())
            with browser.new_context(viewport={"width":1440,"height":960}) as context:
                check_room_assistant(context.new_page())
            with browser.new_context(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True) as context:
                check_assistant_touch(context.new_page())
            check_source_owners(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_conversation_schedule(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_continuity(browser.new_page(viewport={"width": 1280, "height": 800}))
            check_development(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_debug(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_design(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_progress_links(browser.new_page(viewport={"width": 1440, "height": 960}))
            check_recent_conversations(browser.new_page(viewport={"width": 1280, "height": 720}))
            check_dialogue(browser.new_page(viewport={"width": 1280, "height": 800}))
        finally:
            browser.close()
    print("Focus Desk smoke test passed.")
