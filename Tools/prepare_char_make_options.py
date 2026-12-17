"""Extract the fixed client's character-creation option table (Resource/Client/CharMake_SelectOption.bin).

The creation dialog's option rows (#ID CMID_SexType / CMID_ManHairType / ... ) are filled by the client from
this file.  It is a CMHFile record (AES-256-ECB, zero key, version base 20150413) whose payload is a GBK
text table:

    <count> \t <CMID_StaticId> \t ( <label> \t <dwData> \t <dwHelperData> ) * count

The client (cCharMakeManager::LoadUserSelectOption) reads each record as GetString -> strName,
GetDword -> dwData, GetDword -> dwHelperData, and SetUserSelections shows strName verbatim in the static
control.  Hair and face labels therefore carry the 1-based number in the client's own string
(e.g. 啡色短发1 ... 黄色饿狼8, 鹰眼1 ... 奇特8); the old research CSV that dropped the digits no longer exists
after the research area rebuild.

    py Tools/prepare_char_make_options.py
    # -> Assets/UI/char_make/char_make_options.tsv + printed table

Only reads the fixed client and the research area's CMHFile codec; writes nothing into the research area.
"""
import hashlib
import os
import sys

RESEARCH_TOOLS = r"C:\Users\tk\Desktop\moxiang-study\Tools"
SOURCE = r"C:\Users\tk\Desktop\moxiang-study\client\Resource\Client\CharMake_SelectOption.bin"
OUTPUT = r"Assets\UI\char_make\char_make_options.tsv"
EXPECTED_SHA256 = "9e81996a1ae4623cfb1e776c34d3a79d80636c663b55e1bdb643254a423268bf"
EXPECTED_INFO = {"version": 20151167, "type": 42, "payload_size": 712, "version_base": 20150413,
                 "mode": "aes-256-ecb"}
EXPECTED_COUNTS = {
    "CMID_SexType": 2,
    "CMID_ManHairType": 8,
    "CMID_WomanHairType": 8,
    "CMID_ManFaceType": 8,
    "CMID_WomanFaceType": 8,
    "CMID_ClothType": 1,
    "CMID_BootType": 1,
    "CMID_WeaponType": 6,
}


def decode_text():
    sys.path.insert(0, RESEARCH_TOOLS)
    from mhfile_codec import decode_record  # noqa: E402

    data = open(SOURCE, "rb").read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        raise SystemExit("unexpected sha256 for %s: %s" % (SOURCE, digest))
    status, reason, info, decoded = decode_record(data)
    if status != "decoded" or decoded is None:
        raise SystemExit("CharMake_SelectOption.bin not decoded: %s %s" % (status, reason))
    actual = {key: info.get(key) for key in EXPECTED_INFO}
    if actual != EXPECTED_INFO:
        raise SystemExit("unexpected CMHFile header: %s (expected %s)" % (actual, EXPECTED_INFO))
    try:
        text = decoded.decode("gbk")
    except UnicodeDecodeError as error:
        raise SystemExit("payload is not GBK: %s" % error)
    return info, text


def parse_rows(text):
    rows = []
    for line in text.replace("\r\n", "\n").splitlines():
        if not line.strip():
            continue
        fields = line.split("\t")
        count = int(fields[0])
        static_id = fields[1]
        options = []
        for index in range(count):
            base = 2 + index * 3
            options.append({
                "index": index + 1,
                "label": fields[base],
                "value": int(fields[base + 1]),
                "helper": int(fields[base + 2]),
            })
        rows.append({"static_id": static_id, "options": options})
    return rows


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    info, text = decode_text()
    print("status=decoded version=%d type=%d payload=%d base=%d %s"
          % (info["version"], info["type"], info["payload_size"], info["version_base"], info["mode"]))
    rows = parse_rows(text)
    counts = {row["static_id"]: len(row["options"]) for row in rows}
    problems = []
    if len(rows) != len(EXPECTED_COUNTS):
        problems.append("expected %d groups, got %d" % (len(EXPECTED_COUNTS), len(rows)))
    for static_id, expected in EXPECTED_COUNTS.items():
        actual = counts.get(static_id)
        if actual != expected:
            problems.append("%s: expected %d options, got %s" % (static_id, expected, actual))
    for static_id in counts:
        if static_id not in EXPECTED_COUNTS:
            problems.append("unexpected group: %s" % static_id)
    if problems:
        raise SystemExit("option table mismatch: " + "; ".join(problems))

    total = 0
    out_rows = []
    for row in rows:
        labels = []
        for option in row["options"]:
            total += 1
            labels.append(option["label"])
            out_rows.append("%s\t%d\t%s\t%d\t%d" % (
                row["static_id"], option["index"], option["label"], option["value"], option["helper"]))
        print("%-20s %2d  %s" % (row["static_id"], len(row["options"]), " / ".join(labels)))
    print("%d groups, %d options" % (len(rows), total))

    os.makedirs(os.path.dirname(OUTPUT) or ".", exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("# from client/Resource/Client/CharMake_SelectOption.bin "
                     "(CMHFile decoded, sha256 %s)\n" % EXPECTED_SHA256)
        handle.write("# static_id\tindex\tlabel\tvalue\thelper\n")
        handle.write("\n".join(out_rows) + "\n")
    print("wrote %s" % OUTPUT)


if __name__ == "__main__":
    main()
