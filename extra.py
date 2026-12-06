# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Masahiro Uchino
import csv, math, io
from . import shima_sima as core
from qgis.PyQt.QtWidgets import QFileDialog, QMessageBox, QInputDialog, QDialog, QVBoxLayout, QCheckBox, QComboBox, QLabel, QDialogButtonBox
from qgis.PyQt.QtCore import QMetaType, QUrl
from qgis.PyQt.QtGui import QDesktopServices
from qgis.core import Qgis,QgsProject,QgsVectorLayer,QgsFeature,QgsField,QgsGeometry,QgsPoint,QgsLineString,QgsPolygon,QgsPointXY,QgsWkbTypes,QgsSettings,QgsPalLayerSettings,QgsVectorLayerSimpleLabeling

# Qt5 uses QVariant field types; Qt6 uses QMetaType.Type.
from qgis.PyQt.QtCore import QT_VERSION_STR
if int(QT_VERSION_STR.split('.')[0]) >= 6:
    FIELD_STRING = QMetaType.Type.QString
    FIELD_DOUBLE = QMetaType.Type.Double
else:
    from qgis.PyQt.QtCore import QVariant
    FIELD_STRING = QVariant.String
    FIELD_DOUBLE = QVariant.Double

class Extra:
    def label_sima(self, layer):
        settings=QgsPalLayerSettings(); settings.fieldName="name"
        layer.setLabeling(QgsVectorLayerSimpleLabeling(settings)); layer.setLabelsEnabled(True)
    def polygons(self, parcels, title, heights=False, imported=False, prepare=False):
        v=QgsVectorLayer(('PolygonZ?crs=' if heights else 'Polygon?crs=')+self.survey().authid(),title,'memory'); p=v.dataProvider(); p.addAttributes([QgsField('name',FIELD_STRING),QgsField('area_m2',FIELD_DOUBLE)]); v.updateFields(); fs=[]
        for name,rings in parcels:
            if heights:
                poly=QgsPolygon(); poly.setExteriorRing(QgsLineString([QgsPoint(y,x,h if h is not None else float('nan')) for x,y,h in rings[0]])); g=QgsGeometry(poly)
            else: g=QgsGeometry.fromPolygonXY([[QgsPointXY(y,x) for x,y in ring] for ring in rings])
            if g.isEmpty() or not g.isGeosValid(): raise ValueError('不正な画地: '+name)
            f=QgsFeature(v.fields()); f.setGeometry(g); f.setAttributes([name,g.area()]); fs.append(f)
        if not fs: raise ValueError('画地なし')
        if not p.addFeatures(fs)[0]: raise ValueError('画地作成失敗')
        v.updateExtents()
        if prepare:return v
        self.add_import_layer(v) if imported else QgsProject.instance().addMapLayer(v)
    def sima_parcels(self):
        path,_=QFileDialog.getOpenFileName(self.dock,'SIMA読み込み','','SIMA (*.sim *.sima);;All (*)')
        if not path:return
        rs=core.records(core.decode(open(path,'rb').read()))
        points=core.points(rs); parcels=[]; lines=[]
        for g in core.geometry(rs,points):
            ring=[core.xyz(a) for a in g['points']]
            if g['open']: lines.append((g['name'],ring))
            else:
                if ring[0]!=ring[-1]: ring.append(ring[0])
                parcels.append((g['name'],[ring]))
        if self.import_storage.currentIndex()==2:raise ValueError('一時レイヤまたはGeoPackageを選択してください。')
        layers=[]
        if parcels:layers.append(self.polygons(parcels,'SIMA画地',True,True,prepare=True))
        if lines:
            v=QgsVectorLayer('LineStringZ?crs='+self.survey().authid(),'SIMA開放結線','memory'); p=v.dataProvider(); p.addAttributes([QgsField('name',FIELD_STRING)]); v.updateFields(); fs=[]
            for name,ring in lines:
                g=QgsGeometry(QgsLineString([QgsPoint(y,x,h if h is not None else float('nan')) for x,y,h in ring]))
                if g.isEmpty():raise ValueError('不正な結線: '+name)
                f=QgsFeature(v.fields()); f.setGeometry(g); f.setAttributes([name]); fs.append(f)
            if not p.addFeatures(fs)[0]:raise ValueError('結線作成失敗')
            v.updateExtents(); layers.append(v)
        layers.append(self.layer([(a[2],*core.xyz(a)) for a in points.values()],'SIMA測点',prepare=True))
        for v in layers:
            self.label_sima(v)
            self.add_import_layer(v)
    def export_sima(self):
        project=QgsProject.instance()
        candidates=[v for v in project.mapLayers().values() if isinstance(v,QgsVectorLayer) and v.isValid() and v.geometryType() in (Qgis.GeometryType.Point,Qgis.GeometryType.Line,Qgis.GeometryType.Polygon)]
        if not candidates: raise ValueError('保存可能なベクターレイヤーがありません')
        dlg=QDialog(self.dock); dlg.setWindowTitle('SIMA保存'); layout=QVBoxLayout(dlg)
        layout.addWidget(QLabel('保存対象を選択（全地物・同一測量座標系）'))
        checks=[]
        for v in candidates:
            c=QCheckBox(v.name()+' / '+v.crs().authid()); c.setChecked(v==self.iface.activeLayer()); layout.addWidget(c); checks.append((c,v))
        encoding=QComboBox(); encoding.addItems(['CP932 (Shift-JIS)','UTF-8']); layout.addWidget(encoding)
        layout.addWidget(QLabel('C03等の元属性は再出力されません。曲線・穴・マルチ形状は対象外です。'))
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel); buttons.accepted.connect(dlg.accept); buttons.rejected.connect(dlg.reject); layout.addWidget(buttons)
        if not dlg.exec(): return
        layers=[v for c,v in checks if c.isChecked()]
        if not layers: raise ValueError('レイヤーを選択してください')
        if any(v.crs()!=self.survey() for v in layers): raise ValueError('選択した測量座標系と異なるレイヤーがあります。座標系を確認してください。')
        pts=[]; shapes=[]
        def coord(pt):
            h=pt.z(); return (pt.y(),pt.x(),h if math.isfinite(h) else None)
        for v in layers:
            for f in v.getFeatures():
                g=f.geometry()
                if g.isEmpty() or g.isMultipart() or QgsWkbTypes.isCurvedType(g.wkbType()) or not g.isGeosValid(): raise ValueError('空・マルチ・曲線・不正な図形は保存できません: '+v.name())
                field=v.customProperty('shima_survey/name_field','name'); name=str(f[field]) if field in v.fields().names() else str(f.id())
                vertices=[coord(pt) for pt in g.vertices()]
                if v.geometryType()==Qgis.GeometryType.Point: pts.append((name,vertices[0]))
                else:
                    closed=v.geometryType()==Qgis.GeometryType.Polygon
                    if closed:
                        if len(g.asPolygon())!=1: raise ValueError('穴のある画地は未対応')
                        vertices=vertices[:-1]
                    shapes.append((name,not closed,vertices))
        data=core.export_data(pts,shapes).encode('cp932' if encoding.currentIndex()==0 else 'utf-8')
        path,_=QFileDialog.getSaveFileName(self.dock,'SIMA保存','','SIMA (*.sim)')
        if path:
            with open(path if path.lower().endswith('.sim') else path+'.sim','wb') as f: f.write(data)
    def measure_survey(self):
        s,ok=QInputDialog.getMultiLineText(self.dock,'測量計算','X,Y を1行に1点（2点以上）','')
        if not ok:return
        pts=[tuple(map(float,r.split(','))) for r in s.splitlines() if r.strip()]
        if len(pts)<2 or any(len(p)!=2 or not all(map(math.isfinite,p)) for p in pts):raise ValueError('座標入力不正')
        out=[]
        for a,b in zip(pts,pts[1:]):
            dx=b[0]-a[0];dy=b[1]-a[1];d=math.hypot(dx,dy);out.append(f'距離 {d:.3f} m / 方向角 '+(f'{math.degrees(math.atan2(dy,dx))%360:.6f}°' if d else '未定義'))
        if len(pts)>=3:
            g=QgsGeometry.fromPolygonXY([[QgsPointXY(y,x) for x,y in pts+[pts[0]]]])
            out.append(f'面積 {g.area():.3f} m²' if g.isGeosValid() else '面積: 不正な多角形')
        QMessageBox.information(self.dock,'平面座標上の計算（補正なし）','\n'.join(out))
    def website(self,url):QDesktopServices.openUrl(QUrl(url))
    def extra_maps(self):
        base='https://cyberjapandata.gsi.go.jp/xyz/'
        maps=[('地理院 1945～1950年','gazo1', 'jpg',17),('地理院 1961～1969年','gazo2','jpg',17),('地理院 1974～1978年','gazo3','jpg',17),('地理院 1979～1983年','gazo4','jpg',17),('地理院 1984～1986年','gazo5','jpg',17),('地理院 1987～1990年','gazo6','jpg',17)]
        urls=[(n,base+t+'/{z}/{x}/{y}.'+ext,z) for n,t,ext,z in maps]
        for n,t in [('洪水浸水想定 最大規模','01_flood_l2_shinsuishin'),('津波浸水想定','04_tsunami_newlegend_data'),('土砂災害警戒区域 土石流','05_dosekiryukeikaikuiki'),('土砂災害警戒区域 急傾斜','05_kyukeisyachikeikaikuiki'),('土砂災害警戒区域 地すべり','05_jisuberikeikaikuiki')]:urls.append((n,'https://disaportaldata.gsi.go.jp/raster/'+t+'/{z}/{x}/{y}.png',17))
        return urls
