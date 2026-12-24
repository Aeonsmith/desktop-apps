"""Generate the Genosis BioTech Engineering app icon (original geometric artwork)."""

import os

from PIL import Image, ImageDraw


def generate_app_icon():
    assets_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
    os.makedirs(assets_dir, exist_ok=True)
    ico_path = os.path.join(assets_dir, "genosis_mask.ico")
    png_path = os.path.join(assets_dir, "genosis_mask.png")

    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    emerald = (16, 185, 129, 255)
    emerald_dim = (16, 185, 129, 140)
    obsidian = (11, 18, 32, 255)
    gunmetal = (55, 65, 81, 255)
    steel = (148, 163, 184, 255)

    # 1. Obsidian chassis plate with emerald power ring
    draw.rounded_rectangle([8, 8, 248, 248], radius=48, fill=obsidian, outline=emerald, width=6)
    draw.rounded_rectangle([20, 20, 236, 236], radius=38, outline=emerald_dim, width=3)

    # 2. Angular armorplast death-mask face plate
    face = [
        (128, 48), (182, 76), (188, 138), (158, 202),
        (128, 216), (98, 202), (68, 138), (74, 76),
    ]
    draw.polygon(face, fill=gunmetal, outline=steel)
    # Brow ridge
    draw.line([(84, 96), (172, 96)], fill=steel, width=4)
    # Cranial seam
    draw.line([(128, 52), (128, 92)], fill=steel, width=3)

    # 3. Glowing emerald optic slits (vacuum-sealed eyes)
    draw.polygon([(88, 112), (118, 104), (118, 122), (88, 126)], fill=emerald)
    draw.polygon([(168, 112), (138, 104), (138, 122), (168, 126)], fill=emerald)

    # 4. Vocablator grille
    for x in range(108, 149, 8):
        draw.line([(x, 156), (x, 188)], fill=steel, width=3)

    # 5. Quad-grip status nodes (2x2, homage to the LX-44 split arms)
    for nx, ny in ((44, 210), (60, 210), (196, 210), (212, 210)):
        draw.ellipse([nx - 5, ny - 5, nx + 5, ny + 5], fill=emerald, outline=steel, width=1)

    img.save(png_path, format="PNG")
    img.save(ico_path, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    print(f"[*] Generated Icon: {ico_path} and {png_path}")
    return ico_path


if __name__ == "__main__":
    generate_app_icon()
