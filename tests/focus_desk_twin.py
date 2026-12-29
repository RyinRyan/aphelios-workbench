"""用独立浏览器工作区验证分身、会话与产物的交接，不依赖外部服务。"""

import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from focus_desk import DESKTOP_WIDTHS, check_workspace_copy


URI = (Path(__file__).resolve().parents[1] / "focus-desk" / "index.html").as_uri()


def button(page, name):
    return page.get_by_role("button", name=name, exact=True)


def widths(page):
    for width in DESKTOP_WIDTHS:
        page.set_viewport_size({"width": width, "height": 960})
        bad = page.evaluate("""() => [document.documentElement, surface, main,
            ...document.querySelectorAll('.twHome,.twGrid,.twHero,.twBox,.twPaper,.twForm,.artRow,.artDetail,#artPicker')]
            .filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>[e.className,e.clientWidth,e.scrollWidth])""")
        assert not bad, (width, bad)
    page.set_viewport_size({"width": 1440, "height": 960})
    check_workspace_copy(page)


def enter(page):
    page.goto(URI + "#/team")
    expect(page.locator(".twFolder").first).to_contain_text("9 项")
    page.locator(".hubTitle").first.click()


def send(page, text):
    field = page.locator("#roomText")
    field.fill(text)
    field.press("Enter")
    expect(field).to_have_value("")


def check_help(page):
    enter(page)
    draft = page.locator(".twAssist")
    expect(draft).to_contain_text("仅你可见")
    button(page, "参考了 3 条工作记忆 ›").click()
    expect(page.locator(".twMem")).to_contain_text("背景知识")
    page.keyboard.press("Escape")
    button(page, "我的数字分身").click()
    widths(page)
    button(page, "暂停分身").click()
    expect(page.locator(".twHero")).to_contain_text("已暂停")
    button(page, "恢复分身").click()
    button(page, "查看求助").click()
    role = page.get_by_label("协作视角")
    role.select_option("9")
    expect(draft).to_have_count(0)
    role.select_option("7")
    button(page, "确认并回复").click()
    page.locator("#side button").filter(has_text="个人待办").first.click()
    button(page, "查看记录").click()
    button(page, "自主回复建议").click()
    button(page, "启用自主回复").click()
    page.locator(".twItem").filter(has_text="梁星河发起").get_by_text("回到会话").click()
    role.select_option("9")
    button(page, "确认解决").click()
    send(page, "@阴若岩 请确认客户端提示时延验收标准")
    auto = page.locator("#roomLog").get_by_text(re.compile("^分身自主回复"))
    expect(auto).to_have_count(1)
    button(page, "确认解决").click()
    send(page, "@阴若岩 请确认提示时延验收标准并放行门禁")
    expect(auto).to_have_count(1)
    expect(draft).to_have_count(0)
    role.select_option("7")
    button(page, "编辑草稿").click()
    page.locator("#twReply").fill("需要门禁回执，请先同步检查结果。")
    button(page.locator("#modal"), "确认并回复").click()
    expect(page.locator("#roomLog")).to_contain_text("分身协助 · 本人编辑")
    page.reload()
    expect(page.locator("#roomLog")).to_contain_text("请先同步检查结果")


def check_report(page):
    enter(page)
    page.locator(".twTabs button").filter(has_text="产物空间").click()
    widths(page)
    button(page, "上传产物").click()
    button(page, "使用本次复测数据").click()
    button(page, "上传并送审").click()
    page.locator(".artName").filter(has_text="复测原始数据").click()
    button(page, "批准产物").click()
    button(page, "补充引用").click()
    widths(page)
    page.locator(".pickRow").filter(has_text="首轮压测结果").click()
    page.locator("#pickNote").fill("对比两轮结果")
    button(page, "添加到当前任务").click()
    expect(page.locator(".twRun")).to_contain_text("3 份")
    page.reload()
    button(page, "立即生成").click()
    page.locator(".artChip").filter(has_text=".pdf").first.locator("button").first.click()
    expect(page.locator(".twReport")).to_contain_text("2 / 2 个场景达标")
    expect(page.locator(".artGraph").first).to_contain_text("342 ms")
    expect(page.locator(".artGraph").last).to_contain_text("284 ms")
    expect(page.locator(".twHistory")).to_have_count(3)
    with page.expect_download() as out:
        button(page, "下载").click()
    assert out.value.path().read_bytes().startswith(b"%PDF-")
    page.locator("#artOpinion").fill("两轮数据已核对。")
    button(page, "批准产物").click()
    page.reload()
    expect(page.locator(".artBar")).to_contain_text("已批准")
    expect(page.locator(".artDetail")).to_contain_text("两轮数据已核对。")
    widths(page)


def check_files(page):
    enter(page)
    page.locator(".twTabs button").filter(has_text="产物空间").click()
    filename = "验收记录-第二轮.txt"
    content = "会话读取标识 xyz-42".encode()

    def select_file():
        page.locator("#artInput").set_input_files({"name": filename, "mimeType": "text/plain", "buffer": content})

    button(page, "上传产物").click()
    select_file()
    page.locator("#artReviewer").select_option("9")
    page.locator("#artPhase").select_option("2")
    button(page, "上传并送审").click()
    item = page.locator(".artName").filter(has_text=filename)
    item.click()
    expect(button(page, "批准产物")).to_have_count(0)
    role = page.get_by_label("协作视角")
    role.select_option("9")
    button(page, "退回修改").click()
    expect(page.locator("#artOpinion")).to_be_visible()
    page.locator("#artOpinion").fill("请补充复测范围")
    button(page, "退回修改").click()
    role.select_option("7")
    expect(page.locator(".artDetail")).to_contain_text("请补充复测范围")
    button(page, "上传新版本").click()
    select_file()
    button(page, "上传并送审").click()
    expect(page.locator(".artDetail")).to_contain_text("查看 v1.0")
    expect(page.locator(".artBar")).to_contain_text("v2.0")
    role.select_option("9")
    button(page, "批准产物").click()
    role.select_option("7")
    page.reload()
    with page.expect_download() as out:
        button(page, "下载").click()
    assert out.value.path().read_bytes() == content
    button(page, "‹ 返回列表").click()
    expect(item).to_have_count(2)
    item.first.click()
    button(page, "引用").click()
    expect(page.locator("#roomFiles")).to_contain_text(filename)
    page.locator("#roomText").press("Enter")
    expect(page.locator("#roomLog")).to_contain_text("xyz-42")
    page.locator(".twTabs button").filter(has_text="产物空间").click()
    item.first.click()
    button(page, "删除产物").click()
    button(page, "确认删除").click()
    filters = page.locator("#artFilters button")
    filters.filter(has_text="测试").click()
    filters.filter(has_text="已删除").click()
    expect(item).to_have_count(1)
    button(page, "恢复").click()
    expect(item).to_have_count(0)
    filters.filter(has_text="已批准").click()
    expect(item).to_have_count(1)
    page.locator("#side button").filter(has_text="团队空间").first.click()
    page.locator(".twFolder button").nth(1).click()
    expect(page.locator(".artPage")).not_to_contain_text(filename)


def check_followup(page):
    enter(page)
    button(page, "我的数字分身").click()
    button(page, "分身设置").click()
    page.locator("#twMode").select_option("1")
    page.locator("#twLookup").check()
    button(page, "保存设置").click()
    button(page, "查看求助").click()
    role = page.get_by_label("协作视角")
    role.select_option("9")
    send(page, "@阴若岩 请查找《性能验收标准.md》")
    expect(page.locator("#roomLog")).to_contain_text("已找到「性能验收标准.md」v2.1")
    role.select_option("7")
    page.locator(".twTabs button").filter(has_text="产物空间").click()
    button(page, "上传产物").click()
    data = page.locator("#artInput")
    filename = "系统复测结果.csv"
    data.set_input_files({"name": filename, "mimeType": "text/csv", "buffer": b"invalid"})
    button(page, "上传并送审").click()
    expect(page.locator("#artError")).to_contain_text("UTF-8 CSV")
    data.set_input_files({"name": filename, "mimeType": "text/csv",
                          "buffer": "场景,P95(ms)\n登录,401\n切换账号,260".encode()})
    button(page, "上传并送审").click()
    page.locator(".artName").filter(has_text=filename).click()
    button(page, "批准产物").click()
    expect(page.locator(".twRun")).to_contain_text("待确认")
    page.locator(".twRun .artChip").filter(has_text=filename).locator("button").click()
    button(page, "删除产物").click()
    button(page, "确认删除").click()
    button(page, "协作会话").click()
    button(page, "确认生成").click()
    expect(page.locator(".twRun")).to_contain_text("引用有变动")
    page.locator(".twRun .artChip").filter(has_text=filename).locator("button").click()
    button(page, "恢复产物").click()
    button(page, "协作会话").click()
    button(page, "确认生成").click()
    page.locator(".artChip").filter(has_text=".pdf").first.locator("button").first.click()
    expect(page.locator(".twReport")).to_contain_text("1 / 2 个场景达标")
    expect(page.locator(".artGraph").first).to_contain_text("401 ms")


if __name__ == "__main__":
    with sync_playwright() as pw:
        exe = os.getenv("CHROME_BIN")
        options = {"executable_path": exe} if exe else {"channel": "chrome"}
        browser = pw.chromium.launch(**options, headless=True)
        for scenario in (check_help, check_report, check_files, check_followup):
            with browser.new_context(viewport={"width": 1440, "height": 960}) as context:
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda e: errors.append(e.stack))
                try:
                    scenario(page)
                finally:
                    assert not errors, errors
                print(scenario.__name__, "passed", flush=True)
        browser.close()
