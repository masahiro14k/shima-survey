# Shima Survey Tools（しま測量座標）

Japanese-language QGIS plugin for surveying workflows. Version 0.4.1 (experimental).

## Features / 機能
- Japanese plane rectangular coordinates: X north, Y east; optional height.
- CSV/SIMA point import and export; SIMA parcel import and export (limited geometry support).
- Experimental MOJ map XML import (selected JGD2011 zone, supported structures only).
- Survey calculations and background map connections.
- Links to Shima Kouzu and Shima Map.

日本の測量座標、CSV・SIMA入出力、画地、背景地図、測量計算を支援します。標高成果の換算は行いません。地図XMLは試験機能です。

## Installation / インストール
Install the plugin ZIP using QGIS Plugin Manager (Install from ZIP). QGIS 3.28 is the declared minimum inherited from the original package; compatibility has not been independently verified. QGIS 4 compatibility is not confirmed.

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
