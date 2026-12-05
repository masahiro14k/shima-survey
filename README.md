# Shima Survey Tools（しま測量座標）

Japanese-language QGIS plugin for surveying workflows. Version 0.4.7 (non-experimental release).

## Features / 機能
- Japanese plane rectangular coordinates: X north, Y east; optional height.
- CSV/SIMA point import and export; SIMA parcel import and export (limited geometry support).
- Experimental MOJ map XML import (selected JGD2011 zone, supported structures only).
- Survey calculations and background map connections.
- Links to Shima Kouzu and Shima Map.

日本の測量座標、CSV・SIMA入出力、画地、背景地図、測量計算を支援します。標高成果の換算は行いません。地図XMLは試験機能です。

## Documentation / 使用方法
[Japanese and English user guide / 日本語・英語の操作マニュアル](https://masahiro-shizuoka.jp/note/qgis-shima-survey/)

## Installation / インストール
Install the plugin ZIP using QGIS Plugin Manager (Install from ZIP). QGIS 3.28 is the declared minimum inherited from the original package; compatibility has not been independently verified. QGIS 4.x installation is enabled; Qt5/Qt6 field type compatibility is included. Actual operation on QGIS 3.x and 4.x has not been independently verified.

The plugin automatically changes project coordinate display order and registers background map connections on activation. Check project settings and coordinate systems before use. Verify all results against authoritative survey data. Map providers' attribution and usage conditions apply.

## XML security / XMLの安全性
MOJ XML import requires `defusedxml` in the QGIS Python environment. If unavailable, only XML import is disabled with an explanatory error; install defusedxml using the package management method appropriate to your QGIS installation. DTDs, entities and external references are rejected.

法務局XML読み込みにはQGISのPython環境にdefusedxmlが必要です。未導入時はXML読み込みのみエラー案内を表示します。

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

## v0.4.6 — Non-experimental release / 通常公開版
Plugin metadata is now non-experimental. No functional changes from v0.4.5. MOJ XML import remains experimental. Runtime testing is pending.

プラグイン全体を通常公開版に変更しました。機能変更はありません。法務局地図XML読み込みは引き続き試験機能です。

## v0.4.7 — Documentation / 操作マニュアル
Updated the plugin homepage to the bilingual user guide. No functional changes.
