# AI Mesh Maker — Blender 插件

> 一句话定位：在 Blender 里输入文字描述，30 秒生成可编辑 3D 模型。

## 产品定位

| 项 | 内容 |
|----|------|
| **目标用户** | 概念设计师、游戏美术、独立 3D 创作者、Blender 新手 |
| **核心痛点** | 建模慢、不会建模、需要快速概念模型 |
| **解决方案** | Blender 内一键调用 Tripo3D / Meshy AI，输出 mesh 直接进场景 |
| **差异化** | Native Blender 集成（不用切软件）+ 中文 UI + 提示词模板库 |
| **定价** | 免费版 + Pro $29 / 终身 $79 |

## 技术架构

```
用户输入 prompt
   ↓
Blender Add-on UI (Python, bpy)
   ↓
调用 Tripo3D / Meshy API（HTTP）
   ↓
异步轮询任务状态
   ↓
下载 .glb 文件
   ↓
bpy.ops.import_scene.gltf() → 导入场景
```

**关键认知**：我们不训练 AI 模型，只做"工作流胶水"——把现有 AI 3D 服务无缝集成进 Blender。

## 目录结构

```
BLENDER-PLUGIN/
├── README.md                — 本文件
├── 30-day-plan.md            — 30 天执行计划
├── TESTER-GUIDE.md           — 给内测朋友的试用指南
├── FEEDBACK-TEMPLATE.md      — 内测反馈问卷模板
├── pack.ps1                  — 一键打包脚本（输出 dist/*.zip）
├── ai_mesh_maker/
│   └── __init__.py           — 插件主文件
├── dist/                     — 打包产物（gitignore）
└── website/                  — 产品介绍站
```

## 安装（开发阶段）

1. 打开 Blender 4.0+
2. Edit → Preferences → Add-ons → Install
3. 选择 `ai_mesh_maker` 文件夹（或打包成 zip）
   - 或者直接把 `ai_mesh_maker` 文件夹复制到 Blender 的 `addons` 目录
4. 勾选启用 "AI Mesh Maker"
5. 在 3D 视图按 N 打开侧边栏 → 找到 "AI Mesh" 标签

## 当前状态（v0.8.0，2026-05-16）

**Week 1（Day 1-7）：环境搭建 + MVP**
- [x] Day 1 插件骨架 + UI 面板
- [x] Day 2-4 Blender 装入验证 + Tripo3D API Key + 命令行 API 跑通
- [x] Day 5-6 API 集成进插件（Tripo3D 提交 / 轮询 / 下载 / 导入）
- [ ] Day 7 demo 视频

**Week 2（Day 8-14）：核心体验打磨**
- [x] Day 8 异步轮询（bpy.app.timers，不卡 UI）
- [x] Day 9 错误处理（分类 + 重试 + 修复建议）
- [x] Day 10 prompt 模板库（12 个预设，6 国风 + 6 通用）
- [x] Day 11 参数面板（多边形 / 风格 / 材质，折叠子面板）
- [x] Day 12 历史记录（JSON 持久化，跨 Blender 重启保留）
- [x] Day 13 🔁 重新生成 + 💾 导出 .glb
- [x] Day 14 内测准备（打包脚本 + 试用指南 + 反馈问卷）→ **等内测反馈中**

**Week 3-4** —— 看 [30-day-plan.md](30-day-plan.md)

详见 [30-day-plan.md](30-day-plan.md)
