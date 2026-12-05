from typing import Literal, Optional, Union
from pydantic import BaseModel, Field
import ollama

#-----------------------------------------------------------------------------------------------
#   TEMPLATES AND ENUMS
#-----------------------------------------------------------------------------------------------

class ResourceSkillHidden(BaseModel):
    is_field_visible: Literal[False]

class ResourceSkillVisible(BaseModel):
    is_field_visible: Literal[True]
    name: str
    description: str
    cost: Optional[int] = Field(default=None)

class FreeSkillHidden(BaseModel):
    is_field_visible: Literal[False]

class FreeSkillVisible(BaseModel):
    is_field_visible: Literal[True]
    name: str
    description: str

StatType = Literal[
    "Strength",
    "Dexterity",
    "Constitution",
    "Intelligence",
    "Wisdom",
    "Charisma",
]

#-----------------------------------------------------------------------------------------------
#   CONDITIONALS
#-----------------------------------------------------------------------------------------------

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

#-----------------------------------------------------------------------------------------------
#   RESPONSE FORMAT/STRUCTURE
#-----------------------------------------------------------------------------------------------

class CharacterOverviewDetails(BaseModel):
    # Sanity check
    is_character_overview: Literal[True]
    do_you_see_a_field_called_basic_attack_in_the_bottom_left_of_the_image_or_just_empty_space_explain: str
    basic_attack: Union[BasicAttackFieldHidden, BasicAttackFieldVisible] = Field(discriminator="is_field_visible")
    comprehensive_summary_scratchpad: str
    confirm_that_you_are_ready_to_copy_the_information_from_the_summary_into_the_below_fields: str
    
    # The name is really the only mandatory class-specific field here if we're prioritizing skills
    character_name: str

    # Optional class details
    character_description: Optional[str] = Field(default=None)
    main_stat: Optional[StatType] = Field(default=None)
    sub_stats: Optional[list[StatType]] = Field(default=None, max_length=2)
    main_roles: Optional[list[str]] = Field(default=None, max_length=3)

    # Skills, which are the important bit, if they exist
    ability_1: Union[Ability1FieldHidden, Ability1FieldVisible] = Field(discriminator="is_field_visible")
    ability_2: Union[Ability2FieldHidden, Ability2FieldVisible] = Field(discriminator="is_field_visible")
    passive_1: Union[Passive1FieldHidden, Passive1FieldVisible] = Field(discriminator="is_field_visible")
    passive_2: Union[Passive2FieldHidden, Passive2FieldVisible] = Field(discriminator="is_field_visible")
    finality: Union[FinalityFieldHidden, FinalityFieldVisible] = Field(discriminator="is_field_visible")

class VisionResponse(BaseModel):
    is_character_overview_reasoning: str
    result: Union[NotACharacterOverview, CharacterOverviewDetails] = Field(discriminator="is_character_overview")

#-----------------------------------------------------------------------------------------------
#   SYSTEM PROMPT
#-----------------------------------------------------------------------------------------------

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

#-----------------------------------------------------------------------------------------------
#   MAIN FEATURES
#-----------------------------------------------------------------------------------------------

import json
import ollama

def scan_images(filepaths):
    results = []
    
    for file in filepaths:
        response = ollama.chat(
            model='gemma3:4b',
            format=VisionResponse.model_json_schema(),
            messages=[
                {'role': 'system', 'content': SYSTEM_PROMPT},
                {'role': 'user', 'images': [file]}
            ]
        )
        
        parsed_response = VisionResponse.model_validate_json(response.message.content)
        new_dict = {"file": str(file), **parsed_response.model_dump()}
        results.append(new_dict)

    print(json.dumps(results, indent=4))
    return results

from dnd_ingest.ocr import extract_images_from_all_listed_files
scan_images(extract_images_from_all_listed_files())