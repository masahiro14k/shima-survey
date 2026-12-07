from . import shima_sima as core
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Masahiro Uchino
import csv, math
from pathlib import Path
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import (QDockWidget,QWidget,QVBoxLayout,QLabel,QLineEdit,QPushButton,QFileDialog,QMessageBox,QComboBox,QScrollArea)
from qgis.PyQt.QtCore import Qt, QSettings, QMetaType, QUrl, QUrlQuery
try:
    from qgis.PyQt.QtGui import QAction
except ImportError:
    from qgis.PyQt.QtWidgets import QAction
from qgis.core import (Qgis,QgsSettings,QgsProject,QgsPoint,QgsPointXY,QgsCoordinateTransform,QgsCoordinateReferenceSystem,QgsVectorLayer,QgsFeature,QgsGeometry,QgsField,QgsWkbTypes,QgsVectorFileWriter)
from qgis.gui import QgsMapToolEmitPoint

# Qt5 uses QVariant field types; Qt6 uses QMetaType.Type.
from qgis.PyQt.QtCore import QT_VERSION_STR
if int(QT_VERSION_STR.split('.')[0]) >= 6:
    FIELD_STRING = QMetaType.Type.QString
    FIELD_DOUBLE = QMetaType.Type.Double
else:
    from qgis.PyQt.QtCore import QVariant
    FIELD_STRING = QVariant.String
    FIELD_DOUBLE = QVariant.Double

from .extra import Extra
from .online import Online

class Plugin(Extra):
    def __init__(self, iface): self.iface=iface; self.canvas=iface.mapCanvas(); self.tool=None
    def initGui(self):
        self.action=QAction(QIcon(str(Path(__file__).with_name('icon.png'))),'しま測量座標',self.iface.mainWindow()); self.action.triggered.connect(self.show); self.iface.addPluginToMenu('しま測量座標',self.action)
        self.iface.addToolBarIcon(self.action)
        self.dock=QDockWidget('しま測量座標',self.iface.mainWindow()); self.dock.setObjectName('ShimaSurveyDock'); w=QWidget(); layout=QVBoxLayout(w); scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setWidget(w); self.dock.setWidget(scroll)
        self.crs=QComboBox(); layout.addWidget(QLabel('測量座標系（入力・出力）')); layout.addWidget(self.crs)
        for datum,base in [('JGD2011',6668),('JGD2000',2442),('旧日本測地系',30160)]:
            for zone in range(1,20): self.crs.addItem(f'{datum} 第{zone}系 (EPSG:{base+zone})',base+zone)
        idx=self.crs.findData(int(QSettings().value('shima_survey/epsg',6676))); self.crs.setCurrentIndex(max(0,idx))
        self.crs.currentIndexChanged.connect(lambda _:QSettings().setValue('shima_survey/epsg',self.crs.currentData()))
        self.online=Online(self)
        for label,fn in [('プロジェクト座標系にも適用',self.apply_crs),('背景地図を一括登録',self.register_maps),('背景地図を直接表示',self.add_background),('バーチャル静岡　OFF',lambda:self.online.toggle('ortho')),('現在の表示範囲を固定取得',lambda:self.online.fixed()),('オルソ画像・ワールドファイル保存',self.online.export_ortho),('バーチャル静岡 オルソ画像（ファイル）',self.virtual_ortho),('バーチャル静岡 データ取得先',lambda:self.website('https://virtualshizuokaproject.my.canva.site/'))]:
            b=QPushButton(label); b.clicked.connect(lambda checked=False,f=fn:self.guard(f)); layout.addWidget(b)
            if label=="バーチャル静岡　OFF":
                self.ortho_button=b; b.setCheckable(True); self.online.sync_button()
        self.pos=QLabel('X（北） / Y（東）'); layout.addWidget(self.pos)
        self.x=QLineEdit(); self.y=QLineEdit(); self.name=QLineEdit('P1'); self.h=QLineEdit(); self.height_datum=QComboBox(); self.height_datum.addItems(['不明','標高成果2011','標高成果2024']); layout.addWidget(QLabel('標高成果（入力時の指定・換算なし）')); layout.addWidget(self.height_datum)
        for label,field in [('測量 X（北）',self.x),('測量 Y（東）',self.y),('標高 H（m・省略可）',self.h),('点名',self.name)]: layout.addWidget(QLabel(label)); layout.addWidget(field)
        self.import_storage=QComboBox(); self.import_storage.addItems(['GeoPackage（永続保存）','一時レイヤ（保存なし）','CSV直接参照（QGIS標準方式）']); layout.addWidget(QLabel('CSV・SIMA読み込み方式')); layout.addWidget(self.import_storage)
        self.import_storage.setCurrentIndex(max(0,min(2,int(QSettings().value('shima_survey/import_storage',0)))))
        self.storage_note=QLabel(); self.storage_note.setWordWrap(True); layout.addWidget(self.storage_note)
        self.sima_import_buttons=[]
        for label,fn in [('座標へ移動',self.move),('点を作成',self.create),('地図から座標取得',self.pick),('CSV読み込み',lambda:self.load(False)),('選択点レイヤーをCSV出力',lambda:self.save(False))]:
            b=QPushButton(label); b.clicked.connect(lambda checked=False,f=fn:self.guard(f)); layout.addWidget(b)
            if label in ('SIMA読み込み','SIMA画地読み込み'): self.sima_import_buttons.append(b)
        for label,fn in [("SIMA読み込み",self.sima_parcels),("SIMA保存",self.export_sima),("距離・面積・方向角",self.measure_survey),("全国都市計画情報（国土数値情報）",lambda:self.website("https://nlftp.mlit.go.jp/ksj/")),("しま公図",lambda:self.website("https://masahiro-shizuoka.jp/tools/shima-kouzu/")),("しまマップ",lambda:self.website("https://masahiro-shizuoka.jp/tools/chizu/chizu.html"))]:
            b=QPushButton(label); b.clicked.connect(lambda checked=False,f=fn:self.guard(f)); layout.addWidget(b)
            if label in ('SIMA読み込み','SIMA画地読み込み'): self.sima_import_buttons.append(b)
        self.import_storage.currentIndexChanged.connect(self.update_import_storage)
        self.update_import_storage(self.import_storage.currentIndex())
        layout.addStretch(); self.iface.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,self.dock); self.canvas.xyCoordinates.connect(self.cursor); self.dock.hide()
        self.iface.projectRead.connect(self.apply_coordinate_order)
        self.iface.newProjectCreated.connect(self.apply_coordinate_order)
        self.apply_coordinate_order()
        self.guard(self.register_maps)
    def update_import_storage(self,index):
        QSettings().setValue('shima_survey/import_storage',index)
        for button in self.sima_import_buttons: button.setEnabled(index!=2)
        self.storage_note.setText(['元ファイルから独立したGeoPackageを保存します。','一時レイヤです。終了前に保存してください。','元のCSVを直接参照します。移動・削除しないでください。標高成果の換算は行いません。'][index])
    def load_csv_reference(self,path,data,encoding):
        records=[r for r in csv.reader(data.splitlines()) if r and any(v.strip() for v in r)]
        if not records: raise ValueError('CSVにデータがありません')
        first=records[0]
        header=first[0].strip().lower() in ('name','点名','測点名')
        fields=first if header else ['field_'+str(i+1) for i in range(len(first))]
        if len(fields)<3: raise ValueError('点名、X（北）、Y（東）の3列が必要です')
        if header:
            normalized=[v.strip().lower() for v in fields]
            def column(names):
                return next((i for i,v in enumerate(normalized) if v in names),None)
            xi=column(('x','survey_x','x（北）','x(北)')); yi=column(('y','survey_y','y（東）','y(東)')); hi=column(('h','標高','z'))
            if xi is None or yi is None: raise ValueError('CSVヘッダーにX・Y列が必要です')
        else: xi,yi,hi=1,2,3 if len(fields)>3 else None
        rows=records[1:] if header else records
        if not rows: raise ValueError('点データがありません')
        for row in rows:
            if len(row)<=max(xi,yi) or not all(math.isfinite(float(row[i])) for i in (xi,yi)): raise ValueError('不正な座標値')
            if hi is not None: self.parse_h(row[hi] if len(row)>hi else None)
        uri=QUrl.fromLocalFile(str(Path(path).resolve())); query=QUrlQuery()
        params={'type':'csv','delimiter':',','encoding':encoding,'useHeader':'yes' if header else 'no','xField':fields[yi],'yField':fields[xi],'crs':self.survey().authid(),'detectTypes':'yes','watchFile':'yes','geomType':'point'}
        if hi is not None: params['zField']=fields[hi]
        for key,value in params.items(): query.addQueryItem(key,value)
        uri.setQuery(query)
        layer=QgsVectorLayer(bytes(uri.toEncoded()).decode('ascii'),Path(path).stem,'delimitedtext')
        if not layer.isValid() or layer.featureCount()!=len(rows): raise ValueError('CSV直接参照レイヤの読み込み・件数確認に失敗しました。')
        layer.setCustomProperty('shima_survey/name_field',fields[0])
        layer.setCustomProperty('shima_survey/height_datum',self.height_datum.currentText())
        QgsProject.instance().addMapLayer(layer)
        self.iface.messageBar().pushInfo('しま測量座標','CSV直接参照: 元ファイルを保持し、プロジェクトを保存してください。')
    def apply_coordinate_order(self):
        try:
            project=QgsProject.instance()
            settings=project.displaySettings()
            order=Qgis.CoordinateOrder.YX
            if settings.coordinateAxisOrder()!=order:
                settings.setCoordinateAxisOrder(order)
                project.setDirty(True)
        except Exception as e:
            self.iface.messageBar().pushWarning('しま測量座標','座標順の自動設定に失敗: '+str(e))
    def show(self):
        self.apply_coordinate_order(); self.dock.show(); self.dock.raise_()
    def unload(self):
        self.online.close()
        self.iface.projectRead.disconnect(self.apply_coordinate_order)
        self.iface.newProjectCreated.disconnect(self.apply_coordinate_order)
        self.canvas.xyCoordinates.disconnect(self.cursor)
        if self.tool and self.canvas.mapTool()==self.tool: self.canvas.unsetMapTool(self.tool)
        self.iface.removeDockWidget(self.dock); self.dock.deleteLater(); self.iface.removePluginMenu('しま測量座標',self.action)
        self.iface.removeToolBarIcon(self.action)
    def guard(self,f):
        try: f()
        except Exception as e: QMessageBox.warning(self.dock,'しま測量座標',str(e))
    def survey(self):
        n=int(self.crs.currentData()); allowed=set(range(2443,2462))|set(range(6669,6688))|set(range(30161,30180))
        if n not in allowed: raise ValueError('日本の平面直角座標系のEPSGを指定してください。')
        c=QgsCoordinateReferenceSystem('EPSG:'+str(n))
        if not c.isValid(): raise ValueError('無効な座標系')
        return c
    def apply_crs(self):
        QgsProject.instance().setCrs(self.survey()); self.apply_coordinate_order(); self.canvas.refresh()
    def map_catalog(self):
        maps=[('地理院 標準地図','https://cyberjapandata.gsi.go.jp/xyz/std/{z}/{x}/{y}.png',18),('地理院 淡色地図','https://cyberjapandata.gsi.go.jp/xyz/pale/{z}/{x}/{y}.png',18),('地理院 白地図','https://cyberjapandata.gsi.go.jp/xyz/blank/{z}/{x}/{y}.png',14),('地理院 航空写真','https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z}/{x}/{y}.jpg',18),('地理院 色別標高図','https://cyberjapandata.gsi.go.jp/xyz/relief/{z}/{x}/{y}.png',15),('地理院 陰影起伏図','https://cyberjapandata.gsi.go.jp/xyz/hillshademap/{z}/{x}/{y}.png',16),('地理院 土地条件図','https://cyberjapandata.gsi.go.jp/xyz/lcm25k_2012/{z}/{x}/{y}.png',16),('OpenStreetMap','https://tile.openstreetmap.org/{z}/{x}/{y}.png',19)]
        maps.extend(self.extra_maps())
        return maps
    def register_maps(self):
        settings=QgsSettings(); added=0; existing=0; errors=[]
        for name,url,zmax in self.map_catalog():
            try:
                key=f'/connections/xyz/items/{name}/'
                if settings.contains(key+'url'):
                    existing+=1; continue
                settings.setValue(key+'url',url)
                settings.setValue(key+'zmin',0)
                settings.setValue(key+'zmax',zmax)
                if settings.value(key+'url')!=url: raise RuntimeError('設定の保存に失敗')
                added+=1
            except Exception as e: errors.append(name+': '+str(e))
        settings.sync()
        try: self.iface.browserModel().refresh()
        except Exception as exc:
            from qgis.core import QgsMessageLog
            QgsMessageLog.logMessage('背景地図ブラウザーの更新に失敗: '+str(exc), 'Shima Survey Tools', Qgis.MessageLevel.Warning)
        msg=f'背景地図設定: 新規 {added} 件 / 既存 {existing} 件。XYZ Tilesを更新してください。'
        if errors: self.iface.messageBar().pushWarning('しま測量座標',msg+' / '+ '; '.join(errors))
        else: self.iface.messageBar().pushInfo('しま測量座標',msg)
    def add_background(self):
        from qgis.core import QgsRasterLayer, QgsDataSourceUri
        from qgis.PyQt.QtWidgets import QInputDialog
        maps=self.map_catalog()
        name,ok=QInputDialog.getItem(self.dock,'背景地図','表示する地図',[n for n,_,_ in maps],0,False)
        if not ok: return
        _,url,zmax=next(m for m in maps if m[0]==name)
        uri=QgsDataSourceUri(); uri.setParam('type','xyz'); uri.setParam('url',url); uri.setParam('zmin','0'); uri.setParam('zmax',str(zmax))
        layer=QgsRasterLayer(bytes(uri.encodedUri()).decode('utf-8'),name,'wms')
        if not layer.isValid(): raise RuntimeError('背景地図レイヤーを作成できません')
        project=QgsProject.instance(); project.addMapLayer(layer,False)
        root=project.layerTreeRoot(); root.addLayer(layer)
    def virtual_ortho(self):
        from qgis.core import QgsRasterLayer
        paths,_=QFileDialog.getOpenFileNames(self.dock,'静岡県 VIRTUAL SHIZUOKA オルソ画像','','GeoTIFF (*.tif *.tiff);;画像 (*.jpg *.jpeg *.png)')
        for path in paths:
            layer=QgsRasterLayer(path,'VIRTUAL SHIZUOKA オルソ '+Path(path).stem)
            if not layer.isValid() or not layer.crs().isValid(): raise ValueError('画像または座標系が不正です: '+path)
            self.virtual_credit(layer)
            project=QgsProject.instance(); project.addMapLayer(layer,False); project.layerTreeRoot().addLayer(layer)
    def virtual_credit(self,layer):
        meta=layer.metadata(); meta.setAbstract('出典：静岡県 VIRTUAL SHIZUOKA（CC BY 4.0 / ODbL。元データの利用条件を確認）'); layer.setMetadata(meta)
    def transform(self,p,a,b): return QgsCoordinateTransform(a,b,QgsProject.instance()).transform(p)
    def mapcrs(self): return self.canvas.mapSettings().destinationCrs()
    def cursor(self,p):
        if not self.dock.isVisible(): return
        try:
            q=self.transform(p,self.mapcrs(),self.survey()); self.pos.setText(f'X（北） {q.y():.3f}\nY（東） {q.x():.3f}')
        except Exception: self.pos.setText('座標変換不可')
    def coords(self):
        x,y=float(self.x.text()),float(self.y.text())
        if not all(map(math.isfinite,(x,y))): raise ValueError('有限の座標値を入力してください')
        return x,y
    def move(self):
        x,y=self.coords(); self.canvas.setCenter(self.transform(QgsPointXY(y,x),self.survey(),self.mapcrs())); self.canvas.refresh()
    def pick(self):
        self.previous=self.canvas.mapTool(); self.tool=QgsMapToolEmitPoint(self.canvas); self.tool.canvasClicked.connect(self.picked); self.canvas.setMapTool(self.tool)
    def picked(self,p,button):
        def run():
            q=self.transform(p,self.mapcrs(),self.survey()); self.x.setText(f'{q.y():.3f}'); self.y.setText(f'{q.x():.3f}'); self.h.clear()
        self.guard(run)
        if self.previous and self.previous!=self.tool: self.canvas.setMapTool(self.previous)
        else: self.canvas.unsetMapTool(self.tool)
    @staticmethod
    def parse_h(value):
        if value is None or not str(value).strip(): return None
        h=float(value)
        if not math.isfinite(h): raise ValueError('不正な標高')
        return h
    def layer(self,rows,title,imported=False,prepare=False):
        c=self.survey(); v=QgsVectorLayer('PointZ?crs='+c.authid(),title,'memory'); pr=v.dataProvider(); pr.addAttributes([QgsField('name',FIELD_STRING),QgsField('survey_X',FIELD_DOUBLE),QgsField('survey_Y',FIELD_DOUBLE),QgsField('H',FIELD_DOUBLE),QgsField('height_datum',FIELD_STRING)]); v.updateFields(); fs=[]
        for name,x,y,h in rows:
            if not all(map(math.isfinite,(x,y))): raise ValueError('不正な座標値')
            f=QgsFeature(v.fields()); f.setGeometry(QgsGeometry(QgsPoint(y,x,h if h is not None else float('nan')))); f.setAttributes([name,x,y,h,self.height_datum.currentText()]); fs.append(f)
        if not fs: raise ValueError('点データがありません')
        if not pr.addFeatures(fs)[0]: raise ValueError('点作成失敗')
        v.updateExtents()
        if prepare:return v
        self.add_import_layer(v) if imported else QgsProject.instance().addMapLayer(v)
    def create(self): self.layer([(self.name.text(),*self.coords(),self.parse_h(self.h.text()))],'測量点')
    def load(self,sima):
        path,_=QFileDialog.getOpenFileName(self.dock,'読み込み','','SIMA (*.sim *.sima);;CSV (*.csv);;All (*)')
        if not path:return
        raw=open(path,'rb').read()
        try: data=raw.decode('utf-8-sig'); encoding='UTF-8'
        except UnicodeDecodeError: data=raw.decode('cp932'); encoding='CP932'
        if self.import_storage.currentIndex()==2:
            if sima: raise ValueError('SIMAは一時レイヤまたはGeoPackageを選択してください。')
            return self.load_csv_reference(path,data,encoding)
        rows=[]
        if sima:
            rows=[(a[2],*core.xyz(a)) for a in core.points(core.records(core.decode(raw))).values()]
        else:
            for r in csv.reader(data.splitlines()):
                if r and r[0].strip().lower() not in ('name','点名'): rows.append((r[0],float(r[1]),float(r[2]),self.parse_h(r[3] if len(r)>3 else None)))
        self.layer(rows,'SIMA測点' if sima else 'CSV測点',True)
    def add_import_layer(self, layer):
        project=QgsProject.instance()
        if self.import_storage.currentIndex()==2: raise ValueError('一時レイヤまたはGeoPackageを選択してください。')
        if self.import_storage.currentIndex()==1:
            project.addMapLayer(layer)
            return
        path,_=QFileDialog.getSaveFileName(self.dock,'GeoPackage保存',layer.name()+'.gpkg','GeoPackage (*.gpkg)')
        if not path:
            return
        if not path.lower().endswith('.gpkg'):
            path += '.gpkg'
        # Never overwrite an existing package or its layers.
        if Path(path).exists():
            raise ValueError('既存のGeoPackageは上書きしません。別のファイル名を指定してください。')
        options=QgsVectorFileWriter.SaveVectorOptions()
        options.driverName='GPKG'
        options.layerName={Qgis.GeometryType.Polygon:'survey_parcels',Qgis.GeometryType.Line:'survey_lines'}.get(layer.geometryType(),'survey_points')
        options.fileEncoding='UTF-8'
        result=QgsVectorFileWriter.writeAsVectorFormatV3(layer,path,project.transformContext(),options)
        if result[0]!=QgsVectorFileWriter.WriterError.NoError:
            raise RuntimeError('GeoPackage保存失敗: '+str(result[1]))
        saved=QgsVectorLayer(path+'|layername='+options.layerName,layer.name(),'ogr')
        if not saved.isValid() or saved.featureCount()!=layer.featureCount():
            raise RuntimeError('保存したGeoPackageの読み込み・件数確認に失敗しました。')
        if layer.labelsEnabled():
            saved.setLabeling(layer.labeling().clone()); saved.setLabelsEnabled(True)
        project.addMapLayer(saved)
        self.iface.messageBar().pushInfo('しま測量座標','GeoPackage保存完了。プロジェクトも保存してください。')
    def save(self,sima):
        v=self.iface.activeLayer()
        if not isinstance(v,QgsVectorLayer) or QgsWkbTypes.flatType(v.wkbType())!=getattr(Qgis, "WkbType", QgsWkbTypes).Point: raise ValueError('単一点レイヤーを選択してください')
        rows=[]
        for f in v.getFeatures():
            if f.geometry().isEmpty():continue
            q=self.transform(QgsPointXY(f.geometry().asPoint()),v.crs(),self.survey()); name_field=v.customProperty('shima_survey/name_field','name'); name=str(f[name_field]) if name_field in v.fields().names() else str(f.id()); 
            pt=f.geometry().constGet(); h=pt.z() if QgsWkbTypes.hasZ(v.wkbType()) else float('nan')
            rows.append((name,q.y(),q.x(),h if math.isfinite(h) else None))
        path,_=QFileDialog.getSaveFileName(self.dock,'出力','','SIMA (*.sim)' if sima else 'CSV (*.csv)')
        if not path:return
        ext='.sim' if sima else '.csv'
        if not path.lower().endswith(ext):path+=ext
        if sima and any(any(c in n for c in ',\r\n') for n,_,_,_ in rows):raise ValueError('SIMA点名にカンマ・改行は使用できません')
        import io
        buf=io.StringIO(newline=''); writer=csv.writer(buf,lineterminator='\r\n')
        if sima:
            writer.writerow(['G00','01','']); writer.writerow(['A00',''])
            for i,(n,x,y,h) in enumerate(rows,1):writer.writerow(['A01',i,n,f'{x:.3f}',f'{y:.3f}',f'{h:.3f}' if h is not None else '',''])
            writer.writerow(['A99',''])
        else:
            writer.writerow(['name','X','Y','H']); writer.writerows((n,f'{x:.3f}',f'{y:.3f}',f'{h:.3f}' if h is not None else '') for n,x,y,h in rows)
        data=buf.getvalue().encode('cp932' if sima else 'utf-8-sig'); open(path,'wb').write(data)
