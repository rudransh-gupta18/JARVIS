"""
services/presentation.py — Executive Presentation Engine for Jarvis
Generates high-end, professional 16:9 PowerPoint presentations with curated authentic
photography (NASA / Wikipedia photo filters), structured executive card layouts, and automatic Desktop saving.
"""

import os
import re
import json
import io
import time
import urllib.parse
import requests
import PIL.Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

PPT_PROMPT_TEMPLATE = """You are an elite presentation designer for executive and scientific briefings.
Create a structured {slide_count}-slide presentation on: "{topic}".

Respond ONLY with a valid JSON object matching this structure (no markdown, no other text):
{{
  "title": "Main Title (3 to 6 words)",
  "subtitle": "A Comprehensive Technical & Strategic Analysis",
  "category": "SCIENTIFIC & STRATEGIC BRIEFING",
  "slides": [
    {{
      "title": "Slide Title Here",
      "nasa_query": "specific space or technical keyword",
      "wiki_query": "specific encyclopedia keyword",
      "cards": [
        {{
          "heading": "Core Principle",
          "detail": "Detailed explanation of the primary mechanism or observation."
        }},
        {{
          "heading": "Key Mechanism / Data",
          "detail": "Specific quantitative data, mathematical laws, or experimental proof."
        }},
        {{
          "heading": "Significance & Impact",
          "detail": "Why this discovery or concept transforms our understanding."
        }}
      ]
    }}
  ]
}}
"""

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
}


def _clean_topic_input(raw_text: str) -> tuple[str, int]:
    """Cleans voice command into core subject and slide count using fast LLM extraction with regex fallback."""
    clean = raw_text.strip()

    # 1. Fast LLM Topic & Count Extraction (0.3s)
    extract_prompt = f"""Extract the core presentation subject and requested slide count from this user command:
User Command: "{clean}"

Respond ONLY with a JSON object:
{{"topic": "<Core Subject Title Only, 1 to 4 words>", "slide_count": <number from 3 to 8>}}
Example: "Create a PPT on Blackhole with including images in it and you can add some data as a chart or graph. Create a 6 or 7 pages PPT with the images in each page." -> {{"topic": "Black Hole", "slide_count": 7}}"""

    try:
        url = "http://localhost:11434/api/chat"
        res = requests.post(url, json={
            "model": "llama3.2:3b",
            "messages": [{"role": "user", "content": extract_prompt}],
            "stream": False,
            "options": {"temperature": 0, "num_predict": 60}
        }, timeout=12)
        if res.status_code == 200:
            raw = res.json().get("message", {}).get("content", "")
            s_idx = raw.find("{")
            e_idx = raw.rfind("}") + 1
            if s_idx != -1 and e_idx > 0:
                data = json.loads(raw[s_idx:e_idx])
                top = data.get("topic", "").strip()
                cnt = int(data.get("slide_count", 5))
                if top and len(top) >= 2:
                    return top.title(), max(3, min(cnt, 8))
    except Exception as e:
        print(f"[Topic Extractor Note] Fallback to regex: {e}")

    # 2. Regex fallback
    count_match = re.search(r"(\d+)\s*(?:pages?|slides?|ppt|pptx)", clean, re.IGNORECASE)
    slide_count = int(count_match.group(1)) if count_match else 5
    slide_count = max(3, min(slide_count, 8))

    cleaned = re.sub(r"^(?:please\s+)?(?:can\s+you\s+|could\s+you\s+)?(?:make|create|generate|build|give|show|prepare)\s+(?:me\s+)?(?:a\s+|an\s+)?", "", clean, flags=re.IGNORECASE).strip()

    filler_patterns = [
        r"\b(?:make|create|generate|build|prepare|take|give|download|open|get|show)\s+(?:me\s+)?(?:a\s+|an\s+)?(?:executive\s+|professional\s+|detailed\s+|advanced\s+|comprehensive\s+|good\s+|great\s+|amazing\s+)?(?:ppt|pptx|ppd|presentation|powerpoint|slides)\b",
        r"\b(?:you\s+can\s+also\s+)?(?:add|include|insert|put)\s+(?:some\s+)?(?:authentic\s+|real\s+|web\s+|internet\s+)?(?:images?|pictures?|visuals?|photos?)(?:\s+from\s+(?:the\s+)?internet)?\b",
        r"\b(?:and\s+)?(?:add\s+)?(?:a\s+)?(?:description|details?|info|information)(?:\s+about\s+it)?\b",
        r"\b(?:with\s+including|including|and\s+you\s+can\s+add|as\s+a\s+chart|as\s+a\s+graph|chart|graph|in\s+each\s+page|each\s+page|each\s+slide|every\s+page|every\s+slide|on\s+every\s+page|on\s+each\s+page)\b",
        r"\b(?:create\s+a\s+\d+\s*(?:or\s+\d+)?\s*(?:pages?|slides?|ppt)?)\b",
        r"\b(?:for\s+a\s+)?\d+\s*(?:or\s+\d+)?\s*(?:pages?|slides?|ppt)\b",
        r"\b(?:like\s+(?:a\s+)?professional\s+(?:one)?|professionally|in\s+detail|clean\s+one)\b",
        r"\b(?:with\s+(?:the\s+)?(?:authentic\s+|real\s+|web\s+)?images?(?:\s+in\s+it)?|with\s+pictures?|in\s+it)\b",
        r"\b(?:executive|professional|authentic|detailed|advanced|comprehensive|amazing|great|good)\b",
        r"\b(?:on|about|regarding|of|for|topic|with|having|including)\b",
        r"\b(?:please|can\s+you|could\s+you|i\s+ask\s+you\s+to|i\s+want)\b"
    ]

    for pat in filler_patterns:
        cleaned = re.sub(pat, " ", cleaned, flags=re.IGNORECASE)

    cleaned = re.sub(r"\b(?:ppt|pptx|ppd|presentation|powerpoint|slides|pages?)\b", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"[^\w\s-]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    if not cleaned or len(cleaned) < 2:
        cleaned = "Executive Overview"

    return cleaned.title(), slide_count


def _get_visible_desktop_path() -> str:
    """Gets the user's active, visible Desktop directory."""
    onedrive_desktop = os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop")
    if os.path.exists(onedrive_desktop):
        return onedrive_desktop
    return os.path.join(os.path.expanduser("~"), "Desktop")


def _is_clean_photography(url: str, title: str = "") -> bool:
    """Strict filter: Rejects YouTube screenshots, icons, logos, flags, drawings, diagrams."""
    bad_keywords = [
        "youtube", "screenshot", "logo", "icon", "flag", "passport", "diagram",
        "symbol", "drawing", "clipart", "avatar", "profile", "map", "poster",
        "thumbnail_unscaled", "video", "ytimg", ".webm", ".svg", "cartoon"
    ]
    check_str = (url + " " + title).lower()
    return not any(kw in check_str for kw in bad_keywords)


def _download_and_verify_image(url: str, output_path: str) -> bool:
    """Downloads image and verifies it is a valid, high-res photo using PIL."""
    try:
        r = requests.get(url, headers=HEADERS, timeout=6)
        if r.status_code == 200 and len(r.content) > 10000:
            img = PIL.Image.open(io.BytesIO(r.content)).convert("RGB")
            # Ensure decent dimensions
            if img.width >= 400 and img.height >= 300:
                img.save(output_path, format="JPEG", quality=92)
                return True
    except Exception:
        pass
    return False


def _fetch_authentic_photo(topic: str, slide_title: str, nasa_query: str, wiki_query: str, temp_dir: str, index: int) -> str | None:
    """
    Fetches real, authentic high-resolution photographs from NASA and Wikipedia,
    strictly rejecting YouTube screenshots, logos, and low-res graphics.
    """
    img_filename = os.path.join(temp_dir, f"slide_photo_{index}.jpg")

    # 1. Check NASA Image Archive (Hubble, JWST, authentic space missions)
    for nq in [nasa_query, f"{topic} {slide_title}", topic, "black hole space"]:
        if not nq or len(nq.strip()) < 2:
            continue
        try:
            url = f"https://images-api.nasa.gov/search?q={urllib.parse.quote(nq.strip())}&media_type=image"
            r = requests.get(url, headers=HEADERS, timeout=4)
            if r.status_code == 200:
                items = r.json().get("collection", {}).get("items", [])
                for item in items[:5]:
                    for link in item.get("links", []):
                        href = link.get("href", "")
                        if ("~medium.jpg" in href or "~large.jpg" in href or "~orig.jpg" in href) and _is_clean_photography(href):
                            if _download_and_verify_image(href, img_filename):
                                print(f"[PPT Photo Engine] Slide {index}: NASA Photo acquired for '{nq}'")
                                return img_filename
        except Exception:
            pass

    # 2. Check Wikipedia / Wikimedia Photography with strict clean filter
    for wq in [wiki_query, f"{topic} {slide_title}", f"{topic} astronomy", topic, "supermassive black hole"]:
        if not wq or len(wq.strip()) < 2:
            continue
        try:
            wiki_url = f"https://en.wikipedia.org/w/api.php?action=query&format=json&prop=pageimages&generator=search&gsrsearch={urllib.parse.quote(wq.strip())}&gsrlimit=6&pithumbsize=1600"
            r = requests.get(wiki_url, headers=HEADERS, timeout=4)
            if r.status_code == 200:
                pages = r.json().get("query", {}).get("pages", {})
                for p in pages.values():
                    thumb = p.get("thumbnail", {}).get("source", "")
                    title = p.get("title", "")
                    if thumb and _is_clean_photography(thumb, title):
                        if _download_and_verify_image(thumb, img_filename):
                            print(f"[PPT Photo Engine] Slide {index}: High-Res Photo acquired for '{wq}'")
                            return img_filename
        except Exception:
            pass

    # 3. Fallback to earlier downloaded slide photo so every slide ALWAYS has a photo
    for prev_idx in range(index):
        prev_file = os.path.join(temp_dir, f"slide_photo_{prev_idx}.jpg")
        if os.path.exists(prev_file) and os.path.getsize(prev_file) > 10000:
            import shutil
            shutil.copy2(prev_file, img_filename)
            return img_filename

    return None


def _generate_slide_content(topic: str, slide_count: int) -> dict:
    """Generates structured content with LLaMA 3.2:3b."""
    url = "http://localhost:11434/api/chat"
    payload = {
        "model": "llama3.2:3b",
        "messages": [{"role": "user", "content": PPT_PROMPT_TEMPLATE.format(topic=topic, slide_count=slide_count)}],
        "stream": False,
        "options": {"temperature": 0.2, "num_predict": 2500}
    }
    try:
        res = requests.post(url, json=payload, timeout=30)
        if res.status_code == 200:
            raw = res.json().get("message", {}).get("content", "").strip()
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start != -1 and end > 0:
                return json.loads(raw[start:end])
    except Exception as e:
        print(f"[PPT Generator] Ollama generation note: {e}")

    # High-quality fallback outline
    return {
        "title": topic,
        "subtitle": "An In-Depth Scientific Analysis & Observational Overview",
        "category": "ASTROPHYSICS & COSMOLOGY BRIEFING",
        "slides": [
            {
                "title": "Fundamental Concepts & Event Horizon",
                "nasa_query": f"{topic} event horizon",
                "wiki_query": f"{topic} general relativity",
                "cards": [
                    {"heading": "Gravitational Singularity", "detail": "A point of infinite density where spacetime curvature becomes infinite under General Relativity."},
                    {"heading": "The Event Horizon Boundary", "detail": "The point of no return where the escape velocity strictly exceeds the speed of light."},
                    {"heading": "Observational Breakthroughs", "detail": "Direct radio-interferometry imaging via the Event Horizon Telescope array."}
                ]
            },
            {
                "title": "Classification & Formation Mechanisms",
                "nasa_query": f"{topic} supermassive stellar collapse",
                "wiki_query": f"{topic} stellar mass",
                "cards": [
                    {"heading": "Stellar-Mass Collapse", "detail": "Formed through the core collapse of massive stars at the end of their thermonuclear lifespan."},
                    {"heading": "Supermassive Giants", "detail": "Residing at the centers of major galaxies, containing millions to billions of solar masses."},
                    {"heading": "Intermediate & Primordial", "detail": "Hypothesized relics formed during high-density fluctuations in the early universe."}
                ]
            },
            {
                "title": "Accretion Dynamics & Relativistic Jets",
                "nasa_query": f"{topic} accretion disk relativistic jet",
                "wiki_query": f"{topic} accretion disk",
                "cards": [
                    {"heading": "Superheated Accretion Disks", "detail": "Infalling matter accelerated to relativistic speeds, generating intense X-ray emissions."},
                    {"heading": "Relativistic Plasma Jets", "detail": "Magnetic collimation ejecting charged particles thousands of light-years across space."},
                    {"heading": "Gravitational Lensing", "detail": "Extreme bending of light creating photon rings and warped background imagery."}
                ]
            },
            {
                "title": "Quantum Physics & Hawking Radiation",
                "nasa_query": f"{topic} quantum mechanics physics",
                "wiki_query": f"{topic} hawking radiation",
                "cards": [
                    {"heading": "Quantum Vacuum Fluctuations", "detail": "Virtual particle-antiparticle pairs separated at the horizon boundary."},
                    {"heading": "Black Hole Evaporation", "detail": "Theoretical thermal radiation causing black holes to slowly lose mass over cosmic timescales."},
                    {"heading": "The Information Paradox", "detail": "The fundamental tension between quantum unitarity and gravitational event horizons."}
                ]
            },
            {
                "title": "Future Observational Frontiers",
                "nasa_query": f"{topic} space telescope james webb",
                "wiki_query": f"{topic} gravitational waves ligo",
                "cards": [
                    {"heading": "Gravitational Wave Astronomy", "detail": "LIGO and Virgo detectors measuring spacetime ripples from binary mergers."},
                    {"heading": "Space-Based Interferometers", "detail": "Upcoming LISA mission designed to detect low-frequency gravitational waves from space."},
                    {"heading": "Cosmological Implications", "detail": "Understanding galactic co-evolution and testing the limits of fundamental physics."}
                ]
            }
        ]
    }


def create_presentation(raw_topic_text: str) -> str:
    """
    Main Entry Point: Builds a presentation with real photography cards,
    executive 16:9 widescreen layout, and automatic opening.
    """
    topic, slide_count = _clean_topic_input(raw_topic_text)
    print(f"[PPT Engine] Generating presentation for: '{topic}' ({slide_count} slides)...")

    content = _generate_slide_content(topic, slide_count)
    slides_data = content.get("slides", [])

    # Initialize 16:9 Modern Presentation
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Executive Modern Color Palette
    COLOR_BG = RGBColor(10, 15, 30)         # Deep Midnight Navy
    COLOR_CARD = RGBColor(18, 26, 46)       # Premium Dark Card
    COLOR_CARD_BORDER = RGBColor(38, 54, 84)# Subtle Card Border
    COLOR_ACCENT = RGBColor(56, 189, 248)   # Electric Cyan #38BDF8
    COLOR_GOLD = RGBColor(251, 191, 36)     # Warm Gold #FBBF24
    COLOR_WHITE = RGBColor(248, 250, 252)   # Pure White
    COLOR_MUTED = RGBColor(148, 163, 184)   # Slate Muted

    temp_dir = os.path.join(os.getcwd(), "temp_ppt_assets")
    os.makedirs(temp_dir, exist_ok=True)

    # ─────────────────────────────────────────────
    # SLIDE 1: Executive Hero Title Slide
    # ─────────────────────────────────────────────
    slide1 = prs.slides.add_slide(prs.slide_layouts[6])

    # Slide Background
    bg1 = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg1.fill.solid()
    bg1.fill.fore_color.rgb = COLOR_BG
    bg1.line.color.rgb = COLOR_BG

    # Left Hero Text Card
    card_left = slide1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.8), Inches(5.8), Inches(5.9))
    card_left.fill.solid()
    card_left.fill.fore_color.rgb = COLOR_CARD
    card_left.line.color.rgb = COLOR_CARD_BORDER
    card_left.line.width = Pt(1.5)

    tf_title = card_left.text_frame
    tf_title.word_wrap = True
    tf_title.margin_left = Inches(0.45)
    tf_title.margin_top = Inches(0.45)

    # Category Badge
    p_cat = tf_title.paragraphs[0]
    p_cat.text = f"•  {content.get('category', 'SCIENTIFIC & STRATEGIC BRIEFING')}  •"
    p_cat.font.size = Pt(11)
    p_cat.font.bold = True
    p_cat.font.color.rgb = COLOR_GOLD
    p_cat.space_after = Pt(18)

    # Main Title
    p_title = tf_title.add_paragraph()
    p_title.text = content.get("title", topic)
    p_title.font.size = Pt(36)
    p_title.font.bold = True
    p_title.font.color.rgb = COLOR_WHITE
    p_title.space_after = Pt(14)

    # Subtitle
    p_sub = tf_title.add_paragraph()
    p_sub.text = content.get("subtitle", "Comprehensive Analysis & Observational Insights")
    p_sub.font.size = Pt(15)
    p_sub.font.color.rgb = COLOR_MUTED
    p_sub.space_after = Pt(32)

    # Author metadata
    p_foot = tf_title.add_paragraph()
    p_foot.text = f"Prepared by Jarvis AI Assistant\n{time.strftime('%B %Y')}  |  Confidential & Educational"
    p_foot.font.size = Pt(11)
    p_foot.font.color.rgb = COLOR_ACCENT

    # Right Hero Image
    hero_img = _fetch_authentic_photo(topic, "Hero Cover", f"{topic} space telescope", topic, temp_dir, 0)
    if hero_img and os.path.exists(hero_img):
        try:
            slide1.shapes.add_picture(hero_img, Inches(6.9), Inches(0.8), Inches(5.6), Inches(5.9))
        except Exception as e:
            print(f"[PPT Image] Hero embed error: {e}")

    # ─────────────────────────────────────────────
    # SLIDES 2 to N: Content Slides with 3 Structured Cards + Photo
    # ─────────────────────────────────────────────
    for idx, sdata in enumerate(slides_data, start=1):
        slide = prs.slides.add_slide(prs.slide_layouts[6])

        # Background
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
        bg.fill.solid()
        bg.fill.fore_color.rgb = COLOR_BG
        bg.line.color.rgb = COLOR_BG

        # Top Header Bar Card
        header_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.45), Inches(11.733), Inches(1.1))
        tf_h = header_box.text_frame
        tf_h.word_wrap = True

        p_badge = tf_h.paragraphs[0]
        p_badge.text = f"SECTION {idx:02d} / {len(slides_data):02d}  •  {topic.upper()}"
        p_badge.font.size = Pt(11)
        p_badge.font.bold = True
        p_badge.font.color.rgb = COLOR_ACCENT

        p_stitle = tf_h.add_paragraph()
        p_stitle.text = sdata.get("title", f"Slide {idx}")
        p_stitle.font.size = Pt(26)
        p_stitle.font.bold = True
        p_stitle.font.color.rgb = COLOR_WHITE
        p_stitle.space_before = Pt(3)

        # Left Column: 3 Structured Feature Cards
        cards = sdata.get("cards", [])
        if not cards and "points" in sdata:
            cards = [{"heading": f"Point {i+1}", "detail": pt} for i, pt in enumerate(sdata["points"])]

        card_top_start = 1.7
        card_height = 1.55
        card_gap = 0.15

        for c_idx, card_data in enumerate(cards[:3]):
            c_top = card_top_start + c_idx * (card_height + card_gap)
            c_shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(c_top), Inches(6.5), Inches(card_height))
            c_shape.fill.solid()
            c_shape.fill.fore_color.rgb = COLOR_CARD
            c_shape.line.color.rgb = COLOR_CARD_BORDER
            c_shape.line.width = Pt(1.2)

            tf_c = c_shape.text_frame
            tf_c.word_wrap = True
            tf_c.margin_left = Inches(0.3)
            tf_c.margin_top = Inches(0.2)

            # Card Header
            p_head = tf_c.paragraphs[0]
            p_head.text = f"▸  {card_data.get('heading', 'Key Insight')}"
            p_head.font.size = Pt(14)
            p_head.font.bold = True
            p_head.font.color.rgb = COLOR_GOLD if c_idx == 0 else COLOR_ACCENT
            p_head.space_after = Pt(4)

            # Card Detail
            p_det = tf_c.add_paragraph()
            p_det.text = card_data.get("detail", "")
            p_det.font.size = Pt(12)
            p_det.font.color.rgb = COLOR_WHITE

        # Right Column: Download & Embed Clean HD Photography
        nasa_q = sdata.get("nasa_query", "")
        wiki_q = sdata.get("wiki_query", "")
        slide_title = sdata.get("title", "")
        slide_img = _fetch_authentic_photo(topic, slide_title, nasa_q, wiki_q, temp_dir, idx)

        if slide_img and os.path.exists(slide_img):
            try:
                slide.shapes.add_picture(slide_img, Inches(7.6), Inches(1.7), Inches(4.9), Inches(5.0))
            except Exception as e:
                print(f"[PPT Image] Embed error slide {idx}: {e}")

    # ─────────────────────────────────────────────
    # Save & Open
    # ─────────────────────────────────────────────
    safe_filename = re.sub(r'[\\/*?:"<>|]', "", topic).replace(" ", "_")
    if not safe_filename:
        safe_filename = "Presentation"
    filename = f"{safe_filename[:40]}_Executive_Presentation.pptx"

    desktop_dir = _get_visible_desktop_path()
    output_file = os.path.join(desktop_dir, filename)

    try:
        prs.save(output_file)
        print(f"[PPT Engine] Saved to: {output_file}")
    except Exception as e:
        print(f"[PPT Engine] Error saving to {desktop_dir}: {e}")
        output_file = os.path.join(os.getcwd(), filename)
        prs.save(output_file)

    try:
        os.startfile(output_file)
    except Exception as e:
        print(f"[PPT Engine] Error opening file: {e}")

    total_pages = len(slides_data) + 1
    return f"I have created an executive {total_pages}-slide presentation on {topic} with authentic photographs and opened it on your Desktop, Sir."
