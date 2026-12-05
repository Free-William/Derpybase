import os,shutil,subprocess,sys,json
M='/home/user/maint'; out={}
for t in ['service-desk','crm','grc']:
  for a in ['plain','told','blend','prefer','light']:
    src=('/home/user/blind' if a in('plain','told','blend') else '/home/user/blind3')+f'/{t}-{a}'
    app=f'{M}/{t}-{a}/app'
    if not os.path.isdir(app): continue
    # locate day-1 app dir: src may have app/ subdir
    d1=src+'/app' if os.path.isdir(src+'/app') and os.path.exists(src+'/app/test.js') else src
    if not os.path.exists(d1+'/test.js'): out[f'{t}-{a}']='no day1 test.js at '+d1; continue
    w=f'/tmp/day1/{t}-{a}'
    if os.path.exists(w): shutil.rmtree(w)
    shutil.copytree(f'{M}/{t}-{a}',w,ignore=shutil.ignore_patterns('node_modules','.git'),symlinks=True)
    shutil.copy(d1+'/test.js',w+'/app/test.js')
    try:
      r=subprocess.run(['node','test.js'],cwd=w+'/app',capture_output=True,text=True,timeout=300)
      tail=(r.stdout+r.stderr).strip().splitlines()[-4:]
      out[f'{t}-{a}']={'rc':r.returncode,'tail':tail}
    except Exception as e: out[f'{t}-{a}']=str(e)
    print(t,a,out[f'{t}-{a}'],flush=True)
json.dump(out,open('d1reg.json','w'),indent=1)
