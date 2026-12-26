"""Wayground Traditional Chinese editor. No publish or assignment operation."""
import argparse,json,re
from pathlib import Path
from urllib.parse import urlparse
from PIL import Image
from playwright.sync_api import sync_playwright,expect
from bank import UI,X,TYPES,validate,prompt,need,HEAD,NOTES,row
from openpyxl import load_workbook

def norm(s):return re.sub(r'[\s\u200b\ufeff]+','',s)
def scan(qs,body):
    # Only assert facts available on the editor overview.
    found={}
    for q in qs:
        matches=list(re.finditer(r'(?<![\w])'+re.escape(q['id'])+'｜',body))
        found[q['id']]=matches
    positions=sorted(m.start() for ms in found.values() for m in ms)
    report={}
    for q in qs:
        ms=found[q['id']]
        if len(ms)!=1:
            report[q['id']]=['missing' if not ms else 'duplicate']
            continue
        i=ms[0].start()
        j=next((x for x in positions if x>i),len(body))
        chunk=norm(body[i:j].split('Answer explanation')[0])
        issues=[]
        head=norm(body[max(0,i-95):i])
        if not re.search(re.escape(TYPES[q['type']])+r'•[^•]+•[^•]*編輯$',head): issues.append('type/header')
        if any(norm(v) not in chunk for v in prompt(q).split('[[ ]]') if v):issues.append('stem')
        if norm(q['explanation']) not in norm(body[i:j]): issues.append('explanation')
        k=q['type']
        vals=q.get('options',[]) if k in ('single','multi','poll') else []
        if k=='match':vals=sum(q['pairs'],[])
        if k=='category':vals=list(q['groups'])+sum(q['groups'].values(),[])
        if k in ('fill','order','dropdown','drag'):vals=q['answer']+q.get('distractors',[])
        if k=='label':vals=[v['name'] for v in q['points']]
        if any(norm(v) not in chunk for v in vals):issues.append('options')
        if k=='order' and not re.search('.*?'.join(re.escape(norm(v)) for v in vals),chunk):issues.append('order')
        if k in ('drag','dropdown') and len(re.findall(r'\([a-z]\)',chunk))!=len(q['answer']):issues.append('blank count')
        report[q['id']]=issues
    return report

def tx(p,s):return p.get_by_text(s,exact=True)
def click(p,s):tx(p,s).click()
def ready(p):tx(p,'預覽測驗').wait_for(timeout=45000)
def read(p):return p.locator('body').inner_text()
def insert(p,loc,v):
    loc.click()
    loc.press('ControlOrMeta+a')
    p.keyboard.insert_text(v)
def upload(p,button,file):
    with p.expect_file_chooser() as ch:click(p,button)
    ch.value.set_files(str(file.resolve()))
def load_excel(p,path):
    click(p,'使用模板')
    upload(p,'選擇文件',path)
    ready(p)

def blank_question(p,q,ed):
    parts=prompt(q).split('[[ ]]')
    insert(p,ed.first,parts[0])
    for i,value in enumerate(q['answer']):
        p.keyboard.type('__',delay=80)
        tile=p.locator('.blank-content').nth(i)
        tile.wait_for()
        p.keyboard.insert_text(value)
        expect(tile).to_have_text(re.compile(re.escape(value)))
        p.keyboard.press('Enter')
        expect(p.locator('.blank-node.has-focus')).to_have_count(0)
        if parts[i+1]:p.keyboard.insert_text(parts[i+1])
        need(norm(tile.inner_text())==norm(value),'空格內容與題幹混合')
    for v in q.get('distractors',[]):
        click(p,'新增')
        insert(p,ed.nth(1),v)
        p.keyboard.press('Enter')
    click(p,'不正確的選項')
    for sample in ['答案選項','下拉式選單']:
        if sample not in q.get('distractors',[])+q['answer'] and tx(p,sample).count()==1:
            click(p,sample)
            p.get_by_role('button',name=re.compile('刪除值.*'+sample)).click()
    need([norm(x) for x in p.locator('.blank-content').all_inner_texts()]==list(map(norm,q['answer'])),'空格順序異常')

def coords(box,w,h,pt):
    scale=min(box['width']/w,box['height']/h)
    return (box['x']+box['width']/2+(pt['x']-.5)*w*scale,
            box['y']+box['height']/2+(pt['y']-.5)*h*scale)

def image_question(p,q,ed,root):
    f=root/q['file']
    with Image.open(f) as im:
        need(im.getexif().get(274,1)==1,'請先校正圖片方向')
        w,h=im.size
    upload(p,'上傳圖片',f)
    click(p,'使用圖片')
    insert(p,ed.first,prompt(q))
    label=q['type']=='label'
    canvas=p.locator('.canvas').filter(visible=True) if label else p.locator('canvas:visible')
    if not label:p.get_by_role('button',name='觀點',exact=True).click()
    for i,pt in enumerate(q['points']):
        canvas.scroll_into_view_if_needed()
        box=canvas.bounding_box()
        need(box and min(box['width'],box['height'])>100,'請確認圖片位置')
        p.mouse.click(*coords(box,w,h,pt))
        if label:
            expect(ed).to_have_count(i+2)
            field=ed.nth(i+1)
            insert(p,field,pt['name'])
            field.press('Enter')
            expect(field).to_have_text(pt['name'])
        else:
            expect(p.locator('body')).to_contain_text(re.compile(r'\b'+str(i+1)+r'\s*/\s*20'))
            mark=p.get_by_role('button',name='正確',exact=True)
            mark.wait_for()
            if ('text-green' in mark.get_attribute('class'))!=pt['correct']:mark.click()
            if pt['correct']:expect(mark).to_have_class(re.compile('text-green'))
            else:expect(mark).not_to_have_class(re.compile('text-green'))

def append(p,q,root):
    ready(p)
    need(q['id']+'｜' not in read(p),'同 ID 已存在，請先核對')
    click(p,'新增題目')
    click(p,UI[q['type']])
    tx(p,'儲存題目').wait_for()
    ed=p.locator('[contenteditable=true]:visible')
    if q['type']=='category':
        insert(p,ed.first,prompt(q))
        for i,(group,values) in enumerate(q['groups'].items()):
            p.get_by_placeholder(re.compile('類型類別名稱')).filter(visible=True).first.fill(group)
            for value in values:
                tx(p,'添加答案選項').nth(i).click()
                insert(p,ed.nth(1),value)
                ed.nth(1).press('Enter')
                expect(p.locator('body')).to_contain_text(value)
    elif q['type'] in ('drag','dropdown'):blank_question(p,q,ed)
    else:image_question(p,q,ed,root)
    click(p,'新增題目詳解')
    tx(p,'保存答案說明').wait_for()
    expect(ed).to_have_count(1)
    insert(p,ed.first,q['explanation'])
    click(p,'保存答案說明')
    tx(p,'編輯答案說明').wait_for()
    expect(p.locator('body')).to_contain_text(q['id']+'｜')
    click(p,'儲存題目')
    ready(p)
    expect(p.locator('body')).to_contain_text(q['id']+'｜')

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('bank',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('mode',choices=['import','append','verify'])
    ap.add_argument('--draft')
    ap.add_argument('--id')
    ap.add_argument('--profile',type=Path,default=Path.home()/'.wayground-builder-browser')
    a=ap.parse_args()
    qs=validate(json.loads(a.bank.read_text(encoding='utf-8-sig')),a.bank.parent)
    xs=[q for q in qs if q['type'] in X]
    if a.mode=='import':
        need(xs and not a.draft,'只可匯入新草稿')
        path=a.out/'import.xlsx'
        need([tuple(HEAD),tuple(NOTES)]+[tuple(row(q)) for q in xs]==list(load_workbook(path).active.values),'題庫與 Excel 不符')
        need(not (a.out/'draft.txt').exists(),'已有匯入紀錄，先查草稿')
        url='https://wayground.com/explore/admin?tab=upload'
    else:
        need(a.draft and re.fullmatch(r'https://wayground\.com/activity/admin/quiz/[a-zA-Z0-9_-]+/edit',a.draft),'請用無查詢參數的草稿網址')
        url=a.draft
    if a.mode=='append':
        q=next((q for q in qs if q['id']==a.id and q['type'] in UI),None)
        need(q,'請提供一個有效的互動題 ID')
    a.out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        ctx=pw.chromium.launch_persistent_context(str(a.profile),headless=False,viewport={'width':1600,'height':900})
        p=ctx.new_page()
        p.set_default_timeout(9000)
        try:
            p.goto(url,wait_until='domcontentloaded')
            input('請在專用視窗確認登入與目標頁，準備好按 Enter，取消按 Ctrl+C。')
            need(urlparse(p.url).netloc=='wayground.com','請確認登入')
            if a.mode=='import':
                need(p.url.split('?')[0]==url.split('?')[0],'請返回上傳頁')
                (a.out/'draft.txt').write_text('匯入已啟動，重試前檢查資源庫',encoding='utf8')
                load_excel(p,path)
                (a.out/'draft.txt').write_text(p.url.split('?')[0],encoding='utf8')
            else:
                need(p.url.split('?')[0]==url,'草稿已變更')
                ready(p)
                if a.mode=='append':append(p,q,a.bank.parent)
            p.reload(wait_until='domcontentloaded')
            ready(p)
            result=scan(qs,read(p))
            report={'url':p.url.split('?')[0],'overview_issues':result,
                    'manual_checks':['答案與計分','位置與媒體','計時','學生端試作']}
            print(json.dumps(report,ensure_ascii=False,indent=2))
            (a.out/('overview-'+(a.id or a.mode)+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
            targets=xs if a.mode=='import' else [q] if a.mode=='append' else qs
            need(not any(result[item['id']] for item in targets),'部分欄位需現場確認，勿重複新增')
        except Exception:
            print('停在',p.url.split('?')[0])
            input('請檢查畫面與儲存狀態，按 Enter 結束。')
            raise
        finally:ctx.close()

if __name__=='__main__':main()
