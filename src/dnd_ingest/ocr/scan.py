from dnd_ingest.paths import REPO_ROOT
from dnd_ingest.pdf import crop_page_to_image
from PIL import Image
import pdfplumber

DM_DIR = REPO_ROOT / "dm"
CLASSES_DIR = DM_DIR / "classes.pdf"
EXTRACTED_IMAGES_DIR = REPO_ROOT / "extracted_images"
CLASS_TEMPLATE_ROOT = DM_DIR / "template_class_72ppi.png"
SKILL_TEMPLATE_ROOT = DM_DIR / "template_skill_72ppi.png"
TEMPLATE_TO_PDF_MAX_ERROR_PPI = 1.0

x = 0

with Image.open(CLASS_TEMPLATE_ROOT) as img:
    class_template_width, class_template_height = img.size

with Image.open(SKILL_TEMPLATE_ROOT) as img:
    skill_template_width, skill_template_height = img.size

with pdfplumber.open(CLASSES_DIR) as pdf:
    for page in pdf.pages:
        for image in page.images:
            x += 1

            does_width_match = abs(image["width"] - class_template_width) <= TEMPLATE_TO_PDF_MAX_ERROR_PPI
            does_height_match = abs(image["height"] - class_template_height) <= TEMPLATE_TO_PDF_MAX_ERROR_PPI
            if (not does_width_match) or (not does_height_match):
                continue

            cropped_page = crop_page_to_image(page, image)
            image = cropped_page.to_image(resolution=600)

            image_name = rf"{x}.png"
            image_path = EXTRACTED_IMAGES_DIR / image_name
            image_path.parent.mkdir(parents=True, exist_ok=True)
            image_path.unlink(missing_ok=True)
            
            image.save(image_path, format="PNG")
            print(x)