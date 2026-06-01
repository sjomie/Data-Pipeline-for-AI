import requests
from bs4 import BeautifulSoup
import csv
import urllib.parse
import sys
import os
import logging
from datetime import datetime

# --- CONFIGURATION DES LOGS ---
# On définit le format pour correspondre à votre image
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler("scraping_log.log", encoding='utf-8'), # Sauvegarde dans le fichier
        logging.StreamHandler(sys.stdout) # Affichage dans la console
    ]
)

# Configuration du projet
BASE_URL = "https://books.toscrape.com/"
CSV_FILENAME = "livres_data_bts.csv"
RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

def get_soup(url):
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, timeout=10, headers=headers)
        response.raise_for_status() 
        return BeautifulSoup(response.content, "html.parser")
    except Exception as e:
        # logging.error avec exc_info=True génère le Traceback complet comme sur votre image
        logging.error(f"Erreur de connexion sur {url}", exc_info=True)
        return None

def load_existing_data():
    existing_books = {}
    if os.path.exists(CSV_FILENAME):
        try:
            logging.info(f"Chargement des données existantes depuis {CSV_FILENAME}")
            with open(CSV_FILENAME, mode='r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f, delimiter=';')
                for row in reader:
                    key = (row['Titre'], row['Catégorie'])
                    existing_books[key] = row
        except Exception as e:
            logging.warning(f"Impossible de lire l'ancien fichier : {e}")
    else:
        logging.info("Aucun fichier existant trouvé. Un nouveau sera créé.")
    return existing_books

def scrape_books():
    all_books = []
    logging.info(f"Démarrage du scraping sur {BASE_URL}")
    soup = get_soup(BASE_URL)
    if not soup: return []

    categories_links = soup.select(".side_categories ul > li > ul > li > a")
    logging.info(f"Structure identifiée : {len(categories_links)} catégories à analyser.")

    for cat in categories_links:
        category_name = cat.get_text(strip=True)
        category_url = urllib.parse.urljoin(BASE_URL, cat['href'])
        current_page_url = category_url
        
        while current_page_url:
            cat_soup = get_soup(current_page_url)
            if not cat_soup: break
            
            books = cat_soup.find_all("article", class_="product_pod")
            for book in books:
                try:
                    title = book.h3.a["title"]
                    price = book.find("p", class_="price_color").get_text(strip=True).replace("Â", "")
                    rating_tag = book.find("p", class_="star-rating")
                    rating_number = RATING_MAP.get(rating_tag["class"][1], 0) if rating_tag else 0
                    
                    all_books.append({
                        "Titre": title,
                        "Prix": price,
                        "Note": rating_number,
                        "Catégorie": category_name,
                        "Dernière vérification": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    })
                except Exception as e:
                    logging.error(f"Erreur lors de l'extraction d'un livre", exc_info=True)
                    continue
            
            next_button = cat_soup.find("li", class_="next")
            current_page_url = urllib.parse.urljoin(current_page_url, next_button.a["href"]) if next_button else None
                
        logging.info(f"Succès : Catégorie [{category_name}] traitée.")
    return all_books

def process_updates(new_data, old_data):
    logging.info("Comparaison des données pour mise à jour des statuts...")
    final_data = []
    
    for book in new_data:
        key = (book['Titre'], book['Catégorie'])
        if key not in old_data:
            book['Statut'] = "Nouveau"
        else:
            old_price = old_data[key]['Prix']
            old_rating = str(old_data[key]['Note'])
            if old_price != book['Prix'] or old_rating != str(book['Note']):
                book['Statut'] = "Mis à jour"
                book['Ancien Prix'] = old_price 
                logging.info(f"Mise à jour détectée : {book['Titre']} ({old_price} -> {book['Prix']})")
            else:
                book['Statut'] = "Constant"
        final_data.append(book)
    
    scraped_keys = [(b['Titre'], b['Catégorie']) for b in new_data]
    for key, old_book in old_data.items():
        if key not in scraped_keys:
            old_book['Statut'] = "Indisponible"
            final_data.append(old_book)

    return final_data

def save_to_csv(data):
    if not data:
        logging.warning("Aucune donnée à sauvegarder.")
        return
    
    fieldnames = ["Titre", "Prix", "Ancien Prix", "Note", "Catégorie", "Dernière vérification", "Statut"]
    try:
        with open(CSV_FILENAME, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=';', extrasaction='ignore')
            writer.writeheader()
            writer.writerows(data)
        logging.info(f"Fichier CSV '{CSV_FILENAME}' mis à jour avec succès ({len(data)} lignes).")
    except IOError as e:
        logging.error("Erreur critique lors de l'écriture du fichier CSV", exc_info=True)

if __name__ == "__main__":
    try:
        old_history = load_existing_data()
        fresh_data = scrape_books()
        final_table = process_updates(fresh_data, old_history)
        save_to_csv(final_table)
        logging.info("--- Fin du processus avec succès ---")
        
    except KeyboardInterrupt:
        logging.warning("Script interrompu manuellement par l'utilisateur (Ctrl+C).")
        sys.exit()
    except Exception as e:
        logging.error("Le programme a rencontré une erreur inattendue et a dû s'arrêter.", exc_info=True)