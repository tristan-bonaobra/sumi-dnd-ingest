from dnd_ingest.paths import DM_DIR
from dnd_ingest.pdf import crop_page_to_image
from pathlib import Path
import pdfplumber

CLASSES_PATH = DM_DIR / "classes.pdf"

x = 0

with pdfplumber.open(CLASSES_PATH) as pdf:
    for page in pdf.pages:
        for image in page.images:
            x += 1

            cropped_page = crop_page_to_image(page, image)
            image = cropped_page.to_image(resolution=1600)

            image_path = Path(rf"C:/Users/tjames/Desktop/images/{x}.png")
            image_path.parent.mkdir(parents=True, exist_ok=True)
            image_path.unlink(missing_ok=True)
            
            image.save(image_path, format="PNG")