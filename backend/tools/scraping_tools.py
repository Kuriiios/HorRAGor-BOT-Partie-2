import requests
from bs4 import BeautifulSoup
from typing import Optional


def scrape_detailed_synopsis(movie_title: str, movie_id: Optional[int] = None) -> Optional[str]:
    """
    Récupère le synopsis détaillé d'un film depuis Wikipédia ou TMDB.
    
    Args:
        movie_title: Titre du film
        movie_id: ID optionnel du film pour recherche TMDB
    
    Returns:
        Synopsis détaillé ou None si non trouvé
    """
    try:
        # Try Wikipedia first
        wiki_url = f"https://en.wikipedia.org/wiki/{movie_title.replace(' ', '_')}"
        response = requests.get(wiki_url, timeout=5)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, "html.parser")
            
            # Find the plot section
            plot_section = soup.find("span", {"id": "Plot"})
            if plot_section:
                # Get the following paragraph
                plot_content = plot_section.find_next("p")
                if plot_content:
                    # Extract additional paragraphs for more context
                    paragraphs = []
                    current = plot_content
                    for _ in range(5):  # Get up to 5 paragraphs
                        if current:
                            text = current.get_text(strip=True)
                            if text and len(text) > 20:
                                paragraphs.append(text)
                            current = current.find_next("p")
                        else:
                            break
                    
                    return "\n\n".join(paragraphs) if paragraphs else None
        
        # Fallback: Generic scraping
        response = requests.get(wiki_url, timeout=5)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, "html.parser")
            paragraphs = soup.find_all("p")[:3]  # First 3 paragraphs
            synopsis = " ".join([p.get_text() for p in paragraphs])
            return synopsis if synopsis else None
    
    except Exception as e:
        print(f"Erreur lors du scraping du synopsis: {e}")
        return None
    
    return None