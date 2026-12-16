import re, os, sys

INPUT_FILE = "te.txt"
OUTPUT_DIR = "split_files"

if not os.path.exists(INPUT_FILE):
    print(f"❌ Not found: {INPUT_FILE}")
    print(f"   Working dir: {os.getcwd()}")
    print(f"   Files here : {os.listdir('.')}")
    sys.exit(1)

with open(INPUT_FILE, "r", encoding="utf-8") as f:
    content = f.read()

# ---------- 1. Diagnose ----------
opens  = len(re.findall(r"<details\b[^>]*>", content, re.IGNORECASE))
closes = len(re.findall(r"</details\s*>", content, re.IGNORECASE))
print(f"<details> opens  : {opens}")
print(f"</details> closes: {closes}")

if opens != closes:
    print("⚠️  UNBALANCED — file is truncated / has missing tags")
    if opens > closes:
        content += "\n" + "</details>\n" * (opens - closes)
        print(f"   → auto-appended {opens - closes} closing </details> at end")
    else:
        print(f"   → {closes - opens} extra closing tags (will be tolerated)")

lines = content.splitlines(keepends=True)

# ---------- 2. Tier 1: split at top-level <details> and headings ----------
chunks  = []
current = []
depth   = 0

for line in lines:
    s     = line.strip()
    low   = s.lower()
    is_open  = bool(re.match(r"^<details\b", low))
    is_close = bool(re.match(r"^</details\s*>", low))
    is_head  = (depth == 0 and re.match(r"^#{1,3}\s+", s))
    is_top   = is_open and depth == 0

    if (is_top or is_head) and current and any(l.strip() for l in current):
        chunks.append(current)
        current = []

    current.append(line)
    if is_open:  depth += 1
    if is_close: depth = max(0, depth - 1)

if current and any(l.strip() for l in current):
    chunks.append(current)

# ---------- 3. Tier 2: split any oversized chunk at --- separators ----------
final = []
for ch in chunks:
    if len(ch) > 800:                       # big blob → break further
        sub, cur = [], []
        for ln in ch:
            if re.match(r"^-{3,}\s*$", ln) and len(cur) > 200:
                sub.append(cur); cur = []
            cur.append(ln)
        if cur: sub.append(cur)
        final.extend(sub)
    else:
        final.append(ch)

# ---------- 4. Write ----------
os.makedirs(OUTPUT_DIR, exist_ok=True)
for i, ch in enumerate(final, 1):
    # name from first heading
    name = None
    for ln in ch:
        m = re.match(r"^#{1,6}\s+(.+)", ln.strip())
        if m:
            name = re.sub(r"[^a-zA-Z0-9_\-]", "_", m.group(1))[:40].strip("_")
            break
    # else from first <summary>
    if not name:
        for ln in ch:
            m = re.search(r"<summary>(.+)", ln, re.IGNORECASE)
            if m:
                t = re.sub(r"<[^>]+>", "", m.group(1)).strip()
                name = re.sub(r"[^a-zA-Z0-9_\-]", "_", t)[:40].strip("_")
                break
    if not name:
        name = "section"

    fname = f"{i:02d}_{name}.md"
    with open(os.path.join(OUTPUT_DIR, fname), "w", encoding="utf-8") as f:
        f.writelines(ch)
    print(f"✅ {fname}  ({len(ch)} lines)")

print(f"\n📁 {len(final)} files written to '{OUTPUT_DIR}/'")