import random
from typing import Dict, Optional


def horror_survival_simulator(
    movie_title: str,
    movie_year: Optional[int] = None,
    movie_genre: Optional[str] = None,
    synopsis: Optional[str] = None
) -> Dict[str, str]:
    """
    Simule les chances de survie dans un scénario horrifique basé sur un film.
    
    Args:
        movie_title: Titre du film
        movie_year: Année de sortie du film
        movie_genre: Genre du film
        synopsis: Synopsis du film (optionnel)
    
    Returns:
        Dictionnaire contenant les chances de survie et l'analyse
    """
    
    # Base survival factors
    survival_factors = {
        "intelligence": random.randint(40, 95),
        "agility": random.randint(30, 90),
        "luck": random.randint(10, 100),
        "nerve": random.randint(20, 85),
    }
    
    # Analyze movie characteristics
    movie_features = {
        "is_supernatural": False,
        "is_slasher": False,
        "is_creature": False,
        "is_psychological": False,
        "is_apocalyptic": False,
    }
    
    movie_lower = movie_title.lower() + (movie_genre.lower() if movie_genre else "")
    synopsis_lower = synopsis.lower() if synopsis else ""
    
    if any(word in synopsis_lower for word in ["demon", "ghost", "spirit", "curse", "supernatural"]):
        movie_features["is_supernatural"] = True
    if any(word in movie_lower for word in ["slasher", "killer", "murders", "masked"]):
        movie_features["is_slasher"] = True
    if any(word in movie_lower for word in ["creature", "monster", "alien", "beast"]):
        movie_features["is_creature"] = True
    if any(word in movie_lower for word in ["psychological", "mind", "sanity"]):
        movie_features["is_psychological"] = True
    if any(word in movie_lower for word in ["apocalypse", "zombie", "outbreak", "plague"]):
        movie_features["is_apocalyptic"] = True
    
    # Adjust survival based on movie type
    if movie_features["is_supernatural"]:
        survival_factors["intelligence"] += 15
        survival_factors["nerve"] -= 20
    elif movie_features["is_slasher"]:
        survival_factors["agility"] += 20
        survival_factors["luck"] -= 15
    elif movie_features["is_creature"]:
        survival_factors["agility"] += 10
        survival_factors["intelligence"] -= 5
    elif movie_features["is_psychological"]:
        survival_factors["intelligence"] += 25
        survival_factors["nerve"] -= 25
    elif movie_features["is_apocalyptic"]:
        survival_factors["luck"] -= 20
        survival_factors["intelligence"] += 10
    
    # Calculate final survival rate
    average_score = sum(survival_factors.values()) / len(survival_factors)
    
    # Determine survival scenario
    scenario_templates = {
        "high": [
            f"Vous avez d'excellentes chances de survie dans {movie_title}! Votre intelligence et votre agilité vous permettraient de trouver une solution rapide.",
            f"Avec un score de survie élevé, vous seriez probablement l'un des rares survivants de {movie_title}.",
            f"Votre chance vous sourit dans {movie_title} - vous bénéficieriez de plusieurs occasions de fuite inattendues.",
        ],
        "medium": [
            f"Vos chances de survie dans {movie_title} sont mitigées. Tout dépendrait de vos décisions clés.",
            f"Vous auriez environ 50/50 chances de survie dans {movie_title}, selon que vous gardez votre calme.",
            f"Il y aurait un combat rapproché entre la survie et le sort dans {movie_title}.",
        ],
        "low": [
            f"Les chances de survie dans {movie_title} seraient faibles. Les facteurs d'horreur vous submergent.",
            f"Vous seriez parmi les premiers à succomber dans {movie_title}. L'horreur serait trop intense.",
            f"Vos chances de survie dans {movie_title} seraient très réduites. Seul un miracle pourrait vous sauver.",
        ]
    }
    
    if average_score >= 70:
        survival_rate = f"{random.randint(70, 95)}%"
        scenario = random.choice(scenario_templates["high"])
        emoji = "✅"
    elif average_score >= 50:
        survival_rate = f"{random.randint(40, 65)}%"
        scenario = random.choice(scenario_templates["medium"])
        emoji = "⚠️"
    else:
        survival_rate = f"{random.randint(10, 35)}%"
        scenario = random.choice(scenario_templates["low"])
        emoji = "💀"
    
    analysis = f"{emoji} **Analyse de survie dans {movie_title}**\n\n"
    analysis += f"**Taux de survie estimé :** {survival_rate}\n\n"
    analysis += f"**Profil :**\n"
    analysis += f"- Intelligence: {survival_factors['intelligence']}/100\n"
    analysis += f"- Agilité: {survival_factors['agility']}/100\n"
    analysis += f"- Chance: {survival_factors['luck']}/100\n"
    analysis += f"- Sang-froid: {survival_factors['nerve']}/100\n\n"
    analysis += f"**Scénario :** {scenario}"
    
    return {
        "survival_rate": survival_rate,
        "analysis": analysis,
        "movie_title": movie_title,
    }