"""Generate the original SpaLink brand mark at Home Assistant icon sizes."""
from pathlib import Path
from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parents[1] / "custom_components/spalink_bestway/brand"

def icon(size):
    # Draw oversampled for smooth edges. Deep teal tile, white waves, mint link.
    image = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((24, 24, 1000, 1000), radius=220, fill="#103C49")
    # Two linked rounded capsules suggest both water circulation and connectivity.
    draw.rounded_rectangle((228, 230, 614, 468), radius=119, outline="#65E6D1", width=56)
    draw.rounded_rectangle((410, 350, 796, 588), radius=119, outline="#FFFFFF", width=56)
    # Three repeating wave crests.
    for y in (681, 796):
        points = []
        import math
        for x in range(218, 807):
            points.append((x, y + 34 * math.sin((x - 218) / 588 * 4 * math.pi)))
        draw.line(points, fill="#FFFFFF", width=40, joint="curve")
        for x, yy in (points[0], points[-1]):
            draw.ellipse((x-20, yy-20, x+20, yy+20), fill="#FFFFFF")
    return image.resize((size, size), Image.Resampling.LANCZOS)

if __name__ == "__main__":
    BASE.mkdir(parents=True, exist_ok=True)
    for name, size in (("icon.png", 256), ("icon@2x.png", 512)):
        icon(size).save(BASE / name, optimize=True)
