----------------------------------------------------------------------------------------------
-- DIMENSIONS
----------------------------------------------------------------------------------------------

CREATE TABLE class (
	id SERIAL PRIMARY KEY,
	name TEXT UNIQUE,
	parent_id INT REFERENCES class(id) ON DELETE CASCADE
);

CREATE TABLE stat (
	id SERIAL PRIMARY KEY,
	name TEXT UNIQUE,
	short CHAR(3) UNIQUE
);

CREATE TABLE stat_type (
	id SERIAL PRIMARY KEY,
	name TEXT UNIQUE,
	short VARCHAR(2) UNIQUE
);

CREATE TABLE ability (
	id SERIAL PRIMARY KEY,
	name TEXT UNIQUE,
	def TEXT,
	cd INT,
	mp_cost INT
);

CREATE TABLE attack (
	id SERIAL PRIMARY KEY,
	name TEXT UNIQUE,
	def TEXT,
	cd INT,
	mp_cost INT
);

CREATE TABLE passive (
	id SERIAL PRIMARY KEY,
	name TEXT UNIQUE,
	def TEXT
);

CREATE TABLE finality (
	id SERIAL PRIMARY KEY,
	name TEXT UNIQUE,
	def TEXT
);

CREATE TABLE target_type (
    id SERIAL PRIMARY KEY,
    name TEXT UNIQUE
);

CREATE TABLE effect (
    id SERIAL PRIMARY KEY,
    name TEXT UNIQUE
);

CREATE TABLE keyword (
    id SERIAL PRIMARY KEY,
    name TEXT UNIQUE,
    def TEXT
);

----------------------------------------------------------------------------------------------
-- JOINT TABLES
----------------------------------------------------------------------------------------------

CREATE TABLE class_stat (
	class_id INT REFERENCES class(id) ON DELETE CASCADE,
	stat_id INT REFERENCES stat(id) ON DELETE CASCADE,
	type_id INT REFERENCES stat_type(id) ON DELETE CASCADE,
	PRIMARY KEY (class_id, stat_id)
);

CREATE TABLE class_ability (
	class_id INT REFERENCES class(id) ON DELETE CASCADE,
	ability_id INT REFERENCES ability(id) ON DELETE CASCADE,
	PRIMARY KEY (class_id, ability_id)
);

CREATE TABLE class_attack (
	class_id INT REFERENCES class(id) ON DELETE CASCADE,
	attack_id INT REFERENCES attack(id) ON DELETE CASCADE,
	PRIMARY KEY (class_id, attack_id)
);

CREATE TABLE class_passive (
	class_id INT REFERENCES class(id) ON DELETE CASCADE,
	passive_id INT REFERENCES passive(id) ON DELETE CASCADE,
	PRIMARY KEY (class_id, passive_id)
);

CREATE TABLE class_finality (
	class_id INT REFERENCES class(id) ON DELETE CASCADE,
	finality_id INT REFERENCES finality(id) ON DELETE CASCADE,
	PRIMARY KEY (class_id, finality_id)
);

CREATE TABLE ability_target_type (
    ability_id INT REFERENCES ability(id) ON DELETE CASCADE,
    type_id INT REFERENCES target_type(id) ON DELETE CASCADE,
    PRIMARY KEY (ability_id, type_id)
);

CREATE TABLE ability_effect (
    ability_id INT REFERENCES ability(id) ON DELETE CASCADE,
    effect_id INT REFERENCES effect(id) ON DELETE CASCADE,
    PRIMARY KEY (ability_id, effect_id)
);

CREATE TABLE ability_keyword (
    ability_id INT REFERENCES ability(id) ON DELETE CASCADE,
    keyword_id INT REFERENCES keyword(id) ON DELETE CASCADE,
    PRIMARY KEY (ability_id, keyword_id)
);

CREATE TABLE attack_target_type (
    attack_id INT REFERENCES attack(id) ON DELETE CASCADE,
    type_id INT REFERENCES target_type(id) ON DELETE CASCADE,
    PRIMARY KEY (attack_id, type_id)
);

CREATE TABLE attack_effect (
    attack_id INT REFERENCES attack(id) ON DELETE CASCADE,
    effect_id INT REFERENCES effect(id) ON DELETE CASCADE,
    PRIMARY KEY (attack_id, effect_id)
);

CREATE TABLE attack_keyword (
    attack_id INT REFERENCES attack(id) ON DELETE CASCADE,
    keyword_id INT REFERENCES keyword(id) ON DELETE CASCADE,
    PRIMARY KEY (attack_id, keyword_id)
);

CREATE TABLE passive_target_type (
    passive_id INT REFERENCES passive(id) ON DELETE CASCADE,
    type_id INT REFERENCES target_type(id) ON DELETE CASCADE,
    PRIMARY KEY (passive_id, type_id)
);

CREATE TABLE passive_effect (
    passive_id INT REFERENCES passive(id) ON DELETE CASCADE,
    effect_id INT REFERENCES effect(id) ON DELETE CASCADE,
    PRIMARY KEY (passive_id, effect_id)
);

CREATE TABLE passive_keyword (
    passive_id INT REFERENCES passive(id) ON DELETE CASCADE,
    keyword_id INT REFERENCES keyword(id) ON DELETE CASCADE,
    PRIMARY KEY (passive_id, keyword_id)
);

CREATE TABLE finality_target_type (
    finality_id INT REFERENCES finality(id) ON DELETE CASCADE,
    type_id INT REFERENCES target_type(id) ON DELETE CASCADE,
    PRIMARY KEY (finality_id, type_id)
);

CREATE TABLE finality_effect (
    finality_id INT REFERENCES finality(id) ON DELETE CASCADE,
    effect_id INT REFERENCES effect(id) ON DELETE CASCADE,
    PRIMARY KEY (finality_id, effect_id)
);

CREATE TABLE finality_keyword (
    finality_id INT REFERENCES finality(id) ON DELETE CASCADE,
    keyword_id INT REFERENCES keyword(id) ON DELETE CASCADE,
    PRIMARY KEY (finality_id, keyword_id)
);

CREATE TABLE keyword_effect (
    keyword_id INT REFERENCES keyword(id) ON DELETE CASCADE,
    effect_id INT REFERENCES effect(id) ON DELETE CASCADE,
    PRIMARY KEY (keyword_id, effect_id)
);

----------------------------------------------------------------------------------------------
-- INDICES
----------------------------------------------------------------------------------------------

CREATE INDEX idx_class_parent_id ON class(parent_id);

CREATE INDEX idx_class_stat_stat_id ON class_stat(stat_id);
CREATE INDEX idx_class_stat_type_id ON class_stat(type_id);

CREATE INDEX idx_class_ability_ability_id ON class_ability(ability_id);
CREATE INDEX idx_class_attack_attack_id ON class_attack(attack_id);
CREATE INDEX idx_class_passive_passive_id ON class_passive(passive_id);
CREATE INDEX idx_class_finality_finality_id ON class_finality(finality_id);

CREATE INDEX idx_ability_target_type_type_id ON ability_target_type(type_id);
CREATE INDEX idx_ability_effect_effect_id ON ability_effect(effect_id);
CREATE INDEX idx_ability_keyword_keyword_id ON ability_keyword(keyword_id);

CREATE INDEX idx_attack_target_type_type_id ON attack_target_type(type_id);
CREATE INDEX idx_attack_effect_effect_id ON attack_effect(effect_id);
CREATE INDEX idx_attack_keyword_keyword_id ON attack_keyword(keyword_id);

CREATE INDEX idx_passive_target_type_type_id ON passive_target_type(type_id);
CREATE INDEX idx_passive_effect_effect_id ON passive_effect(effect_id);
CREATE INDEX idx_passive_keyword_keyword_id ON passive_keyword(keyword_id);

CREATE INDEX idx_finality_target_type_type_id ON finality_target_type(type_id);
CREATE INDEX idx_finality_effect_effect_id ON finality_effect(effect_id);
CREATE INDEX idx_finality_keyword_keyword_id ON finality_keyword(keyword_id);

CREATE INDEX idx_keyword_effect_effect_id ON keyword_effect(effect_id);

----------------------------------------------------------------------------------------------
-- FUNCTIONS
----------------------------------------------------------------------------------------------

CREATE FUNCTION add_class_stat (
    for_class_id INT,
    new_short CHAR(3),
    new_stat_type INT
) RETURNS void AS $$
    BEGIN
        INSERT INTO class_stat(class_id, stat_id, type_id) VALUES (for_class_id, (SELECT id FROM stat WHERE short = new_short), new_stat_type);
    END;
$$ LANGUAGE plpgsql;

CREATE FUNCTION add_class_ability (
    for_class_id INT,
    new_name TEXT,
    new_def TEXT,
    new_cd INT,
    new_mp_cost INT,
    new_target_type_name TEXT DEFAULT '<null>',
    new_effect_names TEXT[] DEFAULT ARRAY['<null>'],
    new_keywords TEXT[] DEFAULT ARRAY['<null>']
) RETURNS INT AS $$
    DECLARE
        new_ability_id INT;
        new_effect_name TEXT;
        new_keyword TEXT;
    BEGIN
        new_effect_names := COALESCE(new_effect_names, ARRAY['<null>']);
        INSERT INTO ability(name, def, cd, mp_cost) VALUES (new_name, new_def, new_cd, new_mp_cost) RETURNING id INTO new_ability_id;
        INSERT INTO class_ability(class_id, ability_id) VALUES (for_class_id, new_ability_id);
        INSERT INTO ability_target_type(ability_id, type_id) VALUES (new_ability_id, (SELECT id FROM target_type WHERE name = new_target_type_name));
        FOREACH new_effect_name IN ARRAY new_effect_names LOOP
            INSERT INTO ability_effect(ability_id, effect_id)
            VALUES (new_ability_id, (SELECT id FROM effect WHERE name = new_effect_name));
        END LOOP;
        FOREACH new_keyword IN ARRAY new_keywords LOOP
            INSERT INTO ability_keyword(ability_id, keyword_id) VALUES (new_ability_id, (SELECT id FROM keyword WHERE name = new_keyword));
        END LOOP;
        RETURN new_ability_id;
    END;
$$ LANGUAGE plpgsql;

CREATE FUNCTION add_class_attack (
    for_class_id INT,
    new_name TEXT,
    new_def TEXT,
    new_cd INT,
    new_mp_cost INT,
    new_target_type_name TEXT DEFAULT '<null>',
    new_effect_names TEXT[] DEFAULT ARRAY['<null>'],
    new_keywords TEXT[] DEFAULT ARRAY['<null>']
) RETURNS INT AS $$
    DECLARE
        new_attack_id INT;
        new_effect_name TEXT;
        new_keyword TEXT;
    BEGIN
        new_effect_names := COALESCE(new_effect_names, ARRAY['<null>']);
        INSERT INTO attack(name, def, cd, mp_cost) VALUES (new_name, new_def, new_cd, new_mp_cost) RETURNING id INTO new_attack_id;
        INSERT INTO class_attack(class_id, attack_id) VALUES (for_class_id, new_attack_id);
        INSERT INTO attack_target_type(attack_id, type_id) VALUES (new_attack_id, (SELECT id FROM target_type WHERE name = new_target_type_name));
        FOREACH new_effect_name IN ARRAY new_effect_names LOOP
            INSERT INTO attack_effect(attack_id, effect_id)
            VALUES (new_attack_id, (SELECT id FROM effect WHERE name = new_effect_name));
        END LOOP;
        FOREACH new_keyword IN ARRAY new_keywords LOOP
            INSERT INTO attack_keyword(attack_id, keyword_id) VALUES (new_attack_id, (SELECT id FROM keyword WHERE name = new_keyword));
        END LOOP;
        RETURN new_attack_id;
    END;
$$ LANGUAGE plpgsql;

CREATE FUNCTION add_class_passive (
    for_class_id INT,
    new_name TEXT,
    new_def TEXT,
    new_target_type_name TEXT DEFAULT '<null>',
    new_effect_names TEXT[] DEFAULT ARRAY['<null>'],
    new_keywords TEXT[] DEFAULT ARRAY['<null>']
) RETURNS INT AS $$
    DECLARE
        new_passive_id INT;
        new_effect_name TEXT;
        new_keyword TEXT;
    BEGIN
        new_effect_names := COALESCE(new_effect_names, ARRAY['<null>']);
        INSERT INTO passive(name, def) VALUES (new_name, new_def) RETURNING id INTO new_passive_id;
        INSERT INTO class_passive(class_id, passive_id) VALUES (for_class_id, new_passive_id);
        INSERT INTO passive_target_type(passive_id, type_id) VALUES (new_passive_id, (SELECT id FROM target_type WHERE name = new_target_type_name));
        FOREACH new_effect_name IN ARRAY new_effect_names LOOP
            INSERT INTO passive_effect(passive_id, effect_id)
            VALUES (new_passive_id, (SELECT id FROM effect WHERE name = new_effect_name));
        END LOOP;
        FOREACH new_keyword IN ARRAY new_keywords LOOP
            INSERT INTO passive_keyword(passive_id, keyword_id) VALUES (new_passive_id, (SELECT id FROM keyword WHERE name = new_keyword));
        END LOOP;
        RETURN new_passive_id;
    END;
$$ LANGUAGE plpgsql;

CREATE FUNCTION add_class_finality (
    for_class_id INT,
    new_name TEXT,
    new_def TEXT,
    new_target_type_name TEXT DEFAULT '<null>',
    new_effect_names TEXT[] DEFAULT ARRAY['<null>'],
    new_keywords TEXT[] DEFAULT ARRAY['<null>']
) RETURNS INT AS $$
    DECLARE
        new_finality_id INT;
        new_effect_name TEXT;
        new_keyword TEXT;
    BEGIN
        new_effect_names := COALESCE(new_effect_names, ARRAY['<null>']);
        INSERT INTO finality(name, def) VALUES (new_name, new_def) RETURNING id INTO new_finality_id;
        INSERT INTO class_finality(class_id, finality_id) VALUES (for_class_id, new_finality_id);
        INSERT INTO finality_target_type(finality_id, type_id) VALUES (new_finality_id, (SELECT id FROM target_type WHERE name = new_target_type_name));
        FOREACH new_effect_name IN ARRAY new_effect_names LOOP
            INSERT INTO finality_effect(finality_id, effect_id)
            VALUES (new_finality_id, (SELECT id FROM effect WHERE name = new_effect_name));
        END LOOP;
        FOREACH new_keyword IN ARRAY new_keywords LOOP
            INSERT INTO finality_keyword(finality_id, keyword_id) VALUES (new_finality_id, (SELECT id FROM keyword WHERE name = new_keyword));
        END LOOP;
        RETURN new_finality_id;
    END;
$$ LANGUAGE plpgsql;

CREATE FUNCTION add_keyword (
    new_name TEXT,
    new_def TEXT,
    new_effect_names TEXT[] DEFAULT ARRAY['<null>']
) RETURNS INT AS $$
    DECLARE
        new_keyword_id INT;
        new_effect_name TEXT;
    BEGIN
        new_effect_names := COALESCE(new_effect_names, ARRAY['<null>']);
        INSERT INTO keyword(name, def) VALUES (new_name, new_def) RETURNING id INTO new_keyword_id;
        FOREACH new_effect_name IN ARRAY new_effect_names LOOP
            INSERT INTO keyword_effect(keyword_id, effect_id) VALUES (new_keyword_id, (SELECT id FROM effect WHERE name = new_effect_name));
        END LOOP;
        RETURN new_keyword_id;
    END;
$$ LANGUAGE plpgsql;

----------------------------------------------------------------------------------------------
-- SUBVIEWS
----------------------------------------------------------------------------------------------

CREATE VIEW v_ability_effects AS SELECT
    ability.id AS ability_id,
    ARRAY_TO_STRING(ARRAY_AGG(effect.name), ', ') AS all
FROM ability
LEFT JOIN ability_effect ON ability_effect.ability_id = ability.id
LEFT JOIN effect ON effect.id = ability_effect.effect_id
GROUP BY ability.id;

CREATE VIEW v_attack_effects AS SELECT
    attack.id AS attack_id,
    ARRAY_TO_STRING(ARRAY_AGG(effect.name), ', ') AS all
FROM attack
LEFT JOIN attack_effect ON attack_effect.attack_id = attack.id
LEFT JOIN effect ON effect.id = attack_effect.effect_id
GROUP BY attack.id;

CREATE VIEW v_passive_effects AS SELECT
    passive.id AS passive_id,
    ARRAY_TO_STRING(ARRAY_AGG(effect.name), ', ') AS all
FROM passive
LEFT JOIN passive_effect ON passive_effect.passive_id = passive.id
LEFT JOIN effect ON effect.id = passive_effect.effect_id
GROUP BY passive.id;

CREATE VIEW v_finality_effects AS SELECT
    finality.id AS finality_id,
    ARRAY_TO_STRING(ARRAY_AGG(effect.name), ', ') AS all
FROM finality
LEFT JOIN finality_effect ON finality_effect.finality_id = finality.id
LEFT JOIN effect ON effect.id = finality_effect.effect_id
GROUP BY finality.id;

CREATE VIEW v_class_ability AS SELECT
    class.name AS "Class",
    'Ability' AS "Skill Type",
    ability.name AS "Skill",
    target_type.name AS "Target Type",
    v_ability_effects.all AS "Effects",
    ability.cd::text AS "CD",
    ability.mp_cost::text AS "MP",
    ability.def AS "Definition"
FROM class
LEFT JOIN class_ability ON class_ability.class_id = class.id
LEFT JOIN ability ON ability.id = class_ability.ability_id
LEFT JOIN ability_target_type ON ability_target_type.ability_id = ability.id
LEFT JOIN target_type ON target_type.id = ability_target_type.type_id
LEFT JOIN v_ability_effects ON v_ability_effects.ability_id = ability.id;

CREATE VIEW v_class_attack AS SELECT
    class.name AS "Class",
    'Basic Attack' AS "Skill Type",
    attack.name AS "Skill",
    target_type.name AS "Target Type",
    v_attack_effects.all AS "Effects",
    attack.cd::text AS "CD",
    attack.mp_cost::text AS "MP",
    attack.def AS "Definition"
FROM class
LEFT JOIN class_attack ON class_attack.class_id = class.id
LEFT JOIN attack ON attack.id = class_attack.attack_id
LEFT JOIN attack_target_type ON attack_target_type.attack_id = attack.id
LEFT JOIN target_type ON target_type.id = attack_target_type.type_id
LEFT JOIN v_attack_effects ON v_attack_effects.attack_id = attack.id;

CREATE VIEW v_class_passive AS SELECT
    class.name AS "Class",
    'Passive' AS "Skill Type",
    passive.name AS "Skill",
    target_type.name AS "Target Type",
    v_passive_effects.all AS "Effects",
    '<null>' AS "CD",
    '<null>' AS "MP",
    passive.def AS "Definition"
FROM class
LEFT JOIN class_passive ON class_passive.class_id = class.id
LEFT JOIN passive ON passive.id = class_passive.passive_id
LEFT JOIN passive_target_type ON passive_target_type.passive_id = passive.id
LEFT JOIN target_type ON target_type.id = passive_target_type.type_id
LEFT JOIN v_passive_effects ON v_passive_effects.passive_id = passive.id;

CREATE VIEW v_class_finality AS SELECT
    class.name AS "Class",
    'Finality' AS "Skill Type",
    finality.name AS "Skill",
    target_type.name AS "Target Type",
    v_finality_effects.all AS "Effects",
    '<null>' AS "CD",
    '<null>' AS "MP",
    finality.def AS "Definition"
FROM class
LEFT JOIN class_finality ON class_finality.class_id = class.id
LEFT JOIN finality ON finality.id = class_finality.finality_id
LEFT JOIN finality_target_type ON finality_target_type.finality_id = finality.id
LEFT JOIN target_type ON target_type.id = finality_target_type.type_id
LEFT JOIN v_finality_effects ON v_finality_effects.finality_id = finality.id;

----------------------------------------------------------------------------------------------
-- MAIN VIEWS
----------------------------------------------------------------------------------------------

CREATE VIEW skill_search AS SELECT * FROM v_class_ability
UNION ALL SELECT * FROM v_class_attack
UNION ALL SELECT * FROM v_class_passive
UNION ALL SELECT * FROM v_class_finality
ORDER BY "Class", "Skill Type";

CREATE VIEW keyword_search AS SELECT
    keyword.name AS "Keyword",
    ARRAY_TO_STRING(ARRAY_AGG(DISTINCT effect.name), ', ') AS "Effects",
    keyword.def AS "Definition",
    ARRAY_TO_STRING(ARRAY_AGG(DISTINCT class.name), CHR(10)) AS "Classes",
    ARRAY_TO_STRING(ARRAY_AGG(DISTINCT ability.name), CHR(10)) AS "Abilities",
    ARRAY_TO_STRING(ARRAY_AGG(DISTINCT attack.name), CHR(10)) AS "Basic Attacks",
    ARRAY_TO_STRING(ARRAY_AGG(DISTINCT passive.name), CHR(10)) AS "Passives",
    ARRAY_TO_STRING(ARRAY_AGG(DISTINCT finality.name), CHR(10)) AS "Finalities"
FROM keyword
LEFT JOIN keyword_effect ON keyword_effect.keyword_id = keyword.id
LEFT JOIN effect ON effect.id = keyword_effect.effect_id
LEFT JOIN ability_keyword ON ability_keyword.keyword_id = keyword.id
LEFT JOIN attack_keyword ON attack_keyword.keyword_id = keyword.id
LEFT JOIN passive_keyword ON passive_keyword.keyword_id = keyword.id
LEFT JOIN finality_keyword ON finality_keyword.keyword_id = keyword.id
LEFT JOIN ability ON ability.id = ability_keyword.ability_id
LEFT JOIN attack ON attack.id = attack_keyword.attack_id
LEFT JOIN passive ON passive.id = passive_keyword.passive_id
LEFT JOIN finality ON finality.id = finality_keyword.finality_id
LEFT JOIN class_ability ON class_ability.ability_id = ability.id
LEFT JOIN class_attack ON class_attack.attack_id = attack.id
LEFT JOIN class_passive ON class_passive.passive_id = passive.id
LEFT JOIN class_finality ON class_finality.finality_id = finality.id
LEFT JOIN class ON class.id = class_ability.class_id
    OR class.id = class_attack.class_id
    OR class.id = class_passive.class_id
    OR class.id = class_finality.finality_id
GROUP BY keyword.name, keyword.def
ORDER BY keyword.name;