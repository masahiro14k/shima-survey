# SPDX-License-Identifier: GPL-2.0-or-later
import shutil, uuid, math, io, zipfile, hashlib, pathlib, http.client, ssl, urllib.parse, gzip, re
from qgis.PyQt.QtCore import QTimer, QUrl
from qgis.PyQt.QtWidgets import QFileDialog, QMessageBox, QDialog, QVBoxLayout, QLabel, QComboBox, QCheckBox, QDialogButtonBox, QPlainTextEdit, QPushButton
from collections import OrderedDict
import threading
from contextlib import contextmanager
from .cache import OrthoCache
from qgis.core import (QgsProject,QgsCoordinateReferenceSystem,QgsCoordinateTransform,QgsRectangle,QgsRasterLayer,QgsTask,QgsApplication)
from osgeo import gdal, osr
M=math.pi*6378137
ROOT='https://gic-shizuoka.s3.ap-northeast-1.amazonaws.com/'
PATHS=['2025/Vectortile/mw/LP/merge/ortho','2022/Vectortile2025/LP22/TIF','2021/Vectortile2025/LPORTHO','2020/Vectortile2025/LPORTHO','2023/Vectortile2025/s-alps/ORTHO','2025/Vectortile/mw/ALB/ortho','2022/Vectortile2025/ALB22/TIF','2021/Vectortile2025/ALBORTHO','2020/Vectortile2025/ALBORTHO']
ALLOWED_HOSTS = frozenset(('gic-shizuoka.s3.ap-northeast-1.amazonaws.com',
                           'virtual-shizuoka.s3.ap-northeast-1.amazonaws.com'))

def fetch(url, limit):
    # HTTPS only, exact host allowlist, no credentials, ports or redirects.
    if not isinstance(url, str) or any(ord(c) <= 32 or ord(c) == 127 for c in url) or '\\' in url:
        raise ValueError('不正な取得URL')
    u = urllib.parse.urlsplit(url)
    if u.scheme != 'https' or u.netloc.lower() not in ALLOWED_HOSTS or u.fragment:
        raise ValueError('許可されていない取得URL')
    if not u.path.startswith('/') or u.path.startswith('//'):
        raise ValueError('不正な取得パス')
    path = urllib.parse.quote(u.path, safe="/%:@!$&'()*+,;=-._~")
    if u.query:
        path += '?' + urllib.parse.quote(u.query, safe="%=&?/:@!$'()*+,;~-._")
    conn = http.client.HTTPSConnection(u.netloc.lower(), timeout=15,
                                       context=ssl.create_default_context())
    try:
        conn.request('GET', path, headers={'User-Agent': 'ShimaSurvey/0.4.22'})
        with conn.getresponse() as response:
            if response.status in (403, 404):
                return None
            if response.status != 200:
                raise ValueError(f'画像取得 HTTP {response.status}（リダイレクト不可）')
            data = response.read(limit + 1)
            if len(data) > limit:
                raise ValueError('取得容量上限')
            return data
    finally:
        conn.close()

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
    protected=set()
    rows=[]; errors=[]
    for name,(url,e,n) in seen.items():
        if task.isCanceled():return None
        try:
            target=cache.open()/(hashlib.sha256(url.encode()).hexdigest()+'.tif')
            if not target.exists():
                raw=fetch(url,80*1024**2)
                if not raw:raise ValueError('画像なし')
                tmp=cache.open()/(uuid.uuid4().hex+'.tif')
                try:
                    with zipfile.ZipFile(io.BytesIO(raw)) as zz:
                        info=next(i for i in zz.infolist() if i.filename.lower().endswith(('.tif','.tiff')))
                        if info.file_size>160*1024**2:raise ValueError('TIFF too large')
                        cache.reserve(info.file_size, protected)
                        tmp.write_bytes(zz.read(info)); tfw=next((i for i in zz.infolist() if i.filename.lower().endswith('.tfw')),None)
                        ds=gdal.Open(str(tmp),gdal.GA_Update)
                        if ds is None:raise ValueError('TIFF invalid')
                        try:
                            if tfw and tfw.file_size<4096:
                                a,d,c,f,x0,y0=map(float,zz.read(tfw).split());ds.SetGeoTransform((x0-(a+c)/2,a,c,y0-(d+f)/2,d,f))
                            elif ds.GetGeoTransform(can_return_null=True) is None:ds.SetGeoTransform((e,400/ds.RasterXSize,0,n,0,-300/ds.RasterYSize))
                            if not ds.GetProjection():sr=osr.SpatialReference();sr.ImportFromEPSG(6676);ds.SetProjection(sr.ExportToWkt())
                        finally: ds=None
                    cache.reserve(0, protected | {tmp})
                    tmp.replace(target)
                finally: tmp.unlink(missing_ok=True)
            if destination is None:
                protected.add(target)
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

def mosaic_dimensions(gt,width,height):
    # GDAL origin is the outer corner; TFW origin is the first pixel centre.
    a,d,c,e,xc,yc=world_values(gt)
    summary = (f'座標系 / CRS: JGD2011 第8系 / EPSG:6676\n'
            f'横幅 / Image width: {width*math.hypot(a,d):.9f} m\n'
            f'縦幅 / Image height: {height*math.hypot(c,e):.9f} m\n'
            f'画素数 / Pixels: {width} x {height}\n'
            f'画素寸法 / Pixel size: {math.hypot(a,d):.9f} x {math.hypot(c,e):.9f} m\n'
            f'TFW 左上画素中心 / Upper-left pixel centre: X(北/N)={yc:.9f}, Y(東/E)={xc:.9f} m\n'
            f'画像左上外縁 / Upper-left outer corner: X(北/N)={gt[3]:.9f}, Y(東/E)={gt[0]:.9f} m\n'
            f'左上から右上の画素中心間距離 / First-to-last column centre distance: {(width-1)*math.hypot(a,d):.9f} m\n'
            '寸法は平面座標上の値 / Dimensions are projected grid distances.')
    return summary + '\n\nCAD配置用・画像外縁4隅 / CAD placement: four outer corners\n' + corner_tsv(gt,width,height) + '\n\n' + CORNER_LEGEND

CORNER_LEGEND = '凡例 / Legend: UL=左上, UR=右上, LL=左下, LR=右下。列 / Columns: 点名, X(北/N), Y(東/E); m; TAB. CADでは画像外縁を使用 / Use outer corners for edge-based CAD placement.'

def corner_tsv(gt,width,height):
    _,a,c,_,d,e=gt
    corners = []
    for label, i, j in [('UL',0,0),('UR',width,0),('LL',0,height),('LR',width,height)]:
        east = gt[0]+i*a+j*c
        north = gt[3]+i*d+j*e
        corners.append(f'{label}\t{north:.9f}\t{east:.9f}')
    return '\n'.join(corners)

def cad_text_path(path):
    return path.with_name(path.stem + '_CAD座標.txt')

def remove_export_files(path):
    for suffix in ('.tif','.tfw','.prj','.txt'):
        path.with_suffix(suffix).unlink(missing_ok=True)
    cad_text_path(path).unlink(missing_ok=True)

def write_sidecars(path,gt,wkt,source,original=None):
    path.with_suffix('.tfw').write_bytes(original if original is not None else ('\n'.join(format(v,'.17g') for v in world_values(gt))+'\n').encode('ascii'))
    path.with_suffix('.prj').write_text(wkt,encoding='utf-8')
    path.with_suffix('.txt').write_text('静岡県 VIRTUAL SHIZUOKA / CC BY 4.0\nhttps://creativecommons.org/licenses/by/4.0/\n'+source+'\n',encoding='utf-8')
    if 'CAD配置用・画像外縁4隅 / CAD placement: four outer corners\n' in source:
        block=source.split('CAD配置用・画像外縁4隅 / CAD placement: four outer corners\n',1)[1].split('\n\n',1)[0]
        cad_text_path(path).write_text(block+'\n',encoding='utf-8')

def export_images(task,seen,destination,merge,merged_only=False):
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
            write_sidecars(path,gt,wkt,url+'\nOriginal TIFF (unchanged)\n'+mosaic_dimensions(gt,width,height),original)
            rows.append((name,str(path)));spec.append((path,gt,wkt,width,height,signature))
        except Exception as exc:
            ds=None
            remove_export_files(path)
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
            gt=result.GetGeoTransform();dimensions=mosaic_dimensions(gt,result.RasterXSize,result.RasterYSize);result=None;vrt=None
            write_sidecars(target,gt,wkt,'Mosaic / 結合画像\n'+dimensions+'\n'+'\n'.join(v[0] for v in seen.values()));rows.append(('結合',str(target)))
        except Exception as exc:
            result=None;vrt=None
            remove_export_files(target)
            errors.append(str(exc))
        finally:
            for v in out.glob('_*.vrt'):v.unlink(missing_ok=True)
    if merged_only and not errors and any(name=='結合' for name,path in rows):
        for name,path in rows:
            if name!='結合':
                remove_export_files(pathlib.Path(path))
        rows=[row for row in rows if row[0]=='結合']
    return rows,errors

class Online:
    def __init__(self,p):
        self.p=p;self.active=set();self.layers={};self.task=None;self.fixed_task=None;self.serial=0;self.generation=0;self.closed=False;self.cache=OrthoCache();self.index_cache=OrderedDict();self.lock=threading.Lock();self.timer=QTimer();self.timer.setSingleShot(True);self.timer.timeout.connect(self.start);p.canvas.extentsChanged.connect(self.queue);p.iface.projectRead.connect(self.reset);p.iface.newProjectCreated.connect(self.reset)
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

        self.cleanup_if_idle()

    def cleanup_if_idle(self):
        if self.closed and self.lock.acquire(False):
            try:
                self.cache.close()
            finally:
                self.lock.release()

    @contextmanager
    def worker(self):
        try:
            with self.lock:
                yield
        finally:
            self.cleanup_if_idle()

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
        if k=="ortho":self.cache.visible=frozenset()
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
            with self.worker():
                if self.closed or task.isCanceled():return None
                found=discover(task,b,plane,self.index_cache)
                if found is None:return None
                seen,errors=found
                if len(seen)>16:return [],errors,'16区画を超えるため取得停止。拡大してください。'
                self.cache.pending=frozenset()
                result=obtain(task,seen,self.cache)
                if result is not None:
                    self.cache.pending=frozenset(pathlib.Path(path) for _,path in result[0])
                if result is None:return None
                rows,errs=result;return rows,errors+errs,'自動表示'
        def done(exc,result=None):
            if self.closed or serial!=self.serial:return
            self.task=None
            if exc:self.message(str(exc));return
            if result is None:return
            rows,errors,msg=result;self.remove('ortho');ids=[]
            self.cache.visible=frozenset(pathlib.Path(path) for _,path in rows)
            for name,path in rows:self.add(name,path,ids,False)
            self.layers['ortho']=ids;self.message(msg+'：'+str(len(ids))+'区画'+('／取得失敗あり' if errors else ''))
        self.task=QgsTask.fromFunction('オルソ自動表示',work,on_finished=done);QgsApplication.taskManager().addTask(self.task)
    def fixed(self, export=False, mode=0, add_layers=True):
        if self.fixed_task:self.message('固定取得処理中です。');return
        b,plane,scale=self.extent();generation=self.generation
        if (plane[2]-plane[0])*(plane[3]-plane[1])>24*120000 or len(tiles(b,14))>16:self.message('表示範囲が広すぎます。拡大してください。');return
        def work(task):
            with self.worker():return None if task.isCanceled() else discover(task,b,plane,self.index_cache)
        def done(exc,result=None):
            if self.closed or generation!=self.generation:return
            self.fixed_task=None
            if exc:self.message(str(exc));return
            if result is None:return
            seen,errors=result
            if not seen or len(seen)>24:self.message('対象 '+str(len(seen))+' 区画。固定取得は1〜24区画です。');return
            yes=QMessageBox.StandardButton.Yes
            no=QMessageBox.StandardButton.No
            if QMessageBox.question(self.p.iface.mainWindow(),('オルソ画像・ワールドファイル保存' if export else 'オルソ固定取得'),f'{len(seen)}区画を保存しますか？'+('（索引の一部取得失敗）' if errors else ''),yes|no,no)!=yes:return
            folder=QFileDialog.getExistingDirectory(self.p.iface.mainWindow(),'オルソ画像保存先')
            if not folder:return
            def download(task):
                with self.worker():
                    if self.closed or task.isCanceled():return None
                    if export:return export_images(task,seen,pathlib.Path(folder),mode!=0,mode==1)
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
                if export and rows:
                    dialog=QDialog(self.p.iface.mainWindow());dialog.setWindowTitle('画像の実寸・CAD配置座標');dialog.resize(760,480)
                    layout=QVBoxLayout(dialog);layout.addWidget(QLabel(f'{len(rows)}画像を保存しました。画像を選択して座標を一括コピーできます。'))
                    choice=QComboBox(dialog);layout.addWidget(choice)
                    for name,path in rows:choice.addItem(name,str(path))
                    details=QLabel();details.setWordWrap(True);layout.addWidget(details)
                    coords=QPlainTextEdit(dialog);coords.setReadOnly(True);layout.addWidget(coords)
                    legend=QLabel(CORNER_LEGEND);legend.setWordWrap(True);layout.addWidget(legend)
                    copy=QPushButton('4点の座標を一括コピー',dialog);layout.addWidget(copy)
                    def refresh(*_):
                        path=pathlib.Path(choice.currentData())
                        try:
                            report=path.with_suffix('.txt').read_text(encoding='utf-8')
                            summary=report.split('座標系 / CRS:',1)[1].split('CAD配置用・画像外縁4隅',1)[0]
                            details.setText('座標系 / CRS:'+summary.strip())
                            coords.setPlainText(cad_text_path(path).read_text(encoding='utf-8').rstrip('\n'));copy.setEnabled(True)
                        except (OSError,IndexError) as err:
                            details.setText(str(err));coords.clear();copy.setEnabled(False)
                    def copy_coords():
                        QgsApplication.clipboard().setText(coords.toPlainText())
                    choice.currentIndexChanged.connect(refresh);copy.clicked.connect(copy_coords);refresh()
                    enum=getattr(QDialogButtonBox,'StandardButton',QDialogButtonBox)
                    buttons=QDialogButtonBox(enum.Close,dialog);buttons.rejected.connect(dialog.reject);layout.addWidget(buttons)
                    (getattr(dialog,'exec',None) or dialog.exec_)()

            self.fixed_task=QgsTask.fromFunction('オルソ固定取得',download,on_finished=finish);QgsApplication.taskManager().addTask(self.fixed_task)
        self.fixed_task=QgsTask.fromFunction('オルソ区画確認',work,on_finished=done);QgsApplication.taskManager().addTask(self.fixed_task)
    def export_ortho(self):
        if self.fixed_task is not None:
            self.message('固定取得処理中です。');return
        dialog=QDialog(self.p.iface.mainWindow());dialog.setWindowTitle('オルソ画像・ワールドファイル保存')
        layout=QVBoxLayout(dialog);layout.addWidget(QLabel('保存形式を選択してください（TIFF・TFW・PRJ・出典TXT）'))
        choice=QComboBox(dialog);choice.addItems(['区画別保存（個別TIFF＋TFW）','結合保存（1枚のTIFF＋TFW）','区画別・結合の両方を保存']);layout.addWidget(choice)
        note=QLabel('結合できない場合は取得済みの区画別画像を残します。');note.setWordWrap(True);layout.addWidget(note)
        layers=QCheckBox('QGISにもレイヤーを追加する',dialog);layout.addWidget(layers)
        enum=getattr(QDialogButtonBox,'StandardButton',QDialogButtonBox)
        buttons=QDialogButtonBox(enum.Ok|enum.Cancel,dialog);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);layout.addWidget(buttons)
        run=getattr(dialog,'exec',None) or dialog.exec_
        if run()!=getattr(getattr(QDialog,'DialogCode',QDialog),'Accepted'):return
        self.fixed(export=True,mode=choice.currentIndex(),add_layers=layers.isChecked())
    def add(self,name,path,ids,fixed):
        p=QgsProject.instance();raster_layer=QgsRasterLayer(path,('固定' if fixed else '自動')+' VIRTUAL SHIZUOKA '+name)
        if not raster_layer.isValid():return
        m=raster_layer.metadata();m.setAbstract('静岡県 VIRTUAL SHIZUOKA（CC BY 4.0）／参考表示');raster_layer.setMetadata(m);p.addMapLayer(raster_layer,False);p.layerTreeRoot().addLayer(raster_layer);ids.append(raster_layer.id())
