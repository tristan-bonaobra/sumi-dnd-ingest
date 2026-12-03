################################################################################################
## DEPENDENCIES AND CONFIGS
################################################################################################

from dnd_ingest.pdf import crop_page_to_image
from typing import Literal, Optional, Union
from dnd_ingest.paths import REPO_ROOT
from pydantic import BaseModel, Field
from PIL import Image
import pdfplumber
import ollama

DM_DIR = REPO_ROOT / "dm"
CLASSES_DIR = DM_DIR / "classes.pdf"
EXTRACTED_IMAGES_DIR = REPO_ROOT / "extracted_images"

CLASS_TEMPLATE_ROOT = DM_DIR / "template_class_72ppi.png"
SKILL_TEMPLATE_ROOT = DM_DIR / "template_skill_72ppi.png"
SAMPLE_OVERVIEW_IMAGE_PATH = EXTRACTED_IMAGES_DIR / "15.png"

################################################################################################
## VARIABLES
################################################################################################

TEMPLATE_TO_PDF_MAX_ERROR_PPI = 1.0

x = 0

with Image.open(CLASS_TEMPLATE_ROOT) as img:
    class_template_width, class_template_height = img.size

with Image.open(SKILL_TEMPLATE_ROOT) as img:
    skill_template_width, skill_template_height = img.size

################################################################################################
## TEST 1
################################################################################################

def test():
    with pdfplumber.open(CLASSES_DIR) as pdf:
        for page in pdf.pages:
            for image in page.images:
                x += 1

                does_width_match = abs(image["width"] - class_template_width) <= TEMPLATE_TO_PDF_MAX_ERROR_PPI
                does_height_match = abs(image["height"] - class_template_height) <= TEMPLATE_TO_PDF_MAX_ERROR_PPI
                if (not does_width_match) or (not does_height_match):
                    continue

                cropped_page = crop_page_to_image(page, image, right_bump=skill_template_width)
                image = cropped_page.to_image(resolution=600)

                image_name = rf"{x}.png"
                image_path = EXTRACTED_IMAGES_DIR / image_name
                image_path.parent.mkdir(parents=True, exist_ok=True)
                image_path.unlink(missing_ok=True)
                
                image.save(image_path, format="PNG")
                print(x)

################################################################################################
## TEST 2
################################################################################################

# Enums-ish

StatType = Literal[
    "Strength",
    "Dexterity",
    "Constitution",
    "Intelligence",
    "Wisdom",
    "Charisma",
]

# Helper funcs

def clean_string(text):
    return " ".join(text.split())

# Reusable Base & Conditional Models

TEMPLATE_FIELDS = {
    "str": Field(default=None, description="Null if not visible."),
    "int": Field(default=None, description="Null if not visible. Integer value only.")
}

class ResourceSkillHidden(BaseModel):
    is_visible: Literal[False]

class ResourceSkillVisible(BaseModel):
    is_visible: Literal[True]
    name: Optional[str] = TEMPLATE_FIELDS["str"]
    cost: Optional[int] = TEMPLATE_FIELDS["int"]
    description: Optional[str] = TEMPLATE_FIELDS["str"]

class FreeSkillHidden(BaseModel):
    is_visible: Literal[False]

class FreeSkillVisible(BaseModel):
    is_visible: Literal[True]
    name: Optional[str] = TEMPLATE_FIELDS["str"]
    description: Optional[str] = TEMPLATE_FIELDS["str"]

class NotAClassOverview(BaseModel):
    is_class_overview: Literal[False]

# Main Details

class ClassOverviewDetails(BaseModel):
    is_class_overview: Literal[True]

    reasoning_left: str = Field(
        description="List the exact text visible in the large left card under each section: title, tagline, Main Stat, Sub Stats, and Main Role(s)."
    )
    class_name: Optional[str] = Field(
        default=None,
        description="Name of the class if shown, otherwise null."
    )
    class_description: Optional[str] = Field(
        default=None,
        description="The description written directly underneath the class name if shown, otherwise null."
    )
    main_stat: Optional[StatType] = Field(
        default=None,
        description="The main stat near the top-middle of the largest card if shown, otherwise null."
    )
    sub_stats: Optional[list[StatType]] = Field(
        default=None,
        max_length=2,
        description="Stat names under the 'Sub Stats' heading (e.g., Constitution, Dexterity) in the upper-middle of the left card.",
    )
    main_roles: Optional[list[str]] = Field(
        default=None,
        max_length=3,
        description="Role lines under the 'Main Role(s)' heading on the lower-left of the card (e.g., Physical DPS, Survivability).",
    )
    reasoning_right: str = Field(
        description="List the exact skill names and costs under each right-hand card: Abilities, Passives, and Finality."
    )
    ability_1: Union[ResourceSkillHidden, ResourceSkillVisible] = Field(
        discriminator="is_visible",
        description='Set is_visible to True if 1 or more abilities are visible in the "Abilities" card (top right); otherwise False.'
    )
    ability_2: Union[ResourceSkillHidden, ResourceSkillVisible] = Field(
        discriminator="is_visible",
        description='Set is_visible to True if 2 or more abilities are visible in the "Abilities" card (top right); otherwise False.'
    )
    passive_1: Union[FreeSkillHidden, FreeSkillVisible] = Field(
        discriminator="is_visible",
        description='Set is_visible to True if 1 or more passives are visible in the "Passives" card (middle right); otherwise False.'
    )
    passive_2: Union[FreeSkillHidden, FreeSkillVisible] = Field(
        discriminator="is_visible",
        description='Set is_visible to True if 2 or more passives are visible in the "Passives" card (middle right); otherwise False.'
    )
    finality: Union[FreeSkillHidden, FreeSkillVisible] = Field(
        discriminator="is_visible",
        description='Set is_visible to True if the card labelled "Finality" is visible (bottom right); otherwise False.'
    )
    reasoning_basic_attack: str = Field(
        description=clean_string("""
        Confirm again whether an header for Basic Attack is shown at the bottom left of the image.
        If so, what is the name of the basic attack?
        IMPORTANT: "Basic Attack" is distinct from Ability, so check the subheader! Some classes do not have a basic attack at all!
        """)
    )
    basic_attack: Union[ResourceSkillHidden, ResourceSkillVisible] = Field(
        discriminator="is_visible",
        description='Set is_visible to True if the "Basic Attack" subheader is visible at the bottom left of the image; otherwise False.'
    )

# Merge and Prompt

class VisionResponse(BaseModel):
    reasoning: str = Field(
        description="Briefly describe what UI elements and text are visible in the image, and explain why it is or isn't an RPG class overview."
    )
    result: Union[NotAClassOverview, ClassOverviewDetails] = Field(
        discriminator="is_class_overview",
        description="Set is_class_overview to False if not a valid RPG class overview; otherwise True."
    )

SYSTEM_PROMPT = """
You are an image interpreter for RPG class overviews.

A "class overview" must include text and cards detailing the following:
1. An RPG class's name in the largest card
2. A small Abilities card in the top right
3. A small Passives card in the middle right
4. A small Finality card in the bottom right

If the image is gameplay, an inventory screen, a main menu, or unrelated, set is_class_overview to false.
Never guess or invent data. If a field is missing entirely, return null.
"""

def test2():
    response = ollama.chat(
        model='qwen3-vl:4b',
        messages=[
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {
                'role': 'user',
                'content': 'Classify this image and extract details if it meets the class overview criteria.',
                'images': [SAMPLE_OVERVIEW_IMAGE_PATH],
            }
        ],
        format=VisionResponse.model_json_schema(),
        options={'num_ctx': 4096}
    )
    
    parsed_response = VisionResponse.model_validate_json(response.message.content)
    print(parsed_response.model_dump_json(indent=4))

test2()