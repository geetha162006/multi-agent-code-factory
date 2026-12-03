import hashlib, re, uuid
from pathlib import Path
from app.schemas import BRDSection, ParsedBRD

HEADING = re.compile(r"^(#{1,4})\s+(.+?)\s*$")

def parse_brd(path: str | Path) -> ParsedBRD:
    path = Path(path)
    if path.suffix.lower() not in {".md", ".txt"}:
        raise ValueError("BRD must be a .md or .txt file.")
    raw = path.read_bytes()
    try:
        content = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("BRD must be valid UTF-8.") from exc
    if not content.strip():
        raise ValueError("BRD file is empty.")
    words = len(content.split())
    if words > 3000:
        raise ValueError(f"BRD has {words} words; maximum is 3000.")
    lines = content.splitlines()
    sections = []
    stack = []
    current = None
    for i, line in enumerate(lines, 1):
        match = HEADING.match(line)
        if match:
            if current:
                current["end_line"] = i - 1
                current["text"] = "\n".join(lines[current["start_line"]-1:i-1]).strip()
                sections.append(BRDSection(**current))
            level, heading = len(match.group(1)), match.group(2).strip()
            stack = stack[:level-1]
            stack.append(len([s for s in sections if s.level == level]) + 1)
            sid = "S" + ".".join(str(x) for x in stack)
            current = dict(section_id=sid, heading=heading, level=level, start_line=i+1,
                           end_line=len(lines), text="")
    if current:
        current["text"] = "\n".join(lines[current["start_line"]-1:]).strip()
        sections.append(BRDSection(**current))
    if not sections:
        sections = [BRDSection(section_id="S0", heading=None, level=0, start_line=1,
                               end_line=max(1, len(lines)), text=content.strip())]
    title = next((s.heading for s in sections if s.level == 1), path.stem)
    has_interface = any((s.heading or "").strip().lower() == "interface" for s in sections)
    return ParsedBRD(brd_id=str(uuid.uuid4()), file_name=path.name,
                     content_sha256=hashlib.sha256(raw).hexdigest(), word_count=words,
                     title=title, sections=sections, has_interface_section=has_interface,
                     content=content)

def sectioned_content(parsed: ParsedBRD) -> str:
    return "\n\n".join(f"[{s.section_id}] {s.heading or 'Text'}\n{s.text}" for s in parsed.sections)
