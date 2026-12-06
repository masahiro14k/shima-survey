# Shima Survey Tools（しま測量座標）

Japanese-language QGIS plugin for surveying workflows. Version 0.4.21 (non-experimental release).

## Features / 機能
- Japanese plane rectangular coordinates: X north, Y east; optional height.
- CSV point exchange; unified SIMA point, parcel and open line import/export (straight geometries only).
- Survey calculations and background map connections.
- Links to Shima Kouzu and Shima Map.

日本の測量座標、CSV・SIMA入出力、画地、背景地図、測量計算を支援します。標高成果の換算は行いません。

## Documentation / 使用方法
[Japanese and English user guide / 日本語・英語の操作マニュアル](https://masahiro-shizuoka.jp/note/qgis-shima-survey/)

## Installation / インストール
Install the plugin ZIP using QGIS Plugin Manager (Install from ZIP). QGIS 3.28 is the declared minimum inherited from the original package; compatibility has not been independently verified. QGIS 4.x installation is enabled; Qt5/Qt6 field type compatibility is included. Actual operation on QGIS 3.x and 4.x has not been independently verified.

The plugin automatically changes project coordinate display order and registers background map connections on activation. Check project settings and coordinate systems before use. Verify all results against authoritative survey data. Map providers' attribution and usage conditions apply.

## License / ライセンス
Copyright (C) 2026 Masahiro Uchino. Licensed under GNU GPL version 2 or (at your option) any later version. See LICENSE. External web services and map data are not licensed by this notice.

## Contact
- https://masahiro-shizuoka.jp/
- https://github.com/masahiro14k/shima-survey/issues
- masahiro14k@gmail.com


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
