Data Pipeline for AI — Veille tarifaire automatisée (Books to Scrape)
Projet réalisé par Stanley JOMIE — Eugenia School Encadrant : Matthieu LARBOULLET

Pipeline ETL (Extract, Transform, Load) de web scraping qui transforme le catalogue web non structuré de Books to Scrape en une base de données historisée et fiable. L'outil collecte systématiquement les prix, catégories et notes clients, détecte les variations entre deux exécutions, et produit un fichier CSV exploitable, auto-actualisé et historisé.



Problématique
Comment concevoir une pipeline d'extraction de données web robuste capable de maintenir l'intégrité d'un historique de prix face à l'instabilité du réseau et aux évolutions structurelles d'un site ?

Le site cible
Books to Scrape est un site « bac à sable » (sandbox) pédagogique. Il imite une vraie librairie en ligne (fiches produit, prix en £, notes en étoiles, indicateur de stock) mais aucun livre n'y est réellement vendu. Conçu pour l'entraînement au scraping, il est légal, sûr et dépourvu de mécanismes de blocage (pas de CAPTCHA), ce qui en fait un terrain idéal pour s'exercer à la pagination, à l'exploration de catalogues et à la structuration de données brutes.



Architecture
La pipeline est conteneurisée avec Docker. Au lancement, le code Python passe par une série de « gardes-fou » (vérifications de robustesse) avant d'écrire dans le fichier CSV et de générer les logs / messages d'alerte. Un Dockerfile dédié crée l'espace /app monté en volume.

┌────────────────────────── PIPELINE FOR AI ──────────────────────────┐
│  ┌──────────────── DOCKER (Python) ───────────────┐   ┌ DOCKERFILE ┐ │
│                                                                       │
│  Lancement   →   Gardes-fou   →  ┌─────────────────────┐              │
│  du code        (validation)     │ Status code page    │             │
│                                  │ Catégories inexist. │             │
│                                  │ Éléments demandés   │ → CSV → Logs │
│                                  │ Délimiteur ";"      │              │
│                                  │ url_false           │   Création   │
│                                  │ Log                 │   /app       │
│                                  └─────────────────────┘   (volume)   │
└───────────────────────────────────────────────────────────────────────┘
 
Mécanismes de robustesse intégrés :

Vérification du status code / existence de la page
Gestion des catégories inexistantes
Contrôle de l'existence des éléments demandés
Délimiteur CSV ; explicite
Gestion des URL invalides (url_false)
Journalisation complète (logs fichier + console)
Fonctionnement du code
Le script principal s'articule autour de plusieurs fonctions :

      Fonction

 Rôle

        get_soup(url)

 Requête HTTP (timeout 10s, User-Agent), parsing BeautifulSoup, log du Traceback complet en cas d'erreur

      load_existing_data()

 Charge l'historique depuis le CSV existant (clé = Titre + Catégorie)

      scrape_books()

 Parcourt toutes les catégories et leur pagination, extrait titre, prix, note et catégorie de chaque livre

      process_updates(new, old)

 Compare nouvelles et anciennes données et attribue un statut : Nouveau, Mis à jour (avec ancien prix), Constant ou Indisponible

      save_to_csv(data)

 Écrit le résultat (délimiteur ;, encodage utf-8-sig)

      Configuration clé :

BASE_URL = "https://books.toscrape.com/"
CSV_FILENAME = "livres_data_bts.csv"
RATING_MAP : conversion des notes texte (One…Five) en chiffres (1…5)
Logs au format %(asctime)s %(levelname)s %(message)s, sauvegardés dans scraping_log.log et affichés en console
Le bloc __main__ enchaîne : chargement de l'historique → scraping → comparaison → sauvegarde, avec gestion propre des interruptions (Ctrl+C) et des erreurs inattendues.



Données collectées
Chaque ligne du CSV contient :

Titre · Prix · Ancien Prix · Note · Catégorie · Dernière vérification · Statut

Une exécution complète traite l'ensemble des catégories (Travel, Mystery, Romance, Womens Fiction, etc.) pour ~1000 livres.



Robustesse en conditions réelles
Les logs montrent la pipeline résistant à des erreurs injectées volontairement (« Chaos Monkey » : tests d'erreur sur certaines URL). Les erreurs 404 HTTPError sont capturées, journalisées avec leur Traceback complet, et n'interrompent pas le traitement des autres catégories. Le processus se termine bien par --- Fin du processus avec succès ---, y compris après détection de mises à jour de prix (ex. The Star-Touched Queen : £32.30 → £46.02).



Installation & exécution
# Dépendances
pip install -r requirements.txt   # requests, beautifulsoup4, ...
 
# Exécution directe
python3 src/scraper.py
 
# Ou via Docker
docker compose up
Une planification automatique est prévue via crontab.sh pour rafraîchir périodiquement les données.

Structure du projet :

project/
├── src/
│   ├── scraper.py            # script principal
│   ├── main.py
│   ├── livres_data_bts.csv   # base historisée
│   ├── livres_data.csv
│   ├── requirements.txt
│   └── scraping_log.log
├── dockerfile
├── docker-compose.yml
└── crontab.sh
Problématiques rencontrées
Livres en double portant des UPC différents
Délimiteur mal choisi à l'origine, empêchant la distinction correcte des données (résolu en imposant ;)
Conclusion
Le projet démontre que pour analyser un marché de manière pertinente, la qualité de la capture (résilience) est aussi cruciale que l'analyse elle-même. L'outil n'est pas un simple extracteur : c'est une pipeline ETL complète qui transforme un site web instable en base de données structurée, permettant de croiser la valeur perçue par le client (la note) avec la stratégie tarifaire (le prix).

Résultat : un fichier CSV exploitable, auto-actualisé et historisé, qui transforme le Web en tableau de bord stratégique fiable.



Limites et améliorations possibles
Monitoring & Alerting : notifications automatiques (Slack / Discord / Email) lors d'une baisse de prix importante sur un livre 5 étoiles.
Dashboard de visualisation : Streamlit ou Tableau pour transformer le CSV en graphiques interactifs en temps réel.
