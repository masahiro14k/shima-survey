# Shima Survey Tools（しま測量座標）

**日本の測量実務に対応した無料・オープンソースのQGISプラグイン**

Current Version: 0.4.16

## 概要

「しま測量座標」は、土地家屋調査士、測量技術者、行政機関、不動産関係者などのGIS活用を支援するために開発したQGISプラグインです。

日本の測量座標の表記順に対応し、SIMA・CSVデータの入出力、画地の表示、測量計算、背景地図の利用などをQGIS上で手軽に行うことができます。

土地家屋調査士が実際の測量業務で使用することを想定して開発しています。

## 主な機能

### 1. 日本の測量座標への対応

- 日本の測量座標表記（X：北方向、Y：東方向、H：標高）への対応
- 平面直角座標系第1系～第19系への対応
- QGISの座標表示順の自動設定
- 指定座標への地図移動
- 座標入力による測点作成
- 地図上の指定位置から座標取得

### 2. SIMAファイルの読み込み・保存

測量CADなどで使用されるSIMA形式に対応しています。

- 測点・画地・開放結線の統合読み込み
- データ内容に応じた自動レイヤー作成
- 点名・画地名の自動ラベル表示
- 画地面積の属性情報への追加
- 測点・画地・開放結線のSIMA出力
- CP932・UTF-8への対応
- C03レコードを含むSIMAファイルの形状読み込み

SIMA読み込みでは、ファイルの内容に応じて必要なレイヤーを自動作成します。

SIMA保存では、出力対象のレイヤーを選択できます。選択したレイヤーは同一の測量座標系である必要があります。

なお、C03の線属性は再出力されません。曲線、穴のある画地、マルチパート形状など、一部の形式には対応していません。

### 3. CSVデータの入出力・管理

- 日本の測量座標順に対応したCSV読み込み
- 測点レイヤーのCSV出力
- QGIS標準方式によるCSV直接参照
- GeoPackageへの永続保存
- 一時レイヤーとしての読み込み

用途に応じて読み込み方式を選択できます。

### 4. 測量計算

- 距離計算
- 面積計算
- 方向角計算

日本の測量実務における座標や方向角の確認を支援します。

距離・面積は平面座標上の計算値です。標高補正や投影補正を加えた現地距離等ではありません。

### 5. 背景地図・地理情報

各種背景地図の接続先を一括登録する機能と、選択した背景地図を直接表示する機能を備えています。

- 地理院地図
- OpenStreetMap
- 航空写真
- 年代別の過去の航空写真
- 標高図・陰影起伏図
- 土地条件図
- 各種ハザードマップ

測量成果と背景地図を重ね合わせることで、現地状況の確認、土地調査、資料作成などに活用できます。

### 6. バーチャル静岡（VIRTUAL SHIZUOKA）

静岡県が公開するオルソ画像をQGIS上で利用できます。

#### オルソ画像の自動表示

- ON/OFF切替
- 地図の移動・拡大縮小への自動追従
- 縮尺1/2500までの表示
- 最大16区画の取得制限
- キャッシュによる通信量の抑制

広範囲の画像を不用意に取得しないよう、縮尺および取得区画数に制限を設けています。

#### オルソ画像の固定取得

- 現在の地図表示範囲を対象とした画像取得
- 最大24区画
- 取得前の区画数確認
- 指定フォルダへの画像保存
- QGISの通常のラスターレイヤーとして利用

固定取得した画像は、自動表示をOFFにしても残ります。

保存した画像ファイルとQGISプロジェクトを保持することで、次回以降の作業にも利用できます。

#### オルソ画像・ワールドファイル保存（測量CAD向け）

バーチャル静岡のオルソ画像を、QGIS以外の測量CADやGISでも利用できるように保存する機能です。

現在の地図表示範囲を対象として、最大24区画を取得できます。

保存形式：

- TIFF（.tif）：配信元のオリジナル画像
- TFW（.tfw）：画像の位置情報を記録したワールドファイル
- PRJ（.prj）：座標参照系の情報
- TXT（.txt）：出典・取得元・ライセンス情報

配信元の原画像は書き換えずに保存します。

ワールドファイルが配信データに含まれている場合は原本を保存し、含まれていない場合は画像内の位置情報から生成します。

複数区画を取得する場合は、区画別保存に加えて結合保存も選択できます。

結合保存では、座標系・画素格子・バンド構成などが一致する画像を対象とし、不要な再投影や解像度変更を行わずに結合します。

QGISへのレイヤー追加は任意です。画像ファイルの取得・保存のみを行うこともできます。

位置情報が不明または不整合な画像は除外します。

測量CADに取り込む際は、対応する画像形式、座標系、配置位置および縮尺を必ず確認してください。

#### オルソ画像ファイルの読み込み

取得済みの位置情報付きオルソ画像をQGISに読み込むこともできます。

出典：静岡県 VIRTUAL SHIZUOKA（CC BY 4.0）

[バーチャル静岡プロジェクト](https://virtualshizuokaproject.my.canva.site/)

データの利用にあたっては、配信元の利用条件をご確認ください。

### 7. 関連Webアプリ

本プラグインは、同じ開発者が公開している無料Webアプリと併せて利用できます。

#### しま公図

法務省登記所備付地図データの検索・閲覧・図面作成を支援するWebアプリです。

公共座標系の対応データをGeoJSONとして出力し、QGISで利用できます。

https://masahiro-shizuoka.jp/tools/shima-kouzu/index.html

#### しまマップ

地図・航空写真などを利用した土地調査や位置図作成を支援するWebアプリです。

https://masahiro-shizuoka.jp/tools/chizu/chizu.html

#### 測量アプリ一覧

https://masahiro-shizuoka.jp/survey-tools/

## インストール方法

QGISのプラグイン管理画面から「Shima Survey Tools」を検索してインストールしてください。

ZIPファイルを利用する場合は、「ZIPからインストール」を選択してください。

- QGIS最小バージョン設定：3.28
- QGIS 4.x対応設定
- 日本語ユーザーインターフェース
- 無料・オープンソース

すべてのQGISバージョンおよび動作環境での動作を保証するものではありません。

[QGIS公式プラグインページ](https://plugins.qgis.org/plugins/shima_survey/)

## 操作マニュアル

日本語・英語の操作マニュアルを公開しています。

https://masahiro-shizuoka.jp/note/qgis-shima-survey/

## 測量CADとQGISの使い分け

本プラグインは、専用の測量CADを置き換えることを目的としたものではありません。

測量CADによる精密な測量計算・登記図面作成と、QGISによる測量成果の蓄積・地理情報の管理・分析を組み合わせた活用を想定しています。

また、バーチャル静岡のオルソ画像保存機能により、QGISで取得した画像を他の測量CAD等で活用することもできます。

## 利用上の注意

- 使用する測量座標系を必ず確認してください。
- 標高成果2011・2024の自動換算は行いません。
- 計算結果は実測成果や正式な測量資料と照合してください。
- 背景地図やオルソ画像は、筆界や土地の権利関係を証明するものではありません。
- CSV直接参照では元のCSVファイルを保持してください。
- オルソ画像の自動表示は一時利用を想定しています。
- 永続的に利用する場合は固定取得または画像保存を利用してください。
- 測量CADへの画像取り込み時は、座標系と配置位置を確認してください。
- 外部地図サービスの提供状況により、一部機能が利用できなくなる場合があります。
- 外部データの利用にあたっては、各提供元の利用条件に従ってください。

## 更新履歴

### Version 0.4.16

- バーチャル静岡オルソ画像の測量CAD向け保存機能を追加
- TIFF・TFW・PRJ・出典情報の保存に対応
- 条件が一致する複数画像の結合保存に対応
- QGISへのレイヤー追加を任意選択可能に変更
- 日英併記のメタデータ・ドキュメントを更新

### Version 0.4.15

- オルソ画像取得時のタスク管理を改善
- 終了済みタスクのキャンセルエラーを修正
- 自動表示OFF時の待機タイマーを停止
- メタデータを日英併記に更新

### Version 0.4.14

- バーチャル静岡オルソ画像の固定取得機能を追加
- 固定取得画像の永続保存に対応
- 自動取得の縮尺・区画数制限を強化

### Version 0.4.13

- バーチャル静岡のON/OFF状態を明確化
- 点群関連機能を廃止

### Version 0.4.12

- バーチャル静岡オルソ画像のオンライン自動表示機能を追加

### Version 0.4.11

- SIMA読み込み・保存機能を統合
- 法務省XML直接読み込み機能を廃止

### Version 0.4.10

- 測点・画地・開放結線の一括読み込み
- 点名・画地名の自動ラベル表示
- 画地面積属性の追加

### Version 0.4.9

- C03レコードを含むSIMAへの対応を改善

---

# English Documentation

## Overview

Shima Survey Tools is a free and open-source QGIS plugin designed to support Japanese surveying workflows.

Developed by a Japanese land and house investigator, the plugin provides practical tools for surveying coordinates, SIMA and CSV data exchange, parcel visualization, survey calculations, background maps and ortho imagery.

## Key Features

### Japanese Survey Coordinates

- Japanese coordinate convention: X = northing, Y = easting, H = height.
- Japanese Plane Rectangular Coordinate Systems, Zones I–XIX.
- Automatic coordinate display order configuration.
- Map navigation using specified coordinates.
- Survey point creation and coordinate extraction.

### SIMA Import and Export

- Unified SIMA import and export.
- Automatic detection of survey points, parcels and open connections.
- Automatic point and parcel labeling.
- Parcel area attributes in square metres.
- CP932 and UTF-8 support.
- Improved geometry import for SIMA files containing C03 records.

Selected export layers must use the same survey CRS.

C03 line attributes are not exported. Curves, polygons with holes and multipart geometries are not supported.

### CSV Data Exchange

- CSV point import and export.
- Direct CSV reference using the native QGIS provider.
- Persistent GeoPackage storage.
- Temporary layer creation.

### Survey Calculations

- Distance calculation.
- Area calculation.
- Survey direction angle calculation.

Calculations are based on projected plane coordinates.

### Background Maps

- Batch registration of background map connections.
- Direct display of selected background maps.
- GSI maps, OpenStreetMap, aerial imagery, historical imagery, elevation maps and hazard maps.

### VIRTUAL SHIZUOKA Ortho Imagery

Online ortho imagery provided by Shizuoka Prefecture is available through the following functions.

#### Automatic Display

- Clear ON/OFF indicator.
- Automatic updates following map navigation.
- Available at scales of 1:2500 or closer.
- Maximum of 16 meshes.
- Caching to reduce unnecessary network requests.

#### Fixed Acquisition

- Acquisition based on the current map extent.
- Maximum of 24 meshes.
- Confirmation before downloading.
- Permanent local storage.
- Standard QGIS raster layers.
- Fixed layers remain available when automatic display is disabled.

#### Ortho Imagery Export for Surveying CAD

Original VIRTUAL SHIZUOKA ortho imagery can be saved for use in external surveying CAD and GIS applications.

Up to 24 meshes can be acquired from the current map extent.

Supported output files:

- TIFF (.tif): original ortho imagery.
- TFW (.tfw): world file containing image positioning information.
- PRJ (.prj): coordinate reference system information.
- TXT (.txt): source, attribution and licensing information.

Original TIFF bytes are preserved.

Original world files are retained when available. Otherwise, world files are generated from embedded georeferencing information.

Individual mesh export and optional mosaic export are supported.

Mosaic export requires compatible coordinate reference systems, pixel grids and band configurations. Compatible images are merged without unnecessary reprojection or resizing.

Adding the exported imagery to QGIS is optional.

Images with missing or inconsistent georeferencing are rejected.

Always verify coordinate systems, image positioning and format compatibility before using exported imagery in surveying CAD applications.

#### Local Ortho Imagery

Previously acquired georeferenced ortho imagery can also be loaded into QGIS.

Attribution: Shizuoka Prefecture, VIRTUAL SHIZUOKA (CC BY 4.0).

[VIRTUAL SHIZUOKA Project](https://virtualshizuokaproject.my.canva.site/)

Please comply with the applicable data provider's terms of use.

## Related Web Applications

### Shima Kouzu

A free web application for searching, viewing and exporting Japanese cadastral map data.

Supported georeferenced cadastral data can be exported as GeoJSON for use in QGIS.

https://masahiro-shizuoka.jp/tools/shima-kouzu/index.html

### Shima Map

A web-based map viewer supporting land investigation, aerial imagery and location map creation.

https://masahiro-shizuoka.jp/tools/chizu/chizu.html

### Surveying Applications

https://masahiro-shizuoka.jp/survey-tools/

## Installation

Install the plugin using the QGIS Plugin Manager or the Install from ZIP option.

- Declared minimum QGIS version: 3.28.
- QGIS 4.x compatibility enabled.
- Japanese user interface.
- Free and open-source.

Compatibility with every QGIS version and operating environment is not guaranteed.

[Official QGIS Plugin Repository](https://plugins.qgis.org/plugins/shima_survey/)

## Documentation

Japanese and English user guide:

https://masahiro-shizuoka.jp/note/qgis-shima-survey/

## Recommended Workflow

Shima Survey Tools is not intended to replace dedicated surveying CAD software.

It is designed to complement existing surveying workflows through geographic data management, survey result visualization, background imagery and long-term spatial data storage.

Exported VIRTUAL SHIZUOKA imagery can also be used in compatible external surveying CAD and GIS applications.

## Important Notes

- Always verify the selected coordinate reference system.
- Height datum conversion is not performed.
- Verify calculation results against authoritative survey data before professional use.
- Background maps and ortho imagery do not establish legal boundaries.
- Keep source CSV files when using direct reference mode.
- Use fixed acquisition or imagery export for persistent storage.
- Verify image positioning and coordinate systems when importing imagery into external CAD applications.
- External map services are subject to their respective availability and terms of use.

## Changelog

### Version 0.4.16

- Added original VIRTUAL SHIZUOKA ortho imagery export for surveying CAD.
- Added TIFF, TFW, PRJ and attribution file storage.
- Added optional mosaic export for compatible imagery.
- Added optional QGIS layer loading.
- Updated bilingual metadata and documentation.

### Version 0.4.15

- Improved automatic ortho acquisition task lifecycle management.
- Fixed cancellation of completed tasks.
- Stopped pending acquisition timers when automatic display is disabled.
- Updated bilingual plugin metadata.

### Version 0.4.14

- Added fixed acquisition and permanent storage of ortho imagery.
- Improved acquisition limits and network request management.

### Version 0.4.13

- Added a clear ON/OFF indicator for ortho imagery.
- Removed point cloud features.

### Version 0.4.12

- Added automatic online display of VIRTUAL SHIZUOKA ortho imagery.

### Version 0.4.11

- Unified SIMA import and export.
- Removed direct MOJ cadastral map XML import.

### Version 0.4.10

- Added combined point, parcel and open line import.
- Added automatic labeling and parcel area attributes.

### Version 0.4.9

- Improved compatibility with SIMA files containing C03 records.

## License / ライセンス

Copyright (C) 2026 Masahiro Uchino.

Licensed under the GNU General Public License, version 2 or, at your option, any later version.

See the LICENSE file for details.

External map services and geographic datasets are subject to their respective licenses and terms of use.

## Developer / 開発者

**土地家屋調査士・行政書士 内野成広**

Masahiro Uchino  
Land and House Investigator / Administrative Scrivener  
Shizuoka, Japan

Website: https://masahiro-shizuoka.jp/

GitHub: https://github.com/masahiro14k/shima-survey

Issues: https://github.com/masahiro14k/shima-survey/issues

---

静岡市から全国へ。

Supporting Japanese surveying workflows with QGIS and open geographic data.
