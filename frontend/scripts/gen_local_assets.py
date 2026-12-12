"""Generate local SVG cover/logo assets and replace dead external image URLs.

Run:  python scripts/gen_local_assets.py
Safe to re-run: it is idempotent (URLs replaced once, assets overwritten).
"""
import re
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
COVERS = PUBLIC / "covers"
LOGOS = PUBLIC / "logos"
SRC = ROOT / "src" / "views"

FONT = "'Microsoft YaHei','PingFang SC','Noto Sans SC',sans-serif"

# (slug, chinese title, english subtitle, gradient start, gradient end, theme glyph, category)
BOOKS = [
    ("frontend-engineering", "前端工程师\n面试指南", "FRONTEND ENGINEERING", "#2563EB", "#7C3AED", "</>", "技术面试"),
    ("algorithm", "算法竞赛\n入门经典", "ALGORITHMS", "#7C3AED", "#DB2777", "Σ", "算法"),
    ("system-design", "系统设计\n面试题解析", "SYSTEM DESIGN", "#0891B2", "#2563EB", "☁", "架构"),
    ("java", "Java核心技术\n面试指南", "JAVA CORE", "#EA580C", "#DB2777", "JAVA", "后端"),
    ("product-manager", "产品经理\n面试实战指南", "PRODUCT MANAGER", "#059669", "#0891B2", "PM", "产品"),
    ("frontend-performance", "前端性能优化\n全攻略", "PERFORMANCE", "#0284C7", "#4F46E5", "⚡", "性能"),
    ("python-data", "Python数据分析\n实战", "PYTHON DATA", "#CA8A04", "#EA580C", "Py", "数据"),
    ("react-native", "React Native\n跨平台开发", "REACT NATIVE", "#0891B2", "#6366F1", "RN", "移动端"),
    ("network-security", "网络安全\n基础与实践", "NETWORK SECURITY", "#334155", "#0F766E", "盾", "安全"),
    ("docker", "Docker容器化\n实战", "DOCKER", "#0369A1", "#0E7490", "▤", "DevOps"),
    ("vue3", "Vue3\n实战教程", "VUE 3", "#16A34A", "#0891B2", "V", "前端框架"),
    ("sql", "SQL优化\n实战指南", "SQL TUNING", "#B45309", "#BE123C", "DB", "数据库"),
    ("machine-learning", "机器学习\n入门与实践", "MACHINE LEARNING", "#6D28D9", "#2563EB", "AI", "人工智能"),
    ("uiux", "UI/UX\n设计原则", "UI / UX DESIGN", "#DB2777", "#F59E0B", "✦", "设计"),
    ("aws", "AWS云服务\n实战", "AWS CLOUD", "#EA580C", "#CA8A04", "☁", "云计算"),
]

# (slug, english name, chinese name, brand color, secondary)
COMPANIES = [
    ("bytedance", "ByteDance", "字节跳动", "#325AB4", "#40A9FF"),
    ("alibaba", "Alibaba", "阿里巴巴", "#FF6A00", "#FFB300"),
    ("tencent", "Tencent", "腾讯", "#0052D9", "#00A4FF"),
    ("meituan", "Meituan", "美团", "#FFD100", "#FFB000"),
    ("jd", "JD.com", "京东", "#E1251B", "#FF5C38"),
]


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def cover_svg(title, en, c1, c2, glyph, category):
    lines = title.split("\n")
    title_svg = "".join(
        f'<text x="400" y="{470 + i * 74}" text-anchor="middle" font-family="{FONT}" '
        f'font-size="54" font-weight="700" fill="#FFFFFF">{esc(line)}</text>'
        for i, line in enumerate(lines)
    )
    y0 = 470 + len(lines) * 74
    glyph_size = 150 if len(glyph) > 3 else 190
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800" width="800" height="800" role="img" aria-label="{esc(en)}">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient></defs>
<rect width="800" height="800" fill="url(#g)"/>
<circle cx="700" cy="90" r="190" fill="#FFFFFF" opacity="0.08"/>
<circle cx="90" cy="720" r="150" fill="#FFFFFF" opacity="0.07"/>
<rect x="56" y="56" width="688" height="688" rx="24" fill="none" stroke="#FFFFFF" stroke-opacity="0.28" stroke-width="2"/>
<text x="400" y="230" text-anchor="middle" font-family="Arial,sans-serif" font-size="{glyph_size}" font-weight="800" fill="#FFFFFF" opacity="0.92">{esc(glyph)}</text>
<text x="400" y="322" text-anchor="middle" font-family="Arial,sans-serif" font-size="24" letter-spacing="6" fill="#FFFFFF" opacity="0.85">{esc(en)}</text>
{title_svg}
<text x="400" y="{y0 + 26}" text-anchor="middle" font-family="{FONT}" font-size="24" fill="#FFFFFF" opacity="0.8">{esc(category)}</text>
<line x1="320" y1="{y0 + 62}" x2="480" y2="{y0 + 62}" stroke="#FFFFFF" stroke-opacity="0.5" stroke-width="3"/>
</svg>'''


def logo_svg(en, zh, c1, c2):
    initial = en[0].upper()
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" width="400" height="400" role="img" aria-label="{esc(en)}">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient></defs>
<rect width="400" height="400" rx="24" fill="#FFFFFF"/>
<rect x="12" y="12" width="376" height="376" rx="18" fill="url(#g)"/>
<circle cx="200" cy="150" r="72" fill="#FFFFFF" opacity="0.18"/>
<text x="200" y="178" text-anchor="middle" font-family="Arial,sans-serif" font-size="96" font-weight="800" fill="#FFFFFF">{esc(initial)}</text>
<text x="200" y="292" text-anchor="middle" font-family="Arial,sans-serif" font-size="38" font-weight="700" fill="#FFFFFF">{esc(en)}</text>
<text x="200" y="334" text-anchor="middle" font-family="{FONT}" font-size="26" fill="#FFFFFF" opacity="0.9">{esc(zh)}</text>
</svg>'''


def main():
    COVERS.mkdir(parents=True, exist_ok=True)
    LOGOS.mkdir(parents=True, exist_ok=True)
    prompt_to_path = {}

    for slug, title, en, c1, c2, glyph, cat in BOOKS:
        (COVERS / f"{slug}.svg").write_text(cover_svg(title, en, c1, c2, glyph, cat), encoding="utf-8")
    for slug, en, zh, c1, c2 in COMPANIES:
        (LOGOS / f"{slug}.svg").write_text(logo_svg(en, zh, c1, c2), encoding="utf-8")

    # Map each original URL prompt to a local file, keyed by distinctive keyword order.
    # Order matters: match the most specific prompt first.
    book_keys = [
        ("front end engineering", "frontend-engineering"),
        ("algorithm book", "algorithm"),
        ("system design", "system-design"),
        ("Java programming", "java"),
        ("product manager", "product-manager"),
        ("performance optimization", "frontend-performance"),
        ("Python data", "python-data"),
        ("React Native", "react-native"),
        ("network security", "network-security"),
        ("Docker containerization", "docker"),
        ("Vue3 tutorial", "vue3"),
        ("SQL optimization", "sql"),
        ("machine learning", "machine-learning"),
        ("UI UX design", "uiux"),
        ("AWS cloud", "aws"),
    ]
    company_keys = [
        ("ByteDance", "bytedance"),
        ("Alibaba", "alibaba"),
        ("Tencent", "tencent"),
        ("Meituan", "meituan"),
        ("JD.com", "jd"),
    ]

    def local_url(prompt, filename, folder):
        return f"/{folder}/{filename}.svg"

    changed = {}
    for fname in ("Knowledge.vue", "Matching.vue"):
        path = SRC / fname
        text = path.read_text(encoding="utf-8")

        def repl(m):
            url = m.group(0)
            prompt = urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("prompt", [""])[0]
            for key, slug in (book_keys if fname == "Knowledge.vue" else company_keys):
                if key.lower() in prompt.lower():
                    folder = "covers" if fname == "Knowledge.vue" else "logos"
                    prompt_to_path[prompt] = local_url(prompt, slug, folder)
                    return f"'{prompt_to_path[prompt]}'"
            print(f"  [WARN] unmatched prompt: {prompt}")
            return f"'{url}'"

        new_text, n = re.subn(r"'https://trae-api-cn\.mchost\.guru[^']+'", repl, text)
        if n:
            path.write_text(new_text, encoding="utf-8")
        changed[fname] = n

    # index.html title + favicon
    idx = ROOT / "index.html"
    html = idx.read_text(encoding="utf-8")
    html = html.replace('<link rel="icon" type="image/svg+xml" href="/vite.svg" />',
                        '<link rel="icon" type="image/svg+xml" href="/favicon.svg" />')
    html = re.sub(r"<title>.*?</title>", "<title>面面俱到 · AI 智能面试平台</title>", html)
    idx.write_text(html, encoding="utf-8")
    (PUBLIC / "favicon.svg").write_text(
        '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="16" fill="#4F46E5"/><text x="32" y="44" text-anchor="middle" font-family="sans-serif" font-size="38" font-weight="700" fill="#fff">面</text></svg>''',
        encoding="utf-8",
    )

    print("Generated:", len(BOOKS), "covers +", len(COMPANIES), "logos + 1 favicon")
    print("Replaced:", changed)


if __name__ == "__main__":
    main()
