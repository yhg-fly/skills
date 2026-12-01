#!/usr/bin/env python3
"""Check the review structure or build its sample-derived Word layout.

Standard library only. Supported input: # title, ## section, plain paragraphs,
and standalone ![Chinese caption](relative/local.png) or JPEG images.
This checks structure, not the truth or completeness of a paper summary.
"""

import argparse
import json
import re
import struct
import sys
from functools import partial
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile


W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC = "http://schemas.openxmlformats.org/drawingml/2006/picture"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
NS = {"w": W, "r": R, "a": A, "wp": WP, "pic": PIC}
for prefix, uri in NS.items():
    ET.register_namespace(prefix, uri)

ALIASES = {
    "解决问题": "problem", "解决的问题": "problem",
    "以前方法": "previous", "以往不足": "previous",
    "技术路线": "route", "主要创新": "innovation", "主要创新点": "innovation",
    "实验平台": "platform", "实验效果": "results",
}
REQUIRED = ["problem", "route", "innovation", "platform", "results"]
ORDER = ["problem", "previous", "route", "innovation", "platform", "results"]
CIRCLES = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
IMAGE = re.compile(r"!\[(.+)\]\((.+)\)")


def valid_open_source_status(text):
    if text in ("未开源", "即将开源"):
        return True
    match = re.fullmatch(r"已开源 (https?://[^\s]+)", text)
    if not match:
        return False
    url = match[1]
    # Accept a single plain URL, excluding prose suffixes and markup.
    if any(char in url for char in '<>"{}|\\^`，。；（）【】'):
        return False
    try:
        return bool(urlsplit(url).hostname)
    except ValueError:
        return False


def node(tag, attrs=None, parent=None, text=None):
    uri, name = tag.split(":", 1)
    el = ET.Element("{" + NS[uri] + "}" + name)
    for key, value in (attrs or {}).items():
        prefix, local = key.split(":", 1)
        el.set("{" + NS[prefix] + "}" + local, str(value))
    if text is not None:
        el.text = text
    if parent is not None:
        parent.append(el)
    return el


def xml(el):
    return ET.tostring(el, encoding="utf-8", xml_declaration=True)


def read_markdown(path):
    blocks, pending = [], []

    def flush():
        if pending:
            blocks.append({"kind": "text", "text": " ".join(pending)})
            pending.clear()

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            flush()
        elif line.startswith("#"):
            flush()
            match = re.fullmatch(r"(#{1,6})\s+(.+)", line)
            if not match:
                raise ValueError("无效的 Markdown 标题：" + line)
            level = len(match[1])
            blocks.append({"kind": "title" if level == 1 else "heading",
                           "level": level, "text": match[2]})
        elif IMAGE.fullmatch(line):
            flush()
            match = IMAGE.fullmatch(line)
            target = Path(match[2])
            if not target.is_absolute():
                target = path.parent / target
            blocks.append({"kind": "image", "text": match[1],
                           "path": str(target.resolve())})
        elif re.match(r"(?:```|~~~|\||[-*+]\s|\d+[.)]\s)", line):
            raise ValueError("中间稿应使用样例段落、圈号和原表截图，不支持该 Markdown 语法：" + line[:70])
        else:
            # Circle items are independent paragraphs even without blank lines.
            if line[0] in CIRCLES:
                flush()
            pending.append(line)
    flush()
    return blocks


def read_docx(path):
    blocks = []
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
        rels = ET.fromstring(archive.read("word/_rels/document.xml.rels"))
        image_rels = {e.get("Id"): e.get("Target") for e in rels
                      if e.get("Type", "").endswith("/image")}
        for paragraph in root.findall(".//w:body//w:p", NS):
            text = "".join(e.text or "" for e in paragraph.findall(".//w:t", NS)).strip()
            style = paragraph.find("w:pPr/w:pStyle", NS)
            style = style.get("{" + W + "}val") if style is not None else ""
            drawings = paragraph.findall(".//w:drawing", NS)
            for drawing in drawings:
                prop = drawing.find(".//wp:docPr", NS)
                blip = drawing.find(".//a:blip", NS)
                rid = blip.get("{" + R + "}embed", "") if blip is not None else ""
                target = image_rels.get(rid, "")
                package_path = ("word/" + target) if not target.startswith("/") else target[1:]
                if not target or package_path not in archive.namelist():
                    raise ValueError("Word 含缺失的图片关系或媒体：" + rid)
                caption = prop.get("descr", "") if prop is not None else ""
                blocks.append({"kind": "image", "text": caption, "embedded": True})
            if not text:
                continue
            if not blocks:
                blocks.append({"kind": "title", "text": text})
            elif style == "ReviewHeading" or text in ALIASES:
                blocks.append({"kind": "heading", "level": 2, "text": text})
            else:
                inline = re.match(r"^(" + "|".join(ALIASES) + r")[：:](.*)$", text)
                if inline:
                    blocks.append({"kind": "heading", "level": 2, "text": inline[1]})
                    if inline[2].strip():
                        blocks.append({"kind": "text", "text": inline[2].strip()})
                else:
                    blocks.append({"kind": "text", "text": text})
    return blocks


def check(blocks, check_files=True):
    errors = []
    titles = [b for b in blocks if b["kind"] == "title"]
    if len(titles) != 1 or not blocks or blocks[0]["kind"] != "title":
        errors.append("文档必须以唯一的英文大标题开始。")
    heading_blocks = [b for b in blocks if b["kind"] == "heading"]
    headings = [ALIASES.get(b["text"], "unknown") for b in heading_blocks]
    if any(b.get("level", 2) != 2 for b in heading_blocks):
        errors.append("章节统一为二级标题；实验圈号和训练说明应为正文。")
    if "unknown" in headings:
        errors.append("出现模板外章节：" + "、".join(b["text"] for b in heading_blocks if b["text"] not in ALIASES))
    if any(headings.count(key) != 1 for key in REQUIRED):
        errors.append("五个必需章节必须各出现一次：解决问题、技术路线、主要创新、实验平台、实验效果。")
    if headings.count("previous") > 1:
        errors.append("以前方法／以往不足不能重复。")
    if headings != [key for key in ORDER if key in headings]:
        errors.append("章节顺序必须为问题→可选前人方法→路线→创新→平台→效果。")

    first_heading = next((i for i, b in enumerate(blocks) if b["kind"] == "heading"), len(blocks))
    meta = [b["text"] for b in blocks[1:first_heading] if b["kind"] == "text"]
    positions = []
    patterns = [r"^标题[：:]", r"^录用时间[：:]", r"^(期刊|发表会议|发表平台)[：:]",
                r"^(第一作者|共同第一作者|共同一作)", r"^团队[：:]",
                # Recognize legacy labels so they produce a specific format error.
                r"^(已开源|未开源|即将开源|开源状态|承诺开源)"]
    for pattern in patterns:
        matches = [i for i, text in enumerate(meta) if re.match(pattern, text)]
        if len(matches) != 1:
            errors.append("论文信息字段缺失或重复：" + pattern)
        else:
            positions.append(matches[0])
    if len(positions) == len(patterns):
        title_i, date_i, venue_i, author_i, team_i, code_i = positions
        if not valid_open_source_status(meta[code_i]):
            errors.append("开源一行只允许“未开源”“已开源 https://实际代码网址”或“即将开源”，不得添加前缀、日期或说明。")
        if not (title_i in (1, 2) and date_i == title_i + 2 and venue_i == date_i + 1
                and author_i == venue_i + 1 and team_i == author_i + 1
                and code_i == team_i + 1 and code_i == len(meta) - 1):
            errors.append("信息区应依次为方法类型、标题、独立中文题名、录用时间、刊会、作者、团队、开源状态。")
        if title_i == 2 and not meta[1].startswith(("（", "(")):
            errors.append("方法类型后只允许必要的括号澄清，不新增信息块。")
        if titles:
            english = re.split(r"[：:]", meta[title_i], maxsplit=1)[1].strip()
            if english != titles[0]["text"]:
                errors.append("英文大标题与“标题：”字段内容不一致。")
        if date_i > 0 and not re.search(r"[\u4e00-\u9fff]", meta[date_i - 1]):
            errors.append("标题字段后缺少独立中文译名。")

    sections = {}
    current = None
    for block in blocks:
        text = block["text"]
        if re.search(r"\{\{.*?\}\}|\b(?:TODO|TBD)\b|待填写|待补充", text):
            errors.append("发现未替换的模板占位符：" + text[:60])
        if block["kind"] == "heading":
            current = ALIASES.get(text)
            sections[current] = []
        elif current:
            sections[current].append(block)
        if block["kind"] == "image":
            if not re.match(r"原文(?:图|表|算法)\s*(?:S\s*\d+|\d+|[IVXLC]+)", text):
                errors.append("图像须有原图表编号和中文说明：" + text[:60])
            if not re.search(r"[：:]\s*\S.{3,}", text):
                errors.append("图像缺少具体中文说明：" + text[:60])
            if check_files and "path" in block and not Path(block["path"]).is_file():
                errors.append("图片文件不存在：" + block["path"])

    for key, content in sections.items():
        if not any(b["text"].strip() for b in content):
            errors.append("章节为空：" + str(key))
    for key in ("innovation", "results"):
        content = sections.get(key, [])
        items = [b for b in content if b["kind"] == "text" and b["text"][:1] in CIRCLES]
        if not items:
            errors.append("创新和实验效果均应有从①开始的圈号条目：" + key)
        expected = list(CIRCLES[:len(items)])
        if [b["text"][0] for b in items] != expected:
            errors.append("圈号重复、跳号或未从①开始：" + key)
        if key == "results":
            group = []
            for b in content + [{"kind": "text", "text": "①END"}]:
                if b["kind"] == "text" and b["text"][:1] in CIRCLES:
                    if group and not any(x["kind"] == "image" for x in group):
                        errors.append("实验组缺少对应原文图表：" + group[0]["text"][:65])
                    group = [b]
                else:
                    group.append(b)
    if sections.get("route") and not any(b["kind"] == "image" for b in sections["route"]):
        errors.append("技术路线缺少原文框架图或传统方法原理图。")
    return list(dict.fromkeys(errors))


def image_size(data):
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        width, height = struct.unpack(">II", data[16:24])
        return width, height, "png", "image/png"
    if data[:2] == b"\xff\xd8":
        offset = 2
        while offset + 4 < len(data):
            if data[offset] != 255:
                offset += 1
                continue
            marker = data[offset + 1]
            offset += 2
            if marker == 255:
                offset -= 1
                continue
            if marker in (0x01, 0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                continue
            length = struct.unpack(">H", data[offset:offset + 2])[0]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                          0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                height, width = struct.unpack(">HH", data[offset + 3:offset + 7])
                return width, height, "jpg", "image/jpeg"
            if length < 2:
                break
            offset += length
    raise ValueError("只支持完整的 PNG 或 JPEG 图片。")


def paragraph(text, style="ReviewBody", prefix=None, profile="common"):
    p = node("w:p")
    prop = node("w:pPr", parent=p)
    # The source exports use direct paragraph/run formatting and empty styles.
    # Avoid changing paragraph-mark metrics through new inherited style sizes.
    if style == "ReviewHeading":
        node("w:pStyle", {"w:val": "1" if profile == "safety-rl" else "2"}, prop)
        node("w:keepNext", parent=prop)
    elif style == "ReviewItem" and profile == "safety-rl":
        node("w:pStyle", {"w:val": "2"}, prop)
        node("w:keepNext", parent=prop)
    elif style == "ReviewItem":
        node("w:keepNext", parent=prop)
    size = 52 if style == "ReviewTitle" else (
        (36 if profile == "safety-rl" else 32) if style == "ReviewHeading" else (
            32 if style == "ReviewItem" and profile == "safety-rl" else 22))
    before = 480 if style == "ReviewTitle" else (320 if style == "ReviewHeading" else 120)
    after = 480 if style == "ReviewTitle" else 120
    node("w:spacing", {"w:before": before, "w:after": after, "w:line": "288", "w:lineRule": "auto"}, prop)
    node("w:ind", {"w:left": "0", "w:firstLine": "0"}, prop)
    node("w:jc", {"w:val": "left"}, prop)
    if style == "ReviewHeading" or (style == "ReviewItem" and profile == "safety-rl"):
        node("w:outlineLvl", {"w:val": "0" if style == "ReviewHeading" and profile == "safety-rl" else "1"}, prop)
    for part, bold in ((prefix, True), (text, False)):
        if not part:
            continue
        run = node("w:r", parent=p)
        rp = node("w:rPr", parent=run)
        node("w:rFonts", {"w:ascii": "Arial", "w:hAnsi": "Arial", "w:cs": "Arial", "w:eastAsia": "等线"}, rp)
        if bold or style in ("ReviewTitle", "ReviewHeading") or (style == "ReviewItem" and profile == "safety-rl"):
            node("w:b", {"w:val": "true"}, rp)
        node("w:sz", {"w:val": size}, rp)
        t = node("w:t", parent=run, text=part)
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return p


def picture(data, index, caption):
    width, height, ext, mime = image_size(data)
    if min(width, height) < 1:
        raise ValueError("图片尺寸必须大于零。")
    # Body area: A4 minus 1 inch on each side. Limit tall images for their caption.
    scale = min(5257800 / width, 7315200 / height)
    cx, cy = round(width * scale), round(height * scale)
    p = node("w:p")
    prop = node("w:pPr", parent=p)
    node("w:keepNext", parent=prop)
    node("w:spacing", {"w:before": "120", "w:after": "120", "w:line": "288", "w:lineRule": "auto"}, prop)
    node("w:ind", {"w:left": "0"}, prop)
    inline = node("wp:inline", parent=node("w:drawing", parent=node("w:r", parent=p)))
    node("wp:extent", parent=inline).attrib.update({"cx": str(cx), "cy": str(cy)})
    node("wp:docPr", parent=inline).attrib.update({"id": str(index), "name": "Figure " + str(index), "descr": caption})
    graphic = node("a:graphic", parent=inline)
    graphic_data = node("a:graphicData", parent=graphic)
    graphic_data.set("uri", PIC)
    pic = node("pic:pic", parent=graphic_data)
    nonvisual = node("pic:nvPicPr", parent=pic)
    node("pic:cNvPr", parent=nonvisual).attrib.update({"id": "0", "name": "image" + str(index) + "." + ext})
    node("pic:cNvPicPr", parent=nonvisual)
    fill = node("pic:blipFill", parent=pic)
    node("a:blip", {"r:embed": "rIdImage" + str(index)}, fill)
    node("a:fillRect", parent=node("a:stretch", parent=fill))
    shape = node("pic:spPr", parent=pic)
    transform = node("a:xfrm", parent=shape)
    node("a:off", parent=transform).attrib.update({"x": "0", "y": "0"})
    node("a:ext", parent=transform).attrib.update({"cx": str(cx), "cy": str(cy)})
    geom = node("a:prstGeom", parent=shape)
    geom.set("prst", "rect")
    node("a:avLst", parent=geom)
    return p, ext, mime


def styles(profile):
    return node("w:styles")


def build(blocks, output, profile="common"):
    root = node("w:document")
    body = node("w:body", parent=root)
    media = []
    make_paragraph = partial(paragraph, profile=profile)
    current, inline_prefix, paired_caption = None, None, None
    for block_index, block in enumerate(blocks):
        kind, text = block["kind"], block["text"]
        if kind == "title":
            body.append(make_paragraph(text, "ReviewTitle"))
        elif kind == "heading":
            if inline_prefix:
                body.append(make_paragraph(inline_prefix))
            current = ALIASES.get(text)
            if profile == "swift-inline":
                inline_prefix = text + "："
            else:
                body.append(make_paragraph(text, "ReviewHeading"))
        elif kind == "image":
            if inline_prefix:
                body.append(make_paragraph(inline_prefix))
                inline_prefix = None
            data = Path(block["path"]).read_bytes()
            pic, ext, mime = picture(data, len(media) + 1, text)
            body.append(pic)
            following = blocks[block_index + 1] if block_index + 1 < len(blocks) else {}
            figure = re.match(r"原文图\s*(\d+)", text)
            next_figure = re.match(r"原文图\s*(\d+)", following.get("text", ""))
            if (following.get("kind") == "image" and figure and next_figure
                    and figure[1] == next_figure[1] and "中文译图" in following["text"]):
                paired_caption = text
            else:
                body.append(make_paragraph(paired_caption or text, "ReviewCaption"))
                paired_caption = None
            media.append((data, ext, mime))
        else:
            style = "ReviewItem" if current == "results" and text[:1] in CIRCLES else "ReviewBody"
            body.append(make_paragraph(text, style, inline_prefix))
            inline_prefix = None
    if inline_prefix:
        body.append(make_paragraph(inline_prefix))
    section = node("w:sectPr", parent=body)
    node("w:pgSz", {"w:w": "11905", "w:h": "16840", "w:orient": "portrait"}, section)
    node("w:pgMar", {"w:top": "1440", "w:right": "1440", "w:bottom": "1440", "w:left": "1440", "w:header": "720", "w:footer": "720", "w:gutter": "0"}, section)
    rels = ET.Element("Relationships", xmlns=REL)
    ET.SubElement(rels, "Relationship", Id="rIdStyles", Type=R + "/styles", Target="styles.xml")
    ET.SubElement(rels, "Relationship", Id="rIdSettings", Type=R + "/settings", Target="settings.xml")
    types = ET.Element("Types", xmlns=CT)
    for ext, mime in [("rels", "application/vnd.openxmlformats-package.relationships+xml"), ("xml", "application/xml")]:
        ET.SubElement(types, "Default", Extension=ext, ContentType=mime)
    for part, mime in [("/word/document.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"), ("/word/styles.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"), ("/word/settings.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml")]:
        ET.SubElement(types, "Override", PartName=part, ContentType=mime)
    for ext in sorted(set(m[1] for m in media)):
        ET.SubElement(types, "Default", Extension=ext, ContentType="image/png" if ext == "png" else "image/jpeg")
    package_rels = ET.Element("Relationships", xmlns=REL)
    ET.SubElement(package_rels, "Relationship", Id="rId1", Type=R + "/officeDocument", Target="word/document.xml")
    for i, (_, ext, _) in enumerate(media, 1):
        ET.SubElement(rels, "Relationship", Id="rIdImage" + str(i), Type=R + "/image", Target="media/image" + str(i) + "." + ext)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise ValueError("目标已存在；请选择新文件名，避免覆盖已有综述：" + str(output))
    with ZipFile(output, "x", compression=ZIP_DEFLATED) as archive:
        for name, content in [("[Content_Types].xml", xml(types)), ("_rels/.rels", xml(package_rels)),
                              ("word/document.xml", xml(root)), ("word/styles.xml", xml(styles(profile))),
                              ("word/settings.xml", xml(node("w:settings"))),
                              ("word/_rels/document.xml.rels", xml(rels))]:
            archive.writestr(name, content)
        for i, (data, ext, _) in enumerate(media, 1):
            archive.writestr("word/media/image" + str(i) + "." + ext, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    checker = subs.add_parser("check", help="检查 .md 或生成后的 .docx；不证明事实正确")
    checker.add_argument("input", type=Path)
    maker = subs.add_parser("build", help="从已核对的中间稿生成 Word；输入必须通过结构检查")
    maker.add_argument("input", type=Path)
    maker.add_argument("output", type=Path)
    maker.add_argument("--profile", choices=["common", "safety-rl", "swift-inline"], default="common")
    args = parser.parse_args()
    try:
        blocks = read_docx(args.input) if args.input.suffix.lower() == ".docx" else read_markdown(args.input)
        errors = check(blocks)
        if errors:
            print(json.dumps({"ok": False, "errors": errors}, ensure_ascii=False, indent=2))
            return 1
        if args.command == "build":
            if args.input.suffix.lower() == ".docx":
                raise ValueError("build 的输入必须是 Markdown 中间稿。")
            if args.output.suffix.lower() != ".docx":
                raise ValueError("build 的输出必须以 .docx 结尾。")
            build(blocks, args.output, args.profile)
            errors = check(read_docx(args.output))
            if errors:
                raise ValueError("生成后检查失败：" + "; ".join(errors))
        print(json.dumps({"ok": True, "message": "结构检查通过；仍需回查原文证据、图稿完整性及视觉排版。"}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, KeyError, ET.ParseError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
