"""Extract the fixed client's UI message table (Image/image_msg.bin) ids used by the creation dialog.

The InterfaceScript files refer to text by numeric id (#TEXT 173, #BTNTEXT 50 ...). Those ids resolve in
the client's UI message table Image/image_msg.bin (CMHFile-wrapped text table: one "id<TAB>text" per line).
The table is decoded with the research area's CMHFile codec (read only); this tool prints and writes the
small set of ids the creation dialog uses, so the labels can be verified instead of transcribed.

    py Tools/prepare_ui_text.py
    # -> Assets/UI/char_make/ui_text_ids.tsv + printed table
"""
import os
import sys

RESEARCH_TOOLS = r"C:\Users\tk\Desktop\moxiang-study\Tools"
SOURCE = r"C:\Users\tk\Desktop\moxiang-study\client\Image\image_msg.bin"
OUTPUT = r"Assets\UI\char_make\ui_text_ids.tsv"
USED = [33, 38, 41, 42, 44, 50, 51, 52, 53, 173, 224]
MARKERS = ("创建角色", "取消")


def decode_table():
    sys.path.insert(0, RESEARCH_TOOLS)
    from mhfile_codec import decode_record  # noqa: E402

    data = open(SOURCE, "rb").read()
    status, reason, info, decoded = decode_record(data)
    if status != "decoded" or decoded is None:
        raise SystemExit("image_msg.bin not decoded: %s %s" % (status, reason))
    for encoding in ("utf-8", "gbk", "cp949"):
        try:
            text = decoded.decode(encoding)
        except UnicodeDecodeError:
            continue
        if all(marker in text for marker in MARKERS):
            print("decoded %d bytes as %s (%s)" % (len(decoded), encoding, info))
            return text
    raise SystemExit("no encoding produced the expected Chinese labels")


def main():
    text = decode_table()
    table = {}
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].strip().isdigit():
            table[int(parts[0].strip())] = parts[1].strip()
    rows = []
    for text_id in USED:
        label = table.get(text_id, "??")
        rows.append("%d\t%s" % (text_id, label))
        print("%d\t%s" % (text_id, label))
    os.makedirs(os.path.dirname(OUTPUT) or ".", exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("# from client/Image/image_msg.bin (CMHFile decoded, research mhfile_codec)\n")
        handle.write("# id\tlabel\n")
        handle.write("\n".join(rows) + "\n")
    print("wrote %s" % OUTPUT)


if __name__ == "__main__":
    main()
