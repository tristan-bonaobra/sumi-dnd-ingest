from dnd_ingest.db import db_engine
from sqlalchemy import text
from typing import Literal
from loguru import logger
from pathlib import Path
from enum import Enum
import ollama
import json

# -----------------------------------------------------------------------------------------------
#   SEED DIMENSION TABLES
# -----------------------------------------------------------------------------------------------

class TargetType(str, Enum):
    SINGLE = "Single"
    MULTI = "Multi"
    SELF = "Self"
    RANDOM = "Random"
    REVENGE = "Revenge"
    AUTO = "Auto"
    SACRIFICE = "Sacrifice"
    FIELD = "Field"
    NOT_APPLICABLE = "<null>"

class Effect(str, Enum):
    DAMAGE = "Damage"
    DOT = "DoT"
    CC = "CC"
    BUFF = "Buff"
    DEBUFF = "Debuff"
    CLEANSE = "Cleanse"
    SUSTAIN = "Sustain"
    ANTIHEAL = "Antiheal"
    STEALTH = "Stealth"
    PERCEPTION = "Perception"
    RESOURCES = "Resources"
    SUMMON = "Summon"
    PERSUASION = "Persuasion"
    ANY = "Any"
    NOT_APPLICABLE = "<null>"

def seed_tags():
    logger.info("Seeding tags")

    engine = db_engine.get_engine()
    with engine.begin() as conn:
        for e in TargetType:
            conn.execute(
                text("INSERT INTO target_type(name) VALUES (:name) ON CONFLICT DO NOTHING;"),
                {"name": e.value}
            )

        for e in Effect:
            conn.execute(
                text("INSERT INTO effect(name) VALUES (:name) ON CONFLICT DO NOTHING;"),
                {"name": e.value}
            )

# -----------------------------------------------------------------------------------------------
#   RESPONSE FORMAT
# -----------------------------------------------------------------------------------------------

def get_response_format():
    return {
        "type": "object",
        "properties": {
            "target_type": {
                "type": "string",
                "enum": [e.value for e in TargetType]
            },
            "effects": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [e.value for e in Effect]
                }
            }
        },
        "required": ["target_type", "effects"]
    }

# -----------------------------------------------------------------------------------------------
#   TAGGING
# -----------------------------------------------------------------------------------------------

SYSTEM_PROMPT = """
# Target Type Guide

Single (Affects one other ally or enemy)
Multi (Affects multiple allies or enemies)
Self (Affects the user)
Random (Affects a random ally or enemy)
Field (Affects the surroundings, such as a conjuring a summon or manipulating terrain)
Revenge (Takes effect upon receiving damage or debuffs)
Auto (Takes effect automatically as soon as a condition is met)
Sacrifice (Takes effect with a cost to health or life)

# Effect Guide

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

# Examples

Prompt: Apply [Charm] to a single enemy for 2 rounds.
Target type: Single
Effects: CC

Prompt: Inflict [Puppeted] to a single enemy for 5 rounds.
Target type: Single
Effects: CC

Prompt: Apply [Dark Plague] on a single target for 3 rounds.
Target type: Single
Effects: Damage

Prompt: Deal 2x [STR base] physical damage to target enemy.
Target type: Single
Effects: Damage

Prompt: Apply [Hex] on a single enemy.
Target type: Single
Effects: Debuff

Prompt: Apply [Hunter Mark] on a single target for 3 rounds.
Target type: Single
Effects: Debuff

Prompt: Apply [Slow] on all enemies for 1 round.
Target type: Multi
Effects: Debuff

Prompt: Inflict a random Debuff/Infliction to all enemies.
Target type: Multi
Effects: Debuff

Prompt: Apply a chosen infliction on the next Arrow Shot.
Target type: Self
Effects: Buff

Prompt: Consume all MP, granting INT for each MP consumed for 2 rounds.
Target type: Self
Effects: Buff

Prompt: Become invisible for 1 round.
Target type: Self
Effects: Stealth

Prompt: Channel a blood field that will deal [CHA base] Magic damage to all enemies. MP per second.
Target type: Multi
Effects: DoT

Prompt: Channel a hex field, enemies casting abilities will be inflected by [Hex]. MP per second.
Target type: Field
Effects: Debuff

Prompt: Convert [Ki] to [Regeneration].
Target type: Self
Effects: Sustain

Prompt: Gain [Defense+] for 3 rounds.
Target type: Self
Effects: Sustain

Prompt: Deal [CHA base] holy damage to all enemies.
Target type: Multi
Effects: Damage

Prompt: Deal [INT base] physical damage to all enemies.
Target type: Multi
Effects: Damage

Prompt: Deal [STR base] physical damage, applying [Imbalance] for 1 round.
Target type: Single
Effects: CC, Damage

Prompt: Deal [STR base] physical damage, applying [Stun] for 1 round.
Target type: Single
Effects: CC, Damage

Prompt: Disable target [Doorway].
Target type: Single
Effects: <null>

Prompt: Enable target [Doorway].
Target type: Single
Effects: Sustain

Prompt: Grant [Magic Shield] for you or an ally for 2 rounds.
Target type: Single
Effects: Sustain

Prompt: Gain [Obedience].
Target type: Multi
Effects: Any

Prompt: Gain [Serenity].
Target type: Multi
Effects: Sustain

Prompt: Party gains [Defense] for 2 rounds.
Target type: Multi
Effects: Sustain

Prompt: Grant [Parry].
Target type: Revenge
Effects: Damage

Prompt: Grant a single ally +1 [STR] and +1 [INT].
Target type: Single
Effects: Buff

Prompt: Grant a single ally [Double Cast].
Target type: Single
Effects: Buff

Prompt: Grant all allies [Inspire] and enemies [Discourage].
Target type: Multi
Effects: Buff

Prompt: Grant the party +1 STR and +1 DEX for 3 rounds.
Target type: Multi
Effects: Buff

Prompt: Inflict [Complete Submission] on a single target.
Target type: Single
Effects: Summon

Prompt: On a single enemy convert [Hel seal] to [Burn] for 3 rounds.
Target type: Single
Effects: DoT

Prompt: Target gains [Poison] for 2 rounds.
Target type: Single
Effects: DoT

Prompt: Remove [Invisibility] for enemies, and cleanses [Blindness] for allies.
Target type: Multi
Effects: Perception

Prompt: Remove all debuffs and inflictions from target ally.
Target type: Single
Effects: Cleanse

Prompt: Target ally gains [Immunity] for 2 rounds.
Target type: Single
Effects: Cleanse

Prompt: Remove all inflictions and debuffs on the caster.
Target type: Self
Effects: Cleanse

Prompt: Rewind a single target to the previous round health value.
Target type: Single
Effects: Any

Prompt: Target gains [Fortune].
Target type: Single
Effects: Any

Prompt: Summon [Bird Familiar].
Target type: Field
Effects: Summon

Prompt: Summon [Storm Totem] for 5 rounds.
Target type: Field
Effects: Summon

Prompt: Target ally gains [Warp].
Target type: Single
Effects: Stealth

Prompt: [Stun] a single enemy and another random enemy,.
Target type: Multi
Effects: CC

Prompt: [Stun] all enemies and deal half [WIS base] dark damage.
Target type: Multi
Effects: CC

Prompt: Abilities grant [Bladedancer Form] until attacked.
Target type: Self
Effects: Buff

Prompt: Gain +1 CHA for each enemy inflicted with [Strung].
Target type: Self
Effects: Buff

Prompt: Ability to speak to animals.
Target type: Self
Effects: Perception

Prompt: Gain 1+ warding efficiency.
Target type: Self
Effects: Perception

Prompt: All enemies gain [Slippery].
Target type: Multi
Effects: Debuff

Prompt: Allies gain +1 Spell Level.
Target type: Multi
Effects: Buff

Prompt: Grant +1 Level for familiars.
Target type: Multi
Effects: Buff

Prompt: Casting spells applies [Regeneration] to a random ally.
Target type: Random
Effects: Sustain

Prompt: Casting spells inflict [Poison] on a random enemy for 2 rounds.
Target type: Random
Effects: Antiheal, DoT

Prompt: Critical hits on enemies will apply [Mirror] for 1 round.
Target type: Multi
Effects: Damage

Prompt: Dealing damage will heal you.
Target type: Self
Effects: Sustain

Prompt: Dealing magic damage will heal you for half the amount.
Target type: Self
Effects: Sustain

Prompt: Evert third ability used, enter [Stage Mode] for 3 rounds.
Target type: Auto
Effects: Cleanse

Prompt: Every 3 rounds, flip a coin to receive bonuses.
Target type: Self
Effects: Resources

Prompt: Gain advantage and proficiency in spellcrafting and witch arts.
Target type: Self
Effects: Resources

Prompt: Every round, cleanse a random ally of one debuff, infliction, or crowd control.
Target type: Random
Effects: Cleanse

Prompt: Gain +1 STR and +1 CON when weapon slot is empty.
Target type: Sacrifice
Effects: Buff

Prompt: Gain -3 CON. On death, ressurect with 50% max health. Refreshes every battle.
Target type: Sacrifice
Effects: Sustain

Prompt: If you cant spend mana to cast a spell, consume your health instead for twice the cost.
Target type: Sacrifice
Effects: Sustain

Prompt: Gain [Doorway].
Target type: Multi
Effects: Sustain

Prompt: On turn skip, all party members gain [Defense] for 1 round.
Target type: Multi
Effects: Sustain

Prompt: Gain advantage on dodge rolls.
Target type: Self
Effects: Stealth

Prompt: Gain advantage on lock picking.
Target type: Self
Effects: Any

Prompt: Gain immunity to inflictions and debuffs.
Target type: Self
Effects: Cleanse

Prompt: Party gains +1 on rolls.
Target type: Multi
Effects: Any

Prompt: Party gains dodge advantage.
Target type: Multi
Effects: Stealth

Prompt: Party gains immunity to fire damage.
Target type: Multi
Effects: Cleanse

Prompt: Taking damage from enemies with [Passage] causes them to receive the same amount of damage.
Target type: Revenge
Effects: Damage

Prompt: Upon dying, deal x2 [INT base] light damage on all enemies.
Target type: Revenge
Effects: Damage

Prompt: Taking damage grants [Defense] for 1 round.
Target type: Revenge
Effects: Sustain

Prompt: Taking damage while having [Rage] grants a stack of [Mediate].
Target type: Revenge
Effects: Buff

Prompt: While below 50% HP, gain [Level] STR.
Target type: Revenge
Effects: Buff

Prompt: The next ally that dies will be resurrected. Occurs once per battle.
Target type: Single
Effects: Sustain

Prompt: [Fear], [Stun], and [Slow] triggers Dread on the target.
Target type: Auto
Effects: Damage

Prompt: [Stun] enemies automatically casts Open Fire on them at no cost.
Target type: Auto
Effects: Damage

Carefully consider what is explicitly stated in the skill's description. Stick to that, and don't make anything up.
"""

SkillType = Literal["ability", "passive"]
script_dir = Path(__file__).parent

def insert_tags_for_skills(skill_type: SkillType):
    engine = db_engine.get_engine()
    with engine.connect() as conn:
        rows = conn.execute(text(f"SELECT * FROM {skill_type};")).fetchall()
        n_rows = len(rows)

    i = 0
    for row in rows:
        if i == 0:
            logger.info(f"Reading system prompt ({len(SYSTEM_PROMPT.encode("utf-8"))} characters)")

        i += 1
        progress = round((i / round(n_rows)) * 100)

        skill_name = getattr(row, "name", "<?>")
        logger.info(f"Inserting tags for {skill_type} {skill_name} ({progress}% progress)")

        bot_response = ollama.chat(
            model="llama3.2",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": getattr(row, "def")}
            ],
            format=get_response_format(),
            options={
                "temperature": 0,
                "seed": 0,
            },
        )
        bot_response = json.loads(bot_response.message.content)

        with engine.connect() as conn:
            conn.execute(
                text(f"""
                    INSERT INTO {skill_type}_target_type ({skill_type}_id, type_id)
                    SELECT :skill_id, id 
                    FROM target_type 
                    WHERE target_type.name = :generated_target_type
                    ON CONFLICT ({skill_type}_id, type_id) DO NOTHING;
                """),
                {"skill_id": row.id, "generated_target_type": bot_response["target_type"]}
            )

            for generated_effect in bot_response["effects"]:
                conn.execute(
                    text(f"""
                        INSERT INTO {skill_type}_effect ({skill_type}_id, effect_id)
                        SELECT :skill_id, id 
                        FROM effect 
                        WHERE effect.name = :generated_effect
                        ON CONFLICT ({skill_type}_id, effect_id) DO NOTHING;
                    """),
                    {"skill_id": row.id, "generated_effect": generated_effect}
                )

            conn.commit()

    logger.info(f"Finished inserting tags for {i} {skill_type} skills")