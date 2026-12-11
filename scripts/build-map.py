#!/usr/bin/env python3
"""Build one offline HTML system map using only the Python standard library."""
import argparse
import base64
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(item, names):
    for name in names.split():
        require(isinstance(item.get(name), str) and item[name].strip(),
                f"Missing text field: {name}")


def index(items, label):
    indexed = {}
    for item in items:
        fields(item, "id name")
        key = item["id"]
        require(re.fullmatch(r"[a-z][a-z0-9-]*", key), f"Invalid {label} ID: {key}")
        require(key not in indexed, f"Duplicate {label} ID: {key}")
        indexed[key] = item
    return indexed


def numbers(value, size):
    return (isinstance(value, list) and len(value) == size
            and all(type(v) in (int, float) and math.isfinite(v) for v in value))


def validate_box(box, canvas, label):
    require(numbers(box, 4), f"Invalid box for {label}")
    x, y, width, height = box
    require(x >= 0 and y >= 0 and width > 0 and height > 0
            and x + width <= canvas[0] and y + height <= canvas[1],
            f"Box outside the canvas: {label}")


def validate(data, image):
    fields(data, "title description")
    if image:
        fields(data, "originalAlt")
    canvas = data["canvas"]
    original = data.get("originalCanvas", canvas)
    for size in [canvas, original]:
        require(numbers(size, 2) and min(size) > 0, "Canvas must be [width, height]")

    regions = index(data["regions"], "region")
    nodes = index(data["nodes"], "node")
    require(regions and nodes, "Add at least one region and one node")
    for region in regions.values():
        fields(region, "color")
        require(re.fullmatch(r"#[0-9a-fA-F]{6}", region["color"]),
                f"Invalid color for {region['id']}")
    for node in nodes.values():
        fields(node, "region summary")
        require(node["region"] in regions, f"Unknown region for {node['id']}")
    for item in [*regions.values(), *nodes.values()]:
        validate_box(item["box"], canvas, item["id"])
        if image:
            validate_box(item.get("originalBox", item["box"]), original, item["id"])

    links = set()
    for edge in data["edges"]:
        fields(edge, "from to")
        a, b = edge["from"], edge["to"]
        require(a in nodes and b in nodes and a != b, f"Invalid edge: {a} → {b}")
        require((a, b) not in links, f"Duplicate edge: {a} → {b}")
        links.add((a, b))
        for key, size in [("points", canvas), ("originalPoints", original)]:
            if key in edge:
                points = edge[key]
                require(isinstance(points, list) and len(points) >= 2 and all(
                    numbers(p, 2) and 0 <= p[0] <= size[0] and 0 <= p[1] <= size[1]
                    for p in points), f"Invalid {key}: {a} → {b}")

    for route in index(data["routes"], "route").values():
        fields(route, "summary")
        steps = route["steps"]
        require(isinstance(steps, list) and len(steps) >= 2
                and all(isinstance(node, str) and node in nodes for node in steps),
                f"Invalid steps: {route['id']}")
        for a, b in zip(steps, steps[1:]):
            require((a, b) in links, f"Missing edge in {route['id']}: {a} → {b}")


def load_image(path):
    mime = IMAGE_TYPES.get(path.suffix.lower())
    require(mime, "Use a PNG, JPEG, or WebP for the original image")
    content = path.read_bytes()
    signatures = {
        "image/png": content.startswith(b"\x89PNG\r\n\x1a\n"),
        "image/jpeg": content.startswith(b"\xff\xd8\xff"),
        "image/webp": content.startswith(b"RIFF") and content[8:12] == b"WEBP",
    }
    require(signatures[mime], "Image contents do not match its file extension")
    encoded = base64.b64encode(content).decode("ascii")
    return {"src": f"data:{mime};base64,{encoded}", "extension": path.suffix.lower()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--image", type=Path)
    args = parser.parse_args()
    try:
        require(args.input.resolve() != args.output.resolve(), "Use a separate output path")
        data = json.loads(args.input.read_text(encoding="utf-8"))
        validate(data, args.image)
        data["image"] = load_image(args.image) if args.image else None
        payload = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
        template_path = ROOT / "assets" / "map.template.html"
        require(args.output.resolve() != template_path.resolve(), "Use a separate output path")
        if args.image:
            require(args.image.resolve() != args.output.resolve(), "Use a separate output path")
        template = template_path.read_text(encoding="utf-8")
        args.output.write_text(template.replace("__SYSTEM_MAP_DATA__", payload, 1), encoding="utf-8")
    except (ValueError, OSError, KeyError, AttributeError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
