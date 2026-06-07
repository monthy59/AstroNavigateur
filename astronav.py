import tkinter as tk
from tkinter import ttk
import turtle
import math
import pycountry
from astro_engine import generate_theme_file
import pytz
from pytz import timezone
from datetime import datetime
import requests
import subprocess, io
#from tkinter import filedialog
import os,sys,time
#import platform,pyautogui
from tkinter import messagebox
from tkinter import scrolledtext
#from PIL import Image, ImageGrab,ImageOps
import platform
from importlib.metadata import version
from astro_engine import generate_theme_file, moon_longitude
os_name = platform.system()
os_version = platform.version()

print("os version: ", os_version[4:])
print("os name: ", os_name)
#print("kerykeion version:", version("kerykeion"))
# Fonction pour obtenir le chemin des fichiers


def get_resource_path(relative_path):
    """ Obtenir le chemin absolu au fichier, que l'on soit dans un exécutable ou pas. """
    try:
        base_path = sys._MEIPASS  # Utilisé lorsque le programme est empaqueté par cx_Freeze
    except AttributeError:
        base_path = os.path.abspath(".")  # Utilisé en mode développement
    
    return os.path.join(base_path, relative_path)


def set_app_icon(win, base_name="logo"):
    """Set application icon in a cross-platform way.
    Try .ico first (Windows/packagers), otherwise try a PNG via iconphoto (Linux/X11).
    Keeps a reference to the PhotoImage on the window object to avoid GC.
    """
    ico_path = get_resource_path(f"{base_name}.ico")
    png_path = get_resource_path(f"{base_name}.png")
    # Try .ico (works on Windows and with some packaged apps)
    try:
        win.iconbitmap(ico_path)
        return
    except Exception:
        pass

    # Fallback to PNG using iconphoto (works on Linux/Wayland/X11)
    try:
        img = tk.PhotoImage(file=png_path)
        try:
            win.iconphoto(True, img)
            # store reference to avoid garbage collection
            setattr(win, "_logo_img", img)
        except Exception:
            # Some tk versions/contexts might not support iconphoto
            pass
    except Exception:
        # If loading fails, ignore - application will continue without custom icon
        pass

def geonames_timezone(lat, lon, username):

    url = (
        "http://api.geonames.org/timezoneJSON"
        f"?lat={lat}"
        f"&lng={lon}"
        f"&username={username}"
    )

    data = requests.get(url, timeout=10).json()
    #print("GeoNames timezone =", data)
    return data["timezoneId"]

import requests

def geonames_lookup(city, country, username):

    url = "https://secure.geonames.org/searchJSON"

    params = {
        "q": city,
        #"country": country,
        "maxRows": 10,
        "username": username,
        "featureClass": "P",   # P = populated places (villes)
        #"orderby": "relevance"
    }

    r = requests.get(url, params=params, timeout=10).json()

    if "geonames" not in r or len(r["geonames"]) == 0:
        #raise ValueError(f"Ville introuvable : {city}")
        return None, None, None

    best = r["geonames"][0]
    try:
        lat = float(best["lat"])
        lon = float(best["lng"])
        code = best.get("countryCode", "")
    except Exception:
        return None, None, None
    #return (
        #float(best["lat"]),
        #float(best["lng"]),
        #best["countryCode"]
    return lat, lon, code    
    


class CircleApp:
    def __init__(self, root):
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        
        self.clicked = False
        
        # Détection du chemin correct en standalone
        if getattr(sys, 'frozen', False):
            base_dir = os.path.dirname(sys.executable)  # Pour standalone
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))  # Pour mode normal

        self.NOM = None
        self.name1 = None
        root.title("Commandes")
        # Set icon in a cross-platform manner (fallback to PNG if ICO unsupported)
        try:
            set_app_icon(root, "logo")
        except Exception:
            # Never let icon issues prevent the app from starting
            pass

        self.root = root
        self.controls_frame = ttk.Frame(self.root)
        self.controls_frame.pack(side=tk.RIGHT, padx=10, pady=10)
        
        self.canvas = tk.Canvas(self.root, width=10, height=450)
        self.canvas.pack(side=tk.LEFT)
        
        self.astro = []
        self.aspects = []
        self.astronow = []
        self.selected_color = None  # Ajout de l'attribut selected_color
        self.del_t = []
        self.del_u = []
        self.del_ext = []
        self.astronow = []
        self.planet_turtles = [] 
        self.timer_active = False  # Démarre désactivé
               
        # Regroupement des traceurs d'aspects et états de clic par suffixe
        self.delti_map = {}
        self.clic_map = {}
        suffixes = [''] + [str(i) for i in range(1, 12)]
        for s in suffixes:
            self.delti_map[s] = []
            self.clic_map[s] = []
            # exposer pour compatibilité avec le code existant
            setattr(self, f'delti{s}', self.delti_map[s])
            setattr(self, f'clic{s}', self.clic_map[s])
        self.houseIx = []
        self.houseIy = []
        self.houseXx = []
        self.houseXy = []
        self.sunx = []
        self.suny = []
        self.moonx = []
        self.moony = []
        self.mercuryx = []
        self.mercuryy = []
        self.venusx = []
        self.venusy = []
        self.marsx = []
        self.marsy = []
        self.jupiterx = []
        self.jupitery = []
        self.saturnx = []
        self.saturny = []
        self.uranusx = []
        self.uranusy = []
        self.neptunex = []
        self.neptuney = []
        self.plutox = []
        self.plutoy = []
        self.neudnordx = []
        self.neudnordy = []
        self.chironx = []
        self.chirony = []
        
        self.online = False
        self.titre = turtle.Turtle()
        self.last_moon_deg = None
        # Définitions par défaut des ensembles d'aspects (angles) utilisés par les handlers
        self.oppos = (173,174,175,176,177,178,179,180,181,182,183,184,185,186,187)
        self.carre = (85,86,87,88,89,90,91,92,93,94,95,
                  265,266,267,268,269,270,271,272,273,274,275)
        self.semicarre = (43,44,45,46,47,313,314,315,316,317)
        self.sextil = (55,56,57,58,59,60,61,62,63,64,65,
                   295,296,297,298,299,300,301,302,303,304,305)
        self.trigone = (114,115,116,117,118,119,120,121,122,123,124,125,126,
                234,235,236,237,238,239,240,241,242,243,244,245,246)
        self.conjonc = (354,355,356,357,358,359,360,1,2,3,4,5,6,7)

        print("Répertoire de travail actuel :", os.getcwd())
        # Création du canevas de tkinter à droite de la fenêtre principale
        self.text_frame = ttk.Frame(self.root)
        self.text_frame.pack(side=tk.RIGHT, padx=10, pady=10, fill=tk.BOTH, expand=True)
        #self.text_frame1 = ttk.Frame(self.root)
        #self.text_frame1.pack(side=tk.RIGHT, padx=10, pady=10, fill=tk.BOTH, expand=True)
        self.scrollbar = tk.Scrollbar(self.text_frame, orient=tk.VERTICAL)
        #self.scrollbar1 = tk.Scrollbar(self.text_frame1, orient=tk.VERTICAL)
        self.nom = "theme/Now.txt"

        turtle.title("Astro navigateur")
        turtle.setup(800, 800)
        self.window = turtle.Screen()
        self.window.bgcolor("#BFBFBF")
        root = self.window.getcanvas().winfo_toplevel()  # Récupérer la fenêtre Tkinter
        # The turtle canvas provides the Tk top-level; set the icon there too.
        try:
            set_app_icon(root, "logo")
        except Exception:
            pass
        #canvas0 = self.window.getcanvas()
        #canvas0.pack(side=tk.RIGHT)
        
        self.is_text_visible = True
        self.create_controls()
        self.interface_defaut()
                
        self.window.addshape("soleil.gif")
        self.window.addshape("Bsoleil.gif")
        self.window.addshape("Gsoleil.gif")
        self.window.addshape("Rsoleil.gif")
        self.window.addshape("Psoleil.gif")
        self.window.addshape("Ysoleil.gif")
        
        self.window.addshape("lune.gif")
        self.window.addshape("Blune.gif")
        self.window.addshape("Glune.gif")
        self.window.addshape("Rlune.gif")
        self.window.addshape("Plune.gif")
        self.window.addshape("Ylune.gif")
        
        self.window.addshape("mercure.gif")
        self.window.addshape("Bmercure.gif")
        self.window.addshape("Gmercure.gif")
        self.window.addshape("Rmercure.gif")
        self.window.addshape("Pmercure.gif")
        self.window.addshape("Ymercure.gif")
        
        self.window.addshape("venuss.gif")
        self.window.addshape("Bvenuss.gif")
        self.window.addshape("Gvenuss.gif")
        self.window.addshape("Rvenuss.gif")
        self.window.addshape("Pvenuss.gif")
        self.window.addshape("Yvenuss.gif")
        
        self.window.addshape("mars.gif")
        self.window.addshape("Bmars.gif")
        self.window.addshape("Gmars.gif")
        self.window.addshape("Rmars.gif")
        self.window.addshape("Pmars.gif")
        self.window.addshape("Ymars.gif")
        
        self.window.addshape("jupiter.gif")
        self.window.addshape("Bjupiter.gif")
        self.window.addshape("Gjupiter.gif")
        self.window.addshape("Rjupiter.gif")
        self.window.addshape("Pjupiter.gif")
        self.window.addshape("Yjupiter.gif")

        self.window.addshape("saturne.gif")
        self.window.addshape("Bsaturne.gif")
        self.window.addshape("Gsaturne.gif")
        self.window.addshape("Rsaturne.gif")
        self.window.addshape("Psaturne.gif")
        self.window.addshape("Ysaturne.gif")

        self.window.addshape("uranus.gif")
        self.window.addshape("Buranus.gif")
        self.window.addshape("Guranus.gif")
        self.window.addshape("Ruranus.gif")
        self.window.addshape("Puranus.gif")
        self.window.addshape("Yuranus.gif")

        self.window.addshape("neptune.gif")
        self.window.addshape("Bneptune.gif")
        self.window.addshape("Gneptune.gif")
        self.window.addshape("Rneptune.gif")
        self.window.addshape("Pneptune.gif")
        self.window.addshape("Yneptune.gif")

        self.window.addshape("pluton.gif")
        self.window.addshape("Bpluton.gif")
        self.window.addshape("Gpluton.gif")
        self.window.addshape("Rpluton.gif")
        self.window.addshape("Ppluton.gif")
        self.window.addshape("Ypluton.gif")
        self.window.addshape("neud_nord.gif")
        self.window.addshape("chiron.gif")
        
        #self.cercle_ext = turtle.Turtle()
        
        self.window.bgpic("zodiactransparent1.png")
        
        #self.donnees()
        self.toggle_button6 = tk.Button(self.controls_frame, text="Maisons minuteur", command=self.toggle_timer)
        self.toggle_button6.grid(row=12,column = 1, padx=5, pady=5)
        


    #######################################
        self.window._root.mainloop()

                                                                               
    def place_object_on_circle(self,t, radius, angle_degrees, planet, ):        
        angle_radians = math.radians(angle_degrees)
        x = radius * math.cos(angle_radians)
        y = radius * math.sin(angle_radians)
        #t.clear()
        t.penup()
        t.goto(x, y)
        #t.pendown()
        t.shape(planet)
        self.del_t.append(t)
        #self.del_u.append(t)
        self.planet = planet

         
    def place_object_on_circle1(self,u, radius, angle_degrees, planets, ):        
        angle_radians = math.radians(angle_degrees)
        x = radius * math.cos(angle_radians)
        y = radius * math.sin(angle_radians)
        #t.clear()
        u.penup()
        u.goto(x, y)
        #t.pendown()
        u.shape(planets)
        self.del_u.append(u)
        #self.del_u.append(t)
        self.planet = planets

    def find_nonoverlapping_radius(self, angle_degrees, initial_radius=260, min_dist=24, max_radius=320, step=3):
        """Renvoie un rayon >= initial_radius tel que la position (angle, rayon)
        n'est pas à moins de `min_dist` d'une position déjà occupée.
        """
        angle_radians = math.radians(angle_degrees)
        r = initial_radius
        while r <= max_radius:
            x = r * math.cos(angle_radians)
            y = r * math.sin(angle_radians)
            collision = False
            for (px, py) in getattr(self, 'planet_positions', []):
                dx = x - px
                dy = y - py
                if math.hypot(dx, dy) < min_dist:
                    collision = True
                    break
            if not collision:
                return r, x, y
            r += step
        # Si aucun rayon trouvé, renvoyer le rayon maximal et sa position
        x = max_radius * math.cos(angle_radians)
        y = max_radius * math.sin(angle_radians)
        return max_radius, x, y

    def clear_planets(self):
        """Efface toutes les tortues des planètes existantes."""
        for turtle_instance in self.planet_turtles:
            turtle_instance.hideturtle()  # Cache la tortue
            turtle_instance.clear()       # Efface le dessin associé
        self.planet_turtles.clear()       # Vide la liste
        # Réinitialiser la liste des positions utilisées pour éviter les chevauchements
        self.planet_positions = []
    def planext(self):#placer les planètes extérieure
        """placer les planètes extérieure"""
        #self.obj.clear_all_planets()
        # Désactiver les mises à jour d'écran pendant le placement pour accélérer
        try:
            self.window.tracer(0)
        except Exception:
            pass
        self.last_moon_deg = self.get_moon_degree()
        self.astronow = []
        self.del_u = []
        self.NOM = (self.name1.get())
        nom = self.NOM
        fiche = "./theme/"
        point = ".txt"
        adr = fiche+nom+point
        adrnow = fiche+nom+point
        f = open(adrnow,'r',encoding="utf-8")
        for line in f:
            self.astronow.append(line)
            
        datenow1 = self.astronow[5]
        datenow = (datenow1[2:12])
        heurenow = (datenow1[12:20])
        self.NOMdatenow = self.NOM + " " + datenow + heurenow
        #self.script_name = nom
            
        if hasattr(self, 'titre1'):
            self.titre1.clear()  # Efface l'ancien texte
        self.titre1 = turtle.Turtle()
        self.titre1.hideturtle()
        self.titre1.penup()
        self.titre1.goto(0,355)
        self.titre1.write(self.NOMdatenow, font=('Arial', 14, 'normal'), align="center")
        self.del_u.append(self.titre1)
        
            
        astredeg = {"Ari": 0, "Tau": 30, "Gem": 60, "Can": 90, "Leo": 120, "Vir": 150, 
                    "Lib": 180, "Sco":210, "Sag": 240, "Cap": 270, "Aqu": 300, "Pis": 330 }
              
        nowplanets_indices = {
            "nowsun": 10, "nowmoon": 11, "nowmercury": 12, "nowvenus": 13, "nowmars": 14,
            "nowjupiter": 15, "nowsaturn": 16, "nowuranus": 17, "nowneptune": 18, "nowpluto": 19,
            "nowneud_nord": 20, "nowchiron": 22
        }

        nowplanets = []

        for name, index in nowplanets_indices.items():
            data = self.astronow[index]
            sign = data[20:23]  # Extrait le signe astrologique
            degree = int(float(data[26:33])) + int(astredeg[sign])  # Calcule la position

            setattr(self, f"{name}1", sign)  # Stocke le signe
            nowplanets.append(degree)  # Ajoute la position calculée à la liste

        self.process_planets(nowplanets)

    def handle_planet(self, planet_value, planet_name, gifs, click_handler):

        for (start, end, gif) in gifs:
            if start <= planet_value < end:
                aspect = gif
                break
        else:
            aspect = f"{planet_name}.gif"

        gif_turtle = turtle.Turtle()

        min_dist = 24
        step = 3
        max_radius = 320

        if planet_name in ("neud_nord", "chiron"):
            min_dist = 18
            step = 3
            max_radius = 290

        radius, x, y = self.find_nonoverlapping_radius(
            planet_value,
            initial_radius=260,
            min_dist=min_dist,
            max_radius=max_radius,
            step=step
        )

        self.place_object_on_circle1(gif_turtle, radius, planet_value, aspect)

        # Stocker les coordonnées extérieures sans écraser les positions intérieures
        name_map_ext = {
            "soleil": ("sunx_ext", "suny_ext"),
            "lune": ("moonx_ext", "moony_ext"),
            "mercure": ("mercuryx_ext", "mercuryy_ext"),
            "venuss": ("venusx_ext", "venusy_ext"),
            "mars": ("marsx_ext", "marsy_ext"),
            "jupiter": ("jupiterx_ext", "jupitery_ext"),
            "saturne": ("saturnx_ext", "saturny_ext"),
            "uranus": ("uranusx_ext", "uranusy_ext"),
            "neptune": ("neptunex_ext", "neptuney_ext"),
            "pluton": ("plutox_ext", "plutoy_ext"),
            "neud_nord": ("neudnordx_ext", "neudnordy_ext"),
            "chiron": ("chironx_ext", "chirony_ext")
        }

        if planet_name in name_map_ext:
            ax, ay = name_map_ext[planet_name]
            try:
                setattr(self, ax, x)
                setattr(self, ay, y)
            except Exception:
                pass

        if not hasattr(self, 'planet_positions'):
            self.planet_positions = []

        self.planet_positions.append((x, y))

        gif_turtle.onclick(click_handler)

        self.planet_turtles.append(gif_turtle)
            
    def process_planets(self, nowplanets):
        self.clear_planets()
        planet_data = [
            (0, "soleil", [
                (0, 30, "Gsoleil.gif"), (120, 150, "Bsoleil.gif"),
                (300, 330, "Rsoleil.gif"), (180, 210, "Psoleil.gif"),
                (240, 270, "Ysoleil.gif")
            ], self.on_click),
            (1, "lune", [
                (30, 60, "Glune.gif"), (90, 120, "Blune.gif"),
                (270, 300, "Rlune.gif"), (210, 240, "Plune.gif"),
                (330, 360, "Ylune.gif")
            ], self.on_click1),
            (2, "mercure", [
                (30, 60, "Gmercure.gif"), (150, 180, "Gmercure.gif"),
                (60, 90, "Bmercure.gif"), (240, 270, "Rmercure.gif"),
                (330, 360, "Pmercure.gif"), (180, 210, "Ymercure.gif"),
                (300, 330, "Ymercure.gif")
            ], self.on_click2),
            (3, "venuss", [
                (30, 60, "Bvenuss.gif"), (180, 210, "Bvenuss.gif"),
                (330, 360, "Gvenuss.gif"), (0, 30, "Rvenuss.gif"),
                (210, 240, "Rvenuss.gif"), (150, 180, "Pvenuss.gif"),
                (60, 90, "Yvenuss.gif"), (300, 330, "Yvenuss.gif")
            ], self.on_click3),
            (4, "mars", [
                (0, 30, "Bmars.gif"), (210, 240, "Bmars.gif"),
                (270, 300, "Gmars.gif"), (180, 210, "Rmars.gif"),
                (30, 60, "Rmars.gif"), (90, 120, "Pmars.gif"),
                (120, 150, "Ymars.gif"), (240, 270, "Ymars.gif")
            ], self.on_click4),
            (5, "jupiter", [
                (240, 270, "Bjupiter.gif"), (230, 260, "Bjupiter.gif"),
                (90, 120, "Gjupiter.gif"), (60, 90, "Rjupiter.gif"),
                (150, 180, "Rjupiter.gif"), (270, 300, "Pjupiter.gif"),
                (0, 30, "Yjupiter.gif"), (120, 150, "Yjupiter.gif"),
                (210, 240, "Yjupiter.gif") 
            ], self.on_click5),
            (6, "saturne", [
                (270, 300, "Bsaturne.gif"), (300, 330, "Bsaturne.gif"),
                (180, 210, "Gsaturne.gif"), (90, 120, "Rsaturne.gif"),
                (120, 150, "Rsaturne.gif"), (0, 30, "Psaturne.gif"),
                (30, 60, "Ysaturne.gif"), (150, 180, "Ysaturne.gif"),
                (60, 90, "Ysaturne.gif")
            ], self.on_click6),
            (7, "uranus", [
                (300, 330, "Buranus.gif"), (210, 240, "Guranus.gif"),
                (120, 150, "Ruranus.gif"), (30, 60, "Puranus.gif"),
                (60, 90, "Yuranus.gif"), (180, 210, "Yuranus.gif")
            ], self.on_click7),
            (8, "neptune", [
                (330, 360, "Bneptune.gif"), (120, 150, "Gneptune.gif"),
                (150, 180, "Rneptune.gif"), (300, 330, "Pneptune.gif"),
                (90, 120, "Yneptune.gif"), (110, 240, "Yneptune.gif")
            ], self.on_click8),
            (9, "pluton", [
                (210, 240, "Bpluton.gif"), (0, 30, "Gpluton.gif"),
                (30, 60, "Rpluton.gif"), (180, 210, "Ppluton.gif"),
                (90, 120, "Ypluton.gif"), (330, 360, "Ypluton.gif")
            ], self.on_click9),
            (10, "neud_nord", [
            ], self.on_click10),
            (11, "chiron", [
            ], self.on_click11),
        ]        
                

        for i, planet_name, gifs, click_handler in planet_data:
            self.handle_planet(nowplanets[i], planet_name, gifs, click_handler)
         
         
        self.maisonExt()
        self.window.update()
        try:
            self.window.tracer(1)
        except Exception:
            pass
         ###########################################
         
    def maisonExt(self):    # Initialisation
        if hasattr(self, 'astresm'):
            self.astresm.clear()
            self.astresm.hideturtle()
            self.del_ext.remove(self.astresm)
            del self.astresm

        self.astresm = turtle.Turtle()
        self.del_ext.append(self.astresm)
        self.astresm.speed(0)
        self.astresm.hideturtle()
        self.astredeg = {
            "Ari": 0, "Tau": 30, "Gem": 60, "Can": 90, "Leo": 120, "Vir": 150,
            "Lib": 180, "Sco": 210, "Sag": 240, "Cap": 270, "Aqu": 300, "Pis": 330
        }

        # Lecture des données
        self.astro = []
        self.nom = self.name1.get()
        self.adr = './theme/' + self.nom + '.txt'

        with open(self.adr, 'r', encoding="utf-8") as f:
            self.astro = f.readlines()

        # Vérification
        if len(self.astro) < 40:
            raise ValueError("Le fichier Now.txt ne contient pas assez de lignes.")

        # Extraction des maisons
        house_names = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
        angles_maisons = []

        for i, name in enumerate(house_names, start=27):
            signe = self.astro[i][19:22].strip()
            deg = int(float(self.astro[i][26:31]))
            angle = self.astredeg.get(signe, 0) + deg
            angles_maisons.append(angle)

        # Calcul des centres
        centres = []
        for i in range(12):
            angle1 = angles_maisons[i]
            angle2 = angles_maisons[(i + 1) % 12]
            diff = (angle2 - angle1) % 360
            centre = (angle1 + diff / 2) % 360
            centres.append(centre)

        # Tracé optimisé : dessiner directement les 12 cuspides et labels
        try:
            self.window.tracer(0)
        except Exception:
            pass

        self.astresm.color("#008000")
        rayon_ext = 310
        rayon_int = 240

        # Dessiner les traits des maisons (12 cuspides)
        for i, angle_maison in enumerate(angles_maisons):
            self.astresm.penup()
            self.astresm.setheading(int(angle_maison))
            self.astresm.goto(0, 0)
            self.astresm.forward(rayon_ext)
            self.astresm.pendown()
            self.astresm.backward(rayon_ext - rayon_int)
            self.astresm.penup()
            self.astresm.forward(50)
            if i == 0:
                self.astresm.write("ASC", font=('Arial', 14, 'normal'), align="center")
            elif i == 9:
                self.astresm.write("MC", font=('Arial', 14, 'normal'), align="center")

        # Écrire les noms des maisons au centre de chaque secteur
        for i, (centre_angle, nom_maison) in enumerate(zip(centres, house_names)):
            self.astresm.penup()
            self.astresm.setheading(centre_angle)
            self.astresm.goto(0, 0)
            self.astresm.forward(285)
            self.astresm.write(nom_maison, font=('Arial', 16, 'normal'), align="center")

        try:
            self.window.update()
            self.window.tracer(1)
        except Exception:
            pass
                    
        ###############################
                    
    def astro_info(self):
        try:self.text_area1.destroy()
        except:pass
        nom = (self.name1.get())
        self.nom = "theme/" + nom + ".txt"
        file_path1 = os.path.abspath(self.nom)
        with open(file_path1, "r",encoding='utf-8') as file:
            content1 = file.read()
        self.text_area = tk.Text(self.text_frame, wrap=tk.WORD, yscrollcommand=self.scrollbar.set)
        self.scrollbar.config(command=self.text_area.yview)
        self.text_area.insert(tk.END,content1)
        # Pack le Scrollbar et la zone de texte
        self.text_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
    def texte(self):
        file_path = get_resource_path('texte.txt')
        with open(file_path, "r",encoding='utf-8') as file:
            content = file.read()
        self.text_area = tk.Text(self.text_frame, wrap=tk.WORD, yscrollcommand=self.scrollbar.set)
        self.scrollbar.config(command=self.text_area.yview)
        self.text_area.insert(tk.END,content)
        # Pack le Scrollbar et la zone de texte
        self.text_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)


    def send_color(self,event = None):
        self.selected_color = self.color.get()
        self.selected_hex = self.color_dict.get(self.selected_color)
        if self.selected_hex:
            self.window.bgcolor(self.selected_hex)  # Changement de la couleur de fond

    def confirm_donnees(self):
        NOM = self.name1.get()
        if NOM == "Now":
            self.ecris_date()
        else: 
            print("NOM = ",NOM)   
            # Fonction pour afficher une boîte de dialogue de confirmation
            response = messagebox.askyesno("Confirmation", "ATTENTION! Avez vous vérifiiez le NOM avant d'enregistrer le thème?")
            if response:
                self.ecris_date()
                
    def ecris_date(self):        
        self.donnees()  # Si l'utilisateur confirme, appelez la fonction donnees()
        file_list = [file[:-4] for file in os.listdir("theme") if file.endswith(".txt") and not file.startswith("._")]
        self.listbox = ttk. Combobox(self.controls_frame, values=file_list)
        self.listbox.grid(row=0,column = 2, padx=5, pady=5)
        self.listbox.bind("<<ComboboxSelected>>", self.on_combobox_select)
        self.label = ttk.Label(self.controls_frame, text="           Choisir un thème:")
        self.label.grid(row=0, column=2, padx=5, pady=5, sticky=tk.W)

    def confirm_suppr(self):
        # Fonction pour afficher une boîte de dialogue de confirmation
        response = messagebox.askyesno("Confirmation", "Voulez vous vraiment supprimer ce thème?")
        if response:
            self.delete_files() 
            self.create_controls() 

    def rafraiche(self):
        now = datetime.now()
        self.name1.delete(0, tk.END)
        self.name1.insert(0,"Now")
        self.annee1.delete(0, tk.END)
        self.annee1.insert(0,now.year)
        self.mois1.delete(0, tk.END)
        self.mois1.insert(0,now.month)
        self.jour1.delete(0, tk.END)
        self.jour1.insert(0,now.day)
        self.hr1.delete(0, tk.END)
        self.hr1.insert(0,now.hour)
        self.min1.delete(0, tk.END)
        self.min1.insert(0,now.minute)
        
        #self.create_controls() 
        #self.donnees()
                
        
        
    def create_controls(self):
        now = datetime.now()
        self.color_dict = {"Violet":"#B588AE", "Gris":"#BFBFBF", "Rouge":"#F57767", "Vert":"#AFCDA8", "Bleu":"#67A0F5",
                "Jaune":"#F5CE67", "Orange":"#F69476"} 
        colors = list(self.color_dict.keys())
        
        file_list = sorted(file[:-4] for file in os.listdir("./theme") if file.endswith(".txt") and not file.startswith("._"))
        self.listbox = ttk. Combobox(self.controls_frame, values=file_list)
        self.listbox.grid(row=0,column = 2, padx=5, pady=5)
        self.listbox.bind("<<ComboboxSelected>>", self.on_combobox_select)
        
        self.label = ttk.Label(self.controls_frame, text="           Choisir un thème:")
        self.label.grid(row=0, column=2, padx=5, pady=5, sticky=tk.W)
        
        self.btn_draw = ttk.Button(self.controls_frame, text="Afficher thème", command=self.draw_circle)
        self.btn_draw.grid(row=1, column=2, padx=5, pady=5)
        
        self.btn_theme = ttk.Button(self.controls_frame, text="Enregistrer thème", command=self.confirm_donnees)
        self.btn_theme.grid(row=2, column=2, padx=5, pady=5)
        
        
        self.btn_ext = ttk.Button(self.controls_frame, text="Placer planètes ext", command=self.up_planext)
        self.btn_ext.grid(row=3, column=2, padx=5, pady=5)

        self.color = ttk.Combobox(self.controls_frame, values=colors)
        self.color.current(1)
        self.color.bind("<<ComboboxSelected>>", self.send_color)
        self.color.grid(row=9,column = 2, padx=5, pady=5)
        
        self.toggle_button = tk.Button(self.controls_frame, text="Afficher info astro", command=self.toggle_content)
        self.toggle_button.grid(row=4,column = 2, padx=5, pady=5)
        
        self.toggle_button1 = tk.Button(self.controls_frame, text="Masquer fenêtre", command=self.toggle_canvas2)
        self.toggle_button1.grid(row=5,column = 2, padx=5, pady=5)
        
        self.toggle_button5 = tk.Button(self.controls_frame, text="Rafraichir", command=self.rafraiche)
        self.toggle_button5.grid(row=7,column = 2, padx=5, pady=5)
        
        self.toggle_button2 = tk.Button(self.controls_frame, text="Appeler ChatGPT", command=self.GPT)
        self.toggle_button2.grid(row=8,column = 2, padx=5, pady=5)
        
        self.toggle_button3 = tk.Button(self.controls_frame, text="Interface par défaut", command=self.interface_defaut)
        self.toggle_button3.grid(row=10,column = 2, padx=5, pady=5)

        self.toggle_button4 = tk.Button(self.controls_frame, text="Supprimer Nom", command=self.confirm_suppr)
        self.toggle_button4.grid(row=11,column = 2, padx=5, pady=5)

        self.toggle_button5 = tk.Button(self.controls_frame, text="Maisons ext", command=self.maisonExtRafraichir)
        self.toggle_button5.grid(row=6,column = 2, padx=5, pady=5)
        
        
        self.name = ttk.Label(self.controls_frame, text="Nom:")
        self.name.grid(row=0, column=0, padx=5, pady=5)
        self.name1 = ttk.Entry(self.controls_frame)
        self.name1.insert(0,"Now")
        self.name1.grid(row=0, column=1, padx=5, pady=5)
        self.annee = ttk.Label(self.controls_frame, text="Année:")
        self.annee.grid(row=1, column=0, padx=5, pady=5)
        self.annee1 = ttk.Entry(  self.controls_frame)
        self.annee1.insert(0,now.year)
        self.annee1.grid(row=1, column=1, padx=5, pady=5)
        self.mois = ttk.Label(self.controls_frame, text="Mois:")
        self.mois.grid(row=2, column=0, padx=5, pady=5)
        self.mois1 = ttk.Entry(self.controls_frame)
        self.mois1.insert(0,now.month)
        self.mois1.grid(row=2, column=1, padx=5, pady=5)
        self.jour = ttk.Label(self.controls_frame, text="Jour:")
        self.jour.grid(row=3, column=0, padx=5, pady=5)
        self.jour1 = ttk.Entry(self.controls_frame)
        self.jour1.insert(0,now.day)
        self.jour1.grid(row=3, column=1, padx=5, pady=5)
        self.hr = ttk.Label(self.controls_frame, text="Heure:")
        self.hr.grid(row=4, column=0, padx=5, pady=5)
        self.hr1 = ttk.Entry(self.controls_frame)
        self.hr1.insert(0,now.hour)
        self.hr1.grid(row=4, column=1, padx=5, pady=5)
        self.min = ttk.Label(self.controls_frame, text="Minute:")
        self.min.grid(row=5, column=0, padx=5, pady=5)
        self.min1 = ttk.Entry(self.controls_frame)
        self.min1.insert(0,now.minute)
        self.min1.grid(row=5, column=1, padx=5, pady=5)
        self.ville = ttk.Label(self.controls_frame, text="Ville:")
        self.ville.grid(row=6, column=0, padx=5, pady=5)
        self.ville1 = ttk.Entry(self.controls_frame)
        #self.ville1.insert(0,"Paris")
        self.ville1.grid(row=6, column=1, padx=5, pady=5)
        self.pays = ttk.Label(self.controls_frame, text="Pays:")
        self.pays.grid(row=7, column=0, padx=5, pady=5)
        self.pays1 = ttk.Entry(self.controls_frame)
        #self.pays1.insert(0,"FR")
        self.pays1.grid(row=7, column=1, padx=5, pady=5)
        
        self.log = ttk.Label(self.controls_frame, text="Longitude:")
        self.log.grid(row=8, column=0, padx=5, pady=5)
        self.log1 = ttk.Entry(self.controls_frame)
        #self.log1.insert( 0,2.35)
        self.log1.grid(row=8, column=1, padx=5, pady=5)
        
        self.lati = ttk.Label(self.controls_frame, text="Latitude:")
        self.lati.grid(row=9, column=0, padx=5, pady=5)
        self.lati1 = ttk.Entry(self.controls_frame)
        #self.lati1.insert( 0,48.87)
        self.lati1.grid(row=9, column=1, padx=5, pady=5)
        
        self.tz_str = ttk.Label(self.controls_frame, text="Time_zone:")
        self.tz_str.grid(row=10, column=0, padx=5, pady=5)
        self.tz_str = ttk.Entry(self.controls_frame)
        #self.tz_str.insert(0,"Europe/Paris")
        self.tz_str.grid(row=10, column=1, padx=5, pady=5)
        self.geoname = ttk.Label(self.controls_frame, text="Geoname:")
        self.geoname.grid(row=11, column=0, padx=5, pady=5)
        self.geoname1 = ttk.Entry(self.controls_frame)
        #self.geoname1.insert(0,"monthy")
        self.geoname1.grid(row=11, column=1, padx=5, pady=5)
        
    def interface_defaut(self):

        fichier = "theme/interface_defaut.txt"

        try:

            with open(fichier, "r", encoding="utf-8") as f:
                nom_theme = f.readline().strip()
                nom_theme = "interface_defaut"

            theme_file = f"theme/{nom_theme}.txt"

            config = {}

            with open(theme_file, "r", encoding="utf-8") as f:

                lecture = False

                for ligne in f:

                    ligne = ligne.strip()

                    if ligne == "#CONFIG":
                        lecture = True
                        continue

                    if ligne == "#ENDCONFIG":
                        break

                    if lecture and "=" in ligne:
                        k, v = ligne.split("=", 1)
                        config[k] = v

            #self.name1.delete(0, tk.END)
            #self.name1.insert(0, "Now")

            self.ville1.delete(0, tk.END)
            self.ville1.insert(0, config["City"])

            self.pays1.delete(0, tk.END)
            self.pays1.insert(0, config["Country"])

            self.lati1.delete(0, tk.END)
            self.lati1.insert(0, config["Latitude"])

            self.log1.delete(0, tk.END)
            self.log1.insert(0, config["Longitude"])

            self.tz_str.delete(0, tk.END)
            self.tz_str.insert(0, config["Timezone"])

            self.geoname1.delete(0, tk.END)
            self.geoname1.insert(0, config["Geoname"])

        except Exception as e:
            print("Erreur interface_defaut :", e)
            
    def get_moon_degree(self):

        try:
            with open("theme/Now.txt", "r", encoding="utf-8") as f:
                lignes = f.readlines()

            # ligne lune = index 11 dans ton format actuel
            ligne = lignes[11]

            signe = ligne[20:23]
            pos = float(ligne[26:33])

            astredeg = {
                "Ari":0,"Tau":30,"Gem":60,"Can":90,
                "Leo":120,"Vir":150,"Lib":180,"Sco":210,
                "Sag":240,"Cap":270,"Aqu":300,"Pis":330
            }

            return astredeg[signe] + pos

        except Exception as e:
            print("Erreur lecture lune :", e)
            return None
               
    def maisonExtRafraichir(self):
        self.rafraiche()
        self.maisonExt()
        
    def check_moon_progress(self):

        try:

            tz = pytz.timezone(self.tz_str.get())

            dt = tz.localize(datetime.now())

            current_moon = moon_longitude(dt)

            if self.last_moon_deg is None:
                self.last_moon_deg = current_moon
                return

            diff = abs(current_moon - self.last_moon_deg)

            if diff > 180:
                diff = 360 - diff

            if diff >= 1.0:

                print(
                    f"Lune déplacée de {diff:.2f}° "
                    "→ mise à jour planètes"
                )

                # Met à jour Now.txt
                self.donnees()

                # Repositionne les planètes extérieures
                self.up_planext()

                # Nouvelle référence
                self.last_moon_deg = current_moon

        except Exception as e:

            print("Erreur contrôle Lune :", e)
            
    def start_timer(self):

        if not self.timer_active:
            return

        # Mise à jour maisons
        self.maisonExtRafraichir()

        # Contrôle déplacement lunaire
        self.check_moon_progress()

        self.root.after(60000, self.start_timer)
                              
    def toggle_timer(self):

        self.timer_active = not self.timer_active

        if self.timer_active:

            tz = pytz.timezone(self.tz_str.get())

            dt = tz.localize(datetime.now())

            self.last_moon_deg = moon_longitude(dt)

            self.toggle_button6.config(text="STOP")

            self.start_timer()

        else:

            self.toggle_button6.config(
                text="Maisons minuteur"
            )
                    
    def donnees(self):
        if self.ville1.get() and not self.lati1.get():
            self.online = True
        else:
            self.online = False
        
        if self.online:

            lat, lon, code = geonames_lookup(
                self.ville1.get(),
                None,
                self.geoname1.get()
            )
            if lat is None:
                messagebox.showerror("GeoNames", "Ville introuvable")
                return
                
            tz_name = geonames_timezone(
                lat,
                lon,
                self.geoname1.get()
            )

            # Mise à jour de l'interface
            self.pays1.delete(0, tk.END)
            self.pays1.insert(0, code)
            
            self.lati1.delete(0, tk.END)
            self.lati1.insert(0, lat)

            self.log1.delete(0, tk.END)
            self.log1.insert(0, lon)
            
            self.tz_str.delete(0, tk.END)
            self.tz_str.insert(0, tz_name)

        else:

            lat = float(self.lati1.get())
            lon = float(self.log1.get())

        NOM = self.name1.get()

        dt = datetime(
            int(self.annee1.get()),
            int(self.mois1.get()),
            int(self.jour1.get()),
            int(self.hr1.get()),
            int(self.min1.get())
        )

        tz = pytz.timezone(self.tz_str.get())
        dt = tz.localize(dt)

        filename = f"theme/{NOM}.txt"

        generate_theme_file(
            filename,
            dt,
            float(self.lati1.get()),
            float(self.log1.get()),
            self.ville1.get(),
            self.pays1.get(),
            self.tz_str.get(),
            self.geoname1.get(),
            self.name1.get()
            
        )  
            
    def delete_files(self):
        # Chemin du dossier 'theme'
        folder = "theme"

        NOM = (self.name1.get())
        # Noms des fichiers à supprimer
        files_to_delete = [f"{NOM}.txt", f"{NOM}.py"]

        # Initialisation des fichiers manquants
        missing_files = []

        for file_name in files_to_delete:
            # Construction du chemin complet pour chaque fichier
            file_path = os.path.join(folder, file_name)

            # Vérifier si le fichier existe
            if os.path.exists(file_path):
                try:
                    # Supprimer le fichier
                    os.remove(file_path)
                except Exception as e:
                    messagebox.showerror("Erreur", f"Erreur lors de la suppression du fichier {file_name} : {e}")
            else:
                # Ajouter les fichiers manquants à la liste
                missing_files.append(file_name)

        if missing_files:
            messagebox.showwarning("Attention", f"Les fichiers suivants n'existent pas : {', '.join(missing_files)}")
        #else:
            #messagebox.showinfo("Succès", "Les fichiers ont été supprimés avec succès.")

    """def toggle_ligne(self):
        self.online = not self.online
        
        # Change le texte du bouton et affiche l'état actuel
        if self.online:
            self.toggle_button3.config(text="Mise hors ligne")
        else:
            self.toggle_button3.config(text="Mise en ligne")"""
            
              
    def GPT(self):
        import webbrowser

        # URL pour accéder à la plateforme de ChatGPT d'OpenAI
        url = "https://chat.openai.com/"

        # Ouvrir l'URL dans le navigateur par défaut
        webbrowser.open(url)
        
    def on_combobox_select(self, event):
        selected_file = self.listbox.get()
        self.name1.delete(0, tk.END)
        self.name1.insert(0, selected_file)

    def toggle_canvas2(self):
        if self.text_frame.winfo_ismapped():
            self.text_frame.pack_forget()
            self.toggle_button1.config(text="Afficher fenêtre")
        else:
            #self.astro_info()
            self.text_frame.pack(side=tk.RIGHT, padx=10, pady=10, fill=tk.BOTH, expand=True)
            self.toggle_button1.config(text="Masquer fenêtre")
        
    def toggle_content(self):
        # On vide la frame actuelle
        for widget in self.text_frame.winfo_children():
            widget.pack_forget()

        if self.is_text_visible:
            self.astro_info()
            # Afficher les infos astro
            #self.label_astro.pack()
            self.toggle_button.config(text="   Afficher texte   ")
        else:
            #self.text_area.pack(side=tk.RIGHT, padx=10, pady=10, fill=tk.BOTH, expand=True)
            self.texte()
            # Afficher le texte
            #self.label_text.pack()
            self.toggle_button.config(text="Afficher info astro")

        # Inverser l'état actuel
        self.is_text_visible = not self.is_text_visible

    def up_planext(self):

        #self.obj.clear_planet()
        self.planext()


    def clear_planet(self):
        for t in self.del_t:
            t.shape("blank")
            t.clear()
        self.del_t = []

    def draw_circle(self):
        self.window.tracer(0)
        # Effacer les anciennes données
        self.clear_planet()

        self.astro = []

        self.NOM = (self.name1.get())
        self.nom = self.NOM
        self.fiche = "./theme/"
        self.point = ".txt"
        self.adr = self.fiche+self.nom+self.point
        adrnow = self.fiche+"Now"+self.point
        self.f = open(self.adr,'r',encoding="utf-8")
        for self.line in self.f:
            self.astro.append(self.line)

        f = open(adrnow,'r',encoding="utf-8")
        for line in f:
            self.astronow.append(line)

        date1 = self.astro[5]
        date = (date1[2:12])
        heure = (date1[12:20])
        self.NOMdate = self.NOM + " " + date + heure
        print(self.NOM)
        self.root.title(f"Commandes - {self.NOM}")
        self.script_name = ("theme/%s.py"%self.NOM)
        
        
        
        self.titre.hideturtle()
        self.titre.penup()
        self.titre.goto(0,375)
        self.titre.color("black")
        self.titre.write(self.NOMdate, font=('Arial', 14, 'normal'), align="center")
        self.del_t.append(self.titre)
        
        self.cercle_ext = turtle.Turtle()
        self.cercle_ext.speed(0)  # Vitesse maximale du crayon
        self.cercle_ext.hideturtle()
        penint = turtle.Turtle()
        penint.speed(0) 
        penint.hideturtle()
        grad_30 = turtle.Turtle()
        grad_30.speed(0)  
        grad_30.hideturtle()
        grad_ext = turtle.Turtle()
        grad_ext.speed(0)  # Vitesse maximale du crayon
        grad_ext.hideturtle()
        grad_int = turtle.Turtle()
        grad_int.speed(0)  # Vitesse maximale du crayon
        grad_int.hideturtle()
        self.astres = turtle.Turtle()
        self.del_t.append(self.astres)
        self.astres.speed(0)  # Vitesse maximale du crayon
        self.astres.hideturtle()
        self.maisons_traits = turtle.Turtle()
        self.del_t.append(self.maisons_traits)
        self.maisons_traits.speed(0)
        self.maisons_traits.hideturtle()
        self.aspecte = turtle.Turtle()
        self.del_t.append(self.aspecte)
        self.aspecte.speed(0)
        self.aspecte.hideturtle()
        rayon = 300
        centre_x = 0
        centre_y = 0
        #self.astres.goto(centre_x, centre_y - 50)
        # Dessin du cercle gradué
        self.cercle_ext.penup()
        self.cercle_ext.goto(centre_x, centre_y - 150)
        self.cercle_ext.pendown()
        self.cercle_ext.circle(150)
        penint.penup()
        penint.goto(centre_x, centre_y - rayon)
        penint.pendown()
        grad_30.penup()
        grad_30.goto(centre_x, centre_y - 150)
        grad_30.pendown()

        liste = (0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330)

        liste1 = (5, 10, 15, 20, 25, 35, 40, 45, 50, 55, 65, 70, 75, 80, 85, 95, 100, 105, 110,
                  115, 125, 130, 135, 140, 155, 160, 165, 170, 175, 185, 190, 195, 200, 205, 215,
                  220, 225, 230, 235, 245, 250, 255, 260, 265, 275, 280, 285, 290, 295, 305, 310,
                  315, 320, 325, 335, 340, 345, 350, 355)

        signe = (15, 45, 75, 105, 135, 165, 195, 225, 255, 285, 315, 345)

        
        self.astredeg = {"Ari": 0, "Tau": 30, "Gem": 60, "Can": 90, "Leo": 120, "Vir": 150, 
                    "Lib": 180, "Sco":210, "Sag": 240, "Cap": 270, "Aqu": 300, "Pis": 330 }


        planets = {
            "sun": 10, "moon": 11, "mercury": 12, "venus": 13, "mars": 14,
            "jupiter": 15, "saturn": 16, "uranus": 17, "neptune": 18, "pluto": 19,
            "neudnord": 20, "chiron": 22
        }

        for name, index in planets.items():
            data = self.astro[index]
            setattr(self, f"{name}1", data[20:23])
            setattr(self, name, int(float(data[26:33])))
            
            
            ###########################################

        house_names = [
            "I", "II", "III", "IV", "V", "VI",
            "VII", "VIII", "IX", "X", "XI", "XII"
        ]

        for i, name in enumerate(house_names, start=27):
            line = self.astro[i]
            setattr(self, f"house{name}1", line[19:22])
            setattr(self, f"house{name}", int(float(line[26:31])))
    
        maison1 = (self.houseI+int(self.astredeg[self.houseI1]))
        maison2 = (self.houseII+int(self.astredeg[self.houseII1]))
        maison3 = (self.houseIII+int(self.astredeg[self.houseIII1]))
        maison4 = (self.houseIV+int(self.astredeg[self.houseIV1]))
        maison5 = (self.houseV+int(self.astredeg[self.houseV1]))
        maison6 = (self.houseVI+int(self.astredeg[self.houseVI1]))
        maison7 = (self.houseVII+int(self.astredeg[self.houseVII1]))
        maison8 = (self.houseVIII+int(self.astredeg[self.houseVIII1]))
        maison9 = (self.houseIX+int(self.astredeg[self.houseIX1]))
        maison10 = (self.houseX+int(self.astredeg[self.houseX1]))
        maison11 = (self.houseXI+int(self.astredeg[self.houseXI1]))
        maison12 = (self.houseXII+int(self.astredeg[self.houseXII1]))


        # Angles des cuspides (positions des maisons)
        angles_maisons = [maison1, maison2, maison3, maison4, maison5, maison6,
                          maison7, maison8, maison9, maison10, maison11, maison12]

        # Calcul des centres entre chaque cuspide
        centres = []
        for i in range(12):
            diff = (angles_maisons[(i + 1) % 12] - angles_maisons[i]) / 2
            centre = int(diff if diff >= 0 else diff + 180)
            centres.append(centre)

        self.astres.color("black")
        self.maisons_traits.color("black")
        maisons_deja_ecrites = set()

        # Dessiner les traits des maisons UNE SEULE FOIS avant la boucle principale
        for i, angle_maison in enumerate(angles_maisons):
            self.maisons_traits.setheading(int(angle_maison))
            self.maisons_traits.penup()
            self.maisons_traits.goto(centre_x, centre_y)
            self.maisons_traits.forward(250)
            self.maisons_traits.pendown()
            self.maisons_traits.forward(-100)
            self.maisons_traits.penup()

        # Boucle principale pour dessiner les lignes et les noms
        for self.angle in range(361):
            
            self.maison1()
            self.maison10()  
                      
            self.soleil()
            self.lune()
            self.mercure()
            self.venuss()
            self.marsss()
            self.jupiterr()
            self.saturne()
            self.uranuss()
            self.neptunee()
            self.pluton()
            self.neud_nord() 
            self.chironn()

            
            radian = math.radians(self.angle)

            # Tracer les lignes de maison - DÉSACTIVÉ car déjà dessinées plus haut
            # Les noms ASC et MC sont affichés ici
            for i, angle_maison in enumerate(angles_maisons):
                if self.angle == int(angle_maison):
                    if i == 0:
                        self.maisons_traits.setheading(self.angle)
                        self.maisons_traits.penup()
                        self.maisons_traits.goto(centre_x, centre_y)
                        #self.maisons_traits.forward(250)
                        #self.maisons_traits.forward(50)
                        self.maisons_traits.forward(310)
                        self.maisons_traits.write("ASC", font=('Arial', 14, 'normal'), align="center")
                    elif i == 9:
                        self.maisons_traits.setheading(self.angle)
                        self.maisons_traits.penup()
                        self.maisons_traits.goto(centre_x, centre_y)
                        #self.maisons_traits.forward(250)
                        #self.maisons_traits.forward(50)
                        self.maisons_traits.forward(310)
                        self.maisons_traits.write("MC", font=('Arial', 14, 'normal'), align="center")

            # Écriture des noms des maisons au centre de chaque secteur
            for i, (angle_maison, centre) in enumerate(zip(angles_maisons, centres)):
                nom_maison = house_names[i]
                
                angle_centre = math.radians((angle_maison + centre) % 360)

                x = 200 * math.cos(angle_centre)
                y = 200 * math.sin(angle_centre)

                self.astres.penup()
                self.astres.goto(x, y)

                self.astres.write(
                    nom_maison,
                    font=('Arial',16,'normal'),
                    align="center"
                )     
                    
                maisons_deja_ecrites.add(nom_maison) 
                    
            #-------------------
            self.astres.setheading(self.angle)
            self.astres.penup()
            self.astres.goto(centre_x, centre_y)
            self.astres.forward(250)
            self.astres.pendown()
            
        self.positions = {

            "sun": (
                self.sun + self.astredeg[self.sun1],
                self.sunx,
                self.suny
            ),

            "moon": (
                self.moon + self.astredeg[self.moon1],
                self.moonx,
                self.moony
            ),

            "mercury": (
                self.mercury + self.astredeg[self.mercury1],
                self.mercuryx,
                self.mercuryy
            ),

            "venus": (
                self.venus + self.astredeg[self.venus1],
                self.venusx,
                self.venusy
            ),

            "mars": (
                self.mars + self.astredeg[self.mars1],
                self.marsx,
                self.marsy
            ),

            "jupiter": (
                self.jupiter + self.astredeg[self.jupiter1],
                self.jupiterx,
                self.jupitery
            ),

            "saturn": (
                self.saturn + self.astredeg[self.saturn1],
                self.saturnx,
                self.saturny
            ),

            "uranus": (
                self.uranus + self.astredeg[self.uranus1],
                self.uranusx,
                self.uranusy
            ),

            "neptune": (
                self.neptune + self.astredeg[self.neptune1],
                self.neptunex,
                self.neptuney
            ),

            "pluto": (
                self.pluto + self.astredeg[self.pluto1],
                self.plutox,
                self.plutoy
            ),
        
            "asc": (
                self.houseI+self.astredeg[self.houseI1], 
                self.houseIx, 
                self.houseIy
            ),
            "mc": (
                self.houseX+self.astredeg[self.houseX1], 
                self.houseXx, 
                self.houseXy
            )
        }
        self.window.update()
        self.window.tracer(1)
        self.trace_tous_les_aspects()
            
    #""" -------------------------------- """
            
    def calc_aspect(self, angle1, angle2):
        diff = abs(angle1 - angle2)
        if diff > 180:
            diff = 360 - diff
        return diff            
            
    def get_orbe(self, p1, p2):

        return max(
            self.ORBES.get(p1,4),
            self.ORBES.get(p2,4)
        )



    def find_aspect(self, p1, angle1, p2, angle2):
        diff = abs(angle1-angle2)
        if diff > 180:
            diff = 360-diff
        orbe = self.get_orbe(p1,p2)
        for nom,valeur in {
            "conjonction":0,
            "sextile":60,
            "carré":90,
            "trigone":120,
            "opposition":180
        }.items():
            if abs(diff-valeur) <= orbe:
                return nom
        return None

        
    def trace_tous_les_aspects(self):

        noms = list(self.positions.keys())

        for i in range(len(noms)):

            for j in range(i+1, len(noms)):

                p1 = noms[i]
                p2 = noms[j]

                deg1,x1,y1 = self.positions[p1]
                deg2,x2,y2 = self.positions[p2]

                aspect = self.find_aspect(
                    p1, deg1,
                    p2, deg2
                )

                if aspect:

                    self.aspecte.penup()
                    self.aspecte.goto(x1,y1)

                    if aspect in ("carré","opposition"):
                        self.aspecte.color("red")
                    else:
                        self.aspecte.color("blue")

                    self.aspecte.pendown()
                    self.aspecte.goto(x2,y2)

    def _on_click_common(self, suffix, x, y):
        # suffix: '' for sun, '1'..'11' for others
        delti_attr = 'delti' + suffix
        clic_attr = 'clic' + suffix

        delti = getattr(self, delti_attr, None)
        if delti is None:
            return

        if getattr(self, clic_attr, None) == "efface":
            for t in delti:
                try:
                    t.clear()
                except Exception:
                    pass
            delti.clear()
            setattr(self, clic_attr, [])
            return

        influence = turtle.Turtle()
        influence.penup()
        influence.hideturtle()
        influence.speed(0)
        delti.append(influence)
        try:
            self.window.tracer(0)
        except Exception:
            pass

        aspects = {
            'oppos': 'red',
            'carre': 'red',
            'semicarre': 'red',
            'sextil': 'blue',
            'trigone': 'blue'
        }

        x1, y1 = x, y
        angle_radians1 = math.atan2(y1, x1)

        # Plan des positions dans l'ordre attendu
        planet_order = ['sun','moon','mercury','venus','mars','jupiter',
                        'saturn','uranus','neptune','pluto','neud_nord','chiron']
        plan = []
        for p in planet_order:
            pos = self.positions.get(p) if hasattr(self, 'positions') else None
            if pos:
                _, px, py = pos
                plan.append((px, py))

        for x2, y2 in plan:
            angle_radians2 = math.atan2(y2, x2)
            diff_radians = angle_radians1 - angle_radians2
            angle = abs(int(math.degrees(diff_radians)))
            if angle > 186:
                angle -= 360
            angle = abs(angle)

            for aspect_name, color in aspects.items():
                aspect_set = getattr(self, aspect_name, ())
                if angle in aspect_set:
                    influence.goto(x1, y1)
                    influence.pendown()
                    influence.color(color)
                    influence.pensize(1)
                    influence.goto(x2, y2)
                    influence.penup()
                    break

        try:
            self.window.update()
        except Exception:
            pass
        try:
            self.window.tracer(1)
        except Exception:
            pass

        setattr(self, clic_attr, "efface")
        if suffix != '':
            try:
                self.clicked = not self.clicked
            except Exception:
                pass


    """ASPECTS = {
        "conjonction": (0, 8),
        "sextile": (60, 4),
        "carré": (90, 6),
        "trigone": (120, 6),
        "opposition": (180, 8),
    }   """         

    ORBES = {
        "sun": 8,
        "moon": 8,
        "mercury": 5,
        "venus": 5,
        "mars": 5,
        "jupiter": 6,
        "saturn": 6,
        "uranus": 4,
        "neptune": 4,
        "pluto": 4,
        "asc": 5,
        "mc": 5
    }
            
    def on_click(self, x, y):  # Soleil
        return self._on_click_common('', x, y)
    
    def on_click1(self, x, y):  # Lune
        return self._on_click_common('1', x, y)
              
    def on_click2(self,x,y): # Mercure
        plan = [
            (self.sunx, self.suny), (self.moonx, self.moony), (self.mercuryx, self.mercuryy),
            (self.venusx, self.venusy), (self.marsx, self.marsy), (self.jupiterx, self.jupitery),
            (self.saturnx, self.saturny), (self.uranusx, self.uranusy), (self.neptunex, self.neptuney),
            (self.plutox, self.plutoy), (self.neudnordx, self.neudnordy), (self.chironx, self.chirony)
        ]

        if self.clic2 == "efface":
            for t in self.delti2:
                t.clear()
            self.delti2.clear()
            self.clic2 = []
            return

        # Crée un nouveau traceur (optimisé)
        influence = turtle.Turtle()
        influence.penup()
        influence.hideturtle()
        influence.speed(0)
        self.delti2.append(influence)
        try:
            self.window.tracer(0)
        except Exception:
            pass

        # Dictionnaire des aspects et leur couleur
        aspects = {
            'oppos': 'red',
            'carre': 'red',
            'semicarre': 'red',
            'sextil': 'blue',
            'trigone': 'blue'
        }

        x1, y1 = x, y
        angle_radians1 = math.atan2(y1, x1)

        for x2, y2 in plan:
            angle_radians2 = math.atan2(y2, x2)
            diff_radians = angle_radians1 - angle_radians2
            angle = abs(int(math.degrees(diff_radians)))
            if angle > 186:
                angle -= 360
            angle = abs(angle)

            # Vérifie si l’angle est dans un des aspects
            for aspect_name, color in aspects.items():
                if angle in getattr(self, aspect_name):
                    influence.goto(x1, y1)
                    influence.pendown()
                    influence.color(color)
                    influence.pensize(1)
                    influence.goto(x2, y2)
                    influence.penup()
                    break  # Ne teste pas les autres aspects une fois trouvé

        try:
            self.window.update()
        except Exception:
            pass
        try:
            self.window.tracer(1)
        except Exception:
            pass
        return self._on_click_common('2', x, y)
        
    def on_click3(self,x,y): # Vénus
        plan = [
            (self.sunx, self.suny), (self.moonx, self.moony), (self.mercuryx, self.mercuryy),
            (self.venusx, self.venusy), (self.marsx, self.marsy), (self.jupiterx, self.jupitery),
            (self.saturnx, self.saturny), (self.uranusx, self.uranusy), (self.neptunex, self.neptuney),
            (self.plutox, self.plutoy), (self.neudnordx, self.neudnordy), (self.chironx, self.chirony)
        ]

        if self.clic3 == "efface":
            for t in self.delti3:
                t.clear()
            self.delti3.clear()
            self.clic3 = []
            return

        # Crée un nouveau traceur (optimisé)
        influence = turtle.Turtle()
        influence.penup()
        influence.hideturtle()
        influence.speed(0)
        self.delti3.append(influence)
        try:
            self.window.tracer(0)
        except Exception:
            pass

        # Dictionnaire des aspects et leur couleur
        aspects = {
            'oppos': 'red',
            'carre': 'red',
            'semicarre': 'red',
            'sextil': 'blue',
            'trigone': 'blue'
        }

        x1, y1 = x, y
        angle_radians1 = math.atan2(y1, x1)

        for x2, y2 in plan:
            angle_radians2 = math.atan2(y2, x2)
            diff_radians = angle_radians1 - angle_radians2
            angle = abs(int(math.degrees(diff_radians)))
            if angle > 186:
                angle -= 360
            angle = abs(angle)

            # Vérifie si l’angle est dans un des aspects
            for aspect_name, color in aspects.items():
                if angle in getattr(self, aspect_name):
                    influence.goto(x1, y1)
                    influence.pendown()
                    influence.color(color)
                    influence.pensize(1)
                    influence.goto(x2, y2)
                    influence.penup()
                    break  # Ne teste pas les autres aspects une fois trouvé

        try:
            self.window.update()
        except Exception:
            pass
        try:
            self.window.tracer(1)
        except Exception:
            pass
        return self._on_click_common('3', x, y)
        
    def on_click4(self,x,y): # Mars
        plan = [
            (self.sunx, self.suny), (self.moonx, self.moony), (self.mercuryx, self.mercuryy),
            (self.venusx, self.venusy), (self.marsx, self.marsy), (self.jupiterx, self.jupitery),
            (self.saturnx, self.saturny), (self.uranusx, self.uranusy), (self.neptunex, self.neptuney),
            (self.plutox, self.plutoy), (self.neudnordx, self.neudnordy), (self.chironx, self.chirony)
        ]

        if self.clic4 == "efface":
            for t in self.delti4:
                t.clear()
            self.delti4.clear()
            self.clic4 = []
            return

        # Crée un nouveau traceur (optimisé)
        influence = turtle.Turtle()
        influence.penup()
        influence.hideturtle()
        influence.speed(0)
        self.delti4.append(influence)
        try:
            self.window.tracer(0)
        except Exception:
            pass

        # Dictionnaire des aspects et leur couleur
        aspects = {
            'oppos': 'red',
            'carre': 'red',
            'semicarre': 'red',
            'sextil': 'blue',
            'trigone': 'blue'
        }

        x1, y1 = x, y
        angle_radians1 = math.atan2(y1, x1)

        for x2, y2 in plan:
            angle_radians2 = math.atan2(y2, x2)
            diff_radians = angle_radians1 - angle_radians2
            angle = abs(int(math.degrees(diff_radians)))
            if angle > 186:
                angle -= 360
            angle = abs(angle)

            # Vérifie si l’angle est dans un des aspects
            for aspect_name, color in aspects.items():
                if angle in getattr(self, aspect_name):
                    influence.goto(x1, y1)
                    influence.pendown()
                    influence.color(color)
                    influence.pensize(1)
                    influence.goto(x2, y2)
                    influence.penup()
                    break  # Ne teste pas les autres aspects une fois trouvé

        try:
            self.window.update()
        except Exception:
            pass
        try:
            self.window.tracer(1)
        except Exception:
            pass
        return self._on_click_common('4', x, y)
        
    def on_click5(self,x,y): # Jupiter
        plan = [
            (self.sunx, self.suny), (self.moonx, self.moony), (self.mercuryx, self.mercuryy),
            (self.venusx, self.venusy), (self.marsx, self.marsy), (self.jupiterx, self.jupitery),
            (self.saturnx, self.saturny), (self.uranusx, self.uranusy), (self.neptunex, self.neptuney),
            (self.plutox, self.plutoy), (self.neudnordx, self.neudnordy), (self.chironx, self.chirony)
        ]

        if self.clic5 == "efface":
            for t in self.delti5:
                t.clear()
            self.delti5.clear()
            self.clic5 = []
            return

        # Crée un nouveau traceur (optimisé)
        influence = turtle.Turtle()
        influence.penup()
        influence.hideturtle()
        influence.speed(0)
        self.delti5.append(influence)
        try:
            self.window.tracer(0)
        except Exception:
            pass

        # Dictionnaire des aspects et leur couleur
        aspects = {
            'oppos': 'red',
            'carre': 'red',
            'semicarre': 'red',
            'sextil': 'blue',
            'trigone': 'blue'
        }

        x1, y1 = x, y
        angle_radians1 = math.atan2(y1, x1)

        for x2, y2 in plan:
            angle_radians2 = math.atan2(y2, x2)
            diff_radians = angle_radians1 - angle_radians2
            angle = abs(int(math.degrees(diff_radians)))
            if angle > 186:
                angle -= 360
            angle = abs(angle)

            # Vérifie si l’angle est dans un des aspects
            for aspect_name, color in aspects.items():
                if angle in getattr(self, aspect_name):
                    influence.goto(x1, y1)
                    influence.pendown()
                    influence.color(color)
                    influence.pensize(1)
                    influence.goto(x2, y2)
                    influence.penup()
                    break  # Ne teste pas les autres aspects une fois trouvé

        try:
            self.window.update()
        except Exception:
            pass
        try:
            self.window.tracer(1)
        except Exception:
            pass
        return self._on_click_common('5', x, y)
                    
    def on_click6(self,x,y): # Saturne
        plan = [
            (self.sunx, self.suny), (self.moonx, self.moony), (self.mercuryx, self.mercuryy),
            (self.venusx, self.venusy), (self.marsx, self.marsy), (self.jupiterx, self.jupitery),
            (self.saturnx, self.saturny), (self.uranusx, self.uranusy), (self.neptunex, self.neptuney),
            (self.plutox, self.plutoy), (self.neudnordx, self.neudnordy), (self.chironx, self.chirony)
        ]

        if self.clic6 == "efface":
            for t in self.delti6:
                t.clear()
            self.delti6.clear()
            self.clic6 = []
            return

        # Crée un nouveau traceur (optimisé)
        influence = turtle.Turtle()
        influence.penup()
        influence.hideturtle()
        influence.speed(0)
        self.delti6.append(influence)
        try:
            self.window.tracer(0)
        except Exception:
            pass

        # Dictionnaire des aspects et leur couleur
        aspects = {
            'oppos': 'red',
            'carre': 'red',
            'semicarre': 'red',
            'sextil': 'blue',
            'trigone': 'blue'
        }

        x1, y1 = x, y
        angle_radians1 = math.atan2(y1, x1)

        for x2, y2 in plan:
            angle_radians2 = math.atan2(y2, x2)
            diff_radians = angle_radians1 - angle_radians2
            angle = abs(int(math.degrees(diff_radians)))
            if angle > 186:
                angle -= 360
            angle = abs(angle)

            # Vérifie si l’angle est dans un des aspects
            for aspect_name, color in aspects.items():
                if angle in getattr(self, aspect_name):
                    influence.goto(x1, y1)
                    influence.pendown()
                    influence.color(color)
                    influence.pensize(1)
                    influence.goto(x2, y2)
                    influence.penup()
                    break  # Ne teste pas les autres aspects une fois trouvé

        try:
            self.window.update()
        except Exception:
            pass
        try:
            self.window.tracer(1)
        except Exception:
            pass
        return self._on_click_common('6', x, y)
                    
    def on_click7(self,x,y): # Uranus
        plan = [
            (self.sunx, self.suny), (self.moonx, self.moony), (self.mercuryx, self.mercuryy),
            (self.venusx, self.venusy), (self.marsx, self.marsy), (self.jupiterx, self.jupitery),
            (self.saturnx, self.saturny), (self.uranusx, self.uranusy), (self.neptunex, self.neptuney),
            (self.plutox, self.plutoy), (self.neudnordx, self.neudnordy), (self.chironx, self.chirony)
        ]

        if self.clic7 == "efface":
            for t in self.delti7:
                t.clear()
            self.delti7.clear()
            self.clic7 = []
            return

        # Crée un nouveau traceur (optimisé)
        influence = turtle.Turtle()
        influence.penup()
        influence.hideturtle()
        influence.speed(0)
        self.delti7.append(influence)
        try:
            self.window.tracer(0)
        except Exception:
            pass

        # Dictionnaire des aspects et leur couleur
        aspects = {
            'oppos': 'red',
            'carre': 'red',
            'semicarre': 'red',
            'sextil': 'blue',
            'trigone': 'blue'
        }

        x1, y1 = x, y
        angle_radians1 = math.atan2(y1, x1)

        for x2, y2 in plan:
            angle_radians2 = math.atan2(y2, x2)
            diff_radians = angle_radians1 - angle_radians2
            angle = abs(int(math.degrees(diff_radians)))
            if angle > 186:
                angle -= 360
            angle = abs(angle)

            # Vérifie si l’angle est dans un des aspects
            for aspect_name, color in aspects.items():
                if angle in getattr(self, aspect_name):
                    influence.goto(x1, y1)
                    influence.pendown()
                    influence.color(color)
                    influence.pensize(1)
                    influence.goto(x2, y2)
                    influence.penup()
                    break  # Ne teste pas les autres aspects une fois trouvé

        try:
            self.window.update()
        except Exception:
            pass
        try:
            self.window.tracer(1)
        except Exception:
            pass
        return self._on_click_common('7', x, y)
                    
    def on_click8(self,x,y): # Neptune
        plan = [
            (self.sunx, self.suny), (self.moonx, self.moony), (self.mercuryx, self.mercuryy),
            (self.venusx, self.venusy), (self.marsx, self.marsy), (self.jupiterx, self.jupitery),
            (self.saturnx, self.saturny), (self.uranusx, self.uranusy), (self.neptunex, self.neptuney),
            (self.plutox, self.plutoy), (self.neudnordx, self.neudnordy), (self.chironx, self.chirony)
        ]

        if self.clic8 == "efface":
            for t in self.delti8:
                t.clear()
            self.delti8.clear()
            self.clic8 = []
            return

        # Crée un nouveau traceur (optimisé)
        influence = turtle.Turtle()
        influence.penup()
        influence.hideturtle()
        influence.speed(0)
        self.delti8.append(influence)
        try:
            self.window.tracer(0)
        except Exception:
            pass

        # Dictionnaire des aspects et leur couleur
        aspects = {
            'oppos': 'red',
            'carre': 'red',
            'semicarre': 'red',
            'sextil': 'blue',
            'trigone': 'blue'
        }

        x1, y1 = x, y
        angle_radians1 = math.atan2(y1, x1)

        for x2, y2 in plan:
            angle_radians2 = math.atan2(y2, x2)
            diff_radians = angle_radians1 - angle_radians2
            angle = abs(int(math.degrees(diff_radians)))
            if angle > 186:
                angle -= 360
            angle = abs(angle)

            # Vérifie si l’angle est dans un des aspects
            for aspect_name, color in aspects.items():
                if angle in getattr(self, aspect_name):
                    influence.goto(x1, y1)
                    influence.pendown()
                    influence.color(color)
                    influence.pensize(1)
                    influence.goto(x2, y2)
                    influence.penup()
                    break  # Ne teste pas les autres aspects une fois trouvé

        try:
            self.window.update()
        except Exception:
            pass
        try:
            self.window.tracer(1)
        except Exception:
            pass
        return self._on_click_common('8', x, y)
                    
    def on_click9(self,x,y): # Pluton
        plan = [
            (self.sunx, self.suny), (self.moonx, self.moony), (self.mercuryx, self.mercuryy),
            (self.venusx, self.venusy), (self.marsx, self.marsy), (self.jupiterx, self.jupitery),
            (self.saturnx, self.saturny), (self.uranusx, self.uranusy), (self.neptunex, self.neptuney),
            (self.plutox, self.plutoy), (self.neudnordx, self.neudnordy), (self.chironx, self.chirony)
        ]

        if self.clic9 == "efface":
            for t in self.delti9:
                t.clear()
            self.delti9.clear()
            self.clic9 = []
            return

        # Crée un nouveau traceur (optimisé)
        influence = turtle.Turtle()
        influence.penup()
        influence.hideturtle()
        influence.speed(0)
        self.delti9.append(influence)
        try:
            self.window.tracer(0)
        except Exception:
            pass

        # Dictionnaire des aspects et leur couleur
        aspects = {
            'oppos': 'red',
            'carre': 'red',
            'semicarre': 'red',
            'sextil': 'blue',
            'trigone': 'blue'
        }

        x1, y1 = x, y
        angle_radians1 = math.atan2(y1, x1)

        for x2, y2 in plan:
            angle_radians2 = math.atan2(y2, x2)
            diff_radians = angle_radians1 - angle_radians2
            angle = abs(int(math.degrees(diff_radians)))
            if angle > 186:
                angle -= 360
            angle = abs(angle)

            # Vérifie si l’angle est dans un des aspects
            for aspect_name, color in aspects.items():
                if angle in getattr(self, aspect_name):
                    influence.goto(x1, y1)
                    influence.pendown()
                    influence.color(color)
                    influence.pensize(1)
                    influence.goto(x2, y2)
                    influence.penup()
                    break  # Ne teste pas les autres aspects une fois trouvé

        try:
            self.window.update()
        except Exception:
            pass
        try:
            self.window.tracer(1)
        except Exception:
            pass
        return self._on_click_common('9', x, y)
                    
    def on_click10(self,x,y): # neud_nord
        plan = [
            (self.sunx, self.suny), (self.moonx, self.moony), (self.mercuryx, self.mercuryy),
            (self.venusx, self.venusy), (self.marsx, self.marsy), (self.jupiterx, self.jupitery),
            (self.saturnx, self.saturny), (self.uranusx, self.uranusy), (self.neptunex, self.neptuney),
            (self.plutox, self.plutoy), (self.neudnordx, self.neudnordy), (self.chironx, self.chirony)
        ]

        if self.clic10 == "efface":
            for t in self.delti10:
                t.clear()
            self.delti10.clear()
            self.clic10 = []
            return

        # Crée un nouveau traceur (optimisé)
        influence = turtle.Turtle()
        influence.penup()
        influence.hideturtle()
        influence.speed(0)
        self.delti10.append(influence)
        try:
            self.window.tracer(0)
        except Exception:
            pass

        # Dictionnaire des aspects et leur couleur
        aspects = {
            'oppos': 'red',
            'carre': 'red',
            'semicarre': 'red',
            'sextil': 'blue',
            'trigone': 'blue'
        }

        x1, y1 = x, y
        angle_radians1 = math.atan2(y1, x1)

        for x2, y2 in plan:
            angle_radians2 = math.atan2(y2, x2)
            diff_radians = angle_radians1 - angle_radians2
            angle = abs(int(math.degrees(diff_radians)))
            if angle > 186:
                angle -= 360
            angle = abs(angle)

            # Vérifie si l’angle est dans un des aspects
            for aspect_name, color in aspects.items():
                if angle in getattr(self, aspect_name):
                    influence.goto(x1, y1)
                    influence.pendown()
                    influence.color(color)
                    influence.pensize(1)
                    influence.goto(x2, y2)
                    influence.penup()
                    break  # Ne teste pas les autres aspects une fois trouvé

        try:
            self.window.update()
        except Exception:
            pass
        try:
            self.window.tracer(1)
        except Exception:
            pass
        return self._on_click_common('10', x, y)
                    
    def on_click11(self,x,y): # chiron
        plan = [
            (self.sunx, self.suny), (self.moonx, self.moony), (self.mercuryx, self.mercuryy),
            (self.venusx, self.venusy), (self.marsx, self.marsy), (self.jupiterx, self.jupitery),
            (self.saturnx, self.saturny), (self.uranusx, self.uranusy), (self.neptunex, self.neptuney),
            (self.plutox, self.plutoy), (self.neudnordx, self.neudnordy), (self.chironx, self.chirony)
        ]

        if self.clic11 == "efface":
            for t in self.delti11:
                t.clear()
            self.delti11.clear()
            self.clic11 = []
            return

        # Crée un nouveau traceur (optimisé)
        influence = turtle.Turtle()
        influence.penup()
        influence.hideturtle()
        influence.speed(0)
        self.delti11.append(influence)
        try:
            self.window.tracer(0)
        except Exception:
            pass

        # Dictionnaire des aspects et leur couleur
        aspects = {
            'oppos': 'red',
            'carre': 'red',
            'semicarre': 'red',
            'sextil': 'blue',
            'trigone': 'blue'
        }

        x1, y1 = x, y
        angle_radians1 = math.atan2(y1, x1)

        for x2, y2 in plan:
            angle_radians2 = math.atan2(y2, x2)
            diff_radians = angle_radians1 - angle_radians2
            angle = abs(int(math.degrees(diff_radians)))
            if angle > 186:
                angle -= 360
            angle = abs(angle)

            # Vérifie si l’angle est dans un des aspects
            for aspect_name, color in aspects.items():
                if angle in getattr(self, aspect_name):
                    influence.goto(x1, y1)
                    influence.pendown()
                    influence.color(color)
                    influence.pensize(1)
                    influence.goto(x2, y2)
                    influence.penup()
                    break  # Ne teste pas les autres aspects une fois trouvé

        try:
            self.window.update()
        except Exception:
            pass
        try:
            self.window.tracer(1)
        except Exception:
            pass
        return self._on_click_common('11', x, y)
                   
    def maison1(self):
        if self.angle == (self.houseI+int(self.astredeg[self.houseI1])):
            # Dessiner et positionner Chiron
            self.astres.pendown()
            self.astres.forward(-15)
            self.houseIx = self.astres.xcor()
            self.houseIy = self.astres.ycor()
                            
    def maison10(self):
        if self.angle == (self.houseX+int(self.astredeg[self.houseX1])):
            # Dessiner et positionner Chiron
            self.astres.pendown()
            self.astres.forward(-15)
            self.houseXx = self.astres.xcor()
            self.houseXy = self.astres.ycor()
                            
    def soleil(self):
        if self.angle == (self.sun+int(self.astredeg[self.sun1])):
            # Dessiner et positionner Chiron
            self.astres.pendown()
            self.astres.forward(-15)
            soleil = turtle.Turtle()
            self.del_t.append(soleil)
            self.sunx = self.astres.xcor()
            self.suny = self.astres.ycor()
            soleil.penup()
            soleil.goto(self.sunx,self.suny)
            while True:
                if self.angle >= 0 and self.angle < 30:
                    soleil.shape("Gsoleil.gif")
                    break
                if self.angle >= 120 and self.angle < 150:
                    soleil.shape("Bsoleil.gif")
                    break
                if self.angle >= 300 and self.angle < 330:
                    soleil.shape("Rsoleil.gif")
                    break
                if self.angle >= 180 and self.angle < 210:
                    soleil.shape("Psoleil.gif")
                    break
                if self.angle >= 240 and self.angle < 270:
                    soleil.shape("Ysoleil.gif")
                    break
                else:
                    soleil.shape("soleil.gif")
                    break

    def lune(self):
        if self.angle == (self.moon+int(self.astredeg[self.moon1])):
            # Dessiner et positionner Chiron
            self.astres.pendown()
            self.astres.forward(-15)
            lune = turtle.Turtle()
            self.del_t.append(lune)
            self.moonx = self.astres.xcor()
            self.moony = self.astres.ycor()
            lune.penup()
            lune.goto(self.moonx,self.moony)
            while True:
                if self.angle >= 30 and self.angle < 60:
                    lune.shape("Glune.gif")
                    break
                if self.angle >= 90 and self.angle < 120:
                    lune.shape("Blune.gif")
                    break
                if self.angle >= 270 and self.angle < 300:
                    lune.shape("Rlune.gif")
                    break
                if self.angle >= 210 and self.angle < 240:
                    lune.shape("Plune.gif")
                    break
                if self.angle >= 330 and self.angle < 360:
                    lune.shape("Ylune.gif")
                    break
                else:
                    lune.shape("lune.gif")
                    break

    def mercure(self):
        if self.angle == (self.mercury+int(self.astredeg[self.mercury1])):
            # Dessiner et positionner Chiron
            self.astres.pendown()
            self.astres.forward(-15)
            mercure = turtle.Turtle()
            self.del_t.append(mercure)
            self.mercuryx = self.astres.xcor()
            self.mercuryy = self.astres.ycor()
            mercure.penup()
            mercure.goto(self.mercuryx,self.mercuryy)
            while True:
                if self.angle >= 30 and self.angle < 60:
                    mercure.shape("Gmercure.gif")
                    break
                if self.angle >= 150 and self.angle < 180:
                    mercure.shape("Gmercure.gif")
                    break
                if self.angle >= 60 and self.angle < 90:
                    mercure.shape("Bmercure.gif")
                    break
                if self.angle >= 150 and self.angle < 180:
                    mercure.shape("Bmercure.gif")
                    break
                if self.angle >= 240 and self.angle < 270:
                    mercure.shape("Rmercure.gif")
                    break
                if self.angle >= 330 and self.angle < 360:
                    mercure.shape("Rmercure.gif")
                    break
                if self.angle >= 330 and self.angle < 360:
                    mercure.shape("Pmercure.gif")
                    break
                if self.angle >= 180 and self.angle < 210:
                    mercure.shape("Ymercure.gif")
                    break
                if self.angle >= 300 and self.angle < 330:
                    mercure.shape("Ymercure.gif")
                    break
                else:
                    mercure.shape("mercure.gif")
                    break

    def venuss(self):            
        if self.angle == (self.venus+int(self.astredeg[self.venus1])):
            # Dessiner et positionner Chiron
            self.astres.pendown()
            self.astres.forward(-15)
            venuss = turtle.Turtle()
            self.del_t.append(venuss)
            self.venusx = self.astres.xcor()
            self.venusy = self.astres.ycor()
            venuss.penup()
            venuss.goto(self.venusx,self.venusy)
            while True:
                if self.angle >= 30 and self.angle < 60:
                    venuss.shape("Bvenuss.gif")
                    break
                if self.angle >= 180 and self.angle <210:
                    venuss.shape("Bvenuss.gif")
                    break
                if self.angle >= 330 and self.angle < 360:
                    venuss.shape("Gvenuss.gif")
                    break
                if self.angle >= 0 and self.angle < 30:
                    venuss.shape("Rvenuss.gif")
                    break
                if self.angle >= 210 and self.angle < 240:
                    venuss.shape("Rvenuss.gif")
                    break
                if self.angle >= 150 and self.angle < 180:
                    venuss.shape("Pvenuss.gif")
                    break
                if self.angle >= 60 and self.angle < 90:
                    venuss.shape("Yvenuss.gif")
                    break
                if self.angle >= 300 and self.angle < 330:
                    venuss.shape("Yvenuss.gif")
                    break
                else:
                    venuss.shape("venuss.gif")
                    break

    def marsss(self):
        if self.angle == (self.mars+int(self.astredeg[self.mars1])):
            # Dessiner et positionner Chiron
            self.astres.pendown()
            self.astres.forward(-15)
            marss = turtle.Turtle()
            self.del_t.append(marss)
            self.marsx = self.astres.xcor()
            self.marsy = self.astres.ycor()
            marss.penup()
            marss.goto(self.marsx,self.marsy)
            while True:
                if self.angle >= 0 and self.angle < 30:
                    marss.shape("Bmars.gif")
                    break
                if self.angle >= 210 and self.angle < 240:
                    marss.shape("Bmars.gif")
                    break
                if self.angle >= 270 and self.angle < 300:
                    marss.shape("Gmars.gif")
                    break
                if self.angle >= 180 and self.angle < 210:
                    marss.shape("Rmars.gif")
                    break
                if self.angle >= 30 and self.angle < 60:
                    marss.shape("Rmars.gif")
                    break
                if self.angle >= 90 and self.angle < 120:
                    marss.shape("Pmars.gif")
                    break
                if self.angle >= 120 and self.angle < 150:
                    marss.shape("Ymars.gif")
                    break
                if self.angle >= 240 and self.angle < 270:
                    marss.shape("Ymars.gif")
                    break
                else:
                    marss.shape("mars.gif")
                    break

    def jupiterr(self):
        if self.angle == (self.jupiter+int(self.astredeg[self.jupiter1])):
            # Dessiner et positionner Chiron
            self.astres.pendown()
            self.astres.forward(-15)
            jupiterr = turtle.Turtle()
            self.del_t.append(jupiterr)
            self.jupiterx = self.astres.xcor()
            self.jupitery = self.astres.ycor()
            jupiterr.penup()
            jupiterr.goto(self.jupiterx,self.jupitery)
            while True:
                if self.angle >= 240 and self.angle < 270:
                    jupiterr.shape("Bjupiter.gif")
                    break
                if self.angle >= 230 and self.angle < 260:
                    jupiterr.shape("Bjupiter.gif")
                    break
                if self.angle >= 90 and self.angle < 120:
                    jupiterr.shape("Gjupiter.gif")
                    break
                if self.angle >= 60 and self.angle < 90:
                    jupiterr.shape("Rjupiter.gif")
                    break
                if self.angle >= 150 and self.angle < 180:
                    jupiterr.shape("Rjupiter.gif")
                    break
                if self.angle >= 270 and self.angle < 300:
                    jupiterr.shape("Pjupiter.gif")
                    break
                if self.angle >= 0 and self.angle < 30:
                    jupiterr.shape("Yjupiter.gif")
                    break
                if self.angle >= 210 and self.angle < 240:
                    jupiterr.shape("Yjupiter.gif")
                    break
                if self.angle >= 120 and self.angle < 150:
                    jupiterr.shape("Yjupiter.gif")
                    break
                else:
                    jupiterr.shape("jupiter.gif")
                    break

    def saturne(self):
        if self.angle == (self.saturn+int(self.astredeg[self.saturn1])):
            # Dessiner et positionner Chiron
            self.astres.pendown()
            self.astres.forward(-15)
            saturne = turtle.Turtle()
            self.del_t.append(saturne)
            self.saturnx = self.astres.xcor()
            self.saturny = self.astres.ycor()
            saturne.penup()
            saturne.goto(self.saturnx,self.saturny)
            while True:
                if self.angle >= 270 and self.angle < 300:
                    saturne.shape("Bsaturne.gif")
                    break
                if self.angle >= 300 and self.angle < 330:
                    saturne.shape("Bsaturne.gif")
                    break
                if self.angle >= 180 and self.angle < 210:
                    saturne.shape("Gsaturne.gif")
                    break
                if self.angle >= 90 and self.angle < 120:
                    saturne.shape("Rsaturne.gif")
                    break
                if self.angle >= 120 and self.angle < 150:
                    saturne.shape("Rsaturne.gif")
                    break
                if self.angle >= 0 and self.angle < 30:
                    saturne.shape("Psaturne.gif")
                    break
                if self.angle >= 30 and self.angle < 60:
                    saturne.shape("Ysaturne.gif")
                    break
                if self.angle >= 150 and self.angle < 180:
                    saturne.shape("Ysaturne.gif")
                    break
                if self.angle >= 60 and self.angle <90:
                    saturne.shape("Ysaturne.gif")
                    break
                else:
                    saturne.shape("saturne.gif")
                    break

    def uranuss(self):
        if self.angle == (self.uranus+int(self.astredeg[self.uranus1])):
            # Dessiner et positionner Chiron
            self.astres.pendown()
            self.astres.forward(-15)
            uranuss = turtle.Turtle()
            self.del_t.append(uranuss)
            self.uranusx = self.astres.xcor()
            self.uranusy = self.astres.ycor()
            uranuss.penup()
            uranuss.goto(self.uranusx,self.uranusy)
            while True:
                if self.angle >= 300 and self.angle < 330:
                    uranuss.shape("Buranus.gif")
                    break
                if self.angle >= 210 and self.angle < 240:
                    uranuss.shape("Guranus.gif")
                    break
                if self.angle >= 120 and self.angle < 150:
                    uranuss.shape("Ruranus.gif")
                    break
                if self.angle >= 30 and self.angle < 60:
                    uranuss.shape("Puranus.gif")
                    break
                if self.angle >= 60 and self.angle < 90:
                    uranuss.shape("Yuranus.gif")
                    break
                if self.angle >= 180 and self.angle < 210:
                    uranuss.shape("Yuranus.gif")
                    break
                else:
                    uranuss.shape("uranus.gif")
                    break

    def neptunee(self):
        if self.angle == (self.neptune+int(self.astredeg[self.neptune1])):
            # Dessiner et positionner Chiron
            self.astres.pendown()
            self.astres.forward(-15)
            neptunee = turtle.Turtle()
            self.del_t.append(neptunee)
            self.neptunex = self.astres.xcor()
            self.neptuney = self.astres.ycor()
            neptunee.penup()
            neptunee.goto(self.neptunex,self.neptuney)
            while True:
                if self.angle >= 330 and self.angle < 360:
                    neptunee.shape("Bneptune.gif")
                    break
                if self.angle >= 120 and self.angle < 150:
                    neptunee.shape("Gneptune.gif")
                    break
                if self.angle >= 150 and self.angle < 180:
                    neptunee.shape("Rneptune.gif")
                    break
                if self.angle >= 300 and self.angle < 330:
                    neptunee.shape("Pneptune.gif")
                    break
                if self.angle >= 90 and self.angle < 120:
                    neptunee.shape("Yneptune.gif")
                    break
                if self.angle >= 210 and self.angle < 240:
                    neptunee.shape("Yneptune.gif")
                    break
                else:
                    neptunee.shape("neptune.gif")
                    break

    def pluton(self):            
        if self.angle == (self.pluto+int(self.astredeg[self.pluto1])):
            # Dessiner et positionner Chiron
            self.astres.pendown()
            self.astres.forward(-15)
            pluton = turtle.Turtle()
            self.del_t.append(pluton)
            self.plutox = self.astres.xcor()
            self.plutoy = self.astres.ycor()
            pluton.penup()
            pluton.goto(self.plutox,self.plutoy)
            while True:
                if self.angle >= 330 and self.angle < 360:
                    pluton.shape("Bpluton.gif")
                    break
                if self.angle >= 120 and self.angle < 150:
                    pluton.shape("Gpluton.gif")
                    break
                if self.angle >= 150 and self.angle < 180:
                    pluton.shape("Rpluton.gif")
                    break
                if self.angle >= 300 and self.angle < 330:
                    pluton.shape("Ppluton.gif")
                    break
                if self.angle >= 90 and self.angle < 120:
                    pluton.shape("Ypluton.gif")
                    break
                if self.angle >= 210 and self.angle < 240:
                    pluton.shape("Ypluton.gif")
                    break
                else:
                    pluton.shape("pluton.gif")
                    break
                            
    def neud_nord(self):            
        if self.angle == (self.neudnord+int(self.astredeg[self.neudnord1])):
            # Dessiner et positionner Chiron
            self.astres.pendown()
            self.astres.forward(-15)
            neud_nord = turtle.Turtle()
            self.del_t.append(neud_nord)
            self.neudnordx = self.astres.xcor()
            self.neudnordy = self.astres.ycor()
            neud_nord.penup()
            neud_nord.goto(self.neudnordx, self.neudnordy)
            neud_nord.shape("neud_nord.gif")
                            
    def chironn(self):            
        if self.angle == (self.chiron + int(self.astredeg[self.chiron1])):
            # Dessiner et positionner Chiron
            self.astres.pendown()
            self.astres.forward(-15)
            chiro = turtle.Turtle()
            self.del_t.append(chiro)
            self.chironx = self.astres.xcor()
            self.chirony = self.astres.ycor()
            chiro.penup()
            chiro.goto(self.chironx, self.chirony)
            chiro.shape("chiron.gif")

                
if __name__ == "__main__":
    root = tk.Tk()
    app = CircleApp(root)
    #root.mainloop()
    #app . draw_circle()
    #app.send_color()
