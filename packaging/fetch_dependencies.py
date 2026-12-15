import os,hashlib,subprocess,json,concurrent.futures as cf
def fetch(url,name,sha=None):
 if not os.path.isfile(name):subprocess.run(['curl','-fLsS','--retry','3',url,'-o',name+'.part'],check=True);os.replace(name+'.part',name)
 if sha:assert hashlib.sha256(open(name,'rb').read()).hexdigest()==sha,name
 print(name,flush=True)
def wheels(p):
 pkg,ver=p
 js=json.loads(subprocess.check_output(['curl','-fsSL','https://pypi.org/pypi/'+pkg+'/'+ver+'/json']))
 for item in js['urls']:
  n=item['filename']
  if ('win_amd64' in n or ('manylinux' in n and 'x86_64' in n)) and ('-cp312-' in n or 'abi3-' in n or 'none-' in n):
   fetch(item['url'],n,item['digests']['sha256'])
with cf.ThreadPoolExecutor(4) as ex:
 tasks=[ex.submit(fetch,'https://github.com/astral-sh/python-build-standalone/releases/download/20261211/cpython-3.12.16%2B20261211-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz','py.tar.gz','cd332a11067f6b347839bc5f88a350b0bc00437a1e1db7629d66e03a7d4fba56')]
 for p in [('PyQt6','6.8.1'),('PyQt6-Qt6','6.8.2'),('PyQt6-sip','13.10.0')]:tasks.append(ex.submit(wheels,p))
 for t in tasks:t.result()
