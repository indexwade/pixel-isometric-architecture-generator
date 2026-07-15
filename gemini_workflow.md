# 集成工作流：坐标 / 地块 → 等距像素城市
### forge 几何底图（地块对齐） + Gemini 风格化（img2img） + 分块防缝拼图（isometric.nyc）

两套东西怎么合流：

| 来源 | 贡献的环节 |
|---|---|
| **前面我们做的** | 地块/footprint、`forge` spec + archetype、**程序化等距底图**、`batch` 拼图、TheoTown 打包、照片采色 |
| **isometric.nyc** | 真实数据当条件、**锁风格 img2img**、**2×2 分块防缝**、瓦片地图查看 |
| **合流关键** | 🔑 **forge 的程序化渲染 = 喂给 Gemini 的"条件底图"**：几何精确、占地对齐、光照统一 → Gemini 只重绘画风 → 输出天然对齐地块，可无缝拼城 |

> 这样同时解决了两个老问题：纯 forge「缺手绘细节」→ Gemini 补；纯 Gemini「几何乱、拼不齐」→ forge 底图锁死。

---

## 全流程（5 层）

```
① 地块层   坐标/bbox → 每栋楼一个 plot {tile_x,tile_y, w,d, floors}
② 条件层   每个 plot → forge 程序化底图(几何) [+ 街景照片(细节)]
③ Spec层   属性提取 → 合并成 forge spec (archetype/w/d/floors/roof/features/palette)
④ 生成层   Gemini 锁风格 img2img：条件=底图，邻接防缝 → 像素瓦片 PNG
⑤ 拼装层   按 tile 坐标等距贴图(Z排序) → 城市图集/manifest → TheoTown 或 OpenSeaDragon
```

---

## ① 地块层（Plots）—— 决定"哪里有楼、多大、多高"

- **有数据**：`bbox → OpenStreetMap building footprint + height/levels`（Overpass API）。每个 footprint → 一个 plot：占地投影成 `w×d` tile、`floors = levels`（缺失就按用途估）。
- **无数据**：卫星图做建筑分割，或手工在网格上框。
- 产出：`plots.json`
```json
[{ "id":"p_012", "tile":[14,9], "w":2, "d":2, "floors":2, "photo":"sv_012.jpg" }]
```
> 这一层就是你说的"前面的地块"——它把整片区域离散成对齐的瓦片网格，是能"拼城"的前提。

---

## ② 条件层（Conditioning image）—— 给模型的输入，三选一或叠加

| 方案 | 怎么来 | 特点 |
|---|---|---|
| **A. forge 底图（主力，推荐）** | `python forge.py plot_spec.json` 出的等距灰盒/彩盒 | 几何精确、tile 对齐、光照方向固定 → 拼图不歪 |
| **B. 3D Tiles 正交渲染** | Google 3D Tiles + Three.js 正交相机（要 API） | 真实体量，isometric.nyc 原法 |
| **C. 街景照片** | 你截图 / Street View Static API | 细节/颜色最真 |

**最佳 = A + C 一起喂**：A 定几何轮廓与朝向，C 供真实颜色与招牌等细节。Gemini 同时收两张图。

---

## ③ Spec 层（桥梁）—— forge spec 就是统一的中间语言

先让 Gemini 看照片输出属性（STEP 1），把结果并进 forge spec：

**STEP 1 · 属性提取**（发建筑照片 + 这段）
```
Look at this building photo and output JSON. Describe only what is visible:
{ "floors":<int>, "footprint":"<narrow|square|wide, corner? y/n>",
  "roof":"<flat|hip|mansard|pitched> + colour",
  "wall":"material + colour", "ground_floor":"<storefront|wall+door|...>",
  "signage":"text + colours + location",
  "distinctive":["<=4 must-keep features"] }
```
合并后的 `spec.json`（既喂 forge 出底图，也填进 STEP 2 的主体块）：
```json
{ "name":"misterdonut", "archetype":"mansard_corner_shop",
  "w":2,"d":2,"floors":2,"roof":"mansard",
  "features":["fascia_sign","corner_storefront","side_awning"],
  "palette":{"wall":"#b6c4ba","roof":"#9aa0a6","glow":"#f4e8ba"} }
```

---

## ④ 生成层（Gemini / Nano Banana）—— 锁风格 img2img + 分块防缝

### 主提示词 = 风格块[锁] + 条件块[锁] + 主体块[每次填] + 输出块[锁] + 规避块[锁]
**发送内容**：`条件底图(forge)` +（可选）`街景照片` +（批量时）`一张已满意的风格参考 sprite` + 下面文字。四个"锁"块永不改，只改 `【SUBJECT】`。

```
Repaint the attached isometric render as ONE pixel-art building sprite.

【STYLE — identical every time】
Late-1990s city-builder pixel art (SimCity 2000 / RollerCoaster Tycoon / TheoTown).
Strict 2:1 dimetric ISOMETRIC, ORTHOGRAPHIC — never perspective.
Hard-edged pixels, NO anti-aliasing; cohesive limited palette; 1px dark keyline on the
silhouette. Lighting fixed from the UPPER-RIGHT (top lightest, right mid, left darkest),
baked in, no cast shadows. Building on a small isometric ground tile. Transparent background.

【CONDITION — identical every time】
The FIRST attached image is a plain 3D massing render. Treat it as the EXACT ground truth
for silhouette, footprint size, floor count, roof shape, camera angle and lighting.
Keep that silhouette and tile alignment; only upgrade it into detailed pixel art.
(If a photo is also attached, take real colours, materials, storefront and signage from it.)

【SUBJECT — replace per building, from STEP-1 JSON】
Faithfully reproduce this building. Preserve in priority order:
- roof: <e.g. steep grey mansard with shingle lines + glazed dormer>
- walls: <e.g. pale sage-green horizontal siding>
- ground floor: <e.g. corner storefront glass; side door + small blue awning>
- signage: <e.g. black fascia "mister Donut", white text + orange logo>
- distinctive: <2–4 recognizable features>

【OUTPUT — identical】
One PNG, transparent background, square-ish, native ~128–192px look scaled with
NEAREST-NEIGHBOUR (chunky, crisp). No ground beyond the single tile base. Centered.

【AVOID — identical】
photorealism, 3D-render look, gradients, soft/drop shadows, blur, anti-aliasing,
perspective, background scenery, sky, roads, cars, people, bicycles, power lines,
watermarks, UI, any text except the building's own signage.
```

### 一致性（做整片城市/图集时加）—— 代替 isometric.nyc 的"微调锁风格"
每次多附**一张定稿 sprite**当风格参考 +：
```
A STYLE-REFERENCE sprite is also attached. Match its palette family, pixel density,
outline thickness, ground-tile size and lighting angle EXACTLY. Copy its "look", not its shape.
```

### 分块防缝（拼大地图时的关键，isometric.nyc 原法）
- 网格按 **2×2 象限**推进；规则：一个 2×2 只在**不接触任何已生成象限**时才整块生成，靠边只做 1×2 / 2×1。
- 生成边缘块时，把**已生成的相邻瓦片拼成一张"上下文图"**一并喂，并加：
```
The attached context image shows already-finished neighbouring tiles. Make the shared edges
line up seamlessly — continue roads, kerbs, palette and lighting across the boundary.
```

---

## ⑤ 拼装层（Assemble）—— 把瓦片贴回地块，拼成城市

- 每块输出透明 PNG → 按 plot 的 `tile=[gx,gy]` 用等距公式落位（复用我们 `forge_batch` 的画布逻辑）：
```
screenX = originX + (gx - gy) * hw
screenY = originY + (gx + gy) * hh          # Z序：gx+gy 大的后画（前排压后排）
```
- 产出：`city_spritesheet.png` + `manifest.json`（每块的 x,y,w,h,tile）。
- 查看：**OpenSeaDragon**（深度缩放，isometric.nyc 同款）或我们的网页 Building Forge。

---

## 打包层（交付）
- **单栋 → TheoTown 插件**：透明 PNG + `{id,type:"building",width:w,height:d,frames:[{bmp:"building.png",handleY:...}]}`。
- **整片 → 城市图集**：spritesheet + manifest 直接进 OpenSeaDragon viewer。

---

## 一页速记
```
坐标/bbox → plots(OSM footprint+height, 对齐tile网格)
  └每plot→ forge底图(几何,锁对齐) [+街景(细节)]
       └STEP1属性→ forge spec(统一中间语言)
            └Gemini(锁风格 img2img; 条件=底图; 邻接防缝) → 像素瓦片PNG
                 └按tile坐标等距贴图(Z排序) → 城市图集+manifest
                      └TheoTown插件 / OpenSeaDragon查看
批量守则：风格块 & 风格参考图 全程不变，只换 SUBJECT；按2×2防缝推进
```
```
分工记忆：forge=几何与对齐(硬约束) · Gemini=画风与细节(软创作) · 地块网格=可拼城(结构)
```
