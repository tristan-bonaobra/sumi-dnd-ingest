from typing import Literal, Optional, Union
from pydantic import BaseModel, Field
from pathlib import Path
from loguru import logger
import ollama

#-----------------------------------------------------------------------------------------------
#   ENUMS(ISH)
#-----------------------------------------------------------------------------------------------

StatType = Literal[
    "Strength",
    "Dexterity",
    "Constitution",
    "Intelligence",
    "Wisdom",
    "Charisma",
]

TargetType = Literal[
    "Single",
    "Multi",
    "Self",
    "Random",
    "Field",
    "Revenge",
    "Auto",
    "Sacrifice",
]

Effect = Literal[
    "<null>",
    "Damage",
    "DoT",
    "CC",
    "Buff",
    "Debuff",
    "Cleanse",
    "Sustain",
    "Antiheal",
    "Stealth",
    "Perception",
    "Resources",
    "Summon",
    "Persuasion",
    "Any",
]

#-----------------------------------------------------------------------------------------------
#   PROMPTS
#-----------------------------------------------------------------------------------------------

SYSTEM_PROMPT = """
You are an image interpreter for RPG character overviews.

If text is unclear, you may fill the blanks. If a field is missing entirely, return null.
"""

IMAGE_CLASSIFICATION_REMINDER = """
A "character overview" must include text and cards detailing the following:

An RPG character's name in the largest card
A small Abilities card in the top right
A small Passives card in the middle right
A small Finality card in the bottom right

If the image is gameplay, an inventory screen, a main menu, or otherwise unrelated, set is_character_overview to false.
"""

STAT_REMINDER = """
Scan the image for a character's main or sub stats, which could be the following:

Strength
Dexterity
Constitution
Intelligence
Wisdom
Charisma

If none, leave blank.
"""

TARGET_TYPE_REMINDER = """
Select the skill's target type:

Single (Affects one other ally or enemy)
Multi (Affects multiple allies or enemies)
Self (Affects the user)
Random (Affects a random ally or enemy)
Field (Affects the surroundings, such as a conjuring a summon or manipulating terrain)
Revenge (Takes effect upon receiving damage or debuffs)
Auto (Takes effect automatically as soon as a condition is met)
Sacrifice (Takes effect with a cost to health or life)
"""

EFFECT_REMINDER = """
Select the skill's effect:

Damage (Deals damage, reducing the target's health)
DoT (Explicitly deals damage ticks over time)
CC (Crowd control, limiting mobility or suppressing abilities)
Buff (Boosts a stat or capability)
Debuff (Decreases a stat or the effectiveness an ability)
Cleanse (Cures inflictions such as debuffs, crowd control, or damage over time)
Sustain (Heals, reduces damage taken, or otherwise improves longevity)
Antiheal (Decreases or negates the effect of healing or sustain)
Stealth (Prevents being targeted entirely)
Perception (Reveals otherwise hidden information)
Resources (Manifests materials, tools, ammunition, etc.)
Summon (Manifests an autonomous entity onto the field)
Persuasion (Influences motive, feelings, or speech)
Any (Enables any possible effect, e.g. luck and roll chances)
<null> (No or unknown effect)
"""

#-----------------------------------------------------------------------------------------------
#   FORM TEMPLATES
#-----------------------------------------------------------------------------------------------

class SkillHidden(BaseModel):
    is_field_visible: Literal[False]

class SkillVisible(BaseModel):
    is_field_visible: Literal[True]

    # Basics
    name: str
    description: str

    # Target type
    # target_type_reasoning: str
    # target_type: TargetType

    # Effect
    # effect_reasoning: str
    # effect_type: Effect

class SkillCost(BaseModel):
    ac_cost: Optional[int] = None

class ResourceSkillHidden(SkillHidden): pass
class ResourceSkillVisible(SkillVisible, SkillCost): pass
class FreeSkillHidden(SkillHidden): pass
class FreeSkillVisible(SkillVisible): pass

#-----------------------------------------------------------------------------------------------
#   TOP-LEVEL CONDITIONALS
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
    is_character_overview: Literal[True]

    # Sanity check
    do_you_see_a_field_called_basic_attack_in_the_bottom_left_of_the_image_or_just_empty_space_explain: str
    basic_attack: Union[BasicAttackFieldHidden, BasicAttackFieldVisible] = Field(discriminator="is_field_visible")
    comprehensive_summary_scratchpad: str
    confirm_that_you_are_ready_to_copy_the_information_from_the_summary_into_the_below_fields: str
    
    # The name is really the only mandatory class-specific field here if we're prioritizing skills
    character_name: str

    # Class stats
    # stat_reminder: str = Field(json_schema_extra={"enum": [STAT_REMINDER]})
    # main_stat: Optional[StatType] = None
    # sub_stats: Optional[list[StatType]] = Field(default=None, max_length=2)

    # Other class details
    # character_description: Optional[str] = None
    # main_roles: Optional[list[str]] = Field(default=None, max_length=3)

    # Skills, which are the important bit, if they exist
    # target_type_reminder: str = Field(json_schema_extra={"enum": [TARGET_TYPE_REMINDER]})
    # effect_reminder: str = Field(json_schema_extra={"enum": [EFFECT_REMINDER]})
    ability_1: Union[Ability1FieldHidden, Ability1FieldVisible] = Field(discriminator="is_field_visible")
    ability_2: Union[Ability2FieldHidden, Ability2FieldVisible] = Field(discriminator="is_field_visible")
    passive_1: Union[Passive1FieldHidden, Passive1FieldVisible] = Field(discriminator="is_field_visible")
    passive_2: Union[Passive2FieldHidden, Passive2FieldVisible] = Field(discriminator="is_field_visible")
    finality: Union[FinalityFieldHidden, FinalityFieldVisible] = Field(discriminator="is_field_visible")

class VisionResponse(BaseModel):
    image_classification_reminder: str = Field(json_schema_extra={"enum": [IMAGE_CLASSIFICATION_REMINDER]})
    image_classification_reasoning: str
    scan_data: Union[NotACharacterOverview, CharacterOverviewDetails] = Field(discriminator="is_character_overview")

#-----------------------------------------------------------------------------------------------
#   MAIN FEATURES
#-----------------------------------------------------------------------------------------------

def scan_images(filepaths):
    scans = []
    
    for file in filepaths:
        logger.info(f"Scanning {Path(file).name}")

        response = ollama.chat(
            model='gemma3:4b',
            format=VisionResponse.model_json_schema(),
            options={'num_predict': -1},
            messages=[
                {'role': 'system', 'content': SYSTEM_PROMPT},
                {'role': 'user', 'images': [file]}
            ]
        )
        
        parsed_response = VisionResponse.model_validate_json(response.message.content)
        if parsed_response.scan_data.is_character_overview:
            scan = {"file": str(file), **parsed_response.model_dump()}
            scans.append(scan)

    logger.info(f"Finished scanning {len(filepaths)} images")
    return scans