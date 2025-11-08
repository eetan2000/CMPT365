import tkinter as tk
from tkinter import filedialog


class BMPReader:
    # read bytes
    def load_bytes(self, filename):
        with open(filename, "rb") as f:
            return f.read()

    # file size in bytes
    def _get_file_size(self, bmp_bytes):
        return int.from_bytes(bmp_bytes[2:6], "little")

    # image width
    def _get_image_width(self, bmp_bytes):
        return int.from_bytes(bmp_bytes[18:22], "little")

    # image height
    def _get_image_height(self, bmp_bytes):
        return int.from_bytes(bmp_bytes[22:26], "little")

    # bits per pixel
    def _get_bits_per_pixel(self, bmp_bytes):
        return int.from_bytes(bmp_bytes[28:30], "little")

    # bitmap data offset
    def _get_bitmap_data_offset(self, bmp_bytes):
        return int.from_bytes(bmp_bytes[10:14], "little")

    # compression
    def _get_compression(self, bmp_bytes):
        return int.from_bytes(bmp_bytes[30:34], "little")

    # color table
    def _get_color_table(self, bmp_bytes, num_colors):
        color_palette_offset = 54
        colors = []
        for i in range(num_colors):
            offset = color_palette_offset + i * 4
            b = bmp_bytes[offset]
            g = bmp_bytes[offset + 1]
            r = bmp_bytes[offset + 2]
            colors.append([r, g, b])
        return colors

    def _get_signature(self, bmp_bytes):
        return bmp_bytes[0:2].decode("ascii")


class BMPGui:
    def __init__(self, root) -> None:
        self.reader = BMPReader()
        self.root = root
        self.root.title("BMP READER")

        # Open file button
        self.open_btn = tk.Button(root, text="Open BMP File", command=self.open_file)
        self.open_btn.pack(pady=10)

        # Labels
        self.size_label = tk.Label(root, text="File Size: ?")
        self.size_label.pack()

        self.width_label = tk.Label(root, text="Width: ?")
        self.width_label.pack()

        self.height_label = tk.Label(root, text="Height: ?")
        self.height_label.pack()

        self.bpp_label = tk.Label(root, text="Bits Per Pixel: ?")
        self.bpp_label.pack(pady=(0, 20))

        # Image frames and slider frames
        self.main_frame = tk.Frame(root)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.image_frame = tk.Frame(self.main_frame, relief="solid", borderwidth=2)
        self.image_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.control_frame = tk.Frame(self.main_frame, relief="solid", borderwidth=2)
        self.control_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(20, 0))

        # 0 if disabled, 1 if enabled
        self.red = 1
        self.green = 1
        self.blue = 1

        self.original_img = None
        self.img_width = 0
        self.img_height = 0

    def draw_1_bpp_image(self, img, bmp_bytes, width, height, row_size):
        color_table = self.reader._get_color_table(bmp_bytes, 2)
        bitmap_offset = self.reader._get_bitmap_data_offset(bmp_bytes)

        first_color = color_table[0]
        second_color = color_table[1]

        for y in range(height):
            row_start = bitmap_offset + (height - 1 - y) * row_size
            # For each byte in the row (in bytes):
            for byte_index in range(row_size):
                byte_val = bmp_bytes[row_start + byte_index]
                # For each bit in the byte, 8 pixels per byte
                for bit_index in range(8):
                    # Iterate x for every bit, to get the right position
                    x = byte_index * 8 + bit_index
                    if x >= width:  # If the row has been padded, x can exceed the width
                        break
                    bit = (byte_val >> (7 - bit_index)) & 1
                    if bit == 0:
                        img.put(
                            f"#{first_color[0]:02x}{first_color[1]:02x}{first_color[2]:02x}",
                            (x, y),
                        )
                    else:
                        img.put(
                            f"#{second_color[0]:02x}{second_color[1]:02x}{second_color[2]:02x}",
                            (x, y),
                        )

    def draw_4_bpp_image(self, img, bmp_bytes, width, height, row_size):
        color_table = self.reader._get_color_table(bmp_bytes, 16)
        bitmap_offset = self.reader._get_bitmap_data_offset(bmp_bytes)

        for y in range(height):
            row_start = bitmap_offset + (height - 1 - y) * row_size
            # For every byte in the row_size (in bytes)
            for byte_index in range(row_size):
                # Get byte, 2 pixels per byte
                byte_val = bmp_bytes[row_start + byte_index]

                # Get the first 4 bits in the byte by shifting right and masking
                first_pixel_in_byte = (byte_val >> 4) & 0x0F
                # Get the last 4 buts by just masking
                second_pixel_in_byte = byte_val & 0x0F

                # Get the x-positions, each byte has two pixels side by side
                x1 = byte_index * 2
                x2 = x1 + 1

                color1 = color_table[first_pixel_in_byte]
                color2 = color_table[second_pixel_in_byte]

                # Positions could be off if its been padded
                if x1 < width:
                    img.put(f"#{color1[0]:02x}{color1[1]:02x}{color1[2]:02x}", (x1, y))
                if x2 < width:
                    img.put(f"#{color2[0]:02x}{color2[1]:02x}{color2[2]:02x}", (x2, y))

    def draw_8_bpp_image(self, img, bmp_bytes, width, height, row_size):
        color_table = self.reader._get_color_table(bmp_bytes, 256)
        bitmap_offset = self.reader._get_bitmap_data_offset(bmp_bytes)

        for y in range(height):
            row_start = bitmap_offset + (height - 1 - y) * row_size
            # Every byte is an index
            for byte_index in range(row_size):
                byte_val = bmp_bytes[row_start + byte_index]
                color = color_table[byte_val]

                if byte_index < width:
                    img.put(
                        f"#{color[0]:02x}{color[1]:02x}{color[2]:02x}", (byte_index, y)
                    )

    def draw_24_bpp_image(self, img, bmp_bytes, width, height, row_size):
        bitmap_offset = self.reader._get_bitmap_data_offset(bmp_bytes)

        for y in range(height):
            row_start = bitmap_offset + ((height - 1 - y) * row_size)
            x = 0
            for byte_index in range(0, row_size, 3):
                if x < width:
                    b = bmp_bytes[row_start + byte_index]
                    g = bmp_bytes[row_start + byte_index + 1]
                    r = bmp_bytes[row_start + byte_index + 2]
                    img.put(f"#{r:02x}{g:02x}{b:02x}", (x, y))
                    x += 1

    def rgb_to_yuv(self, r, g, b):
        y = int((0.299 * r) + (0.587 * g) + (0.114 * b))
        u = int(b - y)
        v = int(r - y)
        return (y, u, v)

    def yuv_to_rgb(self, y, u, v):
        r = clamp(int(y + (1.140 * v)), 0, 255)
        g = clamp(int(y - (0.395 * u) - (0.581 * v)), 0, 255)
        b = clamp(int(y + (2.032 * u)), 0, 255)
        return (r, g, b)

    def apply_transformations(self):
        # Apply all adjustments: brightness -> scaling -> colors
        if not self.original_img:
            return

        # Get scalings
        brightness_factor = self.slider_brightness.get() / 100.0
        scale_factor = 1 + (self.slider_scale.get() / 100.0)

        # Apply brightness adjustment
        current_img = self.apply_brightness(self.original_img, brightness_factor)

        # Apply scaling
        if scale_factor != 1.0:
            current_img = self.apply_scaling(current_img, scale_factor)

        # Apply color channel filtering and display
        final_img = self.apply_color(current_img)

        self.image_label.config(image=final_img)
        self.image_label.image = final_img

    def apply_brightness(self, source_img, brightness_factor):
        if brightness_factor == 1.0:
            return source_img

        width = source_img.width()
        height = source_img.height()
        brightness_img = tk.PhotoImage(width=width, height=height)

        for y in range(height):
            for x in range(width):
                # Get color
                rgb_color = source_img.get(x, y)

                # Convert rgb -> yuv, apply brightness, yuv -> rgb
                yuv_color = self.rgb_to_yuv(rgb_color[0], rgb_color[1], rgb_color[2])
                y_adjusted = yuv_color[0] * brightness_factor
                rgb_converted = self.yuv_to_rgb(y_adjusted, yuv_color[1], yuv_color[2])

                brightness_img.put(
                    f"#{rgb_converted[0]:02x}{rgb_converted[1]:02x}{rgb_converted[2]:02x}",
                    (x, y),
                )
        return brightness_img

    def apply_scaling(self, source_img, scale_factor):
        original_width = source_img.width()
        original_height = source_img.height()
        scaled_width = int(original_width * scale_factor)
        scaled_height = int(original_height * scale_factor)

        scaled_img = tk.PhotoImage(width=scaled_width, height=scaled_height)

        # Scale up
        if scale_factor >= 1.0:
            for y in range(original_height):
                for x in range(original_width):
                    color = source_img.get(x, y)

                    # Determine how much pixels to duplicate aka expand
                    start_x = int(x * scale_factor)
                    start_y = int(y * scale_factor)
                    end_x = int((x + 1) * scale_factor)
                    end_y = int((y + 1) * scale_factor)

                    for scale_y in range(start_y, end_y):
                        for scale_x in range(start_x, end_x):
                            # If scaled pixels are within bounds of the scaled width and height
                            if (scale_x < scaled_width) and (scale_y < scaled_height):
                                scaled_img.put(
                                    f"#{color[0]:02x}{color[1]:02x}{color[2]:02x}",
                                    (scale_x, scale_y),
                                )
        # Scale down
        else:
            for y in range(original_height):
                for x in range(original_width):
                    # Determine the spots to map original pixels to new smaller image
                    # Make sure it doesn't exceed bounds too
                    scaled_x = min(int(x / scale_factor), original_width - 1)
                    scaled_y = min(int(y / scale_factor), original_height - 1)

                    # Get the color at the spot
                    color = source_img.get(scaled_x, scaled_y)
                    scaled_img.put(
                        f"#{color[0]:02x}{color[1]:02x}{color[2]:02x}", (x, y)
                    )
        return scaled_img

    def apply_color(self, source_img):
        width = source_img.width()
        height = source_img.height()
        filtered_img = tk.PhotoImage(width=width, height=height)

        for y in range(height):
            for x in range(width):
                rgb_color = source_img.get(x, y)
                filtered_img.put(
                    f"#{rgb_color[0] if self.red else 0:02x}{rgb_color[1] if self.green else 0:02x}{rgb_color[2] if self.blue else 0:02x}",
                    (x, y),
                )

        return filtered_img

    def toggle_red(self):
        if self.red == 0:
            self.red_button.config(text="Disable Red")
            self.red = 1
        else:
            self.red_button.config(text="Enable Red")
            self.red = 0

    def toggle_green(self):
        if self.green == 0:
            self.green_button.config(text="Disable Green")
            self.green = 1
        else:
            self.green_button.config(text="Enable Green")
            self.green = 0

    def toggle_blue(self):
        if self.blue == 0:
            self.blue_button.config(text="Disable Blue")
            self.blue = 1
        else:
            self.blue_button.config(text="Enable Blue")
            self.blue = 0

    def reset_controls(self):
        self.slider_scale.set(0)
        self.slider_brightness.set(100)
        self.red = 1
        self.green = 1
        self.blue = 1
        self.red_button.config(text="Disable Red")
        self.green_button.config(text="Disable Green")
        self.blue_button.config(text="Disable Blue")

        # Show original image
        if self.original_img:
            self.image_label.config(image=self.original_img)
            self.image_label.image = self.original_img

    def open_file(self):
        filename = filedialog.askopenfilename(
            title="Select BMP File",
            filetypes=[("BMP files", "*.bmp"), ("All files", "*.*")],
        )
        if not filename:
            self.file_invalid_label = tk.Label(root, text="File is Invald!")
            self.file_invalid_label.pack()
            return

        # Remove old controls
        if hasattr(self, "slider_scale") and self.slider_scale:
            self.slider_scale.destroy()
        if hasattr(self, "slider_brightness") and self.slider_brightness:
            self.slider_brightness.destroy()
        if hasattr(self, "image_label") and self.image_label:
            self.image_label.destroy()
        if hasattr(self, "red_button") and self.red_button:
            self.red_button.destroy()
        if hasattr(self, "blue_button") and self.blue_button:
            self.blue_button.destroy()
        if hasattr(self, "green_button") and self.green_button:
            self.green_button.destroy()
        if hasattr(self, "file_invalid_label") and self.file_invalid_label:
            self.file_invalid_label.destroy()
        if hasattr(self, "apply_button") and self.apply_button:
            self.apply_button.destroy()
        if hasattr(self, "reset_button") and self.reset_button:
            self.reset_button.destroy()

        bmp_bytes = self.reader.load_bytes(filename)

        # Check if BMP file
        signature = self.reader._get_signature(bmp_bytes)
        if signature != "BM":
            self.file_invalid_label = tk.Label(root, text="File is Invald!")
            self.file_invalid_label.pack()
            return

        # Define & Write metadata
        file_size = self.reader._get_file_size(bmp_bytes)
        width = self.reader._get_image_width(bmp_bytes)
        height = self.reader._get_image_height(bmp_bytes)
        bpp = self.reader._get_bits_per_pixel(bmp_bytes)
        compression = self.reader._get_compression(bmp_bytes)

        self.size_label.config(text=f"File Size: {file_size} bytes")
        self.width_label.config(text=f"Width: {width} px")
        self.height_label.config(text=f"Height: {height} px")
        self.bpp_label.config(text=f"Bits Per Pixel: {bpp} bpp")

        img = tk.PhotoImage(width=width, height=height)

        # Need to find row size in bytes to know when to create the next line of the image.
        # Different bits-per-pixel values can entail different row sizes because
        # the padding will be different
        if bpp == 1:
            row_size = ((width * 1 + 31) // 32) * 4
            self.draw_1_bpp_image(img, bmp_bytes, width, height, row_size)
        elif bpp == 4:
            row_size = ((width * 4 + 31) // 32) * 4
            self.draw_4_bpp_image(img, bmp_bytes, width, height, row_size)
        elif bpp == 8:
            row_size = ((width * 8 + 31) // 32) * 4
            self.draw_8_bpp_image(img, bmp_bytes, width, height, row_size)
        elif bpp == 24:
            row_size = ((width * 24 + 31) // 32) * 4
            self.draw_24_bpp_image(img, bmp_bytes, width, height, row_size)

        # Used to keep track of original image for applying transformations
        self.original_img = img
        self.img_width = width
        self.img_height = height

        # SIZE SLIDER
        self.slider_scale = tk.Scale(
            self.control_frame,
            from_=-50,
            to=100,
            orient=tk.HORIZONTAL,
            label="Size Change(%)",
        )
        self.slider_scale.set(0)
        self.slider_scale.pack(pady=20, padx=40)

        # BRIGHTNESS SLIDER
        self.slider_brightness = tk.Scale(
            self.control_frame,
            from_=0,
            to=200,
            orient=tk.HORIZONTAL,
            label="Brightness(%)",
        )
        self.slider_brightness.set(100)
        self.slider_brightness.pack(pady=20, padx=40)

        # RGB BUTTONS
        self.red_button = tk.Button(
            self.control_frame, text="Disable Red", command=self.toggle_red
        )
        self.red_button.pack(pady=5)

        self.green_button = tk.Button(
            self.control_frame, text="Disable Green", command=self.toggle_green
        )
        self.green_button.pack(pady=5)

        self.blue_button = tk.Button(
            self.control_frame, text="Disable Blue", command=self.toggle_blue
        )
        self.blue_button.pack(pady=5)

        # APPLY BUTTON
        self.apply_button = tk.Button(
            self.control_frame,
            text="Apply Changes",
            command=self.apply_transformations,
            bg="lightgreen",
            font=("Arial", 12, "bold"),
        )
        self.apply_button.pack(pady=20)

        # RESET BUTTON
        self.reset_button = tk.Button(
            self.control_frame,
            text="Reset",
            command=self.reset_controls,
            bg="lightcoral",
        )
        self.reset_button.pack(pady=5)

        # DISPLAY STARTER IMAGE
        self.image_label = tk.Label(self.image_frame)
        self.image_label.pack(expand=True)
        self.image_label.config(image=img)
        self.image_label.image = img


def exit_fullscreen(event=None):
    root.attributes("-fullscreen", False)
    root.geometry("1000x700")


def clamp(num, minimum, maximum):
    return max(minimum, min(num, maximum))


if __name__ == "__main__":
    root = tk.Tk()
    root.attributes("-fullscreen", True)
    root.bind("<Escape>", exit_fullscreen)
    app = BMPGui(root)
    root.mainloop()
