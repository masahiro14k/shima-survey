# Shima Survey Tools（しま測量座標）

**日本の測量実務に対応した無料・オープンソースのQGISプラグイン**  
A free, open-source QGIS plugin for Japanese surveying workflows.

**Version 0.4.25 — Non-experimental release**

## 概要 / Overview

土地家屋調査士・測量技術者・自治体職員などのGIS活用を支援します。日本の測量座標、測量成果の管理、背景地図、バーチャル静岡のオルソ画像を活用できます。

Designed to support Japanese land surveyors, cadastral professionals and local government staff with survey data management and geographic information.

## 主な機能 / Features

### 測量座標・計算 / Coordinates and calculations
- 日本の測量座標（X＝北、Y＝東、H＝標高）・平面直角座標系 / Japanese plane rectangular coordinates (X north, Y east, optional height).
- 距離・面積・方向角の計算 / Distance, area and survey direction angle calculations.
- 背景地図の登録 / Background map connections.

### SIMA・CSV / Survey data exchange
- SIMA測点・画地・開放結線の統合入出力 / Unified SIMA point, parcel and open line import/export.
- 点名・画地名の自動ラベル、平面面積属性（㎡） / Automatic labels and planar parcel area attributes.
- CSV入出力・直接参照、一時レイヤー・GeoPackage / CSV exchange, direct referencing, temporary layers and GeoPackage storage.
- UTF-8・CP932対応 / UTF-8 and CP932 support (CSV provider compatibility requires testing).

GeoPackageは新規ファイルに保存し、既存ファイルは上書きしません。レイヤーごとに保存先を指定します。CSV直接参照では元CSVを保持してください。このモードではSIMA読み込みは無効です。

GeoPackage output uses new files without overwriting existing files; destinations are selected per layer. Keep source CSV files in direct reference mode, in which SIMA import is disabled.

SIMA保存は同一測量座標系のレイヤーを対象とします。C03線属性は再出力されず、C01/C02、曲線、穴のある画地、マルチパート形状には対応しません。

SIMA export requires a common survey CRS. C03 attributes are not re-exported; C01/C02, curves, holes and multipart geometries are unsupported.

## バーチャル静岡 / VIRTUAL SHIZUOKA

### 自動表示・固定取得 / Automatic preview and fixed acquisition
- 自動表示：ON/OFF、縮尺1/2500またはそれより大きな縮尺、最大16区画。
- 固定取得：現在の表示範囲から最大24区画を確認後に保存。自動表示OFFでも固定レイヤーは残ります。
- 自動表示は一時キャッシュを参照するため、プロジェクト保存前にOFFにしてください。

Automatic preview follows map navigation at 1:2500 or closer, up to 16 meshes. Fixed acquisition saves up to 24 meshes to a permanent folder after confirmation. Fixed layers remain after disabling preview. Disable automatic preview before saving the project.

### 測量CAD向け画像保存 / CAD imagery export

「オルソ画像・ワールドファイル保存」から、現在の表示範囲の最大24区画を取得できます。区画別・結合のみ・両方を選択でき、QGISへの追加は任意（初期OFF）です。

The CAD export button supports up to 24 meshes from the current extent. Select individual meshes, mosaic only, or both. QGIS layer loading is optional and off by default.

| File | 内容 / Description |
|---|---|
| .tif | オルソ画像 / Ortho imagery |
| .tfw | ワールドファイル / World file |
| .prj | 座標系情報 / CRS information |
| .txt | 寸法・座標・出典 / Dimensions, coordinates and attribution |
| _CAD座標.txt | CAD貼り付け専用座標 / CAD coordinate-only text |

原画像TIFFを保持し、TFWは原本があれば保存、なければ画像内の位置情報から生成します。結合は画素格子・座標系・バンド等が適合する画像に限り、再投影や解像度変更を行いません。位置情報が不明・不整合な画像は除外し、結合失敗時には取得済み区画別画像を保持します。

Original TIFF bytes and available original TFW files are preserved for individual exports. Missing world files are generated from embedded georeferencing. Mosaic export requires compatible pixel grids, CRS and bands, without reprojection or resizing. Missing or inconsistent georeferencing is rejected; acquired individual images are retained if mosaic creation fails.

### CAD配置用寸法・座標 / CAD placement information

区画別・結合画像とも、横幅・縦幅（m）、画素寸法・画素数、TFW左上画素中心、画像外縁4隅の測量座標を詳細TXTと完了画面で確認できます。TFWの基準は左上画素中心なので、外縁配置には半画素補正を考慮した座標を使用します。

Both individual and mosaic images provide full width and height, pixel size/count, upper-left pixel centre and four outer corners in the detailed report and completion dialog. Outer corners account for the half-pixel offset for edge-based CAD placement.

### CAD座標専用TXT・一括コピー / Coordinate TXT and clipboard copy

画像ごとにUTF-8の `_CAD座標.txt` を保存します。点名・X（北）・Y（東）のタブ区切り、小数点以下9桁で、見出し・凡例・単位は含みません。完了画面で画像を選択し、4点を一括コピーできます。

Each image has a headerless UTF-8 coordinate TXT containing point name, northing X and easting Y in metres, separated by tabs, with nine decimal places. Select an image in the completion dialog to copy its four rows.

出力例 / Example:

```text
UL	-117600.000000000	-9600.000000000
UR	-117600.000000000	-8400.000000000
LL	-118500.000000000	-9600.000000000
LR	-118500.000000000	-8400.000000000
```

凡例 / Legend: UL＝左上 / upper left; UR＝右上 / upper right; LL＝左下 / lower left; LR＝右下 / lower right.

寸法は平面座標上の値です。表示桁数は位置精度を保証しません。CADでの座標系・配置基準・縮尺・位置を確認してください。

Dimensions are projected grid distances. Decimal precision does not guarantee positional accuracy. Verify CRS, placement convention, scale and position in CAD.

出典 / Attribution: 静岡県 / Shizuoka Prefecture VIRTUAL SHIZUOKA. Requests go directly to Shizuoka S3. 対象データの利用条件をご確認ください / Check applicable dataset licenses and terms.

[データ取得先 / Data source](https://virtualshizuokaproject.my.canva.site/)

## 関連Webアプリ / Related applications
- [しま公図 / Shima Kouzu](https://masahiro-shizuoka.jp/tools/shima-kouzu/index.html)：公図閲覧・図面作成、対応する公共座標系データのGeoJSON活用 / Cadastral maps and supported georeferenced GeoJSON.
- [しまマップ / Shima Map](https://masahiro-shizuoka.jp/tools/chizu/chizu.html)：土地調査・位置図作成 / Land investigation and location maps.
- [測量アプリ一覧 / Surveying applications](https://masahiro-shizuoka.jp/survey-tools/)

## Documentation / 使用方法
[Japanese and English user guide / 日本語・英語の操作マニュアル](https://masahiro-shizuoka.jp/note/qgis-shima-survey/)

## Installation / インストール
[QGIS公式プラグインページ / Official repository](https://plugins.qgis.org/plugins/shima_survey/)

Install the plugin ZIP using QGIS Plugin Manager (Install from ZIP). QGIS 3.28 is the declared minimum inherited from the original package; compatibility has not been independently verified. QGIS 4.x installation is enabled; Qt5/Qt6 field type compatibility is included. Actual operation on QGIS 3.x and 4.x has not been independently verified.

The plugin automatically changes project coordinate display order. Use 背景地図を一括登録 to register XYZ connections manually. Check project settings and coordinate systems before use. Verify all results against authoritative survey data. Map providers' attribution and usage conditions apply.

標高成果の換算は行いません。背景地図・オルソ画像は筆界を証明するものではありません。座標系・計算結果を確認し、正式な測量成果と照合してください。

Height datum conversion is not performed. Background imagery does not establish legal boundaries.

## License / ライセンス
Copyright (C) 2026 Masahiro Uchino. Licensed under GNU GPL version 2 or (at your option) any later version. See LICENSE. External web services and map data are not licensed by this notice.

## Contact
- https://masahiro-shizuoka.jp/
- https://github.com/masahiro14k/shima-survey/issues
- masahiro14k@gmail.com


## 更新履歴 / Changelog

### v0.4.22 — HTTPS security / 通信安全性

Imagery downloads use certificate-verified HTTPS to two explicitly allowed Shizuoka S3 hosts only. Redirects are rejected. No functional changes intended; live QGIS/network testing remains pending.

画像取得を証明書検証付きHTTPSと許可済みの静岡S3配信先2つに限定し、リダイレクトを拒否します。機能変更は意図していません。QGIS実機・実通信の再検証は未実施です。

## v0.4.3 — GeoPackage import
Choose persistent GeoPackage or temporary layer before importing CSV points, SIMA points or SIMA parcels. Save to a new .gpkg file; existing files are not overwritten. Save the QGIS project separately. Keep the GeoPackage file. Runtime testing is pending.

CSV・SIMA測点・SIMA画地の読み込み先を選択できます。GeoPackageは新規ファイルのみ保存可能です。元のCSV・SIMAには依存しません。QGISプロジェクトは別途保存し、GeoPackageは保持してください。座標系・標高成果は従来どおり手動指定です。

## v0.4.4 — CSV direct reference
CSV can be referenced using the native QGIS delimited text provider, or copied to a temporary layer or GeoPackage. The last import mode is remembered. SIMA import is disabled in reference mode. Keep the source CSV in place; save the project separately. UTF-8 and CP932 are supported by the import detection; provider compatibility requires runtime testing.

CSV直接参照・一時レイヤ・GeoPackageから選択できます。直接参照では元CSVを保持してください。SIMA読み込みは直接参照時に無効です。実機検証は未実施です。

## v0.4.5 — Qt6 compatibility
Use the scoped WriterError.NoError enum for GeoPackage export. Runtime testing pending.

## v0.4.6 — Non-experimental release
Plugin metadata is non-experimental.

## v0.4.7 — Documentation / 操作マニュアル
Updated the plugin homepage to the bilingual user guide. No functional changes.

## 0.4.8
Shared SIMA parser; open connections imported as lines.
SIMA解析共通化・開放結線のライン取込。

## 0.4.9
- C03 line attributes accepted for geometry import; coordinates and B01 order define geometry. C03 attributes are not exported. C01/C02 remain unsupported.
 - VIRTUAL SHIZUOKA: online ortho preview and local georeferenced imagery.
- 出典：静岡県 VIRTUAL SHIZUOKA（CC BY 4.0 / ODbL）。元データの利用条件を確認してください。
- データ取得先：https://virtualshizuokaproject.my.canva.site/

## v0.4.10
SIMA parcel import also creates the point layer and open line layer when present. Parcel area_m2 is planar area in square metres; labels use name. GeoPackage mode prompts separately for each layer.
画地読込で測点・画地・開放結線を一括作成。面積は平面座標求積。GeoPackageはレイヤごとに保存先を指定します。

## v0.4.11
Unified SIMA import and export. Select layers in the export dialog; all features in selected layers are exported. Same survey CRS required. C03 attributes are not exported; curves, holes and multipart geometries are rejected. Experimental MOJ XML import removed. Use Shima Kouzu for XML conversion.
SIMA読み込み・保存を統合。保存対象レイヤーを選択（全地物、同一測量座標系）。C03属性は再出力しません。法務局XML試験機能を廃止。

## VIRTUAL SHIZUOKA / バーチャル静岡
Automatic preview: ON/OFF, scale 1:2500 or closer, maximum 16 meshes. Fixed acquisition: confirm up to 24 meshes and select a permanent folder. Fixed layers remain after disabling preview. Requests go directly to Shizuoka S3. Attribution: Shizuoka Prefecture VIRTUAL SHIZUOKA (CC BY 4.0).
自動表示は1/2500まで、最大16区画。固定取得は最大24区画、確認後に指定フォルダへ保存します。固定レイヤーは自動表示OFFでも残ります。自動表示は一時キャッシュを参照するため、プロジェクト保存前にOFFにしてください。

## v0.4.15 — Task lifecycle fix / タスク管理修正
Clear canceled automatic task references before cancellation and tolerate wrappers already deleted by QGIS. Stop pending timers when disabled. Japanese and English metadata updated. QGIS runtime retest pending.
自動取得タスクの参照をキャンセル前に解除し、QGISが削除済みのタスクにも対応。OFF時の待機タイマーを停止。メタデータを日英併記に更新。実機再検証は未実施。

## v0.4.16 — CAD imagery export / CAD用画像保存
Use オルソ画像・ワールドファイル保存 to save up to 24 meshes in a new subfolder. Original TIFF bytes are preserved; original TFW is retained when available, otherwise generated from embedded georeferencing. PRJ and attribution TXT accompany each image. Optional mosaic requires matching pixel grids and band types; no reprojection or resizing. Optional QGIS layer addition. Missing or inconsistent georeferencing is rejected.

現在の表示範囲から最大24区画を取得し、新規サブフォルダへ原画像TIFF・TFW・PRJ・出典TXTを保存します。TFWがない場合は画像内の位置情報から生成します。画素格子・バンドが一致する場合のみ結合保存できます。QGISへの追加は任意です。位置情報が不明・不整合な画像は除外します。CADでの位置・座標系は必ず確認してください。

## v0.4.17 — Export mode selection / 保存形式選択

The CAD export button opens a dialog before acquisition: individual meshes, mosaic only, or both. QGIS layer addition is optional and off by default. If mosaic creation fails, successfully acquired individual files are retained.

CAD向け保存ボタンを押すと取得前に区画別・結合のみ・両方を選択できます。QGIS追加は初期OFF。結合に失敗した場合は取得済み区画別画像を残します。

## v0.4.18 — Mosaic dimensions / 結合画像の実寸
After successful mosaic export, a dialog and merged.txt report full image width and height in metres, pixel size/count, upper-left pixel centre (TFW), outer corner, and first-to-last column centre distance. Dimensions are projected grid distances.
結合保存後に横幅・縦幅（m）、画素寸法・画素数、TFW左上画素中心、画像左上外縁、左右端画素中心間距離を画面とmerged.txtに表示します。寸法は平面座標上の値です。CADの配置基準を確認してください。

## v0.4.19 — CAD placement / CAD配置座標
Each exported TIFF has a TXT report with full dimensions, TFW pixel centre and four outer corners in Japanese X north / Y east order. The completion dialog shows the report (details for multiple images). Use outer corners for edge-based manual CAD placement.
区画別・結合画像ともに、横幅・縦幅、TFW画素中心、外縁4隅の測量座標を各TXTに記録し、完了画面で確認できます。

## v0.4.21 — CAD coordinate TXT / CAD座標専用TXT

Replaced the separate .tsv export with `_CAD座標.txt`; the detailed report remains unchanged. / 座標専用ファイルの拡張子をTXTに変更。詳細報告TXTは従来どおり保存します。

## CAD coordinate copy / CAD座標一括コピー
Each image has a headerless UTF-8 `_CAD座標.txt` file (tab-separated) containing point name, northing X and easting Y (metres). Select an image in the completion dialog and copy its four rows; legends and dimensions remain outside the copied data.
区画別・結合画像ごとに点名・X（北）・Y（東）のタブ区切りの `_CAD座標.txt` を保存します。完了画面で画像を選択し4点を一括コピーできます。凡例・寸法はコピー対象外です。


## v0.4.24 — Code quality / コード品質

- Resolve Flake8 E741 and F811 findings without functional changes. / 変数名と重複インポートを修正（機能変更なし）。

## v0.4.23 — Qt compatibility / Qt互換性

- Use scoped QMessageBox.StandardButton.Yes and No enums for Qt5/Qt6 compatibility. / 確認ダイアログのYes・Noをスコープ付き列挙型に統一。
- Retain v0.4.22 HTTPS security restrictions. / 0.4.22のHTTPS通信制限を維持。

## v0.4.25 — XYZ registration and temporary orthophotos / 背景地図と一時画像

背景地図のXYZ接続は「背景地図を一括登録」を押した場合だけ登録します。
オルソ取得時に作成する一時TIFFはセッションごとに6 GiBを上限とし、古いものから整理します。
終了時に削除し、異常終了などで残った本版のキャッシュは次回のオルソ取得時に再度整理します。
保存先に指定した画像と旧版の一時フォルダは対象外です。

Temporary TIFFs are created on demand and limited to 6 GiB per session.
Cleanup runs on unload and retries abandoned caches on the next imagery request.
User exports and unmarked legacy directories are excluded.
