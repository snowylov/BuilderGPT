"""Local browser tests only. No model inference or user chats."""
from deck import VERSION
import csv
import json
from pathlib import Path
from shutil import which
import tiktoken
from playwright.sync_api import sync_playwright

home = Path(__file__).resolve().parent
enc = tiktoken.get_encoding('o200k_base')
rows = list(csv.reader((home/'audit.csv').read_text().splitlines()))[1:-1]
assert len(rows)==50 and 10*sum(int(r[2]) for r in rows)<=7*sum(int(r[1]) for r in rows)
errors=[]
url='https://test.example/'
with sync_playwright() as driver:
    browser = driver.chromium.launch(executable_path=which('chromium'))
    page = browser.new_page()
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.route('**/*',lambda r: r.fulfill(path=home/'compare.html',content_type='text/html; charset=utf-8') if r.request.url==url else r.abort())
    page.goto(url)
    assert not errors,errors
    payload = json.loads(page.locator('#data').text_content())
    assert len(payload['tasks'])==50
    all_text=[]
    for task,r in zip(payload['tasks'],rows):
        assert task['id']==r[0]
        prompts=[task['a'],task['b']]
        all_text.extend(prompts)
        assert task['counts']==[len(enc.encode_ordinary(v)) for v in prompts]==list(map(int,r[1:3]))
    all_text.extend(['Hello, café! 📴 你好','92.1%\nFINAL: 103.95','Done!','Here’s a word.'])
    print([(s,a,len(enc.encode_ordinary(s))) for s,a in zip(all_text,page.evaluate("samples=>samples.map(count)",all_text)) if len(enc.encode_ordinary(s))!=a][:6])
    assert page.evaluate('samples=>samples.map(count)',all_text)==[len(enc.encode_ordinary(v)) for v in all_text]
    def stages():
        return tuple(page.get_attribute('#'+key, 'data-match')
                     for key in ('speed1','errors1','speed2','errors2'))

    assert stages()==('unknown',)*4
    for width in [320,340,768,1280]:
        page.set_viewport_size(dict(width=width,height=960))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.fill('#seca','6')
    page.fill('#secb','2')
    page.fill('#outa','private\nFINAL: AELNC')
    page.fill('#outb','mistake')
    assert page.inner_text('#time')=='3.00×'
    assert page.inner_text('#graded')=='1 complete pair · 1 A correct · 0 B correct'
    assert stages()==('yes','unknown','no','unknown')
    assert 'No baseline errors' in page.inner_text('#errors1')
    page.click('#next')
    assert not page.input_value('#outa')
    page.select_option('#question','0')
    assert page.input_value('#outb')=='mistake'
    with page.expect_download() as event:
        page.click('#export')
    data=event.value.path().read_text()
    assert 'private' not in data and 'mistake' not in data
    assert len(json.loads(data))==2
    assert all(row["version"] == VERSION for row in json.loads(data))
    # Four baseline failures and one compact failure. Include exact boundaries.
    page.fill('#outa','FINAL: incorrect')
    page.fill('#seca','4')
    assert stages()==('yes','no','no','no')
    for j,ta,tb in [(1,8,3),(2,20,4),(3,20,4)]:
        page.select_option('#question',str(j))
        page.fill('#seca',str(ta))
        page.fill('#secb',str(tb))
        page.fill('#outa','FINAL: incorrect')
        assert f'{j} of 50' in page.inner_text('#coverage')
        page.fill('#outb',payload['tasks'][j]['key'])
        if j==1:
            assert '2.40×' in page.inner_text('#medians')
            assert stages()==('yes','yes','no','no')
    assert '4.00×' in page.inner_text('#medians')
    assert stages()==('yes',)*4
    assert '75.00%' in page.inner_text('#accuracy')
    assert 'visible proxy only' in page.inner_text('#proxy')
    with page.expect_download() as event:
        page.click('#export')
    exported=json.loads(event.value.path().read_text())
    assert len(exported)==8
    va,vb=(sum(r['input']+r['output'] for r in exported if r['variant']==v)
           for v in ('baseline','compact'))
    assert f'A {va} → B {vb}' in page.inner_text('#tokenCounts')
    assert page.get_attribute('#proxy','data-match')==('yes' if 10*vb<=7*va else 'no')
    page.set_viewport_size(dict(width=320,height=900))
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    browser.close()
print('50 paired inputs passed. Browser tokenizer, UI, grading and private export checks passed.')
