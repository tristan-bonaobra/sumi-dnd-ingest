from dnd_ingest.paths import REPO_ROOT
from dnd_ingest.pdf import crop_page_to_image
from pathlib import Path
import pdfplumber

DM_DIR = REPO_ROOT / "dm"
CLASSES_DIR = DM_DIR / "classes.pdf"
EXTRACTED_IMAGES_DIR = REPO_ROOT / "extracted_images"

x = 0

with pdfplumber.open(CLASSES_DIR) as pdf:
    for page in pdf.pages:
        for image in page.images:
            x += 1

            cropped_page = crop_page_to_image(page, image)
            image = cropped_page.to_image(resolution=600)

            image_name = rf"{x}.png"
            image_path = EXTRACTED_IMAGES_DIR / image_name
            image_path.parent.mkdir(parents=True, exist_ok=True)
            image_path.unlink(missing_ok=True)
            
            image.save(image_path, format="PNG")
            print(x)