#-----------------------------------------------------------------------------------------------
#   DEPENDENCIES AND VARIABLES
#-----------------------------------------------------------------------------------------------

from dnd_ingest.paths import REPO_ROOT
from dnd_ingest.config import CONFIG
from loguru import logger
from pathlib import Path
from PIL import Image
import pdfplumber

DM_DIR = REPO_ROOT / "dm"
EXTRACTED_IMAGES_DIR = REPO_ROOT / "extracted_images"

class_template_path = DM_DIR / CONFIG["CLASS_TEMPLATE"]
skill_template_path = DM_DIR / CONFIG["SKILL_TEMPLATE"]

with Image.open(class_template_path) as img:
    class_template_width, class_template_height = img.size

with Image.open(skill_template_path) as img:
    skill_template_width, skill_template_height = img.size

n_images_saved = 0

#-----------------------------------------------------------------------------------------------
#   HELPER FEATURES: PDF MATH
#-----------------------------------------------------------------------------------------------

def crop_page_to_image(page, image, right_bump=0):
    box = (image["x0"], image["top"], image["x1"] + right_bump, image["bottom"])
    box = clamp_box_to_page(box, page)
    view = page.crop(box)
    return view

def clamp_box_to_page(box, page):
    old_x0, old_y0, old_x1, old_y1 = box
    new_x0 = clamp(old_x0, 0, page.width)
    new_y0 = clamp(old_y0, 0, page.height)
    new_x1 = clamp(old_x1, 0, page.width)
    new_y1 = clamp(old_y1, 0, page.height)
    return (new_x0, new_y0, new_x1, new_y1)

def clamp(x, v_min, v_max):
    return max(v_min, min(x, v_max))

#-----------------------------------------------------------------------------------------------
#   HELPER FEATURES: IMAGES
#-----------------------------------------------------------------------------------------------

def save_pdfimage(pdfimage):
    global n_images_saved
    n_images_saved += 1

    image_name = f"{n_images_saved}.png"
    image_path = EXTRACTED_IMAGES_DIR / image_name
    image_path.parent.mkdir(parents=True, exist_ok=True)

    image_path.unlink(missing_ok=True)
    pdfimage.save(image_path, format="PNG")

    return image_path

def does_image_match_class_template(image):
    does_width_match = abs(image["width"] - class_template_width) <= CONFIG["TEMPLATE_TO_PDF_MAX_ERROR_PPI"]
    does_height_match = abs(image["height"] - class_template_height) <= CONFIG["TEMPLATE_TO_PDF_MAX_ERROR_PPI"]
    return does_width_match and does_height_match

#-----------------------------------------------------------------------------------------------
#   MAIN FEATURES
#-----------------------------------------------------------------------------------------------

asd = 0

def extract_images_from_pdf(pdf):
    extract_paths = []

    for page in pdf.pages:
        for image in page.images:
            if not does_image_match_class_template(image): continue

            # le debug xd
            global asd
            asd += 1
            if asd != 4: continue
            
            logger.info(f"Extracting image #{n_images_saved + 1} from {Path(pdf.stream.name).name}")

            # Crop the page to include the main class card and the three skill cards to its right
            cropped_page = crop_page_to_image(page, image, right_bump=skill_template_width)
            pdfimage = cropped_page.to_image(resolution=600)
            image_path = save_pdfimage(pdfimage)
            extract_paths.append(image_path)

    logger.info(f"Finished extracting {n_images_saved} images")
    return extract_paths

def extract_images_from_all_listed_files():
    all_extract_paths = []

    for filename in CONFIG["EXTRACT_FILES"]:
        path = DM_DIR / filename

        if path.is_file():
            with pdfplumber.open(path) as pdf:
                extract_paths = extract_images_from_pdf(pdf)
                all_extract_paths.extend(extract_paths)

    return all_extract_paths