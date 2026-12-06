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
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'ShimaSurvey/0.4.16'}),timeout=15) as r:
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

def world_values(gt):
    x,a,c,y,d,e=gt
    return a,d,c,e,x+(a+c)/2,y+(d+e)/2

def write_sidecars(path,gt,wkt,source,original=None):
    path.with_suffix('.tfw').write_bytes(original if original is not None else ('\n'.join(format(v,'.17g') for v in world_values(gt))+'\n').encode('ascii'))
    path.with_suffix('.prj').write_text(wkt,encoding='utf-8')
    path.with_suffix('.txt').write_text('静岡県 VIRTUAL SHIZUOKA / CC BY 4.0\nhttps://creativecommons.org/licenses/by/4.0/\n'+source+'\n',encoding='utf-8')

def export_images(task,seen,destination,merge):
    # Unique directory prevents overwriting existing CAD source files.
    out=destination/('VIRTUAL_SHIZUOKA_'+uuid.uuid4().hex[:12]);out.mkdir()
    rows=[];errors=[];spec=[]
    for name,(url,e,n) in seen.items():
        if task.isCanceled():return None
        path=out/(name+'.tif')
        try:
            raw=fetch(url,80*1024**2)
            if not raw:raise ValueError('画像なし')
            with zipfile.ZipFile(io.BytesIO(raw)) as zz:
                info=next(i for i in zz.infolist() if i.filename.lower().endswith(('.tif','.tiff')))
                if info.file_size>160*1024**2:raise ValueError('TIFF too large')
                path.write_bytes(zz.read(info))
                tfw=next((i for i in zz.infolist() if i.filename.lower().endswith('.tfw') and pathlib.PurePosixPath(i.filename).stem.lower()==pathlib.PurePosixPath(info.filename).stem.lower()),None)
                original=zz.read(tfw) if tfw and tfw.file_size<4096 else None
            ds=gdal.Open(str(path))
            if ds is None:raise ValueError('TIFF invalid')
            gt=ds.GetGeoTransform(can_return_null=True);wkt=ds.GetProjection();width,height=ds.RasterXSize,ds.RasterYSize
            if original is not None:
                a,d,c,f,x,y=map(float,original.split());gt=(x-(a+c)/2,a,c,y-(d+f)/2,d,f)
            if gt is None:raise ValueError('位置情報なし：推定せず保存中止')
            if not all(math.isfinite(v) for v in gt) or abs(gt[1]*gt[5]-gt[2]*gt[4])<1e-20:raise ValueError('位置情報不正')
            if not wkt:
                sr=osr.SpatialReference();sr.ImportFromEPSG(6676);wkt=sr.ExportToWkt()
            sr=osr.SpatialReference();sr.ImportFromWkt(wkt);expected=osr.SpatialReference();expected.ImportFromEPSG(6676)
            if not sr.IsSame(expected):raise ValueError('第8系以外の画像')
            # Validate source footprint against index; never silently move imagery.
            corners=[(gt[0]+i*gt[1]+j*gt[2],gt[3]+i*gt[4]+j*gt[5]) for i,j in [(0,0),(width,0),(0,height),(width,height)]]
            if max(abs(min(x for x,y in corners)-e),abs(max(x for x,y in corners)-e-400),abs(max(y for x,y in corners)-n),abs(min(y for x,y in corners)-n+300))>max(2,2*abs(gt[1]),2*abs(gt[5])):raise ValueError('図枠と画像位置が不一致')
            signature=(ds.RasterCount,tuple(ds.GetRasterBand(i).DataType for i in range(1,ds.RasterCount+1)))
            ds=None
            write_sidecars(path,gt,wkt,url+'\nOriginal TIFF (unchanged)',original)
            rows.append((name,str(path)));spec.append((path,gt,wkt,width,height,signature))
        except Exception as exc:
            ds=None
            for suffix in ('.tif','.tfw','.prj','.txt'):path.with_suffix(suffix).unlink(missing_ok=True)
            errors.append(name+': '+str(exc))
    if merge and spec and not errors and not task.isCanceled():
        target=out/'merged.tif';vrt=None;result=None
        try:
            _,base,wkt,_,_,sig=spec[0];a=base[1];b=base[5]
            if a<=0 or b>=0:raise ValueError('画素方向が不正')
            for path,gt,_,w,h,signature in spec:
                if signature!=sig or abs(gt[2])+abs(gt[4])>1e-10 or abs(gt[1]-a)>1e-10 or abs(gt[5]-b)>1e-10 or any(abs(v-round(v))>1e-6 for v in ((gt[0]-base[0])/a,(gt[3]-base[3])/b)):raise ValueError('画素格子・バンドが異なるため結合不可（区画別保存済み）')
            left=min(g[0] for _,g,_,_,_,_ in spec);right=max(g[0]+w*a for _,g,_,w,_,_ in spec);top=max(g[3] for _,g,_,_,_,_ in spec);bottom=min(g[3]+h*b for _,g,_,_,h,_ in spec)
            if (right-left)/a*(top-bottom)/(-b)>250000000:raise ValueError('結合画像の容量上限')
            # Explicit VRT source georeferencing, including original TFW priority.
            sources=[]
            for i,(path,gt,wkt0,w,h,_) in enumerate(spec):
                v=gdal.Translate(str(out/f'_source{i}.vrt'),str(path),format='VRT');v.SetGeoTransform(gt);v.SetProjection(wkt0);v=None;sources.append(str(out/f'_source{i}.vrt'))
            vrt=gdal.BuildVRT(str(out/'_merge.vrt'),sources,options=gdal.BuildVRTOptions(resolution='user',xRes=a,yRes=-b,outputBounds=(left,bottom,right,top),addAlpha=False))
            if vrt is None:raise ValueError('VRT作成失敗')
            result=gdal.Translate(str(target),vrt,format='GTiff',creationOptions=['COMPRESS=LZW','BIGTIFF=IF_SAFER'],callback=lambda *_:0 if task.isCanceled() else 1)
            if result is None or task.isCanceled():raise ValueError('結合中止')
            gt=result.GetGeoTransform();result=None;vrt=None
            write_sidecars(target,gt,wkt,'Mosaic / 結合画像\n'+'\n'.join(v[0] for v in seen.values()));rows.append(('結合',str(target)))
        except Exception as exc:
            result=None;vrt=None
            for suffix in ('.tif','.tfw','.prj','.txt'):target.with_suffix(suffix).unlink(missing_ok=True)
            errors.append(str(exc))
        finally:
            for v in out.glob('_*.vrt'):v.unlink(missing_ok=True)
    return rows,errors

class Online:
    def __init__(self,p):
        self.p=p;self.active=set();self.layers={};self.task=None;self.fixed_task=None;self.serial=0;self.generation=0;self.closed=False;self.cache=pathlib.Path(tempfile.mkdtemp(prefix='shima_online_'));self.index_cache=OrderedDict();self.lock=threading.Lock();self.timer=QTimer();self.timer.setSingleShot(True);self.timer.timeout.connect(self.start);p.canvas.extentsChanged.connect(self.queue);p.iface.projectRead.connect(self.reset);p.iface.newProjectCreated.connect(self.reset)
    def cancel_auto(self):
        task, self.task = self.task, None
        self.cancel_task(task)
    @staticmethod
    def cancel_task(task):
        if task is not None:
            try: task.cancel()
            except RuntimeError: pass  # QGIS may already have destroyed the wrapper.
    def reset(self):
        self.active.clear();self.serial+=1;self.generation+=1;self.timer.stop();self.remove('ortho');self.sync_button()
        self.cancel_auto()
        task, self.fixed_task = self.fixed_task, None
        self.cancel_task(task)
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
        self.cancel_auto()
        self.timer.stop()
        if self.active and not self.closed:self.timer.start(650)
    def extent(self):
        canvas=self.p.canvas;project=QgsProject.instance();crs=canvas.mapSettings().destinationCrs();ext=canvas.extent()
        def box(epsg):
            r=QgsCoordinateTransform(crs,QgsCoordinateReferenceSystem(epsg),project).transformBoundingBox(ext);return r.xMinimum(),r.yMinimum(),r.xMaximum(),r.yMaximum()
        return box('EPSG:3857'),box('EPSG:6676'),canvas.scale()
    def message(self,t):self.p.iface.messageBar().pushInfo('しま測量座標',t)
    def start(self):
        if not self.active or self.closed:return
        b,plane,scale=self.extent();serial=self.serial
        self.cancel_auto()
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
    def fixed(self, export=False):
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
            merge=False; add_layers=True
            if export:
                merge=QMessageBox.question(self.p.iface.mainWindow(),'保存形式','結合画像も保存しますか？（区画別原画像は常に保存）',yes|no,no)==yes
                add_layers=QMessageBox.question(self.p.iface.mainWindow(),'レイヤー追加','保存した画像をQGISにも追加しますか？',yes|no,no)==yes
            def download(task):
                with self.lock:
                    if export:return export_images(task,seen,pathlib.Path(folder),merge)
                    return obtain(task,seen,self.cache,pathlib.Path(folder))
            def finish(exc,result=None):
                if self.closed or generation!=self.generation:return
                self.fixed_task=None
                if exc:self.message(str(exc));return
                if result is None:return
                rows,errs=result;ids=[]
                if add_layers:
                    for name,path in rows:self.add(name,path,ids,True)
                self.message(f'保存：{len(rows)}画像／エラー {len(errs)}件'+('：'+'；'.join(errs) if errs else ''))
            self.fixed_task=QgsTask.fromFunction('オルソ固定取得',download,on_finished=finish);QgsApplication.taskManager().addTask(self.fixed_task)
        self.fixed_task=QgsTask.fromFunction('オルソ区画確認',work,on_finished=done);QgsApplication.taskManager().addTask(self.fixed_task)
    def export_ortho(self):
        self.fixed(export=True)
    def add(self,name,path,ids,fixed):
        p=QgsProject.instance();l=QgsRasterLayer(path,('固定' if fixed else '自動')+' VIRTUAL SHIZUOKA '+name)
        if not l.isValid():return
        m=l.metadata();m.setAbstract('静岡県 VIRTUAL SHIZUOKA（CC BY 4.0）／参考表示');l.setMetadata(m);p.addMapLayer(l,False);p.layerTreeRoot().addLayer(l);ids.append(l.id())
