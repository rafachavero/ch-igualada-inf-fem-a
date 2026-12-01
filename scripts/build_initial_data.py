"""
Genera data/dashboard_data.json y data/dashboard_data.js con el 100% de los datos
oficiales extraídos de iSquad / FCH (80 partidos de 1ª Fase + 56 partidos programados
de 2ª Fase + auditoría de goleadoras/plantillas + dossieres tácticos del entrenador).
"""
import json
from datetime import datetime
from pathlib import Path
from analytics_engine import (
    OUR_TEAM, TARGET_TEAMS, SHORT_NAMES,
    compute_group_standings, compute_h2h_phase1, run_phase2_simulation
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

GRUP_A_MATCHES = [
    {"jornada": 1, "date": "20-09-2026", "home": "AEH Les Franqueses Negre", "home_goals": 19, "away_goals": 31, "away": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "venue": "Pavelló Municipal Les Franqueses"},
    {"jornada": 1, "date": "19-09-2026", "home": "Handbol Poblenou Blanc", "home_goals": 25, "away_goals": 32, "away": "Ceh Vendrell", "venue": "CEM Nova Icària"},
    {"jornada": 1, "date": "19-09-2026", "home": "CH Montornes", "home_goals": 22, "away_goals": 33, "away": "Club Handbol Vilanova del Cami", "venue": "ZEM Les Vernedes"},
    {"jornada": 2, "date": "26-09-2026", "home": "CH Montornes", "home_goals": 27, "away_goals": 25, "away": "Ceh Vendrell", "venue": "Carpa Polivalent el Sorralet"},
    {"jornada": 2, "date": "26-09-2026", "home": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "home_goals": 20, "away_goals": 21, "away": "Handbol Poblenou Blanc", "venue": "CEM Pau Gasol"},
    {"jornada": 2, "date": "26-09-2026", "home": "Club Handbol Vilanova del Cami", "home_goals": 40, "away_goals": 25, "away": "AEH Les Franqueses Negre", "venue": "Poliesportiu Can Titó"},
    {"jornada": 3, "date": "03-10-2026", "home": "AEH Les Franqueses Negre", "home_goals": 19, "away_goals": 23, "away": "Handbol Poblenou Blanc", "venue": "Pavelló Municipal Les Franqueses"},
    {"jornada": 3, "date": "03-10-2026", "home": "Club Handbol Vilanova del Cami", "home_goals": 27, "away_goals": 16, "away": "Ceh Vendrell", "venue": "Poliesportiu Can Titó"},
    {"jornada": 3, "date": "03-10-2026", "home": "CH Montornes", "home_goals": 22, "away_goals": 19, "away": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "venue": "Carpa Polivalent el Sorralet"},
    {"jornada": 4, "date": "19-11-2026", "home": "AEH Les Franqueses Negre", "home_goals": 24, "away_goals": 42, "away": "Ceh Vendrell", "venue": "Pavelló Municipal Les Franqueses"},
    {"jornada": 4, "date": "18-10-2026", "home": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "home_goals": 13, "away_goals": 23, "away": "Club Handbol Vilanova del Cami", "venue": "CEM Pau Gasol"},
    {"jornada": 4, "date": "17-10-2026", "home": "Handbol Poblenou Blanc", "home_goals": 18, "away_goals": 30, "away": "CH Montornes", "venue": "CEM Nova Icària"},
    {"jornada": 5, "date": "25-10-2026", "home": "Ceh Vendrell", "home_goals": 20, "away_goals": 20, "away": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "venue": "Pavelló Municipal del Vendrell"},
    {"jornada": 5, "date": "24-10-2026", "home": "Club Handbol Vilanova del Cami", "home_goals": 44, "away_goals": 29, "away": "Handbol Poblenou Blanc", "venue": "Poliesportiu Can Titó"},
    {"jornada": 5, "date": "24-10-2026", "home": "CH Montornes", "home_goals": 36, "away_goals": 16, "away": "AEH Les Franqueses Negre", "venue": "Carpa Polivalent el Sorralet"},
    {"jornada": 6, "date": "31-10-2026", "home": "Club Handbol Vilanova del Cami", "home_goals": 31, "away_goals": 23, "away": "CH Montornes", "venue": "Poliesportiu Can Titó"},
    {"jornada": 6, "date": "31-10-2026", "home": "Ceh Vendrell", "home_goals": 30, "away_goals": 29, "away": "Handbol Poblenou Blanc", "venue": "Pavelló Municipal del Vendrell"},
    {"jornada": 6, "date": "31-10-2026", "home": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "home_goals": 27, "away_goals": 15, "away": "AEH Les Franqueses Negre", "venue": "CEM Pau Gasol"},
    {"jornada": 7, "date": "08-11-2026", "home": "Ceh Vendrell", "home_goals": 27, "away_goals": 22, "away": "CH Montornes", "venue": "Pavelló Municipal del Vendrell"},
    {"jornada": 7, "date": "07-11-2026", "home": "AEH Les Franqueses Negre", "home_goals": 25, "away_goals": 35, "away": "Club Handbol Vilanova del Cami", "venue": "Pavelló Municipal Les Franqueses"},
    {"jornada": 7, "date": "07-11-2026", "home": "Handbol Poblenou Blanc", "home_goals": 20, "away_goals": 25, "away": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "venue": "CEM Nova Icària"},
    {"jornada": 8, "date": "15-11-2026", "home": "Ceh Vendrell", "home_goals": 28, "away_goals": 29, "away": "Club Handbol Vilanova del Cami", "venue": "Pavelló Municipal del Vendrell"},
    {"jornada": 8, "date": "14-11-2026", "home": "Handbol Poblenou Blanc", "home_goals": 29, "away_goals": 25, "away": "AEH Les Franqueses Negre", "venue": "CEM Nova Icària"},
    {"jornada": 8, "date": "14-11-2026", "home": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "home_goals": 22, "away_goals": 25, "away": "CH Montornes", "venue": "CEM Pau Gasol"},
    {"jornada": 9, "date": "22-11-2026", "home": "Ceh Vendrell", "home_goals": 27, "away_goals": 20, "away": "AEH Les Franqueses Negre", "venue": "Pavelló Municipal del Vendrell"},
    {"jornada": 9, "date": "21-11-2026", "home": "Club Handbol Vilanova del Cami", "home_goals": 23, "away_goals": 27, "away": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "venue": "Poliesportiu Can Titó"},
    {"jornada": 9, "date": "21-11-2026", "home": "CH Montornes", "home_goals": 38, "away_goals": 21, "away": "Handbol Poblenou Blanc", "venue": "Carpa Polivalent el Sorralet"},
    {"jornada": 10, "date": "29-11-2026", "home": "AEH Les Franqueses Negre", "home_goals": 24, "away_goals": 36, "away": "CH Montornes", "venue": "Pavelló el Tub (Granollers)"},
    {"jornada": 10, "date": "28-11-2026", "home": "Handbol Poblenou Blanc", "home_goals": 27, "away_goals": 42, "away": "Club Handbol Vilanova del Cami", "venue": "CEM Nova Icària"},
    {"jornada": 10, "date": "28-11-2026", "home": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "home_goals": 28, "away_goals": 32, "away": "Ceh Vendrell", "venue": "CEM Pau Gasol"},
]

GRUP_B_MATCHES = [
    {"jornada": 1, "date": "19-09-2026", "home": "Mgc Mutua Handol Ribes Ecoclean", "home_goals": 49, "away_goals": 18, "away": "Molins de Q-Handbol Molins", "venue": "Pavelló Municipal Sant Pere de Ribes"},
    {"jornada": 1, "date": "19-09-2026", "home": "C.H. Amposta", "home_goals": 18, "away_goals": 33, "away": "Club Handbol Cardedeu Vermell", "venue": "Pavelló Municipal Amposta"},
    {"jornada": 2, "date": "27-09-2026", "home": "Club Handbol Cardedeu Vermell", "home_goals": 22, "away_goals": 32, "away": "Mgc Mutua Handol Ribes Ecoclean", "venue": "Pavelló Municipal de Cardedeu"},
    {"jornada": 2, "date": "26-09-2026", "home": "Club Handbol Igualada A", "home_goals": 33, "away_goals": 22, "away": "C.H. Amposta", "venue": "Complex Esportiu Les Comes"},
    {"jornada": 3, "date": "04-11-2026", "home": "Mgc Mutua Handol Ribes Ecoclean", "home_goals": 25, "away_goals": 23, "away": "Club Handbol Igualada A", "venue": "Pavelló Municipal Sant Pere de Ribes"},
    {"jornada": 3, "date": "02-10-2026", "home": "Molins de Q-Handbol Molins", "home_goals": 19, "away_goals": 36, "away": "Club Handbol Cardedeu Vermell", "venue": "Poliesportiu la Sínia"},
    {"jornada": 4, "date": "18-10-2026", "home": "Club Handbol Igualada A", "home_goals": 34, "away_goals": 26, "away": "Molins de Q-Handbol Molins", "venue": "Complex Esportiu Les Comes"},
    {"jornada": 4, "date": "17-10-2026", "home": "C.H. Amposta", "home_goals": 23, "away_goals": 29, "away": "Mgc Mutua Handol Ribes Ecoclean", "venue": "Pavelló Municipal Amposta"},
    {"jornada": 5, "date": "25-10-2026", "home": "Club Handbol Cardedeu Vermell", "home_goals": 40, "away_goals": 42, "away": "Club Handbol Igualada A", "venue": "Pavelló Municipal de Cardedeu"},
    {"jornada": 5, "date": "24-10-2026", "home": "Molins de Q-Handbol Molins", "home_goals": 21, "away_goals": 29, "away": "C.H. Amposta", "venue": "Poliesportiu Municipal Molins"},
    {"jornada": 6, "date": "31-10-2026", "home": "Club Handbol Cardedeu Vermell", "home_goals": 22, "away_goals": 13, "away": "C.H. Amposta", "venue": "Pavelló Municipal de Cardedeu"},
    {"jornada": 6, "date": "31-10-2026", "home": "Molins de Q-Handbol Molins", "home_goals": 13, "away_goals": 31, "away": "Mgc Mutua Handol Ribes Ecoclean", "venue": "Poliesportiu Municipal Molins"},
    {"jornada": 7, "date": "07-11-2026", "home": "Mgc Mutua Handol Ribes Ecoclean", "home_goals": 29, "away_goals": 25, "away": "Club Handbol Cardedeu Vermell", "venue": "Pavelló Municipal Sant Pere de Ribes"},
    {"jornada": 7, "date": "07-11-2026", "home": "C.H. Amposta", "home_goals": 28, "away_goals": 22, "away": "Club Handbol Igualada A", "venue": "Pavelló Municipal Amposta"},
    {"jornada": 8, "date": "14-11-2026", "home": "Club Handbol Igualada A", "home_goals": 27, "away_goals": 31, "away": "Mgc Mutua Handol Ribes Ecoclean", "venue": "Complex Esportiu Les Comes"},
    {"jornada": 8, "date": "15-11-2026", "home": "Club Handbol Cardedeu Vermell", "home_goals": 25, "away_goals": 21, "away": "Molins de Q-Handbol Molins", "venue": "Pavelló Municipal de Cardedeu"},
    {"jornada": 9, "date": "22-11-2026", "home": "Mgc Mutua Handol Ribes Ecoclean", "home_goals": 36, "away_goals": 20, "away": "C.H. Amposta", "venue": "Pavelló Municipal Sant Pere de Ribes"},
    {"jornada": 9, "date": "21-11-2026", "home": "Molins de Q-Handbol Molins", "home_goals": 29, "away_goals": 48, "away": "Club Handbol Igualada A", "venue": "Poliesportiu Municipal Molins"},
    {"jornada": 10, "date": "29-11-2026", "home": "Club Handbol Igualada A", "home_goals": 29, "away_goals": 21, "away": "Club Handbol Cardedeu Vermell", "venue": "Complex Esportiu Les Comes"},
    {"jornada": 10, "date": "29-11-2026", "home": "C.H. Amposta", "home_goals": 31, "away_goals": 23, "away": "Molins de Q-Handbol Molins", "venue": "Pavelló Municipal Amposta"},
]

DRETS_MATCHES = [
    {"jornada": 1, "date": "20-09-2026", "home": "Unio Esportiva Sarrià", "home_goals": 19, "away_goals": 36, "away": "Handbol Sant Quirze Verd", "venue": "Pavelló UE Sarrià"},
    {"jornada": 1, "date": "19-09-2026", "home": "Kh-7 BM. Granollers", "home_goals": 26, "away_goals": 34, "away": "Handbol Sant Joan Despi A", "venue": "Palau d'Esports Granollers"},
    {"jornada": 1, "date": "19-09-2026", "home": "Fundacio Handbol Sant Vicenç", "home_goals": 24, "away_goals": 32, "away": "Mubak BM la Roca", "venue": "Poliesportiu Sant Josep"},
    {"jornada": 2, "date": "26-09-2026", "home": "Mubak BM la Roca", "home_goals": 21, "away_goals": 14, "away": "Unio Esportiva Sarrià", "venue": "Pavelló Municipal Joaquim Planas"},
    {"jornada": 2, "date": "26-09-2026", "home": "Handbol Sant Quirze Verd", "home_goals": 32, "away_goals": 29, "away": "Kh-7 BM. Granollers", "venue": "Pavelló Municipal Sant Quirze"},
    {"jornada": 2, "date": "26-09-2026", "home": "Handbol Sant Joan Despi A", "home_goals": 42, "away_goals": 26, "away": "Fundacio Handbol Sant Vicenç", "venue": "Poliesportiu Salvador Gimeno"},
    {"jornada": 3, "date": "03-11-2026", "home": "Fundacio Handbol Sant Vicenç", "home_goals": 24, "away_goals": 32, "away": "Handbol Sant Quirze Verd", "venue": "Poliesportiu Sant Josep"},
    {"jornada": 3, "date": "28-10-2026", "home": "Mubak BM la Roca", "home_goals": 19, "away_goals": 23, "away": "Handbol Sant Joan Despi A", "venue": "Pavelló Municipal Joaquim Planas"},
    {"jornada": 3, "date": "03-10-2026", "home": "Unio Esportiva Sarrià", "home_goals": 27, "away_goals": 34, "away": "Kh-7 BM. Granollers", "venue": "Pavelló UE Sarrià"},
    {"jornada": 4, "date": "18-10-2026", "home": "Handbol Sant Quirze Verd", "home_goals": 26, "away_goals": 24, "away": "Mubak BM la Roca", "venue": "Pavelló Municipal Sant Quirze"},
    {"jornada": 4, "date": "17-10-2026", "home": "Kh-7 BM. Granollers", "home_goals": 34, "away_goals": 38, "away": "Fundacio Handbol Sant Vicenç", "venue": "Palau d'Esports Granollers"},
    {"jornada": 4, "date": "17-10-2026", "home": "Unio Esportiva Sarrià", "home_goals": 20, "away_goals": 36, "away": "Handbol Sant Joan Despi A", "venue": "Pavelló UE Sarrià"},
    {"jornada": 5, "date": "25-10-2026", "home": "Handbol Sant Joan Despi A", "home_goals": 35, "away_goals": 29, "away": "Handbol Sant Quirze Verd", "venue": "Poliesportiu Salvador Gimeno"},
    {"jornada": 5, "date": "25-10-2026", "home": "Mubak BM la Roca", "home_goals": 26, "away_goals": 26, "away": "Kh-7 BM. Granollers", "venue": "Pavelló Municipal Joaquim Planas"},
    {"jornada": 5, "date": "24-10-2026", "home": "Fundacio Handbol Sant Vicenç", "home_goals": 33, "away_goals": 27, "away": "Unio Esportiva Sarrià", "venue": "Poliesportiu Sant Josep"},
    {"jornada": 6, "date": "31-10-2026", "home": "Handbol Sant Quirze Verd", "home_goals": 25, "away_goals": 16, "away": "Unio Esportiva Sarrià", "venue": "Pavelló Municipal Sant Quirze"},
    {"jornada": 6, "date": "31-10-2026", "home": "Mubak BM la Roca", "home_goals": 30, "away_goals": 32, "away": "Fundacio Handbol Sant Vicenç", "venue": "Pavelló Municipal Joaquim Planas"},
    {"jornada": 6, "date": "31-10-2026", "home": "Handbol Sant Joan Despi A", "home_goals": 29, "away_goals": 11, "away": "Kh-7 BM. Granollers", "venue": "Poliesportiu Salvador Gimeno"},
    {"jornada": 7, "date": "07-11-2026", "home": "Unio Esportiva Sarrià", "home_goals": 15, "away_goals": 20, "away": "Mubak BM la Roca", "venue": "Pavelló UE Sarrià"},
    {"jornada": 7, "date": "07-11-2026", "home": "Kh-7 BM. Granollers", "home_goals": 32, "away_goals": 29, "away": "Handbol Sant Quirze Verd", "venue": "Palau d'Esports Granollers"},
    {"jornada": 7, "date": "07-11-2026", "home": "Fundacio Handbol Sant Vicenç", "home_goals": 22, "away_goals": 39, "away": "Handbol Sant Joan Despi A", "venue": "Poliesportiu Sant Josep"},
    {"jornada": 8, "date": "15-11-2026", "home": "Kh-7 BM. Granollers", "home_goals": 25, "away_goals": 29, "away": "Unio Esportiva Sarrià", "venue": "Palau d'Esports Granollers"},
    {"jornada": 8, "date": "15-11-2026", "home": "Handbol Sant Joan Despi A", "home_goals": 26, "away_goals": 24, "away": "Mubak BM la Roca", "venue": "Poliesportiu Salvador Gimeno"},
    {"jornada": 8, "date": "14-11-2026", "home": "Handbol Sant Quirze Verd", "home_goals": 32, "away_goals": 24, "away": "Fundacio Handbol Sant Vicenç", "venue": "Pavelló Municipal Sant Quirze"},
    {"jornada": 9, "date": "21-11-2026", "home": "Mubak BM la Roca", "home_goals": 27, "away_goals": 21, "away": "Handbol Sant Quirze Verd", "venue": "Pavelló Municipal Joaquim Planas"},
    {"jornada": 9, "date": "21-11-2026", "home": "Handbol Sant Joan Despi A", "home_goals": 29, "away_goals": 18, "away": "Unio Esportiva Sarrià", "venue": "Poliesportiu Salvador Gimeno"},
    {"jornada": 9, "date": "21-11-2026", "home": "Fundacio Handbol Sant Vicenç", "home_goals": 23, "away_goals": 36, "away": "Kh-7 BM. Granollers", "venue": "Poliesportiu Sant Josep"},
    {"jornada": 10, "date": "29-11-2026", "home": "Unio Esportiva Sarrià", "home_goals": 26, "away_goals": 32, "away": "Fundacio Handbol Sant Vicenç", "venue": "Pavelló UE Sarrià"},
    {"jornada": 10, "date": "28-11-2026", "home": "Handbol Sant Quirze Verd", "home_goals": 28, "away_goals": 26, "away": "Handbol Sant Joan Despi A", "venue": "Pavelló Municipal Sant Quirze"},
    {"jornada": 10, "date": "28-11-2026", "home": "Kh-7 BM. Granollers", "home_goals": 23, "away_goals": 24, "away": "Mubak BM la Roca", "venue": "Palau d'Esports Granollers"},
]

PHASE2_MATCHES = [
    {"jornada": 1, "date": "13-12-2026", "home": "Mgc Mutua Handol Ribes Ecoclean", "away": "Ceh Vendrell", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Sant Pere de Ribes"},
    {"jornada": 1, "date": "13-12-2026", "home": "Unio Esportiva Sarrià", "away": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "home_goals": None, "away_goals": None, "venue": "Pavelló UE Sarrià"},
    {"jornada": 1, "date": "13-12-2026", "home": "Club Handbol Igualada A", "away": "Handbol Sant Quirze Verd", "home_goals": None, "away_goals": None, "venue": "Complex Esportiu Les Comes"},
    {"jornada": 1, "date": "13-12-2026", "home": "Handbol Poblenou Blanc", "away": "Mubak BM la Roca", "home_goals": None, "away_goals": None, "venue": "Pista Escola Grèvol Barcelona"},

    {"jornada": 2, "date": "20-12-2026", "home": "Ceh Vendrell", "away": "Handbol Poblenou Blanc", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal del Vendrell"},
    {"jornada": 2, "date": "20-12-2026", "home": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "away": "Mgc Mutua Handol Ribes Ecoclean", "home_goals": None, "away_goals": None, "venue": "CEM Pau Gasol"},
    {"jornada": 2, "date": "20-12-2026", "home": "Handbol Sant Quirze Verd", "away": "Unio Esportiva Sarrià", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Sant Quirze"},
    {"jornada": 2, "date": "20-12-2026", "home": "Mubak BM la Roca", "away": "Club Handbol Igualada A", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Joaquim Planas Llivi"},

    {"jornada": 3, "date": "17-01-2027", "home": "Ceh Vendrell", "away": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal del Vendrell"},
    {"jornada": 3, "date": "17-01-2027", "home": "Mgc Mutua Handol Ribes Ecoclean", "away": "Handbol Sant Quirze Verd", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Sant Pere de Ribes"},
    {"jornada": 3, "date": "17-01-2027", "home": "Unio Esportiva Sarrià", "away": "Mubak BM la Roca", "home_goals": None, "away_goals": None, "venue": "Pavelló UE Sarrià"},
    {"jornada": 3, "date": "17-01-2027", "home": "Handbol Poblenou Blanc", "away": "Club Handbol Igualada A", "home_goals": None, "away_goals": None, "venue": "Pista Escola Grèvol Barcelona"},

    {"jornada": 4, "date": "24-01-2027", "home": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "away": "Handbol Poblenou Blanc", "home_goals": None, "away_goals": None, "venue": "CEM Pau Gasol"},
    {"jornada": 4, "date": "24-01-2027", "home": "Handbol Sant Quirze Verd", "away": "Ceh Vendrell", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Sant Quirze"},
    {"jornada": 4, "date": "24-01-2027", "home": "Mubak BM la Roca", "away": "Mgc Mutua Handol Ribes Ecoclean", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Joaquim Planas Llivi"},
    {"jornada": 4, "date": "24-01-2027", "home": "Club Handbol Igualada A", "away": "Unio Esportiva Sarrià", "home_goals": None, "away_goals": None, "venue": "Complex Esportiu Les Comes"},

    {"jornada": 5, "date": "31-01-2027", "home": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "away": "Handbol Sant Quirze Verd", "home_goals": None, "away_goals": None, "venue": "CEM Pau Gasol"},
    {"jornada": 5, "date": "31-01-2027", "home": "Ceh Vendrell", "away": "Mubak BM la Roca", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal del Vendrell"},
    {"jornada": 5, "date": "31-01-2027", "home": "Mgc Mutua Handol Ribes Ecoclean", "away": "Club Handbol Igualada A", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Sant Pere de Ribes"},
    {"jornada": 5, "date": "31-01-2027", "home": "Handbol Poblenou Blanc", "away": "Unio Esportiva Sarrià", "home_goals": None, "away_goals": None, "venue": "Pista Escola Grèvol Barcelona"},

    {"jornada": 6, "date": "07-02-2027", "home": "Handbol Poblenou Blanc", "away": "Handbol Sant Quirze Verd", "home_goals": None, "away_goals": None, "venue": "Pista Escola Grèvol Barcelona"},
    {"jornada": 6, "date": "07-02-2027", "home": "Mubak BM la Roca", "away": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Joaquim Planas Llivi"},
    {"jornada": 6, "date": "07-02-2027", "home": "Club Handbol Igualada A", "away": "Ceh Vendrell", "home_goals": None, "away_goals": None, "venue": "Complex Esportiu Les Comes"},
    {"jornada": 6, "date": "07-02-2027", "home": "Unio Esportiva Sarrià", "away": "Mgc Mutua Handol Ribes Ecoclean", "home_goals": None, "away_goals": None, "venue": "Pavelló UE Sarrià"},

    {"jornada": 7, "date": "14-02-2027", "home": "Handbol Sant Quirze Verd", "away": "Mubak BM la Roca", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Sant Quirze"},
    {"jornada": 7, "date": "14-02-2027", "home": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "away": "Club Handbol Igualada A", "home_goals": None, "away_goals": None, "venue": "CEM Pau Gasol"},
    {"jornada": 7, "date": "14-02-2027", "home": "Ceh Vendrell", "away": "Unio Esportiva Sarrià", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal del Vendrell"},
    {"jornada": 7, "date": "14-02-2027", "home": "Mgc Mutua Handol Ribes Ecoclean", "away": "Handbol Poblenou Blanc", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Sant Pere de Ribes"},

    {"jornada": 8, "date": "21-02-2027", "home": "Ceh Vendrell", "away": "Mgc Mutua Handol Ribes Ecoclean", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal del Vendrell"},
    {"jornada": 8, "date": "21-02-2027", "home": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "away": "Unio Esportiva Sarrià", "home_goals": None, "away_goals": None, "venue": "CEM Pau Gasol"},
    {"jornada": 8, "date": "21-02-2027", "home": "Handbol Sant Quirze Verd", "away": "Club Handbol Igualada A", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Sant Quirze"},
    {"jornada": 8, "date": "21-02-2027", "home": "Mubak BM la Roca", "away": "Handbol Poblenou Blanc", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Joaquim Planas Llivi"},

    {"jornada": 9, "date": "28-02-2027", "home": "Handbol Poblenou Blanc", "away": "Ceh Vendrell", "home_goals": None, "away_goals": None, "venue": "Pista Escola Grèvol Barcelona"},
    {"jornada": 9, "date": "28-02-2027", "home": "Mgc Mutua Handol Ribes Ecoclean", "away": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Sant Pere de Ribes"},
    {"jornada": 9, "date": "28-02-2027", "home": "Unio Esportiva Sarrià", "away": "Handbol Sant Quirze Verd", "home_goals": None, "away_goals": None, "venue": "Pavelló UE Sarrià"},
    {"jornada": 9, "date": "28-02-2027", "home": "Club Handbol Igualada A", "away": "Mubak BM la Roca", "home_goals": None, "away_goals": None, "venue": "Complex Esportiu Les Comes"},

    {"jornada": 10, "date": "07-03-2027", "home": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "away": "Ceh Vendrell", "home_goals": None, "away_goals": None, "venue": "CEM Pau Gasol"},
    {"jornada": 10, "date": "07-03-2027", "home": "Handbol Sant Quirze Verd", "away": "Mgc Mutua Handol Ribes Ecoclean", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Sant Quirze"},
    {"jornada": 10, "date": "07-03-2027", "home": "Mubak BM la Roca", "away": "Unio Esportiva Sarrià", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Joaquim Planas Llivi"},
    {"jornada": 10, "date": "07-03-2027", "home": "Club Handbol Igualada A", "away": "Handbol Poblenou Blanc", "home_goals": None, "away_goals": None, "venue": "Complex Esportiu Les Comes"},

    {"jornada": 11, "date": "14-03-2027", "home": "Handbol Poblenou Blanc", "away": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "home_goals": None, "away_goals": None, "venue": "Pista Escola Grèvol Barcelona"},
    {"jornada": 11, "date": "14-03-2027", "home": "Ceh Vendrell", "away": "Handbol Sant Quirze Verd", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal del Vendrell"},
    {"jornada": 11, "date": "14-03-2027", "home": "Mgc Mutua Handol Ribes Ecoclean", "away": "Mubak BM la Roca", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Sant Pere de Ribes"},
    {"jornada": 11, "date": "14-03-2027", "home": "Unio Esportiva Sarrià", "away": "Club Handbol Igualada A", "home_goals": None, "away_goals": None, "venue": "Pavelló UE Sarrià"},

    {"jornada": 12, "date": "21-03-2027", "home": "Handbol Sant Quirze Verd", "away": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Sant Quirze"},
    {"jornada": 12, "date": "21-03-2027", "home": "Mubak BM la Roca", "away": "Ceh Vendrell", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Joaquim Planas Llivi"},
    {"jornada": 12, "date": "21-03-2027", "home": "Club Handbol Igualada A", "away": "Mgc Mutua Handol Ribes Ecoclean", "home_goals": None, "away_goals": None, "venue": "Complex Esportiu Les Comes"},
    {"jornada": 12, "date": "21-03-2027", "home": "Unio Esportiva Sarrià", "away": "Handbol Poblenou Blanc", "home_goals": None, "away_goals": None, "venue": "Pavelló UE Sarrià"},

    {"jornada": 13, "date": "04-04-2027", "home": "Handbol Sant Quirze Verd", "away": "Handbol Poblenou Blanc", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Sant Quirze"},
    {"jornada": 13, "date": "04-04-2027", "home": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "away": "Mubak BM la Roca", "home_goals": None, "away_goals": None, "venue": "CEM Pau Gasol"},
    {"jornada": 13, "date": "04-04-2027", "home": "Ceh Vendrell", "away": "Club Handbol Igualada A", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal del Vendrell"},
    {"jornada": 13, "date": "04-04-2027", "home": "Mgc Mutua Handol Ribes Ecoclean", "away": "Unio Esportiva Sarrià", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Sant Pere de Ribes"},

    {"jornada": 14, "date": "11-04-2027", "home": "Mubak BM la Roca", "away": "Handbol Sant Quirze Verd", "home_goals": None, "away_goals": None, "venue": "Pavelló Municipal Joaquim Planas Llivi"},
    {"jornada": 14, "date": "11-04-2027", "home": "Club Handbol Igualada A", "away": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "home_goals": None, "away_goals": None, "venue": "Complex Esportiu Les Comes"},
    {"jornada": 14, "date": "11-04-2027", "home": "Unio Esportiva Sarrià", "away": "Ceh Vendrell", "home_goals": None, "away_goals": None, "venue": "Pavelló UE Sarrià"},
    {"jornada": 14, "date": "11-04-2027", "home": "Handbol Poblenou Blanc", "away": "Mgc Mutua Handol Ribes Ecoclean", "home_goals": None, "away_goals": None, "venue": "Pista Escola Grèvol Barcelona"},
]

TEAM_PROFILES = {
    "Club Handbol Igualada A": {
        "badge": "CHI",
        "color": "#2563eb",
        "tier": "Propio · Aspirante Top-2/Top-3",
        "style_tag": "Ritmo Vertiginoso & Pegada Exterior (60,0 goles/PJ)",
        "venue": "Complex Esportiu Les Comes",
        "acta_audit_status": "Volcado en dorsal único (0/8 actas desglosadas en 1ª Fase)",
        "acta_audit_note": "Las actas del Grup B cargaron el total del equipo en Queralt Llorens (#33, 5 partidos), Laia Sánchez (#13, J4) y Eva Alamillo (#14, J7).",
        "group_scorers": [
            {"name": "Queralt Llorens Magre", "dorsal": "33", "goals": 154, "pj": 8, "avg": 19.25, "audit": "5 volcados completos de equipo"},
            {"name": "Laia Sanchez Lopez", "dorsal": "13", "goals": 34, "pj": 8, "avg": 4.25, "audit": "Volcado J4 (34g)"},
            {"name": "Eva Alamillo Martin", "dorsal": "14", "goals": 22, "pj": 5, "avg": 4.40, "audit": "Volcado J7 (22g)"},
        ],
        "roster_top": [
            {"name": "Queralt Llorens Magre", "dorsal": "33", "cum_goals": 302, "role": "Jugadora"},
            {"name": "Mar Conill Hernandez", "dorsal": "-", "cum_goals": 84, "role": "Jugadora"},
            {"name": "Laia Sanchez Lopez", "dorsal": "13", "cum_goals": 53, "role": "Jugadora"},
            {"name": "Ivet Mabras Moreno", "dorsal": "-", "cum_goals": 52, "role": "Jugadora"},
            {"name": "Ariadna Bernadet Cardona", "dorsal": "-", "cum_goals": 27, "role": "Jugadora"},
            {"name": "Ousmane Tanou Dialo", "dorsal": "-", "cum_goals": 23, "role": "Jugadora"},
            {"name": "Eva Alamillo Martin", "dorsal": "14", "cum_goals": 22, "role": "Jugadora"},
        ],
        "tactical_summary": "2º mejor ataque de toda la Sèrie A1 Grup B (32,25 GF/PJ; 29,33 ante rivales A1) y único equipo capaz de exigir hasta el final al invicto Ribes (25-23 y 27-31). Su techo competitivo pasa por corregir la brecha defensiva entre Les Comes (25,0 GC/PJ) y las salidas (30,5 GC/PJ).",
        "reliability": "Sólido en casa (75% pts). Único tropiezo inesperado en J7 en pista del CH Amposta (28-22) al atascarse contra defensa cerrada. 1G-1P en finales de 1-3 goles (ganó 40-42 en Cardedeu y cayó 25-23 en Ribes).",
        "coach_keys_attack": [
            "Mantener la 1ª y 2ª oleada que nos da +5,36 goles sobre la media del grupo, seleccionando pase seguro para no regalar contras.",
            "Contra defensas cerradas de ritmo lento (La Roca, Sant Boi), circular balón hasta extremo/pivote y prohibir tiros forzados en los primeros 8 segundos."
        ],
        "coach_keys_defense": [
            "Objetivo 'Regla de los 25 goles': bajar de 30,5 a <=25,0 GC/PJ como visitantes.",
            "Designar balance defensivo automático de las dos laterales/extremos antes del lanzamiento para cortar las transiciones de Ribes y Sant Quirze."
        ]
    },
    "Mgc Mutua Handol Ribes Ecoclean": {
        "badge": "RIB",
        "color": "#dc2626",
        "tier": "Tier 1 · Favorito #1 al Liderato",
        "style_tag": "Dominador Total · #1 Ataque y #1 Defensa",
        "venue": "Pavelló Municipal Sant Pere de Ribes",
        "acta_audit_status": "1 acta real desglosada (J4) + 5 volcados en dorsal único",
        "acta_audit_note": "En J4 (23-29 en Amposta) se registró el reparto real: June Julián (9), Elena Díez (7), Núria Raventós (4), Berta Raluy (3), Magina Ricart (3), Emma Fornells (2) y Sofía Herrán (1).",
        "group_scorers": [
            {"name": "Nuria Raventos Montero", "dorsal": "68", "goals": 91, "pj": 7, "avg": 13.00, "audit": "4g reales en J4 + 3 volcados (J3, J6, J8)"},
            {"name": "Elena Diez Lopez", "dorsal": "37", "goals": 43, "pj": 8, "avg": 5.38, "audit": "7g reales en J4 + 1 volcado (J9)"},
            {"name": "June Julian Fontfria", "dorsal": "2", "goals": 38, "pj": 8, "avg": 4.75, "audit": "9g reales en J4 (líder real) + 1 volcado (J7)"},
            {"name": "Magina Ricart Miranda", "dorsal": "-", "goals": 3, "pj": 8, "avg": 0.38, "audit": "3g reales en J4"},
            {"name": "Berta Raluy Ruscalleda", "dorsal": "-", "goals": 3, "pj": 8, "avg": 0.38, "audit": "3g reales en J4"},
        ],
        "roster_top": [
            {"name": "Emma Fornells Vila-Masana", "dorsal": "-", "cum_goals": 340, "role": "Jugadora"},
            {"name": "June Julian Fontfria", "dorsal": "2", "cum_goals": 255, "role": "Jugadora"},
            {"name": "Nuria Raventos Montero", "dorsal": "68", "cum_goals": 167, "role": "Jugadora"},
            {"name": "Sofia Herran Cuervo", "dorsal": "-", "cum_goals": 166, "role": "Jugadora"},
            {"name": "Ainara Lopez Martinez", "dorsal": "-", "cum_goals": 101, "role": "Jugadora"},
            {"name": "Elena Diez Lopez", "dorsal": "37", "cum_goals": 63, "role": "Jugadora"},
        ],
        "tactical_summary": "Único equipo invicto (8-0). Combina la mejor defensa del grupo (21,38 GC/PJ; jamás encajó más de 27 goles) con el ataque más productivo (32,75 GF/PJ). Amenaza coral con al menos 5 finalizadoras reales.",
        "reliability": "Fiabilidad del 100%: 0 tropiezos, igual de letal en casa (34,8 GF - 21,5 GC) que fuera (30,8 GF - 21,3 GC). Ganó el único cierre apretado que tuvo (25-23 vs Igualada A).",
        "coach_keys_attack": [
            "Evitar pérdidas en pase central-lateral: su defensa roba y convierte en gol en 4 segundos.",
            "En 1ª Fase ya les hicimos 23 y 27 goles (su tope encajado del año): atacar intervalos amplios y finalizar en extremos para asegurar repliegue."
        ],
        "coach_keys_defense": [
            "No centrarse en una sola jugadora: cerrar líneas sobre June Julián (#2), Elena Díez (#37), Núria Raventós (#68) y Emma Fornells.",
            "Cortar con golpe franco antes de que ganen profundidad en segunda oleada."
        ]
    },
    "Handbol Sant Quirze Verd": {
        "badge": "SQV",
        "color": "#16a34a",
        "tier": "Tier 1 · Co-favorito Top-2 (2º Drets Esportius)",
        "style_tag": "Vertical, Fortín Local (5/5) y Letal en Finales (3G-1P)",
        "venue": "Pavelló Municipal Sant Quirze",
        "acta_audit_status": "Mixto: 6 jugadoras con gol registradas en el grupo",
        "acta_audit_note": "Combina volcados parciales en Aina Cusidó con partidos desglosados donde anotan de forma constante Luna Martínez (#45) y Clàudia Reig (#7).",
        "group_scorers": [
            {"name": "Aina Cusido Garcia", "dorsal": "80", "goals": 140, "pj": 9, "avg": 15.56, "audit": "Referente + volcados parciales"},
            {"name": "Luna Martinez del Rio", "dorsal": "45", "goals": 51, "pj": 9, "avg": 5.67, "audit": "Anotación recurrente real"},
            {"name": "Valeria Vicent Caballero", "dorsal": "70", "goals": 36, "pj": 2, "avg": 18.00, "audit": "Incluye volcado puntual"},
            {"name": "Claudia Reig Porret", "dorsal": "7", "goals": 28, "pj": 10, "avg": 2.80, "audit": "Regular en los 10 PJ"},
            {"name": "Irina Galera Pretell", "dorsal": "6", "goals": 9, "pj": 4, "avg": 2.25, "audit": "Rotación ofensiva"},
        ],
        "roster_top": [
            {"name": "Luna Martinez del Rio", "dorsal": "45", "cum_goals": 610, "role": "Invitada / Referente"},
            {"name": "Aina Cusido Garcia", "dorsal": "80", "cum_goals": 259, "role": "Jugadora"},
            {"name": "Valeria Vicent Caballero", "dorsal": "70", "cum_goals": 193, "role": "Jugadora"},
            {"name": "Julia Gago Vila", "dorsal": "8", "cum_goals": 192, "role": "Invitada"},
            {"name": "Claudia Reig Porret", "dorsal": "7", "cum_goals": 119, "role": "Invitada"},
        ],
        "tactical_summary": "Subcampeón de Drets Esportius (29,0 GF / 25,6 GC contra 100% clubes Sèrie A1). Altísima regularidad anotadora (±4,07 goles) e imbatido como local (10/10 pts, incluido el 28-26 al líder Sant Joan Despí A).",
        "reliability": "Excelente competitividad en finales cerrados (3G-1P por <=3 goles). Su punto vulnerable son los desplazamientos (4/10 pts fuera: perdió en Sant Joan Despí, La Roca y KH-7 Granollers).",
        "coach_keys_attack": [
            "J1 en Les Comes es oro puro: lejos de Sant Quirze su defensa sube de 23,8 a 27,4 GC/PJ.",
            "Castigar sus ayudas exteriores con continuidad rápida y fijación par-impar."
        ],
        "coach_keys_defense": [
            "Vigilancia prioritaria sobre Luna Martínez (#45), Aina Cusidó (#80) y Clàudia Reig (#7).",
            "Máxima concentración en los últimos 5 minutos: ganaron 3 de sus 4 finales apretados."
        ]
    },
    "Mubak BM la Roca": {
        "badge": "ROC",
        "color": "#ea580c",
        "tier": "Tier 2 · Rival Directo Top-3 (3º Drets Esportius)",
        "style_tag": "Muro Defensivo & Control Posicional (47,7 goles/PJ)",
        "venue": "Pavelló Municipal Joaquim Planas Llivi",
        "acta_audit_status": "Volcado íntegro en dorsal único (247/247 goles en 2 dorsales)",
        "acta_audit_note": "Sus 10 actas cargaron los goles del equipo en Ona Gil (#2, 223g) y Martina Ramírez (#99, 24g). Usar datos acumulados de Plantilla para identificar tiradoras reales.",
        "group_scorers": [
            {"name": "Ona Gil Ferreres", "dorsal": "2", "goals": 223, "pj": 10, "avg": 22.30, "audit": "Volcados de acta de equipo"},
            {"name": "Martina Ramirez Ramirez", "dorsal": "99", "goals": 24, "pj": 10, "avg": 2.40, "audit": "Volcado J10 (24g)"},
        ],
        "roster_top": [
            {"name": "Julia Antequera Heredia", "dorsal": "15", "cum_goals": 844, "role": "Invitada"},
            {"name": "Paula Medina Ruiz", "dorsal": "14", "cum_goals": 439, "role": "Jugadora"},
            {"name": "Ona Gil Ferreres", "dorsal": "2", "cum_goals": 279, "role": "Jugadora"},
            {"name": "Martina Delgado Luque", "dorsal": "8", "cum_goals": 75, "role": "Invitada"},
            {"name": "Bruna Cañellas Masjuan", "dorsal": "-", "cum_goals": 52, "role": "Invitada"},
        ],
        "tactical_summary": "Escuela táctica vallesana: 23,00 GC/PJ en el exigente grupo de Drets Esportius, jamás perdió por más de 4 goles (19-23 y 26-24 ante el líder Sant Joan Despí) y ganó el goal average a Sant Quirze (+4).",
        "reliability": "Ultracompetitivo siempre, pero le cuesta cerrar partidos igualados (1G-1E-3P en <=3 goles) y sufrió un tropiezo en casa cuando FH Sant Vicenç le corrió a 30+ goles (30-32 en J6).",
        "coach_keys_attack": [
            "La receta de FH Sant Vicenç (30-32): subir las posesiones del partido por encima de 55; si el choque va a >27 goles, La Roca sufre para anotar (24,7 GF/PJ).",
            "No precipitar lanzamientos exteriores contra su bloque central formado."
        ],
        "coach_keys_defense": [
            "Confirmar en calentamiento si sube Júlia Antequera (#15, Invitada) junto a Paula Medina (#14) y Ona Gil (#2).",
            "En finales apretados, presionar su circulación: perdieron 3 de 5 cierres ajustados."
        ]
    },
    "Ceh Vendrell": {
        "badge": "VEN",
        "color": "#ca8a04",
        "tier": "Tier 2 · Rival Directo Zona Media-Alta (3º LC Grup A)",
        "style_tag": "Equilibrio y Estabilidad Defensiva (Máx. 29 GC en 10 PJ)",
        "venue": "Pavelló Municipal del Vendrell",
        "acta_audit_status": "Volcado mayoritario en dorsal único (2 jugadoras en tabla)",
        "acta_audit_note": "Valeria de Nicolás (#26) acumula 176g por cargas completas en 6 jornadas y Noa Sosa (#22) 30g en J1. El reparto real se observa en Plantilla.",
        "group_scorers": [
            {"name": "Valeria de Nicolas Garcia", "dorsal": "26", "goals": 176, "pj": 10, "avg": 17.60, "audit": "Referente + 6 volcados de equipo"},
            {"name": "Noa Sosa Ropero", "dorsal": "22", "goals": 30, "pj": 10, "avg": 3.00, "audit": "Volcado J1"},
        ],
        "roster_top": [
            {"name": "Valeria de Nicolas Garcia", "dorsal": "26", "cum_goals": 653, "role": "Jugadora"},
            {"name": "Isona Sole Valls", "dorsal": "20", "cum_goals": 161, "role": "Jugadora"},
            {"name": "Ainhoa Ramos Sanchez", "dorsal": "7", "cum_goals": 119, "role": "Jugadora"},
            {"name": "Lucia de Nicolas Garcia", "dorsal": "3", "cum_goals": 82, "role": "Jugadora"},
            {"name": "Noa Sosa Ropero", "dorsal": "22", "cum_goals": 63, "role": "Jugadora"},
        ],
        "tactical_summary": "La defensa más regular en varianza de los 8 equipos (±3,30 goles; nunca encajó 30 goles ni ante Vilanova). Fue de menos a más acabando con 6G-1E-1P en las últimas 8 jornadas.",
        "reliability": "Ganó los goal averages directos a Sant Boi (+4) y Poblenou (+8), tumbó al 2º Montornès (27-22) y cayó de 1 ante el líder Vilanova (28-29), aunque sufrió para cerrar ante Poblenou (30-29) y empató con Sant Boi (20-20).",
        "coach_keys_attack": [
            "Paciencia para superar su barrera de los 28-29 goles en Les Comes (J6): aprovechar transiciones antes de que planten su defensa estática.",
            "Rinden mejor fuera (29,4 GF) que en El Vendrell (26,4 GF): no confiarse en casa."
        ],
        "coach_keys_defense": [
            "Foco defensivo en las hermanas Valeria (#26) y Lucía (#3) de Nicolás, Isona Solé (#20) y Ainhoa Ramos (#7)."
        ]
    },
    "Llibreria Barbus Handbol Cooperativa Sant Boi A": {
        "badge": "SBO",
        "color": "#0d9488",
        "tier": "Tier 2 · Bloque Trampa / Matagigantes (4º LC Grup A)",
        "style_tag": "Cerrojo de Ritmo Ultra-Bajo (45,2 goles/PJ · 22,0 GC/PJ)",
        "venue": "CEM Pau Gasol",
        "acta_audit_status": "Volcado único en 1 dorsal (Naia López #66)",
        "acta_audit_note": "Solo figura Naia López (#66, 163g) en la tabla de grupo por actas simplificadas. En Plantilla sobresalen Naia López y Júlia Hinojosa (#98).",
        "group_scorers": [
            {"name": "Naia Lopez Rotllan", "dorsal": "66", "goals": 163, "pj": 10, "avg": 16.30, "audit": "Volcados de acta de equipo"},
        ],
        "roster_top": [
            {"name": "Naia Lopez Rotllan", "dorsal": "66", "cum_goals": 810, "role": "Jugadora"},
            {"name": "Julia Hinojosa Reverte", "dorsal": "98", "cum_goals": 407, "role": "Invitada"},
            {"name": "Candela Rodriguez Jaramillo", "dorsal": "5", "cum_goals": 92, "role": "Jugadora"},
            {"name": "Leyre Cayero Fernandez", "dorsal": "92", "cum_goals": 82, "role": "Invitada"},
            {"name": "Lia Romero Serrano", "dorsal": "74", "cum_goals": 47, "role": "Jugadora"},
        ],
        "tactical_summary": "2ª mejor defensa del nuevo grupo (22,00 GC/PJ; dejó al rival en <=23g en 8 de 10 partidos) y ritmo más lento (45,2 goles totales). Peligrosísimo visitante (7/10 pts fuera, tumbando 23-27 al líder Vilanova).",
        "reliability": "Irregular en ataques cerrados (23,20 GF/PJ) y muy débil en finales de 1-3 goles (0G-1E-3P). Curiosamente sumó solo 2/10 puntos en su pabellón CEM Pau Gasol (cayó 20-21 con Poblenou).",
        "coach_keys_attack": [
            "Evitar caer en su ritmo de 20-22 goles: correr tras cada parada o gol encajado para romper su bloque bajo.",
            "En el CEM Pau Gasol (J7) sufren presión local; marcar parcial alto de salida."
        ],
        "coach_keys_defense": [
            "Vigilar a Naia López (#66) y chequear si está convocada Júlia Hinojosa (#98, Invitada).",
            "Si el partido llega igualado al min 45, apretar líneas: acumulan 0 victorias en 4 finales cerrados."
        ]
    },
    "Unio Esportiva Sarrià": {
        "badge": "SAR",
        "color": "#7c3aed",
        "tier": "Tier 3 · Zona Baja Curtida en Élite (6º Drets Esportius)",
        "style_tag": "Competitivo a Domicilio pero Corto de Gol (21,1 GF/PJ)",
        "venue": "Pavelló UE Sarrià",
        "acta_audit_status": "Desglose parcial real (5 goleadoras registradas)",
        "acta_audit_note": "Maya Andrada (#35) concentra peso ofensivo real y algunos volcados, escoltada regularmente por Elena Gómez (#36) y Janna Belkhayat-Zougari (#19).",
        "group_scorers": [
            {"name": "Maya Andrada Bilici", "dorsal": "35", "goals": 107, "pj": 10, "avg": 10.70, "audit": "Faro ofensivo + volcados puntuales"},
            {"name": "Elena Gomez Loma", "dorsal": "36", "goals": 29, "pj": 10, "avg": 2.90, "audit": "Anotación regular real"},
            {"name": "Janna Belkhayat-Zougari Palomeras", "dorsal": "19", "goals": 27, "pj": 10, "avg": 2.70, "audit": "Anotación regular real"},
            {"name": "Sònia Pujadas Grande", "dorsal": "26", "goals": 18, "pj": 10, "avg": 1.80, "audit": "Anotación regular real"},
            {"name": "Abril Dominguez Fernandez", "dorsal": "24", "goals": 14, "pj": 7, "avg": 2.00, "audit": "Anotación real"},
        ],
        "roster_top": [
            {"name": "Maya Andrada Bilici", "dorsal": "35", "cum_goals": 439, "role": "Jugadora"},
            {"name": "Elena Gomez Loma", "dorsal": "36", "cum_goals": 81, "role": "Jugadora"},
            {"name": "Abril Dominguez Fernandez", "dorsal": "24", "cum_goals": 69, "role": "Jugadora"},
            {"name": "Janna Belkhayat-Zougari Palomeras", "dorsal": "19", "cum_goals": 68, "role": "Jugadora"},
            {"name": "Marina Guillot Sargatal", "dorsal": "5", "cum_goals": 57, "role": "Jugadora"},
        ],
        "tactical_summary": "No engañarse por su 1G-9P: compitió en Drets Esportius sin rivales débiles y fue capaz de ganar 25-29 en el Palau d'Esports de KH-7 BM Granollers. Le falta pegada para sostener partidos por encima de 25 goles.",
        "reliability": "0/10 puntos en Sarrià (31,6 GC/PJ en casa), mucho más ordenado fuera (26,6 GC/PJ). Sin finales apretados en Fase 1.",
        "coach_keys_attack": [
            "Imponer ritmo de >32 goles desde el minuto 1: nunca alcanzaron los 30 goles en toda la 1ª Fase."
        ],
        "coach_keys_defense": [
            "Disuadir y cerrar ayudas sobre Maya Andrada (#35) y Elena Gómez (#36); sin Maya su producción cae por debajo de 18 goles."
        ]
    },
    "Handbol Poblenou Blanc": {
        "badge": "POB",
        "color": "#0284c7",
        "tier": "Tier 3 · Defensa Más Vulnerable (5º LC Grup A)",
        "style_tag": "Intercambio Abierto con Fragilidad Atrás (30,5 GC/PJ)",
        "venue": "Pista Escola Grèvol / CEM Nova Icària",
        "acta_audit_status": "Desglose coral parcial (5 goleadoras en tabla)",
        "acta_audit_note": "Reparto verificable liderado por Martina Acedo (#24) y una altísima eficacia por partido de Blanca Vila (#2, 4,83 goles/PJ en 6 citas).",
        "group_scorers": [
            {"name": "Martina Acedo Malo", "dorsal": "24", "goals": 102, "pj": 10, "avg": 10.20, "audit": "Referente + volcados puntuales"},
            {"name": "Blanca Vila Aguilella", "dorsal": "2", "goals": 29, "pj": 6, "avg": 4.83, "audit": "4,83/PJ real cuando juega"},
            {"name": "Nuria Ouaked Bodelon", "dorsal": "11", "goals": 29, "pj": 10, "avg": 2.90, "audit": "Regular en los 10 PJ"},
            {"name": "Chloe Ortega Portal", "dorsal": "9", "goals": 23, "pj": 10, "avg": 2.30, "audit": "Regular en los 10 PJ"},
            {"name": "Jana Costa Vazquez", "dorsal": "6", "goals": 20, "pj": 9, "avg": 2.22, "audit": "Regular en 9 PJ"},
        ],
        "roster_top": [
            {"name": "Martina Acedo Malo", "dorsal": "24", "cum_goals": 226, "role": "Jugadora"},
            {"name": "Blanca Vila Aguilella", "dorsal": "2", "cum_goals": 94, "role": "Jugadora"},
            {"name": "Chloe Ortega Portal", "dorsal": "9", "cum_goals": 86, "role": "Jugadora"},
            {"name": "Candela Parrado Vallejo", "dorsal": "3", "cum_goals": 78, "role": "Jugadora"},
            {"name": "Nora Lara Robles", "dorsal": "8", "cum_goals": 77, "role": "Invitada"},
        ],
        "tactical_summary": "Encaja 30,50 GC/PJ (32,63 ante rivales A1), recibiendo 38, 42 y 44 goles ante los líderes de su grupo. Sin embargo, si el favorito se relaja, compite hasta el último segundo (ganó 20-21 en Sant Boi y perdió 30-29 en Vendrell).",
        "reliability": "4 goleadas encajadas (>=12 goles) ante la zona noble, pero 100% efectivo ante el colista y peligroso si el marcador llega bajo al descanso.",
        "coach_keys_attack": [
            "Correr los 50 minutos sin bajar el pie del acelerador: son vulnerables al contraataque directo y segunda oleada."
        ],
        "coach_keys_defense": [
            "Controlar a Martina Acedo (#24) y verificar si juega Blanca Vila (#2), que duplica su amenaza exterior."
        ]
    },
}

VIDEOTECA_DATA = {
    "videos": [
        {
            "id": "sqv-morvedre-2026",
            "youtube_id": "6pwvQndPJ_8",
            "url": "https://www.youtube.com/watch?v=6pwvQndPJ_8",
            "title": "H. Sant Quirze Verd vs BM Morvedre · Infantil Femenino",
            "team": "Handbol Sant Quirze Verd",
            "team_short": "H. Sant Quirze Verd",
            "competition": "Cto. España Infantil Femenino · Sector G",
            "date": "14-05-2026",
            "duration": "1:26:10",
            "channel": "ED Fundación Victoria",
            "relevance": "Prioridad J1 (13/12) · Generación 2013 en pista",
            "analyst_focus": "Observar su presión defensiva, velocidad de 1ª y 2ª oleada tras recuperación y cómo gestionan ventajas cortas en los últimos 10 minutos."
        },
        {
            "id": "sqv-alcobendas-2026",
            "youtube_id": "zgy8qZG2Uq4",
            "url": "https://www.youtube.com/watch?v=zgy8qZG2Uq4",
            "title": "Sant Quirze Verd vs Academia BM Alcobendas · Infantil Femenino",
            "team": "Handbol Sant Quirze Verd",
            "team_short": "H. Sant Quirze Verd",
            "competition": "Cto. España Infantil Femenino · Sector G",
            "date": "15-05-2026",
            "duration": "1:26:33",
            "channel": "ED Fundación Victoria",
            "relevance": "Prioridad J1 (13/12) · Ataque posicional ante defensa cerrada",
            "analyst_focus": "Analizar sus cruces y fijaciones par-impar de primera línea cuando el rival les impide correr, y detectar puntos débiles en su repliegue exterior."
        },
        {
            "id": "chi-ribes-nov2026",
            "youtube_id": "MVpOnykyoVY",
            "url": "https://www.youtube.com/watch?v=MVpOnykyoVY",
            "title": "CH Igualada A (27–31) MGC Mútua Handbol Ribes · 1ª Fase Grup B (J8)",
            "team": "Mgc Mutua Handol Ribes Ecoclean",
            "team_short": "MGC H. Ribes",
            "competition": "Lliga Catalana Infantil Femenina 2026/27 · Grup B",
            "date": "14-11-2026",
            "duration": "1:10:05",
            "channel": "CHIOFICIAL (@CHIOFICIAL)",
            "relevance": "¡Temporada actual 26/27! Duelo directo en Les Comes",
            "analyst_focus": "Bloque matinal (el partido empieza tras el Igualada B-Terrassa, 10:30h). Vídeo imprescindible: auditar qué pérdidas nuestras originaron sus contraataques y cómo repartieron el tiro exterior #2 June Julián, #37 Elena Díez y #68 Núria Raventós."
        },
        {
            "id": "roca-egara-abr2026",
            "youtube_id": "xFriKCE4IWg",
            "url": "https://www.youtube.com/watch?v=xFriKCE4IWg",
            "title": "H. Ègara vs Mubak BM La Roca 1953 · 2ª Fase Nivell 1",
            "team": "Mubak BM la Roca",
            "team_short": "Mubak BM La Roca",
            "competition": "1ª Catalana Nivell 1 (Generación entrante a Infantil)",
            "date": "11-04-2026",
            "duration": "1:37:22",
            "channel": "Handbol Ègara",
            "relevance": "Prioridad J2 (20/12) · Base generacional actual",
            "analyst_focus": "Observar fundamentos individuales y estructura defensiva presionante de la generación que nutre la plantilla actual de La Roca."
        },
        {
            "id": "roca-garbi-top4",
            "youtube_id": "tFsxQjZ5h9I",
            "url": "https://www.youtube.com/watch?v=tFsxQjZ5h9I",
            "title": "CH Garbí vs BM La Roca · Semifinal Top-4 Infantil Femení",
            "team": "Mubak BM la Roca",
            "team_short": "Mubak BM La Roca",
            "competition": "Top-4 Infantil Femení FCH",
            "date": "01-06-2024",
            "duration": "1:26:55",
            "channel": "CH Garbí Palafrugell",
            "relevance": "Modelo táctico de escuela Infantil Femení BM La Roca",
            "analyst_focus": "Referencia del ADN táctico de La Roca en categoría Infantil: control largo de posesión (47,7 goles/PJ) y ayudas cerradas en el centro del 6:0 / 5:1."
        },
        {
            "id": "roca-amposta-top4",
            "youtube_id": "o0qqObGd8k0",
            "url": "https://www.youtube.com/watch?v=o0qqObGd8k0",
            "title": "BM La Roca vs CH Amposta · 3º y 4º Top-4 Infantil Femení",
            "team": "Mubak BM la Roca",
            "team_short": "Mubak BM La Roca",
            "competition": "Top-4 Infantil Femení FCH",
            "date": "02-06-2024",
            "duration": "1:27:36",
            "channel": "CH Garbí Palafrugell",
            "relevance": "Modelo táctico Infantil Femení BM La Roca",
            "analyst_focus": "Útil para observar gestión de marcador ajustado y variantes de golpe franco de escuela BM La Roca."
        },
        {
            "id": "sarria-colores-2026",
            "youtube_id": "-Ete7hsxCq8",
            "url": "https://www.youtube.com/watch?v=-Ete7hsxCq8",
            "title": "Gran Final Sector: UE Sarrià vs BM Colores · Infantil Femenina",
            "team": "Unio Esportiva Sarrià",
            "team_short": "UE Sarrià",
            "competition": "Sector Cto. España Infantil Femenina",
            "date": "17-05-2026",
            "duration": "1:55:25",
            "channel": "UESarrià (UES)",
            "relevance": "Alta calidad (cámara cenital + marcador) · Gen. 2013 presente",
            "analyst_focus": "Identificar a las jugadoras de 1er año (2013) que ahora lideran el equipo 26/27 (especialmente Maya Andrada #35 y Elena Gómez #36) y su sistema defensivo en pista propia."
        },
        {
            "id": "sarria-granollers-rfebm-2026",
            "youtube_id": "cnUEgluIpVY",
            "url": "https://www.youtube.com/watch?v=cnUEgluIpVY",
            "title": "KH-7 BM Granollers vs Unió Esportiva Sarrià · Fase Final Cto. España",
            "team": "Unio Esportiva Sarrià",
            "team_short": "UE Sarrià",
            "competition": "Fase Final #CDEInfantilBM Femenino (RFEBM)",
            "date": "31-05-2026",
            "duration": "1:30:56",
            "channel": "RFEBM Oficial",
            "relevance": "Realización TV oficial RFEBM · Duelo catalán Infantil",
            "analyst_focus": "Comparar cómo responde UE Sarrià ante presión alta y ritmo alto de un rival catalán de Drets Esportius."
        },
        {
            "id": "santboi-cup-d1-2026",
            "youtube_id": "W80Iy7cnWs8",
            "url": "https://www.youtube.com/watch?v=W80Iy7cnWs8",
            "title": "Sant Boi Cup IX – Día 1 (Pretemporada 2026/27 en CEM Pau Gasol)",
            "team": "Llibreria Barbus Handbol Cooperativa Sant Boi A",
            "team_short": "Coop. Sant Boi A",
            "competition": "Torneo Pretemporada 2026/27 · CEM Pau Gasol",
            "date": "05-09-2026",
            "duration": "11:49:00",
            "channel": "H. Cooperativa Sant Boi",
            "relevance": "Temporada actual 26/27 · Misma pista de la J7",
            "analyst_focus": "Emisión continua de jornada completa en el CEM Pau Gasol (pista que visitamos en J7 el 14/02): permite ver dimensiones, bote/iluminación y bloques de base de Sant Boi."
        },
        {
            "id": "santboi-cup-d2-2026",
            "youtube_id": "TxlB2CFHHgk",
            "url": "https://www.youtube.com/watch?v=TxlB2CFHHgk",
            "title": "Sant Boi Cup IX – Día 2 (Pretemporada 2026/27 en CEM Pau Gasol)",
            "team": "Llibreria Barbus Handbol Cooperativa Sant Boi A",
            "team_short": "Coop. Sant Boi A",
            "competition": "Torneo Pretemporada 2026/27 · CEM Pau Gasol",
            "date": "06-09-2026",
            "duration": "11:54:00",
            "channel": "H. Cooperativa Sant Boi",
            "relevance": "Temporada actual 26/27 · Fases finales torneo base",
            "analyst_focus": "Segunda jornada íntegra del torneo de septiembre 2026 en Sant Boi; localizar franjas de categoría Infantil Femenina para ver a #66 Naia López y #98 Júlia Hinojosa."
        },
        {
            "id": "santboi-top4-final",
            "youtube_id": "cM57V2Cm_io",
            "url": "https://www.youtube.com/watch?v=cM57V2Cm_io",
            "title": "Top-4 Infantil Femení – Final (Sede CEM Pau Gasol Sant Boi)",
            "team": "Llibreria Barbus Handbol Cooperativa Sant Boi A",
            "team_short": "Coop. Sant Boi A",
            "competition": "Fase Final Top-4 Infantil Femení FCH",
            "date": "25-05-2025",
            "duration": "1:21:23",
            "channel": "H. Cooperativa Sant Boi",
            "relevance": "Referencia Infantil Femení en pista CEM Pau Gasol",
            "analyst_focus": "Referencia de realización y estructura defensiva de ritmo bajo característica del club en Infantil Femení."
        },
        {
            "id": "chi-cardedeu-nov2026",
            "youtube_id": "NH90BXMan9Y",
            "url": "https://www.youtube.com/watch?v=NH90BXMan9Y",
            "title": "CH Igualada A (29–21) CH Cardedeu Vermell · 1ª Fase Grup B (J10)",
            "team": "Club Handbol Igualada A",
            "team_short": "CH Igualada A",
            "competition": "Lliga Catalana Infantil Femenina 2026/27 · Grup B",
            "date": "29-11-2026",
            "duration": "Partido completo",
            "channel": "CHIOFICIAL (@CHIOFICIAL)",
            "relevance": "Auto-Scouting Propio · Nuestro mejor partido defensivo (21 GC)",
            "analyst_focus": "Modelo a replicar en esta 2ª Fase: analizar la intensidad defensiva y ayudas en Les Comes que dejaron a un equipo de 28 GF/PJ en solo 21 goles."
        },
        {
            "id": "chi-amposta-sep2026",
            "youtube_id": "8XQocQBCRig",
            "url": "https://www.youtube.com/watch?v=8XQocQBCRig",
            "title": "CH Igualada A (33–22) CH Amposta · 1ª Fase Grup B (J2)",
            "team": "Club Handbol Igualada A",
            "team_short": "CH Igualada A",
            "competition": "Lliga Catalana Infantil Femenina 2026/27 · Grup B",
            "date": "26-09-2026",
            "duration": "Partido completo",
            "channel": "CHIOFICIAL (@CHIOFICIAL)",
            "relevance": "Auto-Scouting Propio · Transición ofensiva en Les Comes",
            "analyst_focus": "Comparar la fluidez ofensiva de este 33-22 en casa frente al atasco sufrido en la vuelta en Amposta (28-22) para preparar salidas cerradas."
        }
    ],
    "live_channels": [
        {"team": "Club Handbol Igualada A", "platform": "YouTube (@CHIOFICIAL)", "url": "https://www.youtube.com/@CHIOFICIAL/streams", "note": "Emite en abierto partidos de Infantil Femení A en Les Comes"},
        {"team": "Handbol Sant Quirze Verd", "platform": "YouTube (@handbolsantquirze1953)", "url": "https://www.youtube.com/@handbolsantquirze1953/streams", "note": "Directos habituales Sènior y fases especiales"},
        {"team": "Mubak BM la Roca", "platform": "MyPlay Cámara Directo Pabellón", "url": "https://app.myplay.com/public-live?liveId=Laroca", "note": "Señal en vivo cuando hay partido activo en La Roca (sin archivo diferido)"},
        {"team": "Mubak BM la Roca", "platform": "YouTube (@bmlaroca4891)", "url": "https://www.youtube.com/@bmlaroca4891/streams", "note": "Canal oficial BM La Roca"},
        {"team": "Mgc Mutua Handol Ribes Ecoclean", "platform": "YouTube (@handbolribes)", "url": "https://www.youtube.com/@handbolribes/streams", "note": "Canal oficial Club Handbol Ribes"},
        {"team": "Llibreria Barbus Handbol Cooperativa Sant Boi A", "platform": "YouTube (@handbolcooperativasantboi)", "url": "https://www.youtube.com/@handbolcooperativasantboi/streams", "note": "Torneos base (Sant Boi Cup), Top-4 y equipos Sènior"},
        {"team": "Unio Esportiva Sarrià", "platform": "YouTube (@UESarriàUES)", "url": "https://www.youtube.com/@UESarri%C3%A0UES/streams", "note": "Directos en Pavelló UE Sarrià y sectores estatales"},
        {"team": "Handbol Poblenou Blanc", "platform": "YouTube (@HandbolPoblenou-Hp9)", "url": "https://www.youtube.com/@HandbolPoblenou-Hp9/videos", "note": "Sube partidos semanales de base (vigilar por si suben Inf. Femení en 2ª Fase)"},
        {"team": "Ceh Vendrell", "platform": "YouTube (Escola Handbol El Vendrell)", "url": "https://www.youtube.com/@escolahandbolelvendrell8217", "note": "Sin emisiones regulares de partidos en 1ª Fase"}
    ]
}


def build_dataset() -> dict:
    ga = compute_group_standings(
        "1038584", "LC Primera Fase - Grup A", "Lliga Catalana Infantil Femenina",
        "https://resultadosbalonmano.isquad.es/maqueta/#v=tabla&t=17&am=0&s=1&se=0&temp=2627&cat=3082&comp=211818&id=1038584",
        GRUP_A_MATCHES,
    )
    gb = compute_group_standings(
        "1038585", "LC Primera Fase - Grup B", "Lliga Catalana Infantil Femenina",
        "https://resultadosbalonmano.isquad.es/maqueta/#v=tabla&t=17&am=0&s=1&se=0&temp=2627&cat=3082&comp=211818&id=1038585",
        GRUP_B_MATCHES,
    )
    de = compute_group_standings(
        "1038583", "LC Drets Esportius - Grup Únic", "Lliga Catalana Infantil Femenina - Drets Esportius",
        "https://resultadosbalonmano.isquad.es/maqueta/#v=tabla&t=17&am=0&s=1&se=0&temp=2627&cat=3082&comp=211848&id=1038583",
        DRETS_MATCHES,
    )
    phase1_groups = [ga, gb, de]

    p1_team_map = {}
    for g in phase1_groups:
        for row in g["standings"]:
            if row["team"] in TARGET_TEAMS:
                p1_team_map[row["team"]] = row

    h2h_phase1 = compute_h2h_phase1(phase1_groups)
    projections, enriched_p2_schedule, live_cal = run_phase2_simulation(PHASE2_MATCHES, n_sims=25000)

    # Phase 2 live standings (initially 0 PJ)
    p2_live = compute_group_standings(
        "1041165", "Segunda Fase - Sèrie A1 - Grup B", "Lliga Catalana Infantil Femenina",
        "https://resultadosbalonmano.isquad.es/maqueta/#v=tabla&t=17&am=0&s=1&se=0&temp=2627&cat=3082&comp=211818&id=1041165",
        PHASE2_MATCHES,
    )
    if not p2_live["standings"]:
        p2_live["standings"] = [
            {
                "pos": i + 1, "team": t, "short_name": SHORT_NAMES[t],
                "pj": 0, "pg": 0, "pe": 0, "pp": 0, "pts": 0,
                "gf": 0, "gc": 0, "dif": 0, "gf_avg": 0.0, "gc_avg": 0.0, "dif_avg": 0.0, "last5": "—"
            }
            for i, t in enumerate(TARGET_TEAMS)
        ]

    # Group averages across the 8 Phase 2 teams (from Phase 1 normalized stats)
    t_rows = [p1_team_map[t] for t in TARGET_TEAMS]
    group_averages = {
        "gf_avg": round(sum(r["gf_avg"] for r in t_rows) / len(t_rows), 2),
        "gc_avg": round(sum(r["gc_avg"] for r in t_rows) / len(t_rows), 2),
        "dif_avg": round(sum(r["dif_avg"] for r in t_rows) / len(t_rows), 2),
        "pace_avg": round(sum(r["pace_avg"] for r in t_rows) / len(t_rows), 2),
    }

    # Combine Phase 1 metrics + projections + tactical dossiers per team
    proj_map = {p["team"]: p for p in projections}
    teams_master = []
    for t in TARGET_TEAMS:
        teams_master.append({
            "team": t,
            "short_name": SHORT_NAMES[t],
            "is_our_team": (t == OUR_TEAM),
            "phase1": p1_team_map[t],
            "projection": proj_map[t],
            "profile": TEAM_PROFILES[t],
        })
    teams_master.sort(key=lambda x: x["projection"]["exp_pts"], reverse=True)

    ig_schedule = [m for m in enriched_p2_schedule if m["home"] == OUR_TEAM or m["away"] == OUR_TEAM]
    next_match = next((m for m in ig_schedule if not m["played"]), ig_schedule[-1])

    return {
        "metadata": {
            "title": "CH Igualada Infantil Femení A · Intelligence & Scouting Hub",
            "season": "2026/2027",
            "federation": "Federació Catalana d'Handbol (FCH)",
            "competition": "Lliga Catalana Infantil Femenina · Segunda Fase – Sèrie A1 – Grup B",
            "our_team": OUR_TEAM,
            "our_team_short": SHORT_NAMES[OUR_TEAM],
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M CET"),
            "auto_update_schedule": "Cada lunes a las 07:00 CET vía GitHub Actions (iSquad Live Sync)",
            "urls": {
                "phase2_grup_b": "https://resultadosbalonmano.isquad.es/maqueta/#v=tabla&t=17&am=0&s=1&se=0&temp=2627&cat=3082&comp=211818&id=1041165",
                "phase1_grup_a": "https://resultadosbalonmano.isquad.es/maqueta/#v=jornada&t=17&am=0&s=1&se=0&temp=2627&cat=3082&comp=211818&id=1038584",
                "phase1_grup_b": "https://resultadosbalonmano.isquad.es/maqueta/#v=jornada&s=1&se=0&temp=2627&t=17&am=0&cat=3082&comp=211818&id=1038585",
                "phase1_drets": "https://resultadosbalonmano.isquad.es/maqueta/#v=tabla&t=17&am=0&s=1&se=0&temp=2627&cat=3082&comp=211848&id=1038583",
            },
        },
        "group_averages_phase1": group_averages,
        "teams": teams_master,
        "h2h_phase1": h2h_phase1,
        "phase1_groups": phase1_groups,
        "videoteca": VIDEOTECA_DATA,
        "phase2": {
            "group_id": "1041165",
            "group_name": "Segunda Fase - Sèrie A1 - Grup B",
            "played_matches": p2_live["played_matches"],
            "total_matches": p2_live["total_matches"],
            "standings": p2_live["standings"],
            "projections": projections,
            "schedule": enriched_p2_schedule,
            "igualada_schedule": ig_schedule,
            "next_match": next_match,
            "scorers_live": [],
        },
    }


if __name__ == "__main__":
    dataset = build_dataset()
    json_path = DATA_DIR / "dashboard_data.json"
    js_path = DATA_DIR / "dashboard_data.js"
    json_str = json.dumps(dataset, ensure_ascii=False, indent=2)
    json_path.write_text(json_str, encoding="utf-8")
    js_path.write_text(f"window.DASHBOARD_DATA = {json_str};\n", encoding="utf-8")
    print(f"OK -> Generados {json_path.name} ({len(json_str)} bytes) y {js_path.name}")
