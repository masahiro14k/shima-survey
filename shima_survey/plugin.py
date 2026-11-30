# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Masahiro Uchino
import csv, math
from qgis.PyQt.QtWidgets import (QDockWidget,QWidget,QVBoxLayout,QLabel,QLineEdit,QPushButton,QFileDialog,QMessageBox,QComboBox,QScrollArea)
from qgis.PyQt.QtCore import Qt, QSettings, QMetaType
try:
    from qgis.PyQt.QtGui import QAction
except ImportError:
    from qgis.PyQt.QtWidgets import QAction
from qgis.core import (Qgis,QgsSettings,QgsProject,QgsPoint,QgsPointXY,QgsCoordinateTransform,QgsCoordinateReferenceSystem,QgsVectorLayer,QgsFeature,QgsGeometry,QgsField,QgsWkbTypes)
from qgis.gui import QgsMapToolEmitPoint

from .extra import Extra

class Plugin(Extra):
    def __init__(self, iface): self.iface=iface; self.canvas=iface.mapCanvas(); self.tool=None
    def initGui(self):
        self.action=QAction('しま測量座標',self.iface.mainWindow()); self.action.triggered.connect(self.show); self.iface.addPluginToMenu('しま測量座標',self.action)
        self.dock=QDockWidget('しま測量座標',self.iface.mainWindow()); self.dock.setObjectName('ShimaSurveyDock'); w=QWidget(); l=QVBoxLayout(w); scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setWidget(w); self.dock.setWidget(scroll)
        self.crs=QComboBox(); l.addWidget(QLabel('測量座標系（入力・出力）')); l.addWidget(self.crs)
        for datum,base in [('JGD2011',6668),('JGD2000',2442),('旧日本測地系',30160)]:
            for zone in range(1,20): self.crs.addItem(f'{datum} 第{zone}系 (EPSG:{base+zone})',base+zone)
        idx=self.crs.findData(int(QSettings().value('shima_survey/epsg',6676))); self.crs.setCurrentIndex(max(0,idx))
        self.crs.currentIndexChanged.connect(lambda _:QSettings().setValue('shima_survey/epsg',self.crs.currentData()))
        for label,fn in [('プロジェクト座標系にも適用',self.apply_crs),('背景地図を一括登録',self.register_maps),('背景地図を直接表示',self.add_background)]:
            b=QPushButton(label); b.clicked.connect(lambda checked=False,f=fn:self.guard(f)); l.addWidget(b)
        self.pos=QLabel('X（北） / Y（東）'); l.addWidget(self.pos)
        self.x=QLineEdit(); self.y=QLineEdit(); self.name=QLineEdit('P1'); self.h=QLineEdit(); self.height_datum=QComboBox(); self.height_datum.addItems(['不明','標高成果2011','標高成果2024']); l.addWidget(QLabel('標高成果（入力時の指定・換算なし）')); l.addWidget(self.height_datum)
        for label,field in [('測量 X（北）',self.x),('測量 Y（東）',self.y),('標高 H（m・省略可）',self.h),('点名',self.name)]: l.addWidget(QLabel(label)); l.addWidget(field)
        for label,fn in [('座標へ移動',self.move),('点を作成',self.create),('地図から座標取得',self.pick),('CSV読み込み',lambda:self.load(False)),('SIMA読み込み',lambda:self.load(True)),('選択点レイヤーをCSV出力',lambda:self.save(False)),('選択点レイヤーをSIMA出力',lambda:self.save(True))]:
            b=QPushButton(label); b.clicked.connect(lambda checked=False,f=fn:self.guard(f)); l.addWidget(b)
        for label,fn in [("SIMA画地読み込み",self.sima_parcels),("SIMA画地出力",self.export_parcels),("法務局XML（試験）",self.xml_load),("距離・面積・方向角",self.measure_survey),("全国都市計画情報（国土数値情報）",lambda:self.website("https://nlftp.mlit.go.jp/ksj/")),("しま公図",lambda:self.website("https://masahiro-shizuoka.jp/tools/shima-kouzu/")),("しまマップ",lambda:self.website("https://masahiro-shizuoka.jp/tools/chizu/chizu.html"))]:
            b=QPushButton(label); b.clicked.connect(lambda checked=False,f=fn:self.guard(f)); l.addWidget(b)
        l.addStretch(); self.iface.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,self.dock); self.canvas.xyCoordinates.connect(self.cursor); self.dock.hide()
        self.iface.projectRead.connect(self.apply_coordinate_order)
        self.iface.newProjectCreated.connect(self.apply_coordinate_order)
        self.apply_coordinate_order()
        self.guard(self.register_maps)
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
        self.iface.projectRead.disconnect(self.apply_coordinate_order)
        self.iface.newProjectCreated.disconnect(self.apply_coordinate_order)
        self.canvas.xyCoordinates.disconnect(self.cursor)
        if self.tool and self.canvas.mapTool()==self.tool: self.canvas.unsetMapTool(self.tool)
        self.iface.removeDockWidget(self.dock); self.dock.deleteLater(); self.iface.removePluginMenu('しま測量座標',self.action)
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
        from qgis.core import QgsSettings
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
    def layer(self,rows,title):
        c=self.survey(); v=QgsVectorLayer('PointZ?crs='+c.authid(),title,'memory'); pr=v.dataProvider(); pr.addAttributes([QgsField('name',QMetaType.Type.QString),QgsField('survey_X',QMetaType.Type.Double),QgsField('survey_Y',QMetaType.Type.Double),QgsField('H',QMetaType.Type.Double),QgsField('height_datum',QMetaType.Type.QString)]); v.updateFields(); fs=[]
        for name,x,y,h in rows:
            if not all(map(math.isfinite,(x,y))): raise ValueError('不正な座標値')
            f=QgsFeature(v.fields()); f.setGeometry(QgsGeometry(QgsPoint(y,x,h if h is not None else float('nan')))); f.setAttributes([name,x,y,h,self.height_datum.currentText()]); fs.append(f)
        if not fs: raise ValueError('点データがありません')
        if not pr.addFeatures(fs)[0]: raise ValueError('点作成失敗')
        v.updateExtents(); QgsProject.instance().addMapLayer(v)
    def create(self): self.layer([(self.name.text(),*self.coords(),self.parse_h(self.h.text()))],'測量点')
    def load(self,sima):
        path,_=QFileDialog.getOpenFileName(self.dock,'読み込み','','SIMA (*.sim *.sima);;CSV (*.csv);;All (*)')
        if not path:return
        raw=open(path,'rb').read()
        try: data=raw.decode('utf-8-sig')
        except UnicodeDecodeError: data=raw.decode('cp932')
        rows=[]
        for r in csv.reader(data.splitlines()):
            if not r:continue
            if sima:
                if r[0].strip()=='A01': rows.append((r[2],float(r[3]),float(r[4]),self.parse_h(r[5] if len(r)>5 else None)))
            elif r[0].strip().lower() not in ('name','点名'): rows.append((r[0],float(r[1]),float(r[2]),self.parse_h(r[3] if len(r)>3 else None)))
        self.layer(rows,'SIMA測点' if sima else 'CSV測点')
    def save(self,sima):
        v=self.iface.activeLayer()
        if not isinstance(v,QgsVectorLayer) or QgsWkbTypes.flatType(v.wkbType())!=getattr(Qgis, "WkbType", QgsWkbTypes).Point: raise ValueError('単一点レイヤーを選択してください')
        rows=[]
        for f in v.getFeatures():
            if f.geometry().isEmpty():continue
            q=self.transform(QgsPointXY(f.geometry().asPoint()),v.crs(),self.survey()); name=str(f['name']) if 'name' in v.fields().names() else str(f.id()); 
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
