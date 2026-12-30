# 第14便：西櫓の垂木・軒側支持（YAM-009）

[開発 Issue #87](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/87)。第13便 [#86](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/86) 統合済み main `878d1fe81cd2ddcbc668fe84e808a04a1f6d1b04` / tree `bb055e600261fa767dc55ab5d05602bd201c9359` を基準にする。
[山中城受領記録 第12便](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/72#issuecomment-7426326107)・[第13便](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/72#issuecomment-7426622290)。

## 根拠の区分・固定CADの再読込

- **史料で確認できる範囲**：[三島市の西櫓発掘成果](https://www.city.mishima.shizuoka.jp/page/1301.html) は西櫓の掘立柱建物と元西櫓の礎石建物を区別する。屋根形式・葺材・軒寸法・垂木断面は西櫓の史実として未確認。
- **現行設計の固定条件**：桁天端 5,780 mm、小屋梁天端 5,980 mm、棟木頂 6,620 mm、母屋芯 X=±600 mm。小屋梁は第12便横梁を再配置。母屋・棟木各2型式と束2型式は第13便の正本。母屋・棟木の受け面は Z＝6,620−0.5|X|。CADの母屋・棟木と実接触面積を検証した。元の39/62/39配置は差し替えない。
- **今回の仮定**：一間・二間・段差共通の両流れ5:10、外壁予定面 |X|=1,140 mm。壁の納まり・雨仕舞い・部材固定・耐風耐震・実物強度は未検証。第13便までの模型を現地改変や施工の指示として使わない。

## 比較と選定

|案|実形状の確認|判定|
|---|---|---|
| R1 既存桁直載せ | 垂木は棟・母屋に接するが、桁外縁の下に270 mmあく。母屋より外に受けがない。 | 不採用 |
| **R2 桁上の連続受け** | 受けを2本追加し、小屋梁と重なる箇所だけ新材の下を200 mm切り欠く。受けは桁の上面と横断小屋梁の上面で支える。実CADで棟・母屋・軒受けの面接触を確認。垂木1本につき順に5,031／10,062／10,062 mm²。 | **採用** |
| R3 垂木ごとの受け駒 | 短い専用受けを桁または梁に載せる。14個/26個が必要で、梁上用と桁上用の高さが異なる。 | 不採用。量産・位置合わせでR2を優先。 |

垂木は幅75 mm、鉛直厚100 mm（勾配直角厚89.44 mm）、Y方向350 mm間隔。東西で同じ型式を平面内180°回転。棟側・軒側は鉛直切り。棟で左右端面が接するが固定とはみなさない。垂木受け幅120 mm、支持芯 X=±1,050 mm、長さ2,280 mm／4,380 mm。小屋梁上の最小残り高さ85 mmは模型寸法で、加工公差や木材耐力は未評価。上から置く参考順序は小屋組→連続受け→垂木。組立公差・仕口・浮上拘束は別工程。

|外壁予定面から軒先|X絶対値|軒先上面Z|支持外縁から水平張出し|垂木長（斜辺）|
|---:|---:|---:|---:|---:|
|300 mm|1,440|6,000|330|1,610 mm|
|**450 mm**|**1,590**|**5,925**|**480**|**1,778 mm**|
|650 mm|1,790|5,825|680|2,001 mm|

450 mmを採用。300 mmより壁面から雨滴を離す余地を取り、650 mmより無支持張出しを短くできる中間案。数値は外形と支持の比較で、風を伴う雨やたわみの測定ではない。

|模型|第13便を無加工再利用|垂木|軒受け|総配置|
|---|---:|---:|---:|---:|
|一間|39|14|2|55|
|二間|62|26|2|90|
|120 mm支持差|39|14|2|55|

新規型式は `TIMBER-RAFTER-D`、`TIMBER-EAVE-SEAT-D`、`TIMBER-EAVE-SEAT-TWO-D` の3。既存派生・既存正本改変は0。二間の連続受けは中間小屋梁の位置も切り欠く一材で、共有列の垂木は片側1本のみ。一間に対する120 mm差は下部支持面だけに存在する。

## 次の第15便に渡す面

垂木上面は **Z＝6,720−0.5|X| mm**、棟芯 X=0、軒先 X=±1,590、軒先上面 Z=5,925。一間および段差の垂木芯は Y=−1,050〜+1,050、二間は−1,050〜+3,150。垂木木口の長手側外縁は芯±37.5 mm。下地・屋根面・葺材・けらば・破風板・鼻隠しの設計厚は今回含まない。参考屋根面画像は別表示で、製品エンベロープや正式ポートではない。屋根下地とけらばを先に合わせ、板葺等の候補は資料区分と厚み・重なり・棟の納まりを比較する。通し柱・筋交い・貫は開口割付後に再開する。

## 形式、再生成と検証

CAD・STEPは右手系Z上mm、工房v2とBlenderはZ上m、GLBは右手系Y上mで (X,Z,−Y)/1,000。原点とSHAは[固定マニフェスト](../../cad/stage4b/timber-rafter-eave/)を参照。参考支持面を正式な接続ポートとして登録しない。

```sh
work=$(mktemp -d)
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 scripts/stage4b/wave14/rafter-native.py "$work/native"
blender -b -t 4 --python-exit-code 2 --python scripts/stage4b/wave14/rafter-mesh.py -- "$work/native"
python3 scripts/stage4b/wave14/rafter-manifest.py "$work/native" "$work/fixed"
blender -b -t 4 --python-exit-code 2 --python scripts/stage4b/wave14/rafter-views.py -- "$work/native" "$work/views"
node --test tests/stage4b-wave14.test.mjs
node scripts/build-stage2d-site.mjs
node --test scripts/stage4a-pages-check.mjs
```

作業環境はWork Cloud (Debian 13、FreeCAD 1.0.0、Blender 4.3.2、Node 24.22.3)。三つの採用模型で6,975対を検査し、意図しない体積交差は0。CAD故障6件・メッシュ故障4件を拒否。QGISを使う現地配置、iPhoneの実機Safariと実物の性能試験は対象外。正式CI、独立技術審査、保全、受入はPR会話の固定版記録と照合する。作成したDraftを公開版・採用品にしない。

### 山中城の旧仮面との取合い

[左右別のCAD読取境界](timber-rafter-eave-wave14-interface.json)は棟・軒先・垂木木口のY端を持つ。形状試験用にその面から鉛直上へ60 mmの比較板を置き、BRepで垂木との体積交差がないことを確認した。この60 mmは葺材仕様ではない。
[山中城 #83 の仮屋根生成](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/blob/4d0aedaa66f4052ee6a1598e28a1e34d83689fa3/research/issue82-west-tower/make_roof_proxy.py#L9-L16)の板を同じ座標に再生成すると、一間の垂木と左右各50,085,000 mm³交差した。山中城側が第14便を採用するときは旧仮屋根レイヤーを同時に重ねず、切替または差し替えを行う。山中城側の既存CADは更新していない。インターフェースは `PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 scripts/stage4b/wave14/roof-handoff.py "$work/fixed"` で再生成できる。

[一乗谷の復原町並](https://asakura-museum.pref.fukui.lg.jp/site/walk)は板葺を検討する際の現代復元・他遺跡の比較候補で、山中城の証拠ではない。急勾配の茅葺案を比較するなら材料の見た目だけを変えず、母屋・軒受け・垂木面の納まりから別案とする。
