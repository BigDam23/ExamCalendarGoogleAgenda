from datetime import datetime
import os.path
import pdfplumber
import csv
import pandas as pd
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# If modifying these scopes, delete the file token.json.
SCOPES = ["https://www.googleapis.com/auth/calendar"]

def authentification_google():
    """
    Authentifie et retourne le service Google Calendar
    """
    creds = None
    # Si un token existe déjà, on l'utilise
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    # Si pas de credentials, ou s'ils sont expirés, on en demande de nouveaux
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Sauvegarde des nouveaux credentials dans 'token.json'
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    
    # Création du service Google Calendar
    service = build('calendar', 'v3', credentials=creds)
    return service



def ajouter_evenement(service, titre, date, heure_debut):
    """
    Ajoute un événement dans Google Calendar
    """
    event = {
        'summary': titre,
        'start': {
            'dateTime': f'{date}T{heure_debut}:00',
            'timeZone': 'America/Toronto',  # À ajuster selon ton fuseau horaire
        },
        'end': {
            'dateTime': f"{date}T{heure_debut}:00",  # Même heure de début et de fin pour une tâche
            'timeZone': 'America/Toronto',
        },
    }
    event = service.events().insert(calendarId='primary', body=event).execute()
    print(f"Événement créé : {event.get('htmlLink')}")




def open_pdf_convert_to_csv(file_path, new_file_path):
    """
    Ouvrir le fichier pdf passé en paramètre
    et en ressort les tableaux de chaque page dans un nouveau fichier csv
    """
    # Ouvrir le fichier PDF
    with pdfplumber.open(file_path) as pdf:
        # Ouvrir le fichier CSV pour écrire
        with open(new_file_path, "w", newline="") as csvfile:
            csvwriter = csv.writer(csvfile)
            # Parcourir chaque page du PDF
            for page in pdf.pages:
                tables = page.extract_tables()
                # Si des tables sont trouvées
                if tables:
                    for table in tables:
                        # Écrire chaque ligne du tableau dans le fichier CSV
                        for row in table:
                            csvwriter.writerow(row)
    print(f"Le tableau a été extrait et converti en fichier CSV dans {new_file_path} avec succès.")





def charger_donnees(chemin_fichier):
    """
    Lire le fichier csv passé en paramètre et retourner un DataFrame contenant les données du fichier csv.
    @param file_path : le chemin vers le fichier csv
    @return: DataFrame contenant les données du fichier csv.
    """
    dataframe = pd.read_csv(chemin_fichier, encoding='ISO-8859-1')
    return dataframe



def supprimer_colonne(dataframe, *nom_colonne : str):
    """
    Supprime la colonne du dataframe. L'opération est faite inplace (le DataFrame est modifié directement sans être retourné)
    @param dataframe : Le dataframe sur lequel on veut supprimer la colonne
    @param nom_col : La colonne que l'on veut supprimer
    """
    for colonne in nom_colonne:

        dataframe.drop(colonne, axis = 1, inplace = True)

def convertir_date(date_str):
    """
    Convertir la date passée en paramètre en format "YYYY-MM-DD"
    """
    mois = {
        'janvier': '01', 'février': '02', 'mars': '03', 'avril': '04', 'mai': '05',
        'juin': '06', 'juillet': '07', 'août': '08', 'septembre': '09', 'octobre': '10',
        'novembre': '11', 'décembre': '12'
    }
    
    jour, mois_str, annee = date_str.split()
    mois_num = mois[mois_str.lower()]
    return f"{annee}-{mois_num}-{int(jour):02d}"


def convertir_heure(heure_str):
    """
    Convertir l'heure passée en paramètre en format "HH:MM"
    """
    heure, _, minute = heure_str.split()  # Exemple : "9 h 30"
    return f"{int(heure):02d}:{minute}"  # Retourne '09:30'



def main():

    open_pdf_convert_to_csv("EF-horaire web.pdf", "EF-horaire_web.csv" )
    fichier = charger_donnees("EF-horaire_web.csv")
    supprimer_colonne(fichier, "Local", "Remarque", "Journée")

   # Authentification Google Calendar
    service = authentification_google()
    
    chaine = input("Indiquez le sigle du/des examens finaux à ajouter à votre calendrier en séparant par une virgule chaque sigle. (Exemple : INF100701, AER120501) : ")
    liste = chaine.split(", ")

    for i in liste:
        sigle = i[:7].strip()  # Sigle: les 7 premiers caractères
        section = i[7:].strip()  # Section: les caractères suivants

        # Filtrer les lignes selon les conditions sur deux colonnes
        filtre = (fichier["Sigle"].str.strip() == sigle) & (fichier["Section"].str.strip() == section)
        ligne = fichier[filtre]
        
        if not ligne.empty:
            titre = "Examen final " + ligne["Sigle"].iloc[0]
            date = convertir_date(ligne["Date"].iloc[0])  # Conversion de la date
            heure_debut = convertir_heure(ligne["Période"].iloc[0])  # Conversion de l'heure
            print(f"Ajout de l'examen : {titre} à la date {date}, heure {heure_debut}")
            ajouter_evenement(service, titre, date, heure_debut)
        else:
            print(f"Aucune donnée trouvée pour le sigle {i}. Assurez-vous d'avoir utiliser le bon format.")

if __name__ == "__main__":
  main()