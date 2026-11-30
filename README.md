# Shima Survey Tools（しま測量座標）

![Shima Survey Tools](shima_survey/icon.png)

**QGIS plugin for Japanese surveying and cadastral workflows.**

日本の土地家屋調査士・測量技術者の実務を支援する無料のQGISプラグインです。

土地家屋調査士が実務経験をもとに企画・開発しています。

## 主な機能 / Main Features

### 1. 日本の測量座標系 / Japanese Survey Coordinates

- X：北方向（Northing）
- Y：東方向（Easting）
- H：標高（Height）
- 日本の平面直角座標系に対応
- 座標による地図移動
- 測量点の作成
- 地図上からの座標取得

Supports Japanese plane rectangular coordinate conventions, coordinate navigation, point creation and coordinate acquisition from the map canvas.

### 2. CSV入出力 / CSV Import and Export

用途に応じて3種類の読み込み方式を選択できます。

| 読み込み方式 | 特徴 |
|---|---|
| CSV直接参照 | QGIS標準方式で元のCSVを参照 |
| 一時レイヤ | 編集可能な一時データとして読み込み |
| GeoPackage | 元ファイルから独立した永続データとして保存 |

Three CSV import modes are available: direct CSV reference, editable temporary layers and persistent GeoPackage layers.

### 3. SIMA入出力 / SIMA Import and Export

- SIMA測点の読み込み・出力
- SIMA画地の読み込み・出力
- 測点名・座標・標高の取り扱い
- 一時レイヤまたはGeoPackageへの読み込み

Supports SIMA point and parcel data exchange, subject to supported file and geometry structures.

### 4. 法務局地図XML / MOJ Map XML

法務局地図XMLの読み込みに対応しています（試験機能）。

Experimental import of Japanese Ministry of Justice cadastral map XML data.

This feature requires the defusedxml package in the QGIS Python environment.

### 5. 測量計算 / Survey Calculations

- 距離（Distance）
- 面積（Area）
- 方向角（Direction angle）

### 6. 背景地図 / Background Maps

日本国内の測量・地図調査に便利な背景地図の利用を支援します。

- 国土地理院地図
- 空中写真
- OpenStreetMap
- ハザードマップ

Background map connections for surveying and geographic information workflows in Japan.

### 7. 関連Webアプリ / Related Web Applications

日本の測量・土地調査に役立つ無料Webアプリも公開しています。

- [しま公図 / Shima Kouzu](https://masahiro-shizuoka.jp/tools/shima-kouzu/)
- [しまマップ / Shima Map](https://masahiro-shizuoka.jp/tools/chizu/chizu.html)
- [測量Webアプリ一覧 / Survey Web Tools](https://masahiro-shizuoka.jp/survey-tools/)

## インストール / Installation

### QGIS公式プラグインリポジトリ

[Shima Survey Tools – QGIS Plugins](https://plugins.qgis.org/plugins/shima_survey/)

公式リポジトリでの承認・公開後は、QGISのプラグイン管理画面から「Shima Survey Tools」を検索してインストールできます。

Once approved and published, the plugin can be installed through the QGIS Plugin Manager.

### ZIPファイルからのインストール

1. QGISを起動します。
2. 「プラグインの管理とインストール」を開きます。
3. 「ZIPからインストール」を選択します。
4. プラグインのZIPファイルを指定します。
5. インストール後、しまちゃんのアイコンをクリックします。

## 動作環境 / Requirements

- QGIS 3.28以降（設定上の最低バージョン）
- QGIS 4系への互換性対応
- 日本語ユーザーインターフェース
- 法務局地図XML読み込みにはdefusedxmlが必要

Compatibility across all QGIS versions and operating systems has not been fully verified.

## 使用上の注意 / Important Notes

- 本プラグインは現在、試験版として開発しています。
- 測量成果として使用する場合は、必ず座標系・精度・計算結果をご確認ください。
- 標高成果の換算は行いません。
- CSV直接参照の場合、元のCSVファイルを移動・削除しないでください。
- 一時レイヤはQGIS終了前に必要に応じて保存してください。
- GeoPackageを利用する場合は、GeoPackageファイルとQGISプロジェクトを保持してください。
- 法務局地図XMLは登記所が発行する証明書ではありません。
- 背景地図等の利用については、各データ提供元の利用条件に従ってください。

This plugin is experimental. Verify coordinate reference systems, accuracy and calculation results before professional use. Height datum conversion is not performed. External map data remains subject to its providers' terms of use.

## 開発方針 / Development Policy

日本の測量実務に必要な機能を、できるだけシンプルな操作で利用できることを目指しています。

QGISの標準機能を活用しながら、日本固有の測量座標やSIMAデータの取り扱いを支援します。

The project aims to make QGIS more accessible to Japanese surveying professionals by complementing its native functionality with practical surveying tools.

## 開発者 / Developer

**Masahiro Uchino（内野 成広）**

土地家屋調査士 内野成広事務所

Shizuoka, Japan

- Website: https://masahiro-shizuoka.jp/
- Email: masahiro14k@gmail.com
- Bug reports: [GitHub Issues](https://github.com/masahiro14k/shima-survey/issues)

## ライセンス / License

Copyright (C) 2026 Masahiro Uchino.

GNU General Public License v2.0 or later (GPL-2.0-or-later).

See [LICENSE](shima_survey/LICENSE) for details.

External web services and map data are not covered by this license.
