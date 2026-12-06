from PIL import Image
W, H = 1080, 1920
col = Image.new("RGBA", (1, H))
for y in range(H):
    if y < 520: a = 0.50 * (1 - y / 520.0)
    elif y < 800: a = 0.0
    elif y < 1500: a = 0.72 * ((y - 800) / 700.0) ** 1.3
    else: a = 0.72
    col.putpixel((0, y), (0, 0, 0, int(255 * a)))
col.resize((W, H)).save("grad.png")
print("grad ok")
