import os
import sys
from streamlit.web import cli as stcli

def main():
    # On récupère le chemin absolu vers le script de l'interface
    current_dir = os.path.dirname(os.path.abspath(__file__))
    front_dir = os.path.join(current_dir, "frontend")
    script_path = os.path.join(front_dir, "app_front.py")

    # Crucial : On change le répertoire de travail vers le dossier du front
    # pour que Streamlit trouve le dossier .streamlit/config.toml
    os.chdir(front_dir)

    # On prépare les arguments pour simuler "streamlit run app_front.py"
    sys.argv = ["streamlit", "run", script_path]
    
    # On lance Streamlit
    sys.exit(stcli.main())

if __name__ == "__main__":
    main()