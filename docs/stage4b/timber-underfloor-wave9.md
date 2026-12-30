# Stage 4-B 第9便｜西櫓を想定した床下架構（試作D、YAM-009）

[開発 #74](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/74)、
[第6便 #68](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/68)、
[第8便 #72](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/72)、
[山中城の供給記録 #67](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/67)。

## 選定

| 案 | 荷重経路・組立 | 第6便再利用と限界 | 判定 |
|---|---|---|---|
| B1 柱・梁主体 | 端床板→外周梁→四隅柱。中間床板→根太→外周梁の想定 | 17全部を再利用可能。ただし第6便モデルの根太・梁は側面接触のみ。根太端を担う仕口は不明 | 比較対照。試作Dの幾何では中央床板の鉛直支持経路が未成立 |
| B2 床束・大引主体 | 床板→根太→複数の大引→床束→支持面。柱の上部架構とは分離 | 床板と根太は流用可能だが外周系の再構成、床束・大引の追加が必要。実際の西櫓への裏付け無し | 将来比較 |
| B3 柱・梁＋床下支持部材 | 端床板は四隅柱。中央6枚は既存根太→中央受け梁→中央支持柱2本→基準面 | 第6便17全部を固定資産から継承。異なる高さへの対応は支点ごとの派生部材で比較可能。中央支持列は史実としない | 参考組立に採用 |

B3では側面接触で荷重を受けると仮定せず、上下面が面で接触する経路を実形状から点検する。単純な接触面は仕口の成立、長期安定、反力の分布の証明ではない。土台・礎石はこの経路を説明するうえで不可欠ではないので追加しない。土・石・近世住宅の標準構法を西櫓の事実として再現することも行わない。

## 史料と推定の区分

- **直接確認できる調査記載**：[三島市「山中城跡環境整備事業」](https://www.city.mishima.shizuoka.jp/page/1301.html)は西櫓の掘立柱建物と元西櫓の礎石建物を区別する。[西櫓の紹介](https://www.city.mishima.shizuoka.jp/page/2118.html)に見える柱位置表示は現代整備。元西櫓・兵糧庫の構法・柱割りを西櫓へ移さない。
- **他遺跡での事実と解釈**：[大坂城跡XXI p.38](https://sitereports.nabunken.go.jp/files/attach/67/67676/141754_1_%E5%A4%A7%E5%9D%82%E5%9F%8E%E8%B7%A121.pdf#page=60)の豊臣期SB12では室内支点を報告し、床束・大引・根太へ解釈している。木部は現存しない。別地域・別時期の他例で、西櫓の床部材を証明しない。[元富士大宮司館跡](https://sitereports.nabunken.go.jp/files/attach/42/42207/44162_1_%E5%85%83%E5%AF%8C%E5%A3%AB%E5%A4%A7%E5%AE%AE%E5%8F%B8%E9%A4%A8%E8%B7%A1.pdf#page=31) p.17–18図10は四柱の一間建物を報告するが、見張り小屋・高床は解釈である。寸法や転用は保留。
- **構造上の推定**：既存根太の直下に新しい木製支持列を置く。側面接触を垂直支持と区別する。構造計算、埋設深、盛土上での耐力、変形や地震時の安定は扱わない。
- **便宜設定**：作業寸法と高低差120 mm、木色は展示・参考設計用。平坦な仮想支持面を基準とし、地面の形状は含めない。二間は接続試験であり、実建物規模の根拠ではない。
- **未確定**：西櫓の床下、床高さ、個別部材材質・寸法、柱穴ごとの標高・間隔、施工手順、実際の地形との適合はUNKNOWN。八王子・鴨居・横浜の茅ヶ崎は資料調査候補で、特定の床下構法を未確認のまま援用しない。

## 部材と座標

CAD/STEPは右手系Z上・mm。原点は平坦版の既存第6便4柱の中央、柱下端。BlenderはZ上・m、GLB/Three.jsはY上・mで $(X,Y,Z)_{CAD}\to(X,Z,-Y)_{GLB}/1000$。支持標高と方位を別決定し、山中城のEPSG座標は付与しない。

| 型式 | 一間数量 | 寸法 mm (X,Y,Z) | 注記 |
|---|---:|---|---|
| 既存D1柱 | 4 | 300×300×3,000 | 第6便FCStdの同一ソリッド。柱芯2,100×2,100 |
| 既存外周梁 | 2 | 2,400×300×240 | Z=3,000〜3,240 |
| 既存床根太 | 3 | 140×1,800×180 | Z=3,060〜3,240。X中心−900,0,900 |
| 既存床板 | 8 | 2,400×300×60 | 床上端Z=3,300 |
| 中央受け梁（新） | 1 | 2,100×220×240 | X中心0、Y中心0、Z=2,820〜3,060。根太との接触各30,800 mm² |
| 中央支持柱（新） | 2 | 220×220×2,820 | X中心±700、Y中心0、Z=0〜2,820。中央受け梁との接触各48,400 mm² |

第8便の門用柱脚台は互換性未承認。D2用仮基礎とそれに合う試作部品をそのまま西櫓用に追加しない。高低差試験のみ南側の2柱を3,120 mmへ派生（下端−120 mm、上端同じ）。他は原寸。認定済み勾配や実地条件ではない。

二間では北方向へ2,100 mm増設し、重なる柱2本、梁1本、床板1枚を重複させない。計36部材、床面2,400×4,500 mm、同一高さ、床板15枚。通常工房の保存形式はv2。一間、二間、高低差付きは固定されたまとまりとして、中央受け梁・支持柱は個別型式として配置できる。ポートは追加せず接触はCADで確認する。工房の自由な配置が構造を満たすとは判定しない。展示の床板非表示と分解は視認用で、CAD・保存・配置を変更しない。

## 再現と供給候補

- [設計](../../assembly/stage4b-wave9/design.json)／[通常工房カタログ](../../assembly/stage4b-wave9/catalog.json)／[v2保存例](../../assembly/stage4b-wave9/example.json)
- 原本各組のSHA-256は [一間](../../cad/stage4b/timber-underfloor/underfloor-one.manifest.json)、[二間](../../cad/stage4b/timber-underfloor/underfloor-two.manifest.json)、[高低差](../../cad/stage4b/timber-underfloor/underfloor-slope.manifest.json)、[受け梁](../../cad/stage4b/timber-underfloor/underfloor-girder.manifest.json)、[支持柱](../../cad/stage4b/timber-underfloor/underfloor-bearing-post.manifest.json) に記載。
- Work Cloud Debian 13、FreeCAD 1.0 / OCCT、Blender 4.3.2、Node 24。元資産を編集せず、新しい出力先で作業する。

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/usr/lib/freecad-python3/lib /usr/bin/python3 scripts/stage4b/wave9/native.py /tmp/wave9-new
blender -b -t 4 --python-exit-code 2 --python scripts/stage4b/wave9/mesh.py -- /tmp/wave9-new
node --test tests/stage4b-wave9.test.mjs
node scripts/build-stage2d-site.mjs
node --test scripts/stage4a-pages-check.mjs
```

生成したFCStd／STEP／blend等の内部日時や書き出しメタデータが異なる場合がある。固定配信用マニフェストは固定実バイトの同一性を示し、再生成は形状・配置・接触の数値比較で評価する。新規カタログ生成器は既存配布物の上書きを拒否するため、空の別出力用checkoutでのみ使用する。

供給候補の段階。今後山中城側で仮の配置・周囲地形と試験比較し、必要な接続・高さ・構造変更だけ城郭パーツ側に戻す。案件ごとに柔軟に分担する。正式供給、採用・配置、本番公開は未承認。次便候補は一間または二間と接続できる上部架構の交換インターフェース。史料や山中城側の配置検討で必要寸法を得てから着手する。
