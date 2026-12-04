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

# Enums-ish, templates

StatType = Literal[
    "Strength",
    "Dexterity",
    "Constitution",
    "Intelligence",
    "Wisdom",
    "Charisma",
]

class ResourceSkillHidden(BaseModel):
    is_field_visible: Literal[False]

class ResourceSkillVisible(BaseModel):
    is_field_visible: Literal[True]
    name: Optional[str] = Field(default=None)
    cost: Optional[int] = Field(default=None)
    description: Optional[str] = Field(default=None)

class FreeSkillHidden(BaseModel):
    is_field_visible: Literal[False]

class FreeSkillVisible(BaseModel):
    is_field_visible: Literal[True]
    name: Optional[str] = Field(default=None)
    description: Optional[str] = Field(default=None)

# Reusable Base & Conditional Models

class NotACharacterOverview(BaseModel):
    is_character_overview: Literal[False]

class Ability1FieldHidden(ResourceSkillHidden): pass
class Ability1FieldVisible(ResourceSkillVisible): pass
class Ability2FieldHidden(ResourceSkillHidden): pass
class Ability2FieldVisible(ResourceSkillVisible): pass
class Passive1FieldHidden(FreeSkillHidden): pass
class Passive1FieldVisible(FreeSkillVisible): pass
class Passive2FieldHidden(FreeSkillHidden): pass
class Passive2FieldVisible(FreeSkillVisible): pass
class FinalityFieldHidden(FreeSkillHidden): pass
class FinalityFieldVisible(FreeSkillVisible): pass
class BasicAttackFieldHidden(ResourceSkillHidden): pass
class BasicAttackFieldVisible(ResourceSkillVisible): pass

# Main Details

class CharacterOverviewDetails(BaseModel):
    is_character_overview: Literal[True]
    do_you_see_a_field_called_basic_attack_in_the_bottom_left_of_the_image_or_just_empty_space_explain: str
    basic_attack: Union[BasicAttackFieldHidden, BasicAttackFieldVisible] = Field(discriminator="is_field_visible")
    analysis_and_steps_for_analyzing_the_rest_of_the_overview: str
    character_name: Optional[str] = Field(default=None)
    character_description: Optional[str] = Field(default=None)
    main_stat: Optional[StatType] = Field(default=None)
    sub_stats: Optional[list[StatType]] = Field(default=None, max_length=2)
    main_roles: Optional[list[str]] = Field(default=None, max_length=3)
    ability_1: Union[Ability1FieldHidden, Ability1FieldVisible] = Field(discriminator="is_field_visible")
    ability_2: Union[Ability2FieldHidden, Ability2FieldVisible] = Field(discriminator="is_field_visible")
    passive_1: Union[Passive1FieldHidden, Passive1FieldVisible] = Field(discriminator="is_field_visible")
    passive_2: Union[Passive2FieldHidden, Passive2FieldVisible] = Field(discriminator="is_field_visible")
    finality: Union[FinalityFieldHidden, FinalityFieldVisible] = Field(discriminator="is_field_visible")

# Merge and Prompt

class VisionResponse(BaseModel):
    is_character_overview_reasoning: str
    result: Union[NotACharacterOverview, CharacterOverviewDetails] = Field(discriminator="is_character_overview")

SYSTEM_PROMPT = """
You are an image interpreter for RPG character overviews.

A "character overview" must include text and cards detailing the following:
1. An RPG character's name in the largest card
2. A small Abilities card in the top right
3. A small Passives card in the middle right
4. A small Finality card in the bottom right

Some characters have an explicit Basic Attack header, some do not. Check the bottom left of the image. If it is empty, there is no basic attack.

List of possible Main Stats and Sub Stats:
1. Strength
2. Dexterity
3. Constitution
4. Intelligence
5. Wisdom
6. Charisma

If the image is gameplay, an inventory screen, a main menu, or unrelated, set is_class_overview to false.

If text is unclear, you may guess. If a field is missing entirely, return null.
"""

def test2():
    response = ollama.chat(
        model='gemma3:4b',
        messages=[
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {
                'role': 'user',
                'content': 'Classify this image and extract details if it meets the character overview criteria.',
                'images': [SAMPLE_OVERVIEW_IMAGE_PATH],
            }
        ],
        format=VisionResponse.model_json_schema(),
        options={'num_ctx': 4096}
    )
    
    parsed_response = VisionResponse.model_validate_json(response.message.content)
    print(parsed_response.model_dump_json(indent=4))

test2()