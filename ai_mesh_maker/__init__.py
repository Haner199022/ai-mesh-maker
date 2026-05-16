bl_info = {
    "name": "AI Mesh Maker",
    "author": "TA-F",
    "version": (0, 9, 0),
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar > AI Mesh",
    "description": "Generate 3D models from text using AI (Tripo3D / Hunyuan / Meshy)",
    "category": "Add Mesh",
}

import bpy
import os
import tempfile
import urllib.request
import urllib.error
import json
import datetime

from bpy.props import StringProperty, EnumProperty, PointerProperty, IntProperty
from bpy.types import Panel, Operator, PropertyGroup, AddonPreferences
from bpy_extras.io_utils import ExportHelper


TRIPO_API_BASE = "https://api.tripo3d.ai/v2/openapi"


# ---------- i18n (Day 15) ----------
# 单文件 dict 路线：不依赖 Blender 全局语言；用户在 Preferences 里独立切换
# AUTO 模式按 bpy.app.translations.locale 自动选 ZH 或 EN

STRINGS = {
    'EN': {
        # Preferences
        'pref_provider': "API Provider",
        'pref_tripo_key': "Tripo3D API Key",
        'pref_proxy': "Proxy URL (China users)",
        'pref_ui_lang': "UI Language",
        'pref_hunyuan_note': "Hunyuan 3D integration lands in Week 2 Day 8",
        'pref_btn_tripo': "Get Tripo3D API Key",
        'pref_btn_tencent': "Tencent Cloud API key management",
        'pref_btn_meshy': "Get Meshy API Key",
        'provider_tripo': "Tripo3D (overseas, default)",
        'provider_hunyuan': "Tencent Hunyuan 3D (China, default)",
        'provider_meshy': "Meshy (fallback)",
        # Main panel
        'panel_main': "AI Mesh Maker",
        'step1_template': "① Pick a template (optional):",
        'step2_prompt': "② Enter / edit prompt:",
        'btn_generate': "Generate model",
        'btn_regenerate': "🔁 Regenerate",
        'btn_export': "💾 Export .glb",
        'label_status_prefix': "Status:",
        'fix_hint_header': "💡 Fix suggestion:",
        'provider_line': "Provider: {0}",
        'proxy_line': "Proxy: {0}",
        # Params panel
        'panel_params': "⚙️ Parameters (optional)",
        'face_limit': "Face limit",
        'style': "Style",
        'material': "Material",
        'hint_lowpoly': "Low poly: mobile / web / VR",
        'hint_midpoly': "Mid poly: general game assets (recommended)",
        'hint_highpoly': "High poly: hero / closeup",
        'hint_ultrapoly': "Ultra high: film / 3D printing",
        # History panel
        'panel_history': "📜 History",
        'history_empty_1': "No records yet",
        'history_empty_2': "Generated models will appear here",
        'history_summary': "{0} total, showing latest {1}:",
        'history_meta_faces': "{0} faces",
        'btn_load_params': "↻ Load params",
        'btn_reimport': "📥 Re-import",
        'btn_clear_all': "🗑️ Clear all",
        # Status text shown in panel
        'status_idle': "Idle",
        'status_queued': "Queued",
        'status_running': "Generating",
        'status_submitted': "Submitted ({0}...)",
        'status_imported': "✅ Imported: {0}",
        'status_no_glb': "Success but no .glb URL — see console",
        'status_terminal': "❌ Task {0}",
        'status_import_fail': "Import failed: {0}",
        'status_retry': "⚠️ {0}, retry {1}/{2}",
        'status_err': "❌ {0}",
        # Error titles
        'err_proxy_refused': "Proxy refused",
        'err_proxy_refused_hint': "Check that Clash / V2Ray is running",
        'err_timeout': "Network timeout",
        'err_timeout_hint': "VPN may have dropped, retrying",
        'err_dns': "DNS failed",
        'err_dns_hint': "Proxy off, or no network",
        'err_unauth': "API Key invalid",
        'err_unauth_hint': "Re-paste your Tripo key in Preferences",
        'err_credit': "Insufficient credit",
        'err_credit_hint': "Check Wallet at platform.tripo3d.ai",
        'err_ratelimit': "Rate limited",
        'err_ratelimit_hint': "Wait 30 seconds and retry",
        'err_upstream': "Tripo service error",
        'err_upstream_hint': "Tripo upstream hiccup, retrying",
        'err_unknown': "API error",
        # EnumProperty: template "custom" placeholder description
        'template_custom_desc': "Type your own prompt",
        # Preferences-side language options
        'lang_auto': "Auto (follow Blender locale)",
        'lang_zh': "中文",
        'lang_en': "English",
    },
    'ZH': {
        'pref_provider': "API 服务商",
        'pref_tripo_key': "Tripo3D API Key",
        'pref_proxy': "代理地址（国内用户）",
        'pref_ui_lang': "界面语言",
        'pref_hunyuan_note': "混元 3D 集成在 Week 2 Day 8 上线",
        'pref_btn_tripo': "申请 Tripo3D API Key",
        'pref_btn_tencent': "腾讯云 API 密钥管理",
        'pref_btn_meshy': "申请 Meshy API Key",
        'provider_tripo': "Tripo3D（海外主力）",
        'provider_hunyuan': "腾讯混元 3D（国内主力）",
        'provider_meshy': "Meshy（备用）",
        'panel_main': "AI Mesh Maker",
        'step1_template': "① 选模板（可选）：",
        'step2_prompt': "② 输入 / 修改 prompt：",
        'btn_generate': "生成模型",
        'btn_regenerate': "🔁 重新生成",
        'btn_export': "💾 导出 .glb",
        'label_status_prefix': "状态：",
        'fix_hint_header': "💡 修复建议：",
        'provider_line': "Provider: {0}",
        'proxy_line': "代理: {0}",
        'panel_params': "⚙️ 参数（可选）",
        'face_limit': "多边形上限",
        'style': "风格",
        'material': "材质",
        'hint_lowpoly': "低面：移动 / 网页 / VR",
        'hint_midpoly': "中面：通用游戏资产（推荐）",
        'hint_highpoly': "高面：主角 / 近景",
        'hint_ultrapoly': "超高面：影视 / 3D 打印",
        'panel_history': "📜 历史记录",
        'history_empty_1': "暂无记录",
        'history_empty_2': "生成第一个模型后会出现在这里",
        'history_summary': "共 {0} 条，展示最近 {1} 条：",
        'history_meta_faces': "{0} 面",
        'btn_load_params': "↻ 载入参数",
        'btn_reimport': "📥 重新导入",
        'btn_clear_all': "🗑️ 清空全部",
        'status_idle': "待机中",
        'status_queued': "排队中",
        'status_running': "生成中",
        'status_submitted': "已提交 ({0}...)",
        'status_imported': "✅ 已导入: {0}",
        'status_no_glb': "成功但没找到 .glb URL，看 console",
        'status_terminal': "❌ 任务 {0}",
        'status_import_fail': "导入失败: {0}",
        'status_retry': "⚠️ {0}，重试 {1}/{2}",
        'status_err': "❌ {0}",
        'err_proxy_refused': "代理拒绝连接",
        'err_proxy_refused_hint': "请检查 Clash / V2Ray 是否在运行",
        'err_timeout': "网络超时",
        'err_timeout_hint': "梯子可能掉了，正在重试",
        'err_dns': "DNS 解析失败",
        'err_dns_hint': "代理没启用，或网络不通",
        'err_unauth': "API Key 无效",
        'err_unauth_hint': "去 Preferences 重新填写 Tripo Key",
        'err_credit': "Credit 不足",
        'err_credit_hint': "去 platform.tripo3d.ai 查看 Wallet",
        'err_ratelimit': "请求被限流",
        'err_ratelimit_hint': "稍等 30 秒再试",
        'err_upstream': "Tripo 服务异常",
        'err_upstream_hint': "Tripo 服务器临时故障，正在重试",
        'err_unknown': "API 错误",
        'template_custom_desc': "手动输入 prompt",
        'lang_auto': "自动（跟随 Blender 语言）",
        'lang_zh': "中文",
        'lang_en': "English",
    },
}


def _current_lang():
    """读 AddonPreferences 中的 ui_language；AUTO 时按 Blender locale 解析。"""
    try:
        prefs = bpy.context.preferences.addons[__name__].preferences
        lang = getattr(prefs, 'ui_language', 'AUTO')
    except (KeyError, AttributeError):
        lang = 'AUTO'
    if lang == 'AUTO':
        try:
            locale = bpy.app.translations.locale or ''
        except AttributeError:
            locale = ''
        return 'ZH' if locale.lower().startswith('zh') else 'EN'
    return lang


def _t(key, *args):
    """翻译查找，找不到时回退到 EN，再不行返回 key 本身。"""
    lang = _current_lang()
    s = STRINGS.get(lang, {}).get(key) or STRINGS.get('EN', {}).get(key) or key
    if args:
        try:
            return s.format(*args)
        except (IndexError, KeyError):
            return s
    return s


def _force_redraw(self, context):
    """语言切换后强制重绘所有 UI 区域。"""
    for window in context.window_manager.windows:
        for area in window.screen.areas:
            area.tag_redraw()


# ---------- Prompt template library ----------
# 12 个预设：6 国风（差异化卖点）+ 6 通用
# 标签双语，prompt 用英文（AI 3D 服务对英文训练数据更友好）
# 结构：(id, label_zh, label_en, prompt)
PROMPT_TEMPLATES = [
    ('CUSTOM', "✏️ 自定义", "✏️ Custom", ""),
    # 国风系列
    ('CN_TEAPOT', "🇨🇳 中式青花茶壶", "🇨🇳 Chinese Blue-and-White Teapot",
     "a chinese teapot, blue and white porcelain, ceramic, traditional, ornate handle"),
    ('CN_CHAIR', "🇨🇳 明式木椅", "🇨🇳 Ming Dynasty Wooden Chair",
     "a traditional chinese wooden chair, ming dynasty style, carved details, dark hardwood"),
    ('CN_PAGODA', "🇨🇳 中式古塔", "🇨🇳 Chinese Pagoda",
     "a traditional chinese pagoda, multi-tiered, ornate roof tiles, ancient stone base"),
    ('CN_LANTERN', "🇨🇳 园林石灯", "🇨🇳 Garden Stone Lantern",
     "a traditional chinese garden stone lantern, weathered stone, ornate carvings, moss"),
    ('CN_DRAGON', "🇨🇳 龙形雕塑", "🇨🇳 Chinese Dragon Statue",
     "a chinese dragon statue, ornate scales, traditional style, fierce expression"),
    ('CN_FAN', "🇨🇳 古风折扇", "🇨🇳 Chinese Folding Fan",
     "a chinese folding fan, painted with cherry blossoms, bamboo ribs, traditional"),
    # 通用系列
    ('FOX', "🦊 卡通小狐狸", "🦊 Cartoon Fox",
     "a cute cartoon fox character, stylized, big eyes, fluffy tail, friendly pose"),
    ('TREE', "🌳 低多边形树", "🌳 Low Poly Tree",
     "a low poly tree, stylized, game-ready asset, simple geometry, vibrant leaves"),
    ('HELMET', "🤖 科幻机甲头盔", "🤖 Sci-Fi Mecha Helmet",
     "a sci-fi mecha helmet, futuristic, metallic, hard surface, glowing visor"),
    ('APPLE', "🍎 写实苹果", "🍎 Photoreal Apple",
     "a photorealistic red apple, glossy surface, natural shape, single fruit"),
    ('CHEST', "💎 像素风宝箱", "💎 Pixel Treasure Chest",
     "a pixel art style treasure chest, voxel, low poly, gold trim, game asset"),
    ('SOFA', "🛋️ 现代极简沙发", "🛋️ Minimalist Sofa",
     "a modern minimalist sofa, fabric texture, scandinavian style, neutral color"),
]

_TEMPLATE_LOOKUP = {tid: prompt for tid, _zh, _en, prompt in PROMPT_TEMPLATES}

# Blender 动态 EnumProperty 必须把 items 的字符串保住引用，否则被 GC 后崩
_TEMPLATE_ITEMS_CACHE = []


def _template_items(self, context):
    """动态返回当前语言下的模板下拉项。"""
    global _TEMPLATE_ITEMS_CACHE
    lang = _current_lang()
    items = []
    for tid, label_zh, label_en, prompt in PROMPT_TEMPLATES:
        label = label_zh if lang == 'ZH' else label_en
        desc = prompt if prompt else _t('template_custom_desc')
        items.append((tid, label, desc))
    _TEMPLATE_ITEMS_CACHE = items  # 防止 GC
    return _TEMPLATE_ITEMS_CACHE


def _on_template_change(self, context):
    """Auto-fill prompt when user picks a template (except CUSTOM)."""
    chosen = self.template
    if chosen == 'CUSTOM':
        return
    preset = _TEMPLATE_LOOKUP.get(chosen, "")
    if preset:
        self.prompt = preset


# ---------- HTTP helpers (with proxy support) ----------

def _build_opener(proxy_url):
    if proxy_url:
        return urllib.request.build_opener(
            urllib.request.ProxyHandler({'http': proxy_url, 'https': proxy_url})
        )
    return urllib.request.build_opener()


def _http_json(method, url, api_key, proxy_url=None, body=None, timeout=30):
    req = urllib.request.Request(url, method=method)
    req.add_header('Authorization', f'Bearer {api_key}')
    data = None
    if body is not None:
        req.add_header('Content-Type', 'application/json')
        data = json.dumps(body).encode('utf-8')

    opener = _build_opener(proxy_url)
    try:
        with opener.open(req, data=data, timeout=timeout) as resp:
            raw = resp.read().decode('utf-8')
            return json.loads(raw)
    except urllib.error.HTTPError as e:
        body_text = e.read().decode('utf-8', errors='replace')
        try:
            return json.loads(body_text)
        except json.JSONDecodeError:
            raise RuntimeError(f"HTTP {e.code}: {body_text[:200]}")


def _download(url, dest_path, proxy_url=None, timeout=120):
    opener = _build_opener(proxy_url)
    with opener.open(url, timeout=timeout) as resp:
        with open(dest_path, 'wb') as f:
            f.write(resp.read())


# ---------- Tripo3D API ----------

def submit_tripo_task(api_key, prompt, proxy_url=None,
                      face_limit=None, style=None, texture=True, pbr=True):
    body = {'type': 'text_to_model', 'prompt': prompt}
    if face_limit:
        body['face_limit'] = int(face_limit)
    if style and style != 'NONE':
        body['style'] = style
    body['texture'] = bool(texture)
    body['pbr'] = bool(pbr)

    resp = _http_json(
        'POST',
        f"{TRIPO_API_BASE}/task",
        api_key=api_key,
        proxy_url=proxy_url,
        body=body,
    )
    if resp.get('code') != 0:
        raise RuntimeError(f"Tripo3D 拒绝: {resp.get('message') or resp}")
    task_id = resp.get('data', {}).get('task_id')
    if not task_id:
        raise RuntimeError(f"返回里没有 task_id: {resp}")
    return task_id


def query_tripo_task(api_key, task_id, proxy_url=None):
    return _http_json(
        'GET',
        f"{TRIPO_API_BASE}/task/{task_id}",
        api_key=api_key,
        proxy_url=proxy_url,
    )


def extract_glb_url(task_data):
    output = task_data.get('output') or {}
    for key in ('pbr_model', 'model', 'base_model', 'model_url'):
        url = output.get(key)
        if url:
            return url
    return None


def normalize_progress(raw):
    """兼容 Tripo3D progress 字段的多种格式: 0-100 int / "50%" str / 0-1 float / None"""
    if raw is None:
        return 0
    if isinstance(raw, bool):
        return 0
    if isinstance(raw, str):
        try:
            return max(0, min(100, int(raw.replace('%', '').strip())))
        except (ValueError, AttributeError):
            return 0
    if isinstance(raw, float):
        pct = int(raw * 100) if raw <= 1.0 else int(raw)
        return max(0, min(100, pct))
    if isinstance(raw, int):
        return max(0, min(100, raw))
    return 0


def make_progress_bar(pct, width=10):
    """生成 ▰▰▰▱▱▱▱▱▱▱ 风格的 ASCII 进度条"""
    filled = max(0, min(width, pct * width // 100))
    return "▰" * filled + "▱" * (width - filled)


# 错误分类：(title_key, hint_key_or_text, retryable)
# 返回 i18n key 而不是本地化字符串，调用方用 _t() 翻译
def classify_error(exc_or_response):
    """根据异常或 Tripo 响应判断错误类型，返回 (title_key, hint, retryable)。"""
    msg = str(exc_or_response)
    lower = msg.lower()

    if 'connection refused' in lower:
        return ('err_proxy_refused', _t('err_proxy_refused_hint'), False)
    if 'timed out' in lower or 'timeout' in lower:
        return ('err_timeout', _t('err_timeout_hint'), True)
    if 'nodename nor servname' in lower or 'name or service not known' in lower or 'dns' in lower:
        return ('err_dns', _t('err_dns_hint'), False)
    if '401' in msg or 'unauthorized' in lower or 'invalid token' in lower or 'invalid api key' in lower:
        return ('err_unauth', _t('err_unauth_hint'), False)
    if 'code' in lower and '2010' in msg:
        return ('err_credit', _t('err_credit_hint'), False)
    if "don't have enough credit" in lower or 'not enough credit' in lower or 'insufficient' in lower:
        return ('err_credit', _t('err_credit_hint'), False)
    if '429' in msg or 'rate limit' in lower or 'too many' in lower:
        return ('err_ratelimit', _t('err_ratelimit_hint'), True)
    if '502' in msg or '503' in msg or '504' in msg or 'bad gateway' in lower or 'service unavailable' in lower:
        return ('err_upstream', _t('err_upstream_hint'), True)
    # 最后兜底：hint 是原始报错信息（无法翻译，截断后展示）
    return ('err_unknown', msg[:80] if msg else "?", False)


# ---------- Preferences ----------

def _provider_items(self, context):
    return [
        ('TRIPO', _t('provider_tripo'), "Tripo3D API"),
        ('HUNYUAN', _t('provider_hunyuan'), "Tencent Hunyuan 3D API"),
        ('MESHY', _t('provider_meshy'), "Meshy.ai API"),
    ]


def _lang_items(self, context):
    return [
        ('AUTO', _t('lang_auto'), "Follow Blender's interface locale"),
        ('ZH', _t('lang_zh'), "Force Chinese UI"),
        ('EN', _t('lang_en'), "Force English UI"),
    ]


class AIM_Preferences(AddonPreferences):
    bl_idname = __name__

    ui_language: EnumProperty(
        name="UI Language",
        items=_lang_items,
        update=_force_redraw,
    )

    api_provider: EnumProperty(
        name="API Provider",
        items=_provider_items,
    )

    tripo_api_key: StringProperty(
        name="Tripo3D API Key",
        subtype='PASSWORD',
        description="从 https://platform.tripo3d.ai 获取",
    )

    tripo_proxy_url: StringProperty(
        name="代理地址（国内用户）",
        description="HTTP 代理，例如 http://127.0.0.1:7890（Clash）；海外用户留空",
        default="",
    )

    hunyuan_secret_id: StringProperty(
        name="腾讯云 Secret ID",
        subtype='PASSWORD',
        description="腾讯云控制台 → 访问管理 → API 密钥管理",
    )

    hunyuan_secret_key: StringProperty(
        name="腾讯云 Secret Key",
        subtype='PASSWORD',
        description="腾讯云控制台 → 访问管理 → API 密钥管理",
    )

    meshy_api_key: StringProperty(
        name="Meshy API Key",
        subtype='PASSWORD',
        description="从 https://meshy.ai 获取",
    )

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "ui_language", text=_t('pref_ui_lang'))
        layout.separator()
        layout.prop(self, "api_provider", text=_t('pref_provider'))
        if self.api_provider == 'TRIPO':
            layout.prop(self, "tripo_api_key", text=_t('pref_tripo_key'))
            layout.prop(self, "tripo_proxy_url", text=_t('pref_proxy'))
            layout.operator("wm.url_open", text=_t('pref_btn_tripo')).url = "https://platform.tripo3d.ai"
        elif self.api_provider == 'HUNYUAN':
            box = layout.box()
            box.label(text=_t('pref_hunyuan_note'), icon='INFO')
            box.prop(self, "hunyuan_secret_id")
            box.prop(self, "hunyuan_secret_key")
            box.operator("wm.url_open", text=_t('pref_btn_tencent')).url = "https://console.cloud.tencent.com/cam/capi"
        else:
            layout.prop(self, "meshy_api_key")
            layout.operator("wm.url_open", text=_t('pref_btn_meshy')).url = "https://meshy.ai"


# ---------- Scene Properties ----------

class AIM_Props(PropertyGroup):
    template: EnumProperty(
        name="模板",
        description="选一个预设模板会自动填进 prompt；选『自定义』则保留你手动输入的内容",
        items=_template_items,  # 动态 items：随语言切换
        update=_on_template_change,
    )
    prompt: StringProperty(
        name="Prompt",
        description="描述你想生成的模型，例如：a chinese teapot, ceramic, blue and white",
        default="",
    )
    status: StringProperty(
        name="Status",
        default="",  # 空字符串 → Panel.draw 时按当前语言显示 idle 文案
    )
    progress: IntProperty(
        name="Progress",
        description="生成进度 0-100",
        default=0,
        min=0,
        max=100,
    )
    error_hint: StringProperty(
        name="Error Hint",
        description="最近一次错误的修复建议",
        default="",
    )

    # ----- 生成参数（Day 11）-----
    face_limit: IntProperty(
        name="多边形上限",
        description="模型面数上限。游戏资产 5k-15k，影视/打印 30k+",
        default=10000,
        min=1000,
        max=100000,
        soft_min=2000,
        soft_max=50000,
        step=1000,
    )

    style: EnumProperty(
        name="风格",
        description="Tripo3D 风格滤镜；选『默认』不附加",
        items=[
            ('NONE', "默认（无滤镜）", "保留 prompt 原生风格"),
            ('object:clay', "粘土", "黏土质感，柔和"),
            ('object:steampunk', "蒸汽朋克", "齿轮、金属、维多利亚风"),
            ('gold', "黄金", "金属色 / 高反光"),
            ('ancient_bronze', "古铜", "做旧的青铜质感，国风/文物友好"),
            ('person:person2cartoon', "卡通化（人物）", "把写实人物转为卡通；仅人物 prompt 有效"),
        ],
        default='NONE',
    )

    material_mode: EnumProperty(
        name="材质",
        description="贴图与材质生成方式",
        items=[
            ('NONE', "无贴图（low poly）", "只出网格，跑得快、文件小，适合 stylized / 后期手绘"),
            ('BASIC', "基础贴图", "Diffuse 贴图，不含法线/粗糙度"),
            ('PBR', "PBR 物理材质", "完整 PBR（推荐）：BaseColor + Normal + Roughness + Metallic"),
        ],
        default='PBR',
    )


# ---------- History storage (JSON in user config dir, persists across .blend files) ----------

_HISTORY = []  # list[dict], newest first
HISTORY_CAP = 50  # 最多保留多少条
HISTORY_SHOW = 10  # 面板里展示几条


def _history_path():
    cfg = bpy.utils.user_resource('CONFIG')
    return os.path.join(cfg, 'ai_mesh_maker', 'history.json')


def _load_history():
    global _HISTORY
    p = _history_path()
    if not os.path.exists(p):
        _HISTORY = []
        return
    try:
        with open(p, 'r', encoding='utf-8') as f:
            _HISTORY = json.load(f) or []
    except Exception as e:
        print(f"[AI Mesh] history load failed: {e}")
        _HISTORY = []


def _save_history():
    p = _history_path()
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(_HISTORY[:HISTORY_CAP], f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[AI Mesh] history save failed: {e}")


def _record_history(entry):
    _HISTORY.insert(0, entry)
    if len(_HISTORY) > HISTORY_CAP:
        del _HISTORY[HISTORY_CAP:]
    _save_history()


# ---------- Polling state (module-level, one job at a time for MVP) ----------

_active_poll = {
    'task_id': None,
    'api_key': None,
    'proxy_url': None,
    'prompt': None,
    'retries': 0,
}

MAX_RETRIES = 3


def _finalize_task(status, glb_path=''):
    """终态收尾：把当前 active_poll 写入历史 + 清空状态。status='success' | 'failed'"""
    entry = {
        'prompt': _active_poll.get('prompt', ''),
        'task_id': _active_poll.get('task_id', ''),
        'created_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'status': status,
        'glb_path': glb_path,
        'provider': _active_poll.get('provider', 'TRIPO'),
        'face_limit': _active_poll.get('face_limit', 10000),
        'style': _active_poll.get('style', 'NONE'),
        'material_mode': _active_poll.get('material_mode', 'PBR'),
    }
    try:
        _record_history(entry)
    except Exception as e:
        print(f"[AI Mesh] record history failed: {e}")
    _active_poll['task_id'] = None


def _poll_callback():
    """bpy.app.timers callback. Return seconds for next call, or None to stop."""
    task_id = _active_poll['task_id']
    if not task_id:
        return None

    scene = bpy.context.scene
    props = scene.aim_props if hasattr(scene, 'aim_props') else None

    try:
        resp = query_tripo_task(
            _active_poll['api_key'],
            task_id,
            proxy_url=_active_poll['proxy_url'],
        )
        _active_poll['retries'] = 0  # 成功一次就清零
    except Exception as e:
        title_key, hint, retryable = classify_error(e)
        title = _t(title_key)
        _active_poll['retries'] = _active_poll.get('retries', 0) + 1
        retries = _active_poll['retries']
        print(f"[AI Mesh] poll error ({retries}/{MAX_RETRIES}): {e}")
        if retryable and retries < MAX_RETRIES:
            if props:
                props.status = _t('status_retry', title, retries, MAX_RETRIES)
                props.error_hint = hint
            return 5.0
        if props:
            props.status = _t('status_err', title)
            props.error_hint = hint
        _finalize_task('failed')
        return None

    if resp.get('code') != 0:
        msg = resp.get('message') or str(resp)
        full = f"code={resp.get('code')} {msg}"
        title_key, hint, _ = classify_error(full)
        if props:
            props.status = _t('status_err', _t(title_key))
            props.error_hint = hint
        print("[AI Mesh] poll response:", resp)
        _finalize_task('failed')
        return None

    data = resp.get('data', {})
    status = data.get('status', 'unknown')

    if status in ('queued', 'running', 'pending'):
        pct = normalize_progress(data.get('progress'))
        if status == 'queued' and pct == 0:
            label = _t('status_queued')
        elif status == 'running':
            label = _t('status_running')
        else:
            label = status
        if props:
            props.progress = pct
            props.status = label
        return 3.0

    if status == 'success':
        if props:
            props.progress = 100
        glb_url = extract_glb_url(data)
        if not glb_url:
            if props:
                props.status = _t('status_no_glb')
            print("[AI Mesh] success but no glb url. Full data:", json.dumps(data, indent=2))
            _finalize_task('failed')
            return None

        dest = os.path.join(tempfile.gettempdir(), f"aimesh_{task_id[:8]}.glb")
        imported_ok = False
        try:
            _download(glb_url, dest, proxy_url=_active_poll['proxy_url'])
            bpy.ops.import_scene.gltf(filepath=dest)
            obj = bpy.context.active_object
            if obj:
                prompt = _active_poll.get('prompt') or ''
                obj.name = f"AIMesh_{prompt[:20]}"
            if props:
                props.status = _t('status_imported', (_active_poll.get('prompt') or '')[:30])
            imported_ok = True
        except Exception as e:
            if props:
                props.status = _t('status_import_fail', e)
            print("[AI Mesh] import error:", e)

        _finalize_task('success' if imported_ok else 'failed', glb_path=dest)
        return None

    # failed / cancelled / banned / expired / unknown
    if props:
        props.progress = 0
        props.status = _t('status_terminal', status)
    print("[AI Mesh] terminal status:", status, "data:", data)
    _finalize_task('failed')
    return None


# ---------- Operator: Generate ----------

class AIM_OT_Generate(Operator):
    bl_idname = "aim.generate"
    bl_label = "生成模型"
    bl_description = "调用 AI API 生成 3D 模型并导入场景"

    def execute(self, context):
        props = context.scene.aim_props
        prefs = context.preferences.addons[__name__].preferences

        if not props.prompt.strip():
            self.report({'ERROR'}, "请输入 prompt")
            return {'CANCELLED'}

        if prefs.api_provider != 'TRIPO':
            self.report({'WARNING'}, f"{prefs.api_provider} 集成在 Week 2-3 上线，先选 Tripo3D")
            return {'CANCELLED'}

        if not prefs.tripo_api_key:
            self.report({'ERROR'}, "请先在 Preferences 填 Tripo3D API Key")
            return {'CANCELLED'}

        if _active_poll['task_id']:
            self.report({'WARNING'}, "已有任务在跑，请等当前任务完成")
            return {'CANCELLED'}

        proxy = prefs.tripo_proxy_url or None

        # material_mode → (texture, pbr) 映射
        mode = props.material_mode
        if mode == 'NONE':
            texture, pbr = False, False
        elif mode == 'BASIC':
            texture, pbr = True, False
        else:  # PBR
            texture, pbr = True, True

        try:
            task_id = submit_tripo_task(
                prefs.tripo_api_key,
                props.prompt,
                proxy_url=proxy,
                face_limit=props.face_limit,
                style=props.style,
                texture=texture,
                pbr=pbr,
            )
        except Exception as e:
            title_key, hint, _ = classify_error(e)
            title = _t(title_key)
            self.report({'ERROR'}, f"{title}: {hint}")
            props.status = _t('status_err', title)
            props.error_hint = hint
            print(f"[AI Mesh] submit error: {e}")
            return {'CANCELLED'}

        _active_poll.update({
            'task_id': task_id,
            'api_key': prefs.tripo_api_key,
            'proxy_url': proxy,
            'prompt': props.prompt,
            'retries': 0,
            # Day 12: 这些会跟着 task 一起进历史记录
            'face_limit': props.face_limit,
            'style': props.style,
            'material_mode': props.material_mode,
            'provider': prefs.api_provider,
        })

        props.progress = 0
        props.status = _t('status_submitted', task_id[:8])
        props.error_hint = ""
        bpy.app.timers.register(_poll_callback, first_interval=3.0)
        self.report({'INFO'}, f"task submitted: {task_id[:8]}")
        return {'FINISHED'}


# ---------- Operator: Regenerate (Day 13) ----------

class AIM_OT_Regenerate(Operator):
    bl_idname = "aim.regenerate"
    bl_label = "重新生成"
    bl_description = "用最近一次的 prompt 和参数再跑一次（AI 3D 有随机性，多试几次常出好结果）"

    @classmethod
    def poll(cls, context):
        return bool(_HISTORY) and not _active_poll['task_id']

    def execute(self, context):
        if not _HISTORY:
            self.report({'ERROR'}, "暂无历史记录")
            return {'CANCELLED'}
        if _active_poll['task_id']:
            self.report({'WARNING'}, "已有任务在跑，请等当前任务完成")
            return {'CANCELLED'}

        last = _HISTORY[0]
        props = context.scene.aim_props
        props.template = 'CUSTOM'  # 避免 template 回调反过来覆写
        props.prompt = last.get('prompt', '')
        props.face_limit = last.get('face_limit', 10000)
        try:
            props.style = last.get('style', 'NONE')
        except TypeError:
            props.style = 'NONE'
        try:
            props.material_mode = last.get('material_mode', 'PBR')
        except TypeError:
            props.material_mode = 'PBR'

        return bpy.ops.aim.generate('EXEC_DEFAULT')


# ---------- Operator: Export active object (Day 13) ----------

class AIM_OT_ExportActive(Operator, ExportHelper):
    bl_idname = "aim.export_active"
    bl_label = "导出 .glb"
    bl_description = "把当前选中的物体导出为 .glb 文件（包含网格 + 材质）"

    filename_ext = ".glb"
    filter_glob: StringProperty(default="*.glb", options={'HIDDEN'})

    @classmethod
    def poll(cls, context):
        return context.active_object is not None

    def invoke(self, context, event):
        obj = context.active_object
        if obj:
            safe = "".join(c for c in obj.name if c.isalnum() or c in '_-') or "AIMesh"
            self.filepath = f"{safe}.glb"
        return super().invoke(context, event)

    def execute(self, context):
        if not self.filepath:
            self.report({'ERROR'}, "请选择保存路径")
            return {'CANCELLED'}

        try:
            bpy.ops.export_scene.gltf(
                filepath=self.filepath,
                export_format='GLB',
                use_selection=True,
            )
        except Exception as e:
            self.report({'ERROR'}, f"导出失败: {e}")
            return {'CANCELLED'}

        self.report({'INFO'}, f"已导出: {os.path.basename(self.filepath)}")
        return {'FINISHED'}


# ---------- Operators: History ----------

class AIM_OT_HistoryLoad(Operator):
    bl_idname = "aim.history_load"
    bl_label = "载入参数"
    bl_description = "把这条历史记录的 prompt 和参数填回输入框（方便微调后重新生成）"
    bl_options = {'INTERNAL'}

    index: IntProperty()

    def execute(self, context):
        if self.index < 0 or self.index >= len(_HISTORY):
            self.report({'ERROR'}, "历史记录不存在")
            return {'CANCELLED'}

        entry = _HISTORY[self.index]
        props = context.scene.aim_props
        props.template = 'CUSTOM'  # 先切自定义，避免 template 回调覆盖
        props.prompt = entry.get('prompt', '')
        props.face_limit = entry.get('face_limit', 10000)
        try:
            props.style = entry.get('style', 'NONE')
        except TypeError:
            props.style = 'NONE'  # 老条目里 style 标识符若已废弃
        try:
            props.material_mode = entry.get('material_mode', 'PBR')
        except TypeError:
            props.material_mode = 'PBR'

        self.report({'INFO'}, f"已载入: {entry.get('prompt', '')[:30]}")
        return {'FINISHED'}


class AIM_OT_HistoryReimport(Operator):
    bl_idname = "aim.history_reimport"
    bl_label = "重新导入"
    bl_description = "从缓存的 .glb 文件直接导入，不调用 API（免费）"
    bl_options = {'INTERNAL'}

    index: IntProperty()

    def execute(self, context):
        if self.index < 0 or self.index >= len(_HISTORY):
            self.report({'ERROR'}, "历史记录不存在")
            return {'CANCELLED'}

        entry = _HISTORY[self.index]
        path = entry.get('glb_path', '')
        if not path or not os.path.exists(path):
            self.report({'ERROR'}, "缓存文件已被系统清理，请重新生成")
            return {'CANCELLED'}

        try:
            bpy.ops.import_scene.gltf(filepath=path)
            obj = context.active_object
            if obj:
                obj.name = f"AIMesh_{entry.get('prompt', '')[:20]}"
        except Exception as e:
            self.report({'ERROR'}, f"导入失败: {e}")
            return {'CANCELLED'}

        self.report({'INFO'}, "已从缓存导入")
        return {'FINISHED'}


class AIM_OT_HistoryClear(Operator):
    bl_idname = "aim.history_clear"
    bl_label = "清空历史"
    bl_description = "删除所有历史记录（不会删除场景里已导入的模型，也不会删除缓存的 .glb 文件）"
    bl_options = {'INTERNAL'}

    def invoke(self, context, event):
        # 二次确认
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        n = len(_HISTORY)
        _HISTORY.clear()
        _save_history()
        self.report({'INFO'}, f"已清空 {n} 条历史")
        return {'FINISHED'}


# ---------- UI Panel ----------

class AIM_PT_Main(Panel):
    bl_label = "AI Mesh Maker"
    bl_idname = "AIM_PT_main"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "AI Mesh"

    def draw(self, context):
        layout = self.layout
        props = context.scene.aim_props
        prefs = context.preferences.addons[__name__].preferences

        layout.label(text=_t('step1_template'))
        layout.prop(props, "template", text="")

        layout.label(text=_t('step2_prompt'))
        layout.prop(props, "prompt", text="")

        row = layout.row()
        row.scale_y = 1.5
        row.operator("aim.generate", text=_t('btn_generate'), icon='MESH_CUBE')

        action_row = layout.row(align=True)
        action_row.operator("aim.regenerate", text=_t('btn_regenerate'))
        action_row.operator("aim.export_active", text=_t('btn_export'))

        layout.separator()
        status_text = props.status or _t('status_idle')
        layout.label(text=f"{_t('label_status_prefix')} {status_text}")

        if _active_poll['task_id'] or props.progress > 0:
            bar = make_progress_bar(props.progress)
            layout.label(text=f"{bar}  {props.progress}%")

        if props.error_hint:
            hint_box = layout.box()
            hint_box.label(text=_t('fix_hint_header'), icon='INFO')
            hint_box.label(text=props.error_hint)

        box = layout.box()
        box.label(text=_t('provider_line', prefs.api_provider), icon='URL')
        if prefs.api_provider == 'TRIPO' and prefs.tripo_proxy_url:
            box.label(text=_t('proxy_line', prefs.tripo_proxy_url), icon='WORLD')


class AIM_PT_Params(Panel):
    bl_label = "⚙️ 参数（可选）"
    bl_idname = "AIM_PT_params"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "AI Mesh"
    bl_parent_id = "AIM_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        props = context.scene.aim_props

        layout.prop(props, "face_limit")
        layout.prop(props, "style")
        layout.prop(props, "material_mode")

        # 当前面数对应的提示
        n = props.face_limit
        if n <= 5000:
            hint = "低面：移动 / 网页 / VR"
        elif n <= 15000:
            hint = "中面：通用游戏资产（推荐）"
        elif n <= 30000:
            hint = "高面：主角 / 近景"
        else:
            hint = "超高面：影视 / 3D 打印"
        layout.label(text=f"💡 {hint}", icon='INFO')


class AIM_PT_History(Panel):
    bl_label = "📜 历史记录"
    bl_idname = "AIM_PT_history"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "AI Mesh"
    bl_parent_id = "AIM_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout

        if not _HISTORY:
            layout.label(text="暂无记录")
            layout.label(text="生成第一个模型后会出现在这里", icon='INFO')
            return

        layout.label(text=f"共 {len(_HISTORY)} 条，展示最近 {min(len(_HISTORY), HISTORY_SHOW)} 条：")

        for i, entry in enumerate(_HISTORY[:HISTORY_SHOW]):
            status = entry.get('status', '')
            icon = 'CHECKMARK' if status == 'success' else 'ERROR' if status == 'failed' else 'QUESTION'

            box = layout.box()
            row = box.row()
            row.label(text=entry.get('prompt', '')[:36] or '(无 prompt)', icon=icon)

            # 时间戳剪到 "MM-DD HH:MM"
            ts = entry.get('created_at', '')
            ts_short = ts[5:16].replace('T', ' ') if ts else ''
            meta_row = box.row()
            meta_row.scale_y = 0.7
            meta_row.label(text=f"{ts_short}  ·  {entry.get('provider', '?')}  ·  {entry.get('face_limit', '?')} 面")

            btn_row = box.row(align=True)
            op_load = btn_row.operator('aim.history_load', text="↻ 载入参数")
            op_load.index = i

            # 只有 success + 缓存文件还在时才显示重新导入
            glb = entry.get('glb_path', '')
            if status == 'success' and glb and os.path.exists(glb):
                op_re = btn_row.operator('aim.history_reimport', text="📥 重新导入")
                op_re.index = i

        layout.separator()
        layout.operator('aim.history_clear', text="🗑️ 清空全部", icon='TRASH')


# ---------- Register ----------

classes = (
    AIM_Preferences,
    AIM_Props,
    AIM_OT_Generate,
    AIM_OT_Regenerate,
    AIM_OT_ExportActive,
    AIM_OT_HistoryLoad,
    AIM_OT_HistoryReimport,
    AIM_OT_HistoryClear,
    AIM_PT_Main,
    AIM_PT_Params,
    AIM_PT_History,
)


def register():
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.aim_props = PointerProperty(type=AIM_Props)
    _load_history()


def unregister():
    del bpy.types.Scene.aim_props
    for c in reversed(classes):
        bpy.utils.unregister_class(c)


if __name__ == "__main__":
    register()
