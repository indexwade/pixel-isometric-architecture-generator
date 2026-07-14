# Map2Pix / IsoPixel Forge

坐标 / 框选地图 → 真实建筑 → **等距像素建筑 sprite**（TheoTown 风格）。

三个角色：**forge = 几何与对齐（硬约束）· Gemini = 画风与细节（软创作）· 地块网格 = 可拼城（结构）**。

---

## 目录

| 文件 | 作用 |
|---|---|
| **`isopixel.html`** | ⭐ 纯前端自助工具：框选地图 → OSM 轮廓 → 点建筑 → 街景+灰模 → Gemini → 透明像素 sprite。**本地打开即用**（Artifact/远端会被 CSP 拦网络）。 |
| `forge.py` | 程序化等距像素引擎 + 档案(archetype) + 批量(spritesheet) + TheoTown JSON。`python forge.py spec.json` |
| `osm_plots.py` | bbox → OpenStreetMap 真实 footprint → 对齐 tile 地块 `plots.json`（免费，无 key）。 |
| `streetview.py` | plots → 按质心+朝路 heading 自动抓 Street View 立面（`source=outdoor`）。需 Maps key。 |
| `osm_to_forge.py` | plots → forge 灰模底图画廊（演示 OSM→forge 闭环）。 |
| `run_one.py` | ⭐ 单栋端到端：plot → forge 灰模 → Nano Banana(底图+街景) → 抠图像素化 → sprite。`python run_one.py b019` |
| `gen_gemini.py` | 早期单栋 Gemini 调用脚本（Mister Donut）。 |
| `misterdonut.py` / `render.py` | 手工忠实还原示例（马萨屋顶等特征几何）。 |
| `map2pix.html` | 最早的纯离线程序化 Web 玩具（调 spec 出像素楼，无 API）。 |
| `gemini_workflow.md` | 集成工作流文档（可复制的 Gemini 提示词）。 |
| `plots.json` / `daisho.json` / `batch.json` | 数据 / spec 示例。 |
| `out/` `out_osm/` `sv/` `renders/` | 生成产物（可删可重建）。 |

---

## 管线

```
坐标/bbox ─OSM→ plots(真实footprint→tile) ─┐
                                            ├─ forge 灰模底图(几何/对齐/光照)  ─┐
        每plot ─Street View→ 真实立面(外观) ─┘                                  ├→ Nano Banana img2img(锁风格)
                                                                                └→ 品红 chroma-key + 像素化 → 透明 sprite → TheoTown
```

## 快速开始

```bash
# 环境：Python + Pillow（无需 numpy）。Windows 下加 PYTHONUTF8=1 处理日文名。
export PYTHONUTF8=1

# 纯离线：一个 spec 出一栋
python forge.py daisho.json

# 真实数据：一片 OSM 地块 → forge 底图
python osm_plots.py 35.7120 139.7955 35.7138 139.7978
python osm_to_forge.py

# 全链单栋（需 .gemini_key + .maps_key）
python streetview.py 12
python run_one.py b019
```

## 密钥

`.gemini_key` / `.maps_key` 为明文文件，`isopixel.html`、`gen_gemini.py` 里也内嵌了 key。
**已被 `.gitignore` 排除**。公开前请到 Google 控制台**轮换**并改用环境变量。

## 已知局限（诚实记录）

- 招牌文字是仿字形（图像模型画不出真汉字）。
- Street View 在窄巷常拍到局部；无覆盖的楼降级为只用灰模生成。
- 日本 OSM 的 `building:levels` 常缺失 → 层高多为按类型估算。
- `run_one.py` 的 SUBJECT 描述目前手写；全自动需接 Gemini 视觉 STEP1 属性识别。
# pixel-isometric-architecture-generator
