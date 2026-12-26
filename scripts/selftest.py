"""Local tests. Simulates editor controls and makes no website requests."""
import copy,json,tempfile
from pathlib import Path
from browser import append,load_excel,scan,coords,sync_playwright
from bank import TYPES,build,validate,prompt,load_workbook
ROOT=Path(__file__).resolve().parents[1]/'assets'
SRC=ROOT/'example.json'
DATA=json.loads(SRC.read_text(encoding='utf8'))
Q=validate(DATA,ROOT)

def bad(i,**change):
    d=copy.deepcopy(DATA)
    d['questions'][i].update(change)
    try:validate(d,ROOT)
    except ValueError:return
    raise AssertionError(change)

def offline():
    bad(0,answer=[0])
    bad(1,answer=[1,1])
    bad(2,id='Q01')
    bad(3,rubric='')
    bad(6,pairs=[['甲','a'],['乙','b'],['丙|丁','c']])
    bad(7,answer=['甲','乙'])
    bad(8,groups={'甲':['A'],'乙':['A']})
    bad(9,answer=['太陽'])
    bad(10,distractors=['甲'])
    bad(11,file='../nonexistent.jpg')
    bad(12,points=[dict(v,correct=True) for v in Q[-1]['points']])
    assert coords(dict(width=400,height=400,x=10,y=20),200,400,dict(x=.25,y=.5))==(160,220)
    text='01 配對 • 最低 1 • 1 分 編輯 '+prompt(Q[6])+' 恆星 太陽 行星 地球 衛星 月球 Answer explanation '+Q[6]['explanation']
    assert scan([Q[6]],text)=={'Q07':[]}
    assert 'type/header' in scan([Q[6]],text.replace('配對 •','多選 •'))['Q07']
    assert 'duplicate' in scan([Q[6]],text+' '+text)['Q07']
    assert 'explanation' in scan([Q[6]],text[:-3])['Q07']
    assert 'missing' in scan([Q[6]],'')['Q07']

HTML="""<style>.canvas,canvas{width:400px;height:400px;background:#eee} [contenteditable]{min-width:100px;min-height:22px;border:1px solid}</style>
<button onclick="menu.hidden=false">新增題目</button><span>預覽測驗</span>
<div id=menu hidden></div>
<div id=editor hidden><button onclick="finish()">儲存題目</button>
<button id=exp onclick="main.hidden=true;ex.hidden=false">新增題目詳解</button>
<div id=main><div id=stem contenteditable=true></div><div id=panel></div></div>
<div id=ex hidden><div id=detail contenteditable=true></div>
<button onclick="main.hidden=false;ex.hidden=true;exp.innerText='編輯答案說明'">保存答案說明</button></div></div>
<div id=result></div><script>
const make=(tag,text,parent,fun)=>{let x=document.createElement(tag);x.textContent=text;parent.append(x);if(fun)x.onclick=fun;return x}
const edit=(parent)=>{let x=make('div','',parent);x.contentEditable='true';return x}
const saveCard=target=>{let x=edit(panel);x.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();make('span',x.innerText,target);x.remove()}}}
let points=[],options=[],tiles=[]
function finish(){result.textContent=stem.innerText+' '+detail.innerText;editor.hidden=true}
for(let type of ['分類','拖放题','下拉選單','標籤','熱點'])make('button',type,menu,()=>{
 menu.hidden=true;editor.hidden=false
 if(type==='分類')for(let i=0;i<2;i++){let g=make('section','',panel),x=make('input','',g);x.placeholder='類型類別名稱';x.oninput=()=>{x.placeholder='';options.push(x.value)};make('button','添加答案選項',g,()=>saveCard(g))}
 if(['拖放题','下拉選單'].includes(type)){
 make('span','不正確的選項',panel);make('button','新增',panel,()=>saveCard(panel))
 stem.oninput=()=>{if(stem.innerText.endsWith('__')){stem.innerText=stem.innerText.slice(0,-2);let x=edit(panel);x.className='blank-content blank-node has-focus';x.focus();x.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();tiles.push(x.innerText);x.contentEditable='false';x.classList.remove('has-focus');stem.focus();let s=getSelection();s.selectAllChildren(stem);s.collapseToEnd()}}}}
 }
 if(['熱點','標籤'].includes(type)){
 let f=make('input','',panel);f.type='file';f.hidden=true;make('button','上傳圖片',panel,()=>f.click())
 f.onchange=()=>make('button','使用圖片',panel,()=>{
 let isHot=type==='熱點',cnt=make('span','0 / 20',panel)
 let mark=make('button','正確',panel,()=>{mark.classList.toggle('text-green');points.at(-1).correct=mark.classList.contains('text-green')})
 make('button','觀點',panel);let cv=make(isHot?'canvas':'div','',panel);cv.className='canvas'
 cv.onclick=e=>{points.push({x:e.offsetX,y:e.offsetY,correct:false});cnt.textContent=points.length+' / 20';mark.className='unselected';if(!isHot){let item=edit(panel);item.onkeydown=e=>{if(e.key==='Enter')e.preventDefault()}}}
 })
 }
})
</script>"""

def run():
    offline()
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        dst=Path(tmp)
        build(SRC,dst)
        validate(json.loads((dst/'bank.json').read_text(encoding='utf8')),dst)
        assert all((dst/x['file']).is_file() for x in json.loads((dst/'plan.json').read_text(encoding='utf8'))['browser'] if 'file' in x)
        s=load_workbook(dst/'import.xlsx').active
        assert s.max_row==10 and s['C9'].value=='太陽 | 恆星' and s['H10'].value is None and s['H4'].value=='1,3,5'
        b=pw.chromium.launch()
        for q in Q[8:]:
            page=b.new_page()
            page.route('**/*',lambda r:r.abort())
            page.set_content(HTML)
            page.set_default_timeout(2500)
            append(page,q,ROOT)
            assert q['explanation'] in page.locator('#result').inner_text()
            k=q['type']
            if k in ('drag','dropdown'):
                assert page.evaluate('tiles')==q['answer']
                assert page.locator('#panel span').last.text_content()==q['distractors'][0]
            if k=='category':
                for i,v in enumerate(q['groups'].values()):
                    assert page.locator('section').nth(i).locator('span').all_text_contents()==v
            if k in ('hotspot','label'):
                pts=page.evaluate('points')
                assert len(pts)==2 and pts[0]['x']<pts[1]['x']
                if k=='hotspot':assert [v['correct'] for v in pts]==[True,False]
                else:assert page.locator('#panel [contenteditable=true]').all_text_contents()==['地球','月球']
            print(k,'ok')
            page.close()
        p=b.new_page()
        p.set_content("""<button>使用模板</button><button onclick="f.click()">選擇文件</button>
        <input type=file id=f onchange="ok.hidden=false"><span hidden id=ok>預覽測驗</span>""")
        load_excel(p,dst/'import.xlsx')
        assert p.locator('input').input_value().endswith('import.xlsx')
        b.close()
    from partial import run as audit_partial
    audit_partial(ROOT/'moon/bank.json', ROOT/'moon/runs.csv')
    from update_check import compare, verify_urls
    from scorecheck import check
    from partial import records, evidence
    four = ROOT/"moon4"
    compare(ROOT/"moon/bank.json", four/"bank.json", "Q12", 4, True)
    audit_partial(four/"bank.json", four/"runs.csv")
    for case in ("正例 10 0 0 3 100", "反例 0 0 10 3 0", "混合 3 7 0 3 68"):
        check(four/"runs.csv", *case.split())
    qs = json.loads((four/"bank.json").read_text(encoding="utf8"))["questions"]
    rows = records(four/"runs.csv", qs)
    row = rows["Q12", "混合"]
    for answer in ("75%、25%、100%、50%", "75%、25%、50%、50%", "75%、25%、50%"):
        row[1] = answer
        try:
            evidence(qs[11], rows)
        except ValueError:
            continue
        raise AssertionError("未識別四標籤排列錯誤")
    url = "https://wayground.com/activity/admin/quiz/test01"
    restricted = "受限制的"
    verify_urls(url, url+"/edit?at=version", url+"?at=next", restricted, restricted)
    for final, state in [(url+"2", restricted), (url, "公開可見")]:
        try:
            verify_urls(url, url+"/edit", final, restricted, state)
        except ValueError:
            continue
        raise AssertionError("資源變更未識別")
    with tempfile.TemporaryDirectory() as temp:
        import shutil
        fixture = ROOT/"moon"
        current = Path(temp)/"bank.json"
        shutil.copytree(fixture/"media", current.parent/"media")
        data = json.loads((fixture/"bank.json").read_text(encoding="utf8"))
        data["questions"][11]["points"].pop()
        current.write_text(json.dumps(data), encoding="utf8")
        compare(current, fixture/"bank.json", "Q12", 3)
        data["questions"][0]["stem"] += " test"
        current.write_text(json.dumps(data), encoding="utf8")
        try:
            compare(current, fixture/"bank.json", "Q12", 3)
        except ValueError:
            pass
        else:
            raise AssertionError("未偵測其他題目異動")
    print('Offline checks passed')

if __name__=='__main__':run()
