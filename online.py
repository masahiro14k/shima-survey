# SPDX-License-Identifier: GPL-2.0-or-later
import shutil, uuid, math, io, zipfile, hashlib, tempfile, pathlib, urllib.request, urllib.error, gzip, re
from qgis.PyQt.QtCore import QTimer, QUrl
from qgis.PyQt.QtWidgets import QFileDialog, QMessageBox
from collections import OrderedDict
import threading
from qgis.core import (QgsProject,QgsCoordinateReferenceSystem,QgsCoordinateTransform,QgsRectangle,QgsRasterLayer,QgsTask,QgsApplication)
from osgeo import gdal, osr
M=math.pi*6378137
ROOT='https://gic-shizuoka.s3.ap-northeast-1.amazonaws.com/'
PATHS=['2025/Vectortile/mw/LP/merge/ortho','2022/Vectortile2025/LP22/TIF','2021/Vectortile2025/LPORTHO','2020/Vectortile2025/LPORTHO','2023/Vectortile2025/s-alps/ORTHO','2025/Vectortile/mw/ALB/ortho','2022/Vectortile2025/ALB22/TIF','2021/Vectortile2025/ALBORTHO','2020/Vectortile2025/ALBORTHO']
def fetch(url,limit):
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'ShimaSurvey/0.4.14'}),timeout=15) as r:
            b=r.read(limit+1)
            if len(b)>limit: raise ValueError('取得容量上限')
            return b
    except urllib.error.HTTPError as e:
        if e.code in (403,404): return None
        raise

def var(b,i):
    v=0
    for k in range(10):
        x=b[i]; i+=1; v|=(x&127)<<(7*k)
        if x<128:return v,i
    raise ValueError('varint')
def fields(b):
    i=0
    while i<len(b):
        tag,i=var(b,i); w=tag%8
        if w==0: v,i=var(b,i)
        elif w==2:
            n,i=var(b,i); v=b[i:i+n]; i+=n
        elif w in (1,5): i+=8 if w==1 else 4; continue
        else: raise ValueError('PBF wire')
        if i>len(b): raise ValueError('PBF length')
        yield tag//8,v

def index(b):
    if b[:2]==b'\x1f\x8b': b=gzip.decompress(b)
    for t,layer in fields(b):
        if t!=3:continue
        fs=list(fields(layer)); keys=[v.decode() for k,v in fs if k==3]; vals=[next((x.decode() for a,x in fields(v) if a==1),'') for k,v in fs if k==4]
        for k,v in fs:
            if k!=2:continue
            tags=next((x for a,x in fields(v) if a==2),b''); i=0; d={}
            while i<len(tags):
                a,i=var(tags,i); c,i=var(tags,i); d[keys[a]]=vals[c]
            name=d.get('MESH_NO',''); url=d.get('URL',''); m=re.fullmatch(r'08([A-T])([A-H])(\d)(\d)(\d)(\d)',name)
            if not m or not re.fullmatch(r'https://(?:virtual-shizuoka|gic-shizuoka)\.s3\.ap-northeast-1\.amazonaws\.com/.+\.zip',url,re.I):continue
            a,c,d,e,f,g=m.groups(); north=300000-(ord(a)-65)*30000-int(d)*3000-int(f)*300; east=-160000+(ord(c)-65)*40000+int(e)*4000+int(g)*400
            yield name,url,east,north

def tiles(box,z):
    u=2*M/2**z; a,b,c,d=box
    return [(x,y) for x in range(max(0,math.floor((a+M)/u)),min(2**z-1,math.floor((c+M)/u))+1) for y in range(max(0,math.floor((M-d)/u)),min(2**z-1,math.floor((M-b)/u))+1)]
def discover(task,b,plane,cache):
    seen={}; errors=[]; ts=tiles(b,14)
    if len(ts)>16: raise ValueError('表示範囲が広すぎます。拡大してください。')
    for path in PATHS:
        for x,y in ts:
            if task.isCanceled(): return None
            key=ROOT+f'{path}/14/{x}/{y}.pbf'
            try:
                if key not in cache:
                    raw=fetch(key,8*1024**2); cache[key]=list(index(raw)) if raw else []
                    if len(cache)>256: cache.popitem(last=False)
                else: cache.move_to_end(key)
                for name,url,e,n in cache[key]:
                    if e<plane[2] and e+400>plane[0] and n>plane[1] and n-300<plane[3]:seen.setdefault(name,(url,e,n))
            except Exception as exc: errors.append(str(exc))
    return seen,errors

def obtain(task,seen,cache,destination=None):
    rows=[]; errors=[]
    for name,(url,e,n) in seen.items():
        if task.isCanceled():return None
        try:
            target=cache/(hashlib.sha256(url.encode()).hexdigest()+'.tif')
            if not target.exists():
                raw=fetch(url,80*1024**2)
                if not raw:raise ValueError('画像なし')
                tmp=cache/(uuid.uuid4().hex+'.tif')
                try:
                    with zipfile.ZipFile(io.BytesIO(raw)) as zz:
                        info=next(i for i in zz.infolist() if i.filename.lower().endswith(('.tif','.tiff')))
                        if info.file_size>160*1024**2:raise ValueError('TIFF too large')
                        tmp.write_bytes(zz.read(info)); tfw=next((i for i in zz.infolist() if i.filename.lower().endswith('.tfw')),None)
                        ds=gdal.Open(str(tmp),gdal.GA_Update)
                        if ds is None:raise ValueError('TIFF invalid')
                        try:
                            if tfw and tfw.file_size<4096:
                                a,d,c,f,x0,y0=map(float,zz.read(tfw).split());ds.SetGeoTransform((x0-(a+c)/2,a,c,y0-(d+f)/2,d,f))
                            elif ds.GetGeoTransform(can_return_null=True) is None:ds.SetGeoTransform((e,400/ds.RasterXSize,0,n,0,-300/ds.RasterYSize))
                            if not ds.GetProjection():sr=osr.SpatialReference();sr.ImportFromEPSG(6676);ds.SetProjection(sr.ExportToWkt())
                        finally: ds=None
                    tmp.replace(target)
                finally: tmp.unlink(missing_ok=True)
            if destination:
                saved=destination/(name+'_'+target.stem[:12]+'.tif')
                if not saved.exists():
                    tmp=destination/(uuid.uuid4().hex+'.tmp')
                    try: shutil.copyfile(target,tmp);tmp.replace(saved)
                    finally:tmp.unlink(missing_ok=True)
                target=saved
            rows.append((name,str(target)))
        except Exception as exc:errors.append(name+': '+str(exc))
    return rows,errors

class Online:
    def __init__(self,p):
        self.p=p;self.active=set();self.layers={};self.task=None;self.fixed_task=None;self.serial=0;self.generation=0;self.closed=False;self.cache=pathlib.Path(tempfile.mkdtemp(prefix='shima_online_'));self.index_cache=OrderedDict();self.lock=threading.Lock();self.timer=QTimer();self.timer.setSingleShot(True);self.timer.timeout.connect(self.start);p.canvas.extentsChanged.connect(self.queue);p.iface.projectRead.connect(self.reset);p.iface.newProjectCreated.connect(self.reset)
    def reset(self):
        self.active.clear();self.serial+=1;self.generation+=1;self.timer.stop();self.remove('ortho');self.sync_button()
        for task in (self.task,self.fixed_task):
            if task:task.cancel()
        self.task=None;self.fixed_task=None
    def close(self):
        self.closed=True;self.reset();self.p.canvas.extentsChanged.disconnect(self.queue);self.p.iface.projectRead.disconnect(self.reset);self.p.iface.newProjectCreated.disconnect(self.reset)
    def toggle(self,k):
        if k in self.active:self.active.remove(k);self.remove(k)
        else:self.active.add(k)
        self.sync_button();self.queue()
    def sync_button(self):
        b=getattr(self.p,'ortho_button',None)
        if b is None:return
        on='ortho' in self.active;b.setChecked(on);b.setText('オルソ自動表示：'+('ON' if on else 'OFF'));b.setStyleSheet('QPushButton {background:#187743;color:white;font-weight:bold;}' if on else 'QPushButton {background:#eeeeee;color:#333333;}')
    def remove(self,k):
        for i in self.layers.pop(k,[]):QgsProject.instance().removeMapLayer(i)
    def queue(self):
        self.serial+=1
        if self.task:self.task.cancel()
        if self.active:self.timer.start(650)
    def extent(self):
        canvas=self.p.canvas;project=QgsProject.instance();crs=canvas.mapSettings().destinationCrs();ext=canvas.extent()
        def box(epsg):
            r=QgsCoordinateTransform(crs,QgsCoordinateReferenceSystem(epsg),project).transformBoundingBox(ext);return r.xMinimum(),r.yMinimum(),r.xMaximum(),r.yMaximum()
        return box('EPSG:3857'),box('EPSG:6676'),canvas.scale()
    def message(self,t):self.p.iface.messageBar().pushInfo('しま測量座標',t)
    def start(self):
        if not self.active or self.closed:return
        b,plane,scale=self.extent();serial=self.serial
        if scale>2500 or (plane[2]-plane[0])*(plane[3]-plane[1])>16*120000:
            self.remove('ortho');return
        def work(task):
            with self.lock:
                if task.isCanceled():return None
                found=discover(task,b,plane,self.index_cache)
                if found is None:return None
                seen,errors=found
                if len(seen)>16:return [],errors,'16区画を超えるため取得停止。拡大してください。'
                result=obtain(task,seen,self.cache)
                if result is None:return None
                rows,errs=result;return rows,errors+errs,'自動表示'
        def done(exc,result=None):
            if self.closed or serial!=self.serial:return
            self.task=None
            if exc:self.message(str(exc));return
            if result is None:return
            rows,errors,msg=result;self.remove('ortho');ids=[]
            for name,path in rows:self.add(name,path,ids,False)
            self.layers['ortho']=ids;self.message(msg+'：'+str(len(ids))+'区画'+('／取得失敗あり' if errors else ''))
        self.task=QgsTask.fromFunction('オルソ自動表示',work,on_finished=done);QgsApplication.taskManager().addTask(self.task)
    def fixed(self):
        if self.fixed_task:self.message('固定取得処理中です。');return
        b,plane,scale=self.extent();generation=self.generation
        if (plane[2]-plane[0])*(plane[3]-plane[1])>24*120000 or len(tiles(b,14))>16:self.message('表示範囲が広すぎます。拡大してください。');return
        def work(task):
            with self.lock:return None if task.isCanceled() else discover(task,b,plane,self.index_cache)
        def done(exc,result=None):
            if self.closed or generation!=self.generation:return
            self.fixed_task=None
            if exc:self.message(str(exc));return
            if result is None:return
            seen,errors=result
            if not seen or len(seen)>24:self.message('対象 '+str(len(seen))+' 区画。固定取得は1〜24区画です。');return
            yes=QMessageBox.StandardButton.Yes if hasattr(QMessageBox,'StandardButton') else QMessageBox.Yes
            no=QMessageBox.StandardButton.No if hasattr(QMessageBox,'StandardButton') else QMessageBox.No
            if QMessageBox.question(self.p.iface.mainWindow(),'オルソ固定取得',f'{len(seen)}区画を保存しますか？'+('（索引の一部取得失敗）' if errors else ''),yes|no,no)!=yes:return
            folder=QFileDialog.getExistingDirectory(self.p.iface.mainWindow(),'オルソ画像保存先')
            if not folder:return
            def download(task):
                with self.lock:return obtain(task,seen,self.cache,pathlib.Path(folder))
            def finish(exc,result=None):
                if self.closed or generation!=self.generation:return
                self.fixed_task=None
                if exc:self.message(str(exc));return
                if result is None:return
                rows,errs=result;ids=[]
                for name,path in rows:self.add(name,path,ids,True)
                self.message(f'固定取得：{len(ids)}区画／失敗 {len(errs)+len(rows)-len(ids)}区画')
            self.fixed_task=QgsTask.fromFunction('オルソ固定取得',download,on_finished=finish);QgsApplication.taskManager().addTask(self.fixed_task)
        self.fixed_task=QgsTask.fromFunction('オルソ区画確認',work,on_finished=done);QgsApplication.taskManager().addTask(self.fixed_task)
    def add(self,name,path,ids,fixed):
        p=QgsProject.instance();l=QgsRasterLayer(path,('固定' if fixed else '自動')+' VIRTUAL SHIZUOKA '+name)
        if not l.isValid():return
        m=l.metadata();m.setAbstract('静岡県 VIRTUAL SHIZUOKA（CC BY 4.0）／参考表示');l.setMetadata(m);p.addMapLayer(l,False);p.layerTreeRoot().addLayer(l);ids.append(l.id())
