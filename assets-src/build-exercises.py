"""Write the exercise library from exercises.csv into www/index.html (between /*EX:BEGIN*/ and /*EX:END*/).
run from gym-log/:  python -I assets-src/build-exercises.py"""
import csv, json, os, re

here = os.path.dirname(os.path.abspath(__file__))
page = os.path.join(here, "..", "www", "index.html")

ORDER = ["Chest", "Back", "Shoulders", "Traps / Upper Back", "Biceps", "Triceps", "Quadriceps", "Hamstrings", "Glutes",
         "Hips / Adductors", "Calves / Tibialis", "Abs", "Core", "Forearms / Grip", "Olympic Lifts", "Powerlifting",
         "Kettlebell / Full Body", "Full Body", "Bodyweight Upper", "Bodyweight Lower", "Carries / Strongman",
         "Plyometrics", "Conditioning / Mobility"]
# exercises-2.csv uses finer categories: fold them into the app's muscle groups
MAP = {"Back - Vertical Pulls": "Back", "Back - Rows and Spinal Erectors": "Back",
       "Shoulders - Rotator Cuff and Scapula": "Shoulders", "Forearms and Grip": "Forearms / Grip",
       "Adductors Abductors and Hip Flexors": "Hips / Adductors", "Calves Tibialis and Feet": "Calves / Tibialis",
       "Core - Anti-Rotation and Stability": "Core", "Core - Advanced and Gymnastics": "Core",
       "Calisthenics Upper Body": "Bodyweight Upper", "Calisthenics Lower Body and Skills": "Bodyweight Lower",
       "Powerlifting and Barbell Variations": "Powerlifting", "Kettlebell Sandbag and Strongman": "Carries / Strongman",
       "Plyometrics Jumps and Throws": "Plyometrics", "Conditioning Mobility and Prehab": "Conditioning / Mobility"}
# the app's original names: starter routines and existing logs use them, so they stay (listed first in their group)
CLASSIC = {"Chest": ["Bench Press", "Incline Dumbbell Press", "Cable Fly"],
           "Back": ["Barbell Row", "Lat Pulldown", "Seated Cable Row"],
           "Shoulders": ["Overhead Press", "Dumbbell Shoulder Press", "Lateral Raise", "Face Pull"],
           "Biceps": ["Bicep Curl", "Hammer Curl"], "Triceps": ["Tricep Pushdown", "Skull Crusher"],
           "Quadriceps": ["Squat", "Front Squat", "Leg Press", "Leg Extension", "Walking Lunge"],
           "Hamstrings": ["Romanian Deadlift", "Leg Curl"], "Glutes": ["Hip Thrust"], "Calves / Tibialis": ["Calf Raise"],
           "Core": ["Plank"], "Full Body": ["Deadlift"], "Bodyweight Upper": ["Dips", "Pull-Up", "Chin-Up"]}

cats = {c: [] for c in ORDER}
seen = set()
def add(c, n):
    n = n.strip()
    if n and n.lower() not in seen:
        seen.add(n.lower()); cats.setdefault(c, []).append(n)
for c, names in CLASSIC.items():
    for n in names: add(c, n)
for fn in ("exercises.csv", "exercises-2.csv"):
    with open(os.path.join(here, fn), encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            c = row["category"].strip()
            c = MAP.get(c, c)
            if c not in ORDER: raise SystemExit("unknown category %r in %s" % (c, fn))
            add(c, row["exercise_name"])

data = [[c, "|".join(ns)] for c, ns in cats.items() if ns]
block = "/*EX:BEGIN*/const EXCAT=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";/*EX:END*/"
src = open(page, encoding="utf-8").read()
new, n = re.subn(r"/\*EX:BEGIN\*/.*?/\*EX:END\*/", lambda m: block, src, flags=re.S)
if n != 1: raise SystemExit("marker not found in index.html")
open(page, "w", encoding="utf-8", newline="").write(new)
print("%d exercises in %d groups" % (len(seen), len(data)))
