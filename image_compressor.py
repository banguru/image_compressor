import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image
import threading


def convert_and_compress(input_path, output_path, target_format="WEBP", quality=82, max_width=None):
    """Auto-detects original format, converts to target format, and compresses."""
    try:
        with Image.open(input_path) as img:
            original_format = img.format

            if target_format.upper() in ("JPEG", "JPG") and img.mode in ("RGBA", "LA", "P"):
                if img.mode == "RGBA":
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[3])
                    img = background
                else:
                    img = img.convert("RGB")
            else:
                if img.mode not in ("RGB", "RGBA", "L"):
                    img = img.convert("RGB")

            if max_width and max(img.size) > max_width:
                img.thumbnail((max_width, max_width), Image.Resampling.LANCZOS)

            fmt = target_format.upper()
            save_params = {}

            if fmt in ("JPEG", "JPG"):
                save_params = {
                    "quality": quality,
                    "optimize": True,
                    "subsampling": 0,
                    "progressive": False
                }
            elif fmt == "PNG":
                save_params = {
                    "optimize": True,
                    "compress_level": 9
                }
            elif fmt == "WEBP":
                save_params = {
                    "quality": quality,
                    "method": 6,
                    "lossless": False
                }

            img.save(output_path, "JPEG" if fmt in ("JPEG", "JPG") else fmt, **save_params)

            orig_size = os.path.getsize(input_path) / 1024
            new_size = os.path.getsize(output_path) / 1024
            reduction = (1 - new_size / orig_size) * 100 if orig_size > 0 else 0

            return f"✓ {os.path.basename(input_path)} ({original_format or 'Unknown'}) → {fmt} " \
                   f"{orig_size:.0f} KB → {new_size:.0f} KB ({reduction:.0f}% smaller)"

    except Exception as e:
        return f"✗ Error {os.path.basename(input_path)}: {str(e)}"


def process_folder(folder_path, target_format="WEBP", quality=82, max_width=None, keep_structure=True):
    output_root = os.path.join(folder_path, "converted")
    os.makedirs(output_root, exist_ok=True)

    supported = ('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tiff', '.tif')
    results = []
    processed = 0

    for root, dirs, files in os.walk(folder_path):
        if os.path.abspath(root).startswith(os.path.abspath(output_root)):
            continue

        for file in files:
            if file.lower().endswith(supported):
                input_path = os.path.join(root, file)

                if keep_structure:
                    rel_path = os.path.relpath(root, folder_path)
                    output_dir = os.path.join(output_root, rel_path)
                else:
                    output_dir = output_root

                os.makedirs(output_dir, exist_ok=True)

                base_name = os.path.splitext(file)[0]

                # === Minimal change for 4 choices ===
                if target_format.upper() in ("JPEG", "JPG"):
                    new_ext = ".jpg" if target_format.upper() == "JPG" else ".jpeg"
                else:
                    new_ext = f".{target_format.lower()}"

                output_path = os.path.join(output_dir, base_name + new_ext)

                # Avoid overwriting
                counter = 1
                while os.path.exists(output_path):
                    output_path = os.path.join(output_dir, f"{base_name}_{counter}{new_ext}")
                    counter += 1

                result = convert_and_compress(input_path, output_path, target_format, quality, max_width)
                results.append(result)
                processed += 1

    return results, processed


# ========================== GUI ==========================
root = tk.Tk()
root.title("Image Converter & Compressor")
root.geometry("720x520")

tk.Label(root, text="Image Converter + Compressor", font=("Arial", 18, "bold")).pack(pady=15)

folder_var = tk.StringVar()
tk.Label(root, text="Select Folder:").pack(anchor="w", padx=30)
tk.Entry(root, textvariable=folder_var, width=80, state="readonly").pack(padx=30, pady=5, fill="x")
tk.Button(root, text="Browse Folder",
          command=lambda: folder_var.set(filedialog.askdirectory())).pack(pady=5)

frame = ttk.LabelFrame(root, text=" Conversion Settings ", padding=15)
frame.pack(padx=30, pady=15, fill="x")

tk.Label(frame, text="Target Format:").grid(row=0, column=0, sticky="w", pady=5)
format_var = tk.StringVar(value="WEBP")
ttk.Combobox(frame, textvariable=format_var, 
             values=["WEBP", "JPEG", "JPG", "PNG"],   # 4 choices now
             state="readonly", width=15).grid(row=0, column=1, padx=10, sticky="w")

tk.Label(frame, text="Quality (1-100):").grid(row=1, column=0, sticky="w", pady=8)
quality_var = tk.StringVar(value="82")
tk.Entry(frame, textvariable=quality_var, width=10).grid(row=1, column=1, padx=10, sticky="w")

tk.Label(frame, text="Max Width (px, optional):").grid(row=2, column=0, sticky="w", pady=8)
max_width_var = tk.StringVar(value="1920")
tk.Entry(frame, textvariable=max_width_var, width=10).grid(row=2, column=1, padx=10, sticky="w")

keep_var = tk.BooleanVar(value=True)
tk.Checkbutton(frame, text="Keep original folder structure in 'converted' folder",
               variable=keep_var).grid(row=3, column=0, columnspan=2, sticky="w", pady=8)

status_label = tk.Label(root, text="Ready", fg="blue", font=("Arial", 10))
status_label.pack(pady=10)


def start_processing():
    folder = folder_var.get()
    if not folder:
        messagebox.showwarning("Warning", "Please select a folder first!")
        return

    try:
        quality = int(quality_var.get())
        if not 1 <= quality <= 100:
            raise ValueError
        max_w = int(max_width_var.get()) if max_width_var.get().strip() else None
    except ValueError:
        messagebox.showerror("Error", "Quality must be a number between 1 and 100")
        return

    target_format = format_var.get()

    btn.config(state="disabled")
    status_label.config(text="Processing... Auto-converting and compressing images", fg="orange")

    def run():
        results, count = process_folder(
            folder,
            target_format=target_format,
            quality=quality,
            max_width=max_w,
            keep_structure=keep_var.get()
        )
        root.after(0, lambda: finish_processing(results, count))

    threading.Thread(target=run, daemon=True).start()


def finish_processing(results, count):
    btn.config(state="normal")
    status_label.config(text=f"✅ Finished! {count} images processed", fg="green")

    summary = "\n".join(results[:15])
    if len(results) > 15:
        summary += f"\n\n... and {len(results)-15} more files"

    messagebox.showinfo("Success",
        f"Conversion & Compression completed!\n\n"
        f"Target format: {format_var.get()}\n"
        f"Images processed: {count}\n\n"
        f"Check the 'converted' folder inside your selected folder.\n\n"
        f"Details:\n{summary}")


btn = tk.Button(root, text="🚀 Convert & Compress All Images",
                command=start_processing,
                bg="#4CAF50", fg="white", font=("Arial", 12, "bold"), height=2)
btn.pack(pady=20, padx=30, fill="x")

tk.Label(root, text="Original files are untouched • New files saved in 'converted/' folder",
         fg="gray", font=("Arial", 9)).pack(pady=10)

root.mainloop()