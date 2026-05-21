"""Team data for the 2026 FIFA World Cup — 48 teams, 12 groups."""

from dataclasses import dataclass

from data.probabilities import (
    compute_team_strength,
    compute_win_probability,
    derive_attack_strength,
    derive_defense_strength,
)


@dataclass
class Team:
    name: str
    group: str
    fifa_ranking: int
    win_probability: float
    strength: float
    attack: float
    defense: float
    flag_emoji: str


# Win probabilities derived from betting odds (Sportium/Betway/Retabet/bet365, May 2026)
# Normalized from average decimal odds; overround ~22.34%
WIN_PROBABILITIES = {
    "México": 0.0107,
    "Sudáfrica": 0.0012,
    "Corea del Sur": 0.0019,
    "República Checa": 0.0031,
    "Canadá": 0.0054,
    "Bosnia y Herzegovina": 0.0035,
    "Catar": 0.0011,
    "Suiza": 0.0121,
    "Brasil": 0.0859,
    "Marruecos": 0.0145,
    "Haití": 0.0005,
    "Escocia": 0.0038,
    "Estados Unidos": 0.0117,
    "Paraguay": 0.0054,
    "Australia": 0.0019,
    "Turquía": 0.0101,
    "Alemania": 0.0629,
    "Curazao": 0.0005,
    "Costa de Marfil": 0.0029,
    "Ecuador": 0.0103,
    "Países Bajos": 0.0377,
    "Japón": 0.0160,
    "Suecia": 0.0070,
    "Túnez": 0.0016,
    "Bélgica": 0.0248,
    "Egipto": 0.0029,
    "Irán": 0.0019,
    "Nueva Zelanda": 0.0009,
    "España": 0.1505,
    "Cabo Verde": 0.0007,
    "Arabia Saudita": 0.0012,
    "Uruguay": 0.0126,
    "Francia": 0.1323,
    "Senegal": 0.0101,
    "Noruega": 0.0303,
    "Irak": 0.0008,
    "Argentina": 0.0906,
    "Argelia": 0.0022,
    "Austria": 0.0061,
    "Jordania": 0.0007,
    "Portugal": 0.0721,
    "Colombia": 0.0211,
    "Uzbekistán": 0.0007,
    "RD Congo": 0.0016,
    "Inglaterra": 0.1112,
    "Croacia": 0.0101,
    "Ghana": 0.0021,
    "Panamá": 0.0007,
}

# Groups with FIFA rankings
GROUPS_RAW = {
    "A": [
        ("México", 15),
        ("Sudáfrica", 61),
        ("Corea del Sur", 22),
        ("República Checa", 37),
    ],
    "B": [
        ("Canadá", 27),
        ("Bosnia y Herzegovina", 60),
        ("Catar", 51),
        ("Suiza", 17),
    ],
    "C": [
        ("Brasil", 5),
        ("Marruecos", 11),
        ("Haití", 84),
        ("Escocia", 36),
    ],
    "D": [
        ("Estados Unidos", 14),
        ("Paraguay", 39),
        ("Australia", 26),
        ("Turquía", 37),
    ],
    "E": [
        ("Alemania", 9),
        ("Curazao", 82),
        ("Costa de Marfil", 42),
        ("Ecuador", 23),
    ],
    "F": [
        ("Países Bajos", 7),
        ("Japón", 18),
        ("Suecia", 40),
        ("Túnez", 40),
    ],
    "G": [
        ("Bélgica", 8),
        ("Egipto", 34),
        ("Irán", 20),
        ("Nueva Zelanda", 86),
    ],
    "H": [
        ("España", 1),
        ("Cabo Verde", 68),
        ("Arabia Saudita", 60),
        ("Uruguay", 16),
    ],
    "I": [
        ("Francia", 3),
        ("Senegal", 19),
        ("Noruega", 29),
        ("Irak", 66),
    ],
    "J": [
        ("Argentina", 2),
        ("Argelia", 35),
        ("Austria", 24),
        ("Jordania", 66),
    ],
    "K": [
        ("Portugal", 6),
        ("Colombia", 13),
        ("Uzbekistán", 50),
        ("RD Congo", 72),
    ],
    "L": [
        ("Inglaterra", 4),
        ("Croacia", 10),
        ("Ghana", 72),
        ("Panamá", 30),
    ],
}

# Flag emojis for all 48 teams
# Tag-based flags (Scotland, England) use chr() to avoid escape issues
FLAG_EMOJIS: dict[str, str] = {
    "México": "\U0001f1f2\U0001f1fd",
    "Sudáfrica": "\U0001f1ff\U0001f1e6",
    "Corea del Sur": "\U0001f1f0\U0001f1f7",
    "República Checa": "\U0001f1e8\U0001f1ff",
    "Canadá": "\U0001f1e8\U0001f1e6",
    "Bosnia y Herzegovina": "\U0001f1e7\U0001f1e6",
    "Catar": "\U0001f1f6\U0001f1e6",
    "Suiza": "\U0001f1e8\U0001f1ed",
    "Brasil": "\U0001f1e7\U0001f1f7",
    "Marruecos": "\U0001f1f2\U0001f1e6",
    "Haití": "\U0001f1ed\U0001f1f9",
    "Escocia": chr(0x1F3F4) + chr(0xE0067) + chr(0xE0062) + chr(0xE0073) + chr(0xE0063) + chr(0xE0074) + chr(0xE007F),
    "Estados Unidos": "\U0001f1fa\U0001f1f8",
    "Paraguay": "\U0001f1f5\U0001f1fe",
    "Australia": "\U0001f1e6\U0001f1fa",
    "Turquía": "\U0001f1f9\U0001f1f7",
    "Alemania": "\U0001f1e9\U0001f1ea",
    "Curazao": "CUW",
    "Costa de Marfil": "\U0001f1e8\U0001f1ee",
    "Ecuador": "\U0001f1ea\U0001f1e8",
    "Países Bajos": "\U0001f1f3\U0001f1f1",
    "Japón": "\U0001f1ef\U0001f1f5",
    "Suecia": "\U0001f1f8\U0001f1ea",
    "Túnez": "\U0001f1f9\U0001f1f3",
    "Bélgica": "\U0001f1e7\U0001f1ea",
    "Egipto": "\U0001f1ea\U0001f1ec",
    "Irán": "\U0001f1ee\U0001f1f7",
    "Nueva Zelanda": "\U0001f1f3\U0001f1ff",
    "España": "\U0001f1ea\U0001f1f8",
    "Cabo Verde": "CPV",
    "Arabia Saudita": "\U0001f1f8\U0001f1e6",
    "Uruguay": "\U0001f1fa\U0001f1fe",
    "Francia": "\U0001f1eb\U0001f1f7",
    "Senegal": "\U0001f1f8\U0001f1f3",
    "Noruega": "\U0001f1f3\U0001f1f4",
    "Irak": "\U0001f1ee\U0001f1f6",
    "Argentina": "\U0001f1e6\U0001f1f7",
    "Argelia": "\U0001f1e9\U0001f1ff",
    "Austria": "\U0001f1e6\U0001f1f9",
    "Jordania": "JOR",
    "Portugal": "\U0001f1f5\U0001f1f9",
    "Colombia": "\U0001f1e8\U0001f1f4",
    "Uzbekistán": "UZB",
    "RD Congo": "\U0001f1e8\U0001f1e9",
    "Inglaterra": chr(0x1F3F4) + chr(0xE0067) + chr(0xE0062) + chr(0xE0065) + chr(0xE006E) + chr(0xE0067) + chr(0xE007F),
    "Croacia": "\U0001f1ed\U0001f1f7",
    "Ghana": "\U0001f1ec\U0001f1ed",
    "Panamá": "\U0001f1f5\U0001f1e6",
}


def build_teams() -> dict[str, Team]:
    """Build the TEAMS dictionary with all 48 teams."""
    teams: dict[str, Team] = {}
    for group_letter, team_list in GROUPS_RAW.items():
        for name, ranking in team_list:
            explicit = WIN_PROBABILITIES.get(name)
            win_prob = compute_win_probability(ranking, explicit)
            strength = compute_team_strength(win_prob, ranking)
            attack = derive_attack_strength(strength, name)
            defense = derive_defense_strength(strength, name)
            flag = FLAG_EMOJIS.get(name, name[:3].upper())
            teams[name] = Team(
                name=name,
                group=group_letter,
                fifa_ranking=ranking,
                win_probability=win_prob,
                strength=strength,
                attack=attack,
                defense=defense,
                flag_emoji=flag,
            )
    return teams


TEAMS: dict[str, Team] = build_teams()

# GROUPS: group letter → list of Team objects
GROUPS: dict[str, list[Team]] = {
    letter: [TEAMS[name] for name, _ in team_list]
    for letter, team_list in GROUPS_RAW.items()
}
