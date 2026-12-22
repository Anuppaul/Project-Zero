"""Compare GTK subtrees with R11/R12 before testing native signal bindings."""
from pathlib import Path
import xml.etree.ElementTree as ET

base = ET.fromstring(Path("../r11/app/ui.xml").read_text()[1:])
shell = ET.fromstring(Path("ui.xml").read_text()[1:])
late = ET.fromstring(Path("../r13/pages.z").read_text().split('"')[1])


def pages(root):
    return [
        child.find("object") for child in root.find(".//object[@id='tabs']").findall("child")
        if child.get("type") != "tab"
    ]


def tree(node):
    return (node.tag, node.attrib, (node.text or "").strip(), [tree(n) for n in node])


original = pages(base)
initial = pages(shell)
assert len(initial) == len(original) == 9 and len(late) == 8
assert tree(original[0]) == tree(initial[0])
assert [tree(t) for t in base.findall(".//child[@type='tab']")] == [
    tree(t) for t in shell.findall(".//child[@type='tab']")]
for src, target, page in zip(original[1:], initial[1:], late):
    assert page.attrib.pop("id") == target.get("id")
    assert src.findtext("property[@name='name']") == target.findtext("property[@name='name']")
    if page.findtext("property[@name='name']") == "Snapshots":
        button = src.find(".//object[@id='export']")
        button.remove(button.find("accelerator[@key='F10']"))
    assert tree(src) == tree(page)
print("All 9 page bodies and sidebar tabs match, excluding the F10 accelerator handled in native code")
