# archi-dxf

建築 CAD データ（メーカー CADDS 形式の DXF）からプランビュー（水平断面図）を自動検出・抽出するツール。

[ezdxf](https://github.com/mozman/ezdxf) の拡張パッケージとして動作する。

## 対応フォーマット

- LIXIL CADDS（断面詳細図 / 姿図）

## インストール

```bash
pip install -e .
```

ezdxf >= 1.4 が自動的にインストールされる。

## 使い方

```python
import ezdxf
from archi_dxf.view_detect import detect_views
from archi_dxf.planview_extract import identify_planview, extract_to_dxf
from archi_dxf.parsers.lixil import filter_geometry

doc = ezdxf.readfile("path/to/cadds.dxf")

# 1. 幾何レイヤーのみ抽出
geometry = filter_geometry(doc)

# 2. ビュー領域を自動検出
views = detect_views(geometry, gap_threshold=1200)

# 3. プランビューを特定
planview = identify_planview(views)

# 4. DXF として書き出し
if planview:
    extract_to_dxf(planview, output_path="planview.dxf")
```

## ライセンス

MIT
