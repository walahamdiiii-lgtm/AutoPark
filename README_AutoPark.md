# AutoPark — Gestion intelligente de parking

**Version :** 1.0.0  
**Type :** application de bureau Windows  
**Langage principal :** Python

## 1. Présentation

AutoPark est une application de bureau destinée à gérer les activités d'un parking. Elle propose un tableau de bord, la gestion des véhicules et des places, le suivi des entrées et sorties, le calcul des frais de stationnement, le suivi des paiements et une page de caméras avec reconnaissance de plaques par intelligence artificielle.

L'interface graphique est développée avec CustomTkinter. Les données sont stockées dans une base MySQL/MariaDB, prévue pour être utilisée avec XAMPP.

## 2. Objectifs

- Centraliser les informations relatives aux véhicules et aux sessions de stationnement.
- Attribuer une place libre à un véhicule lors de son entrée.
- Enregistrer les heures d'entrée et de sortie.
- Calculer le montant à payer selon les tarifs configurés.
- Suivre les paiements et consulter l'historique.
- Faciliter la détection et la lecture des plaques avec une caméra.

## 3. Fonctionnalités présentes dans le code

- **Tableau de bord :** nombre total de places, places occupées, places disponibles, véhicules présents et recettes du jour.
- **Véhicules :** enregistrement et suivi des véhicules.
- **Parking :** affichage des places et de leur état (libre ou occupée). Le code initialise 50 places, de A01 à A50.
- **Caméras et reconnaissance :** aperçu de la caméra, détection de plaques par YOLO et lecture OCR avec EasyOCR. La page caméra prévoit la sélection Entrée/Sortie et la détection automatique.
- **Paiements :** consultation des paiements et choix d'un moyen de paiement.
- **Historique :** consultation des mouvements et sessions.
- **Paramètres :** modification des tarifs et des moyens de paiement acceptés.

### Tarification configurable

Les paramètres par défaut définis dans `config.py` sont :

| Durée | Tarif par défaut |
|---|---:|
| Jusqu'à 30 minutes | 1.000 DT |
| De 31 à 60 minutes | 2.000 DT |
| Chaque heure supplémentaire commencée | 1.000 DT |

Ces valeurs sont des valeurs initiales. La page **Paramètres de paiement** permet de les modifier et de les enregistrer dans la base de données.

## 4. Technologies utilisées

| Technologie | Rôle |
|---|---|
| Python | Langage de programmation |
| CustomTkinter | Interface graphique de bureau |
| MySQL / MariaDB | Stockage des données |
| XAMPP | Serveur local MariaDB et phpMyAdmin |
| mysql-connector-python | Connexion Python à MySQL/MariaDB |
| OpenCV | Accès caméra et traitement d'images |
| Ultralytics YOLO | Détection de la zone de la plaque |
| EasyOCR | Lecture des caractères de la plaque |
| NumPy | Traitement numérique des images |
| Pillow | Chargement et affichage des images |
| PyInstaller | Préparation éventuelle d'un exécutable Windows |

## 5. Organisation du projet

```text
auto.park/
├── assets/
│   ├── autopark_logo.webp
│   ├── logo.png
│   └── images/
├── database/
│   └── smartpark.db
├── models/
│   └── license_plate.pt
├── modules/
│   ├── cameras.py
│   ├── history.py
│   ├── parking.py
│   ├── payment_dialog.py
│   ├── payments.py
│   ├── settings.py
│   └── vehicles.py
├── recognition/
│   ├── anpr.py
│   ├── camera_manager.py
│   ├── detector.py
│   ├── plate_reader.py
│   └── plate_validator.py
├── camera.py
├── camera_config.py
├── config.py
├── dashboard.py
├── database.py
├── main.py
├── parking_service.py
├── recognition_pipeline.py
└── requirements.txt
```

**Remarque :** le fichier `database/smartpark.db` est présent dans l'archive, mais le code principal actuel utilise MySQL/MariaDB via `mysql-connector-python`. La base SQLite n'est pas importée automatiquement par l'application.

## 6. Prérequis

- Windows 10 ou Windows 11.
- Python 3.12 64 bits recommandé pour l'environnement de ce projet.
- XAMPP avec le service MySQL/MariaDB.
- Une caméra USB si la reconnaissance par caméra doit être utilisée.
- Une connexion Internet lors de la première installation des dépendances et du téléchargement éventuel des modèles EasyOCR.

Le dossier `.venv` fourni dans une archive ne doit pas être réutilisé après déplacement ou suppression. Il faut créer un nouvel environnement virtuel sur le PC cible.

## 7. Installation sous Windows (PowerShell)

### Étape 1 — Extraire le projet

Extraire le contenu de `auto.park.rar` dans un dossier, par exemple :

```text
C:\Users\VotreNom\Desktop\auto.park
```

Ouvrir PowerShell dans ce dossier :

```powershell
cd C:\Users\VotreNom\Desktop\auto.park
```

### Étape 2 — Vérifier Python

```powershell
py -0p
py -3.12 --version
```

Si Python 3.12 n'est pas installé, installer une version compatible de Python 3.12 avant de continuer.

### Étape 3 — Créer et activer l'environnement virtuel

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
```

Si PowerShell bloque l'activation, autoriser les scripts uniquement pour la session en cours :

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

### Étape 4 — Installer les dépendances

```powershell
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

Le fichier `requirements.txt` du projet contient :

```text
customtkinter>=5.2
easyocr
numpy
opencv-python-headless
mysql-connector-python
ultralytics
Pillow
pyinstaller
```

## 8. Configuration de la base de données avec XAMPP

1. Ouvrir le panneau de contrôle XAMPP.
2. Démarrer le service **MySQL** (MariaDB selon la version de XAMPP).
3. Vérifier que le serveur écoute sur le port `3306`.
4. Ouvrir `config.py` et vérifier les paramètres de connexion :

```python
MYSQL_HOST = "127.0.0.1"
MYSQL_PORT = 3306
MYSQL_DATABASE = "smartpark_db"
MYSQL_USER = "root"
MYSQL_PASSWORD = ""
```

Ces paramètres sont les valeurs par défaut du projet. Si le compte MySQL possède un mot de passe ou utilise un autre port, adapter les valeurs dans `config.py` ou définir les variables d'environnement correspondantes (`SMARTPARK_DB_HOST`, `SMARTPARK_DB_PORT`, `SMARTPARK_DB_NAME`, `SMARTPARK_DB_USER`, `SMARTPARK_DB_PASSWORD`).

Au démarrage, `main.py` appelle `initialize_database()`. Cette fonction crée la base si nécessaire, crée les tables et initialise 50 places de parking ainsi que les paramètres de paiement par défaut. Le compte MySQL configuré doit donc avoir les droits nécessaires pour créer la base et les tables.

Tables créées par le code :

- `vehicles`
- `parking_spaces`
- `parking_sessions`
- `payments`
- `payment_settings`
- `camera_events`

## 9. Configuration de la caméra et du modèle IA

Le modèle de détection fourni dans l'archive est :

```text
models/license_plate.pt
```

Le détecteur YOLO utilise ce fichier pour localiser les plaques. EasyOCR tente ensuite de lire les caractères de la zone détectée. Le lecteur OCR est configuré en anglais (`en`) et fonctionne par défaut sur CPU (`gpu=False`).

Les indices des caméras sont définis dans `config.py` :

```python
ENTRY_CAMERA = 0
EXIT_CAMERA = 0
```

L'indice `0` correspond généralement à la première caméra détectée par Windows. Si nécessaire, modifier l'indice selon la caméra connectée. La configuration alternative de `camera_config.py` prévoit également un mode USB ou un flux IP RTSP ; remplacer l'adresse RTSP d'exemple par celle de la caméra réelle avant de choisir ce mode.

Pour obtenir une lecture fiable, placer la plaque dans le champ de la caméra, avec une bonne lumière, une image nette et une résolution suffisante.

## 10. Lancer l'application

Vérifier que l'environnement virtuel est activé et que MySQL/MariaDB est démarré, puis exécuter :

```powershell
python main.py
```

Le point d'entrée de l'application est `main.py`.

## 11. Vérification rapide des dépendances

```powershell
python -c "import customtkinter, cv2, easyocr, numpy, mysql.connector, ultralytics; print('Dépendances principales : OK')"
```

Si une bibliothèque manque, réinstaller les dépendances :

```powershell
pip install -r requirements.txt
```

## 12. Dépannage

| Problème | Vérification / solution |
|---|---|
| `Python was not found` | Installer Python 3.12 et vérifier `py -0p`. |
| `venv` introuvable | Recréer l'environnement avec `py -3.12 -m venv venv`. |
| Activation PowerShell bloquée | Exécuter `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, puis réactiver. |
| `ModuleNotFoundError` | Activer `venv` puis exécuter `pip install -r requirements.txt`. |
| Connexion MySQL refusée | Démarrer MySQL dans XAMPP et vérifier hôte, port, utilisateur et mot de passe dans `config.py`. |
| Modèle YOLO introuvable | Vérifier la présence de `models/license_plate.pt`. |
| Caméra non détectée | Vérifier le branchement, fermer les autres logiciels utilisant la caméra et essayer un autre indice caméra. |
| OCR imprécis | Améliorer l'éclairage, la mise au point, la distance et l'angle de la caméra. |

## 13. Sauvegarde des données

Avant toute modification importante, sauvegarder la base MySQL/MariaDB `smartpark_db` depuis phpMyAdmin ou avec un export SQL. Conserver également une copie du modèle `models/license_plate.pt` et des fichiers de configuration.

## 14. État et limites à vérifier

Ce README décrit les fichiers et le code présents dans l'archive examinée. Il ne constitue pas un certificat de validation complète de toutes les fonctions. Avant une mise en production, tester sur le poste cible : connexion à MariaDB, attribution et libération des places, calcul des tarifs, encaissement, caméras d'entrée et de sortie, qualité OCR et comportement lorsque le parking est complet.

Le système de reconnaissance dépend de la qualité réelle des images et du modèle fourni. Une détection YOLO ou une lecture OCR incorrecte doit être vérifiée par un opérateur avant de valider une entrée, une sortie ou un paiement.

---

**Projet : AutoPark — Gestion intelligente de parking**  
**Version documentée :** 1.0.0
