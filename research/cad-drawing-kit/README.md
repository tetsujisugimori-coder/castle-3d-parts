# 西櫓 建築図面・部材台帳の出力試作

Windows閲覧は出力先の index.html を直接開く（Python不要）。SVGは編集可能、A4原寸印刷時だけ表示縮尺が有効。施工図・強度証明・史実確定ではない。

生成：FreeCAD 1.0 と同じ Python を使用（Debian例）。
```
PYTHONPATH=/usr/lib/freecad-python3/lib /usr/bin/python3 export.py fixed.FCStd output --revision revision-id --previous previous.FCStd
python3 verify.py output fixed.FCStd
```

CADから取得：部材ID、部材数、境界寸法、ソリッド体積、B-rep差分、指定面で切った投影線・立面線。材料・密度は質量の算例のための参考値。重量・床面積・史料比定・耐力・交換工程を確定しない。平面は指定高より下の全投影、断面も片側投影で、背後線あり。床高さは --meta で CAD SHA-256 に紐付く個別定義を与えられる。図中グループIDは部材台帳との参照キー。差分はB-rep表現変更にも反応し、幾何学同値判定ではない。
