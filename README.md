# Shima Survey Tools（しま測量座標）

**日本の測量実務に対応した無料のQGISプラグイン**

Version 0.4.14

## 概要

「しま測量座標」は、土地家屋調査士、測量技術者、行政機関、不動産関係者などのGIS活用を支援するために開発したQGISプラグインです。

日本の測量で使用される座標の表記順に対応し、SIMA・CSVデータの入出力、画地の表示、測量計算、背景地図の利用などを、QGIS上で手軽に行うことができます。

土地家屋調査士が実際の測量業務で使用することを想定して開発しています。

## 主な機能

### 1. 日本の測量座標への対応

- 日本の測量座標表記（X：北方向、Y：東方向）に対応
- 平面直角座標系第1系～第19系への対応
- 座標表示順の自動設定
- 指定座標への地図移動
- 座標入力による測点作成
- 地図上の指定位置から座標取得

### 2. SIMAファイルの読み込み・保存

測量CADなどで使用されるSIMA形式に対応しています。

- 測点データの読み込み
- 画地データの読み込み
- 開放結線データの読み込み
- データ内容に応じた自動レイヤー作成
- 点名・画地名の自動ラベル表示
- 画地面積の属性情報への追加
- 測点・画地・結線のSIMA出力
- CP932・UTF-8への対応
- C03レコードを含むSIMAファイルの形状読み込み

測点・画地・結線を個別に読み込む必要はありません。統合されたSIMA読み込み機能で、ファイルの内容に応じたレイヤーを作成します。

なお、C03の線属性は再出力されません。曲線、穴のある画地、マルチパート形状など、一部の形式には対応していません。

### 3. CSVデータの入出力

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

### 5. 背景地図

背景地図の接続先を一括登録する機能と、選択した背景地図を直接表示する機能を備えています。

測量成果と各種背景地図を重ね合わせることで、現地状況の確認や資料作成に活用できます。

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

#### オルソ画像ファイルの読み込み

取得済みの位置情報付きオルソ画像を読み込むこともできます。

出典：静岡県 VIRTUAL SHIZUOKA（CC BY 4.0）

[バーチャル静岡プロジェクト](https://virtualshizuokaproject.my.canva.site/)

### 7. 関連Webアプリ

本プラグインは、同じ開発者が公開している以下の無料Webアプリと併せて利用できます。

**しま公図**

法務省登記所備付地図データの閲覧や、PDF・CAD・GeoJSONなどへの出力を支援するWebアプリです。

https://masahiro-shizuoka.jp/tools/shima-kouzu/

**しまマップ**

各種地図情報を利用した現地調査や地図閲覧を支援するWebアプリです。

https://masahiro-shizuoka.jp/tools/chizu/chizu.html

法務省登記所備付地図XMLについては、しま公図でGeoJSONに変換してからQGISで利用する方法を推奨します。

## インストール方法

QGISのプラグイン管理画面からインストールしてください。

ZIPファイルを利用する場合は、「ZIPからインストール」を選択してください。

- QGIS最小バージョン設定：3.28
- QGIS 4.x対応設定
- 日本語ユーザーインターフェース
- 無料・オープンソース

すべてのQGISバージョンおよび動作環境での動作を保証するものではありません。

## 操作マニュアル

日本語・英語の操作マニュアルを公開しています。

https://masahiro-shizuoka.jp/note/qgis-shima-survey/

## 利用上の注意

- 使用する測量座標系を必ず確認してください。
- 標高成果の換算は行いません。
- 本プラグインによる計算結果は、実測成果や正式な測量資料と照合してください。
- 背景地図やオルソ画像は、筆界や土地の権利関係を証明するものではありません。
- CSV直接参照では元のCSVファイルを保持してください。
- オルソ画像の自動表示は一時利用を想定しています。永続的に使用する場合は固定取得を利用してください。
- 外部地図サービスの提供状況や利用条件により、一部機能が利用できなくなる場合があります。
- 外部データの利用にあたっては、各提供元の利用条件に従ってください。

## 更新履歴

### Version 0.4.14

- バーチャル静岡オルソ画像の固定取得機能を追加
- 固定取得画像の永続保存に対応
- 自動取得の縮尺・区画数制限を強化
- 大量取得防止対策を改善

### Version 0.4.13

- バーチャル静岡のON/OFF状態を明確化
- 点群関連機能を廃止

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

# English

## Overview

Shima Survey Tools is a free and open-source QGIS plugin designed to support Japanese surveying workflows.

Developed by a Japanese land and house investigator, the plugin provides practical tools for surveying coordinates, SIMA and CSV data exchange, parcel visualization, survey calculations and background imagery.

## Key Features

### Japanese Survey Coordinates

- Japanese coordinate convention: X = northing, Y = easting.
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

### Background Maps

- Batch registration of background map connections.
- Direct display of selected background maps.

### VIRTUAL SHIZUOKA Ortho Imagery

Online ortho imagery provided by Shizuoka Prefecture is available through two acquisition modes.

**Automatic Display**

- Clear ON/OFF indicator.
- Automatic updates following map navigation.
- Available at scales of 1:2500 or closer.
- Maximum of 16 meshes.
- Caching to reduce unnecessary network requests.

**Fixed Acquisition**

- Acquisition based on the current map extent.
- Maximum of 24 meshes.
- Confirmation before downloading.
- Permanent local storage.
- Standard QGIS raster layers.
- Fixed layers remain available when automatic display is disabled.

Local georeferenced ortho imagery can also be loaded.

Attribution: Shizuoka Prefecture, VIRTUAL SHIZUOKA (CC BY 4.0).

### Related Web Applications

**Shima Kouzu**

A web application for viewing Japanese cadastral map data and exporting supported formats.

https://masahiro-shizuoka.jp/tools/shima-kouzu/

**Shima Map**

A web-based map viewer supporting field surveys and geographic information browsing.

https://masahiro-shizuoka.jp/tools/chizu/chizu.html

## Installation

Install the plugin using the QGIS Plugin Manager or the Install from ZIP option.

- Declared minimum QGIS version: 3.28.
- QGIS 4.x compatibility enabled.
- Japanese user interface.
- Free and open-source.

Compatibility with every QGIS version and operating environment is not guaranteed.

## Documentation

Japanese and English user guide:

https://masahiro-shizuoka.jp/note/qgis-shima-survey/

## Important Notes

- Always verify the selected coordinate reference system.
- Height datum conversion is not performed.
- Verify calculation results against authoritative survey data before professional use.
- Background maps and ortho imagery do not establish legal boundaries.
- Keep source CSV files when using direct reference mode.
- Use fixed acquisition for persistent ortho imagery storage.
- External map services are subject to their respective availability and terms of use.

## License

Copyright (C) 2026 Masahiro Uchino.

Licensed under the GNU General Public License, version 2 or, at your option, any later version.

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
