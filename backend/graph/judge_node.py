def judge_response(
    response: str,
    verdict_override: str = None,
    success: bool = None,
) -> dict:
    """
    Évalue la qualité et la validité de la réponse générée.
    
    Args:
        response: Texte de la réponse
        verdict_override: Verdict prédéfini (accepted/rejected)
        success: Flag de succès prédéfini
    
    Returns:
        Dictionnaire avec verdict, success et reasoning
    """
    
    if verdict_override:
        return {
            "verdict": verdict_override,
            "success": success if success is not None else (verdict_override == "accepted"),
            "reasoning": f"Verdict prédéfini : {verdict_override}"
        }
    
    # Criteria for validation
    criteria = {
        "has_content": False,
        "not_error": False,
        "meaningful_length": False,
        "contains_movie_info": False,
    }
    
    # Check 1: Has content
    if response and len(response.strip()) > 0:
        criteria["has_content"] = True
    else:
        return {
            "verdict": "rejected",
            "success": False,
            "reasoning": "Réponse vide ou null"
        }
    
    # Check 2: Not an error message
    error_keywords = ["film introuvable", "erreur", "impossible", "n'existe pas", "non trouvé"]
    if not any(keyword in response.lower() for keyword in error_keywords):
        criteria["not_error"] = True
    
    # Check 3: Meaningful length
    if len(response.strip()) > 50:
        criteria["meaningful_length"] = True
    
    # Check 4: Contains movie information
    info_keywords = ["titre", "année", "réalisateur", "genre", "synopsis", "note", "film"]
    if any(keyword in response.lower() for keyword in info_keywords):
        criteria["contains_movie_info"] = True
    
    # Calculate score
    score = sum(criteria.values()) / len(criteria)
    
    # Determine verdict
    if score >= 0.75:
        verdict = "accepted"
        success = True
        reasoning = "Réponse de haute qualité avec informations complètes"
    elif score >= 0.5:
        verdict = "accepted"
        success = True
        reasoning = "Réponse satisfaisante mais manquant certains critères"
    else:
        verdict = "rejected"
        success = False
        reasoning = f"Réponse insuffisante (score: {score:.2f})"
    
    return {
        "verdict": verdict,
        "success": success,
        "reasoning": reasoning,
        "criteria_met": criteria,
        "score": score
    }