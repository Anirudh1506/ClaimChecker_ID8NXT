import json, pathlib, sys
pathlib.Path("dist").mkdir(exist_ok=True)
root=pathlib.Path(sys.argv[1])
html=(root/'index.html').read_text()
cases=[{k:c[k] for k in ('id','reference','answer')} for c in json.loads((root/'examples.json').read_text())]
js="""
let runtime
async function initEngine(){
 const script=document.createElement('script')
 script.src='https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.js'
 await new Promise((resolve,reject)=>{
  script.onload=resolve
  script.onerror=()=>reject(Error('Could not load Python. Check your connection and retry.'))
  document.head.append(script)
 })
 const py=await loadPyodide()
 py.FS.writeFile('checker.py',CHECKER)
 py.FS.writeFile('cli.py',CLI)
 py.runPython(`
import json
from cli import text_reports
def review(payload):
    data=json.loads(payload)
    try:
        return json.dumps(text_reports(data['reference'],data['answer'],data['batch']))
    except ValueError as exc:
        return json.dumps(dict(error=str(exc).replace('--batch','Batch mode')))
`)
 return py.globals.get('review')
}
""".replace('CHECKER',json.dumps((root/'checker.py').read_text())).replace('CLI)',json.dumps((root/'cli.py').read_text())+')')
html=html.replace('<script>','<script>'+js).replace("fetch('/examples').then(r=>r.json())","Promise.resolve("+json.dumps(cases)+")")
a=html.index('  const response=await fetch')
b=html.index('  render(data)',a)
html=html[:a]+"""  $('run').textContent='Loading checker…'
  runtime ||= initEngine().catch(e=>{runtime=null;throw e})
  const review=await runtime
  if(token!==revision)return
  const data=JSON.parse(review(body))
  if(data.error)throw Error(data.error)
"""+html[b:]
html=html.replace("finally{$('run').disabled=false}","finally{$('run').disabled=false;$('run').textContent='Check claims →'}")
html=html.replace('Rule-based review · No API key required','Runs in your browser · No API key required')
pathlib.Path('dist/index.html').write_text(html)
