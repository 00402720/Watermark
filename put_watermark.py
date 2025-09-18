import os
import time
import tkinter as tk
from tkinter import messagebox
from tkinter import ttk
from pathlib import Path
from PIL import Image, ExifTags, ImageOps
from concurrent.futures import ThreadPoolExecutor, as_completed

# 🔑 Base path is the script's directory
BASE = Path(__file__).parent

# Profiles
profiles = {
    "Multiplaza": {
        "input": BASE / "Multiplaza" / "originales",
        "output": BASE / "Multiplaza" / "editadas",
        "watermark": BASE / "Multiplaza" / "RS_MarcaDeAgua2.png",
    },
    "Presidente Plaza": {
        "input": BASE / "Presidente" / "originales",
        "output": BASE / "Presidente" / "editadas",
        "watermark": BASE / "Presidente" / "Presidente_MarcaDeAgua.png",
    },
    "Las Cascadas": {
        "input": BASE / "Cascadas" / "originales",
        "output": BASE / "Cascadas" / "editadas",
        "watermark": BASE / "Cascadas" / "LasCascadas_MarcaDeAgua.png",
    },
    "Millennium Plaza": {
        "input": BASE / "Millenium" / "originales",
        "output": BASE / "Millenium" / "editadas",
        "watermark": BASE / "Millenium" / "MillenniumPlaza_MarcaDeAgua.png",
    },
}

def ensure_folder_structure():
    """Ensure all required folders and watermark files exist."""
    for profile in profiles.values():
        for key in ["input", "output"]:
            os.makedirs(profile[key], exist_ok=True)
    os.makedirs(BASE, exist_ok=True)

# Process single image
def process_image(img_path, output_dir, watermark_path):
    base_filename = os.path.splitext(os.path.basename(img_path))[0]
    filename = base_filename + ".jpg"
    out_path = os.path.join(output_dir, filename)
    try:
        with Image.open(img_path) as img:
            img = ImageOps.exif_transpose(img)
            if img.height > img.width:
                # Portrait → apply watermark (no rotation, scale to image width, cover whole image)
                with Image.open(watermark_path).convert("RGBA") as wm:
                    # Scale watermark so its width matches the image width
                    scale_factor = img.width / wm.width
                    new_wm_size = (img.width, int(wm.height * scale_factor))
                    wm = wm.resize(new_wm_size, Image.LANCZOS)
                    # If watermark is taller than image, crop it
                    if wm.height > img.height:
                        wm = wm.crop((0, 0, img.width, img.height))
                    # If watermark is shorter, paste at top (0,0) and fill rest with transparency
                    result = img.convert("RGBA")
                    # Overlay watermark at (0,0)
                    result.alpha_composite(wm, dest=(0, 0))
                    result = result.convert("RGB")
                    result.save(out_path, "JPEG")
                return f"✔️ Watermarked: {filename}"
            else:
                img.convert("RGB").save(out_path, "JPEG")
                return f"ℹ️ Copied (landscape): {filename}"
    except Exception as e:
        return f"❌ Error processing {os.path.basename(img_path)}: {e}"

# Run selected profile
def run_profile(profile_name):

    profile = profiles[profile_name]
    input_dir = profile["input"]
    output_dir = profile["output"]
    watermark = profile["watermark"]

    print(f"[DEBUG] Input folder: {input_dir}")
    print(f"[DEBUG] Output folder: {output_dir}")
    print(f"[DEBUG] Watermark file: {watermark}")

    os.makedirs(output_dir, exist_ok=True)
    images = [
        os.path.join(input_dir, f)
        for f in os.listdir(input_dir)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    ]

    print(f"[DEBUG] Found {len(images)} images to process.")

    if not images:
        messagebox.showwarning("No Images", "No JPG/PNG files found in input folder.")
        return

    # Progress bar window
    progress_root = tk.Toplevel()
    progress_root.title("Processing Images")    

    tk.Label(progress_root, text=f"Processing {len(images)} images...", font=("Arial", 12)).pack(pady=10)
    progress = ttk.Progressbar(progress_root, length=300, mode="determinate", maximum=len(images))
    progress.pack(pady=10)
    status_label = tk.Label(progress_root, text="Starting...", font=("Arial", 10))
    status_label.pack(pady=5)

    progress_root.update()

    start = time.time()
    completed = 0

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(process_image, img, output_dir, watermark) for img in images]
        for f in as_completed(futures):
            completed += 1
            result_msg = f.result()
            status_label.config(text=result_msg)
            progress["value"] = completed
            progress_root.update_idletasks()

    end = time.time()
    mins, secs = divmod(int(end - start), 60)
    progress_root.destroy()

    messagebox.showinfo("Done", f"✅ All images processed.\n⏱️ Total time: {mins}m {secs}s")

# Profile selection window
def choose_profile():
    def on_select():
        selected = listbox.get(tk.ACTIVE)
        if selected:
            root.destroy()
            run_profile(selected)

    root = tk.Tk()
    root.title("Select Watermark Profile")

    tk.Label(root, text="Choose a profile:", font=("Arial", 12)).pack(pady=10)

    listbox = tk.Listbox(root, font=("Arial", 11), height=6, selectmode=tk.SINGLE)
    for profile_name in profiles.keys():
        listbox.insert(tk.END, profile_name)
    listbox.pack(padx=20, pady=5)

    tk.Button(root, text="Run", command=on_select, font=("Arial", 11)).pack(pady=10)

    root.mainloop()

def main():
    ensure_folder_structure()
    choose_profile()

if __name__ == "__main__":
    main()

