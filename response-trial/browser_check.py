"""Optional UI smoke test. Install Playwright and Chromium before running this file.

All responses are test fixtures. The browser routes the page to a local file
and blocks other requests, with a private mock clipboard for copy tests.
"""
import json
from pathlib import Path
from shutil import which

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent
URL = "https://trial.test/"
FINAL = "End your response with a plain text line in the format FINAL: value. No Markdown on that line."
CHECK = "Check the constraints before answering. Give only the final line.\n"
PRIVATE = "fixture-should-never-be-stored"


def download(page, deck):
    with page.expect_download() as event:
        page.click("#download")
    result = event.value
    assert result.suggested_filename == f"chatgpt-{deck}.json"
    export = result.path().read_text(encoding="utf-8")
    assert PRIVATE not in export
    return json.loads(export)


def layout(page):
    for width in (320, 375, 768, 800, 1280):
        page.set_viewport_size({"width": width, "height": 800})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        assert page.evaluate("""[...document.querySelectorAll('button,select,input,textarea')]
            .filter(e => e.offsetWidth).every(e =>
            e.getBoundingClientRect().left >= 0 && e.getBoundingClientRect().right <= innerWidth)"""), width


def run(page):
    pilot = json.loads((ROOT / "pilot.json").read_text(encoding="utf-8"))
    tasks = json.loads((ROOT / "tasks.json").read_text(encoding="utf-8"))
    page.set_default_timeout(5000)
    page.add_init_script("""Object.defineProperty(navigator,'clipboard',{
        value: {writeText: async text => { window.copiedText = text }}})""")
    page.goto(URL)
    assert page.input_value("#deck") == "pilot"
    assert page.is_disabled("#download")
    layout(page)
    page.click("#copy")
    assert page.evaluate("window.copiedText") == pilot[0]["prompt"] + "\n\n" + FINAL
    page.click("#timer")
    assert all(page.is_disabled(s) for s in ("#deck", "#seconds", "#save"))
    expect(page.locator("#clock")).not_to_have_text("0.00 s")
    page.click("#timer")
    assert float(page.input_value("#seconds")) > 0
    page.fill("#answer", PRIVATE + "\nFINAL: " + pilot[0]["answer"])
    page.click("#save")
    assert page.input_value("#answer") == ""
    assert PRIVATE not in page.evaluate("JSON.stringify(localStorage)")
    assert page.is_disabled("#download")
    page.reload()
    assert page.input_value("#prompt") == pilot[0]["prompt"] + "\n\n" + CHECK + FINAL
    page.click("#undo")
    assert page.is_disabled("#undo")

    # Exercise every prompt, both orderings, and different grading outcomes.
    page.set_viewport_size({"width": 375, "height": 800})
    expected = []
    for i, task in enumerate(pilot):
        for arm in ("BA" if i % 2 else "AB"):
            assert page.input_value("#prompt") == task["prompt"] + "\n\n" + (CHECK if arm == "B" else "") + FINAL
            seconds = 10 if arm == "A" else 7
            value = task["answer"]
            response = f"{PRIVATE}\n   FINAL: {value}  \n"
            status, correct = "ok", True
            if i == 0 and arm == "A":
                response, correct = f"FINAL: {value.lower()}", False
            if i == 1:
                status, correct = ("timeout" if arm == "B" else "error"), False
            if i == 2 and arm == "B":
                response, correct = f"FINAL: {value}\nAfterword", False
            page.fill("#seconds", str(seconds))
            page.select_option("#status", status)
            if status == "ok":
                page.fill("#answer", response)
            else:
                assert page.is_hidden("#answer")
            page.click("#save")
            expected.append(dict(task_id=task["id"], arm=arm, repeat=1,
                                 seconds=seconds, correct=correct, status=status))
            if len(expected) == 3:
                assert download(page, "pilot") == expected[:2]
    assert page.is_hidden("#workspace")
    assert page.inner_text("#speed") == "30.0% lower"
    assert page.inner_text("#quality") == "No change"
    assert download(page, "pilot") == expected
    page.select_option("#deck", "tasks")
    assert page.input_value("#prompt") == tasks[0]["prompt"] + "\n\n" + FINAL
    assert page.is_disabled("#download")
    layout(page)
    page.locator("summary").filter(has_text="Resume").click()
    page.set_input_files("#import", ROOT / "results/pilot-runs.json")
    expect(page.locator("#notice")).to_contain_text("Import failed")
    page.set_input_files("#import", ROOT / "results/tasks-runs.json")
    saved = json.loads((ROOT / "results/tasks-runs.json").read_text())
    expect(page.locator("#notice")).to_contain_text(f"Imported {len(saved)//2} pairs")
    assert page.is_disabled("#import")
    assert download(page, "tasks") == saved
    if len(saved) < 2*len(tasks):
        assert page.input_value("#prompt").startswith(tasks[len(saved)//2]["prompt"])
    page.select_option("#deck", "pilot")
    assert download(page, "pilot") == expected
    page.once("dialog", lambda dialog: dialog.accept())
    page.click("#reset")
    page.reload()
    assert page.is_visible("#workspace")
    assert page.is_disabled("#download")


def main():
    errors, unexpected = [], []

    def route_request(route):
        if route.request.url == URL:
            route.fulfill(path=ROOT / "trial.html", content_type="text/html; charset=utf-8")
        else:
            unexpected.append(route.request.url)
            route.abort()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=which("chromium"))
        context = browser.new_context()
        context.route("**/*", route_request)
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        run(page)
        assert not unexpected, unexpected
        assert not errors, errors
        browser.close()
    print("Offline UI checks passed. All responses and times were test fixtures.")


if __name__ == "__main__":
    main()
