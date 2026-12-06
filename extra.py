# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Masahiro Uchino
import csv, math, io
from . import shima_sima as core
from qgis.PyQt.QtWidgets import QFileDialog, QMessageBox, QInputDialog
from qgis.PyQt.QtCore import QMetaType, QUrl
from qgis.PyQt.QtGui import QDesktopServices
from qgis.core import Qgis,QgsProject,QgsVectorLayer,QgsFeature,QgsField,QgsGeometry,QgsPoint,QgsLineString,QgsPolygon,QgsPointXY,QgsWkbTypes,QgsSettings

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
    def polygons(self, parcels, title, heights=False, imported=False):
        v=QgsVectorLayer(('PolygonZ?crs=' if heights else 'Polygon?crs=')+self.survey().authid(),title,'memory'); p=v.dataProvider(); p.addAttributes([QgsField('name',FIELD_STRING)]); v.updateFields(); fs=[]
        for name,rings in parcels:
            if heights:
                poly=QgsPolygon(); poly.setExteriorRing(QgsLineString([QgsPoint(y,x,h if h is not None else float('nan')) for x,y,h in rings[0]])); g=QgsGeometry(poly)
            else: g=QgsGeometry.fromPolygonXY([[QgsPointXY(y,x) for x,y in ring] for ring in rings])
            if g.isEmpty() or not g.isGeosValid(): raise ValueError('不正な画地: '+name)
            f=QgsFeature(v.fields()); f.setGeometry(g); f.setAttributes([name]); fs.append(f)
        if not fs: raise ValueError('画地なし')
        if not p.addFeatures(fs)[0]: raise ValueError('画地作成失敗')
        v.updateExtents(); self.add_import_layer(v) if imported else QgsProject.instance().addMapLayer(v)
    def sima_parcels(self):
        path,_=QFileDialog.getOpenFileName(self.dock,'SIMA画地','','SIMA (*.sim *.sima);;All (*)')
        if not path:return
        rs=core.records(core.decode(open(path,'rb').read()))
        parcels=[]; lines=[]
        for g in core.geometry(rs,core.points(rs)):
            ring=[core.xyz(a) for a in g['points']]
            if g['open']: lines.append((g['name'],ring))
            else:
                if ring[0]!=ring[-1]: ring.append(ring[0])
                parcels.append((g['name'],[ring]))
        if not parcels and not lines:raise ValueError('画地・結線なし')
        if parcels:self.polygons(parcels,'SIMA画地',True,True)
        if lines:
            v=QgsVectorLayer('LineStringZ?crs='+self.survey().authid(),'SIMA開放結線','memory'); p=v.dataProvider(); p.addAttributes([QgsField('name',FIELD_STRING)]); v.updateFields(); fs=[]
            for name,ring in lines:
                g=QgsGeometry(QgsLineString([QgsPoint(y,x,h if h is not None else float('nan')) for x,y,h in ring]))
                if g.isEmpty():raise ValueError('不正な結線: '+name)
                f=QgsFeature(v.fields()); f.setGeometry(g); f.setAttributes([name]); fs.append(f)
            if not p.addFeatures(fs)[0]:raise ValueError('結線作成失敗')
            v.updateExtents(); self.add_import_layer(v)
    def export_parcels(self):
        v=self.iface.activeLayer()
        if not isinstance(v,QgsVectorLayer) or v.geometryType()!=Qgis.GeometryType.Polygon:raise ValueError('ポリゴンレイヤーを選択')
        pts={}; parcels=[]
        for f in v.getFeatures():
            g=f.geometry()
            if g.isMultipart() or g.isEmpty() or not g.isGeosValid():raise ValueError('単一の正常な画地のみ対応')
            rings=g.asPolygon()
            if len(rings)!=1:raise ValueError('穴のある画地は未対応')
            ids=[]
            for pt in list(g.vertices())[:-1]:
                q=self.transform(QgsPointXY(pt),v.crs(),self.survey()); h=pt.z() if QgsWkbTypes.hasZ(v.wkbType()) else float('nan'); key=(round(q.y(),3),round(q.x(),3),round(h,3) if math.isfinite(h) else None); ids.append(pts.setdefault(key,len(pts)+1))
            if len(set(ids))!=len(ids):raise ValueError('丸めによる点重複')
            name=str(f['name']) if 'name' in v.fields().names() else str(f.id()); parcels.append((name,ids))
        b=io.StringIO(); w=csv.writer(b,lineterminator='\r\n');w.writerow(['G00','01','']);w.writerow(['A00',''])
        for (x,y,h),i in pts.items():w.writerow(['A01',i,'P'+str(i),f'{x:.3f}',f'{y:.3f}',f'{h:.3f}' if h is not None else '',''])
        w.writerow(['A99',''])
        for i,(name,ids) in enumerate(parcels,1):
            w.writerow(['D00',i,name,'1',''])
            for j in ids:w.writerow(['B01',j,'P'+str(j),''])
            w.writerow(['D99',''])
        data=b.getvalue().encode('cp932'); path,_=QFileDialog.getSaveFileName(self.dock,'画地出力','','SIMA (*.sim)')
        if path:open(path if path.lower().endswith('.sim') else path+'.sim','wb').write(data)
    def xml_load(self):
        path,_=QFileDialog.getOpenFileName(self.dock,'法務局XML','','XML (*.xml)')
        if not path:return
        try:
            from defusedxml import ElementTree as ET
        except ImportError as exc:
            raise RuntimeError('法務局XMLの読み込みには defusedxml が必要です。QGISのPython環境にインストールしてください。') from exc
        root=ET.parse(path, forbid_dtd=True, forbid_entities=True, forbid_external=True).getroot()
        for e in root.iter():e.tag=e.tag.split('}')[-1]
        systems={e.text.strip() for e in root.iter('座標系') if e.text}
        import re
        expected=int(self.crs.currentData())-6668
        if not 1<=expected<=19:raise ValueError('XML取込はJGD2011のみ対応')
        if len(systems)!=1:raise ValueError('座標系を一意に判定できません')
        s=next(iter(systems)); m=re.fullmatch(r'公共座標(\d+)系',s.translate(str.maketrans('０１２３４５６７８９','0123456789')))
        if not m or int(m.group(1))!=expected:raise ValueError('任意座標または選択系と不一致: '+s)
        if QMessageBox.question(self.dock,'測地系確認','XMLの測地系がJGD2011であることを確認しましたか？')!=QMessageBox.StandardButton.Yes:return
        # Resolve explicit point references and direct polygon rings only; unsupported structures fail closed.
        byid={e.get('id'):e for e in root.iter() if e.get('id')}; parcels=[]
        for h in root.iter('筆'):
            ref=h.find('形状'); target=byid.get(ref.get('idref')) if ref is not None else None
            if target is None:raise ValueError('未対応の筆形状参照')
            rings=[]
            for ring in target.iter('GM_Ring'):
                coords=[]
                for p in ring.iter('GM_PointRef'):
                    node=byid.get(p.get('idref')); 
                    if node is None:raise ValueError('点参照不明')
                    x=node.find('.//X'); y=node.find('.//Y')
                    if x is None or y is None:raise ValueError('未対応の点座標構造')
                    coords.append((float(x.text),float(y.text)))
                if len(coords)<3:raise ValueError('未対応のリング構造')
                if coords[0]!=coords[-1]:coords.append(coords[0])
                rings.append(coords)
            if len(rings)!=1:raise ValueError('単一リング以外は未対応')
            parcels.append((h.findtext('地番','不明'),rings))
        self.polygons(parcels,'法務局地図XML（参考）')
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
