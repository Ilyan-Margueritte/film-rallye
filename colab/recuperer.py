"""recuperer.py SESSION FICHIER_DISTANT FICHIER_LOCAL : « colab download » échoue (erreur 500), on passe par la sortie d'un script."""
import base64, hashlib, re, subprocess, sys, tempfile
session, loin, ici = sys.argv[1:]
MORCEAU = 6_000_000


def lancer(code):
    with tempfile.NamedTemporaryFile("w", suffix=".py") as f:
        f.write(code); f.flush()
        return subprocess.run(["colab", "exec", "-s", session, "-f", f.name], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=110).stdout


tete = lancer(f"import hashlib\nd=open({loin!r},'rb').read()\nprint('<<',len(d),hashlib.sha256(d).hexdigest(),'>>')")
taille, somme = re.search(r"<< (\d+) (\w+) >>", tete).groups()
data = b""
while len(data) < int(taille):
    s = lancer(f"import base64\nf=open({loin!r},'rb');f.seek({len(data)})\nprint('<<'+base64.b64encode(f.read({MORCEAU})).decode()+'>>')")
    data += base64.b64decode(re.sub(r"\s", "", re.search(r"<<(.*)>>", s, re.S).group(1)), validate=True)
assert hashlib.sha256(data).hexdigest() == somme, "fichier abîmé"
open(ici, "wb").write(data)
print(ici, len(data), "octets, intact")
