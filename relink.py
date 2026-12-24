"""1.0.0 local lxml relinking aid. Use in a new scratch directory only."""
from pathlib import Path
import sys, subprocess, hashlib, tarfile, zipfile, shutil, os, runpy
versions = {'iconv':'1.19','libxml2':'2.11.9','libxslt':'1.1.45','zlib':'1.4'}
def require(ok, msg):
    if not ok: raise RuntimeError(msg)
def prepare(src, dest):
    pins = {n:h for h,n,url in (line.split() for line in (src/'INDEX.txt').read_text().splitlines() if line.strip())}
    dest.mkdir(parents=True,exist_ok=False)
    for name,target in [('lxml-win-recipe','recipe'),('lxml-6.2.1','lxml')]+[('winlibs-'+n,'recipe/'+n) for n in ('libiconv','libxml2','libxslt','zlib')]:
        f=src/(name+'.tar.gz')
        require(hashlib.sha256(f.read_bytes()).hexdigest()==pins[f.name], str(f))
        tmp=dest/'unpack'
        with tarfile.open(f) as t: t.extractall(tmp,filter='data')
        root,=tmp.iterdir()
        out=dest/target
        if out.exists(): out.rmdir()  # empty submodule placeholder
        root.rename(out)
        tmp.rmdir()
    cwd=dest/'recipe/libiconv'
    subprocess.run(['git','apply','--check','../libiconv.patch'],cwd=cwd,check=True)
    subprocess.run(['git','apply','../libiconv.patch'],cwd=cwd,check=True)
    print('Prepared',dest,'Edit the library under recipe/libiconv/source before compiling.')
def inputs(dest, msvc):
    base=dest/'recipe/dist'
    local=dest/'local'
    local.mkdir(exist_ok=False)
    roots=[]
    for n,v in versions.items():
        f=base/f'{n}-{v}.win64.msvc-{msvc}.zip'
        with zipfile.ZipFile(f) as z:
            require(z.testzip() is None,str(f))
            z.extractall(local/n)
        hits=[p.parent for p in (local/n).rglob('include') if (p.parent/'lib').is_dir()]
        require(len(hits)==1,'Expected one include/lib pair in '+str(f))
        roots.extend(hits)
    for lib in ('iconv_a','libxml2_a','libxslt_a','libexslt_a','zlib'):
        require(any((r/'lib'/(lib+'.lib')).is_file() for r in roots),lib)
    return roots
def link(dest):
    require(sys.platform=='win32' and sys.version_info[:2]==(3,14) and sys.maxsize>2**32,'Use Windows x64 CPython 3.14')
    os.chdir(dest/'lxml')
    tools=runpy.run_path('buildlibxml.py')
    msvc=tools['configure_windows_msvc']('win64')
    roots=inputs(dest,msvc)
    for k in ('STATICBUILD','STATIC_DEPS','LXML_STATIC_BINARIES','LXML_STATIC_CFLAGS','PYTHONPATH'):
        os.environ.pop(k,None)
    os.environ.update(CL='/DLIBXML_STATIC /DLIBXSLT_STATIC /DLIBEXSLT_STATIC', STATIC='true', LXML_WITH_CYTHON='true', WITH_CYTHON='true')
    for kind,sub in [('INCLUDE','include'),('LIBRARY','lib')]:
        os.environ['LXML_STATIC_'+kind+'_DIRS']=os.pathsep.join(str(r/sub) for r in roots)
    subprocess.run([sys.executable,'setup.py','bdist_wheel','--static'], check=True)
    print('Replacement wheel in',dest/'lxml/dist')
if __name__=='__main__':
    if len(sys.argv)==4 and sys.argv[1]=='prepare':
        prepare(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
    elif len(sys.argv)==3 and sys.argv[1]=='link':
        link(Path(sys.argv[2]).resolve())
    else: raise SystemExit('prepare SOURCES NEW_DIRECTORY | link PREPARED_DIRECTORY')


