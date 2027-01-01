# Sur la machine Colab, dans le dossier TRELLIS.2 : image_vers_3d.py NOM FACES TEXTURE
# Lit /content/entree/NOM.png (fond transparent), écrit NOM.glb et NOM-vues.png dans /content/sortie.
import gc, os, sys, time, traceback
os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
sys.path.insert(0, os.getcwd())
import cv2, numpy as np, torch
from PIL import Image
import trellis2.models as modeles
from trellis2.pipelines import base, rembg, Trellis2ImageTo3DPipeline
from flex_gemm.ops.spconv.submanifold_conv3d import SubMConv3dFunction
# FlexGEMM récent exige needs_grad, que TRELLIS ne passe pas ; il ne sert qu'à l'entraînement.
SubMConv3dFunction._compute_neighbor_cache.__defaults__ = (False,)

DEPOT = "microsoft/TRELLIS.2-4B"


def demi(m):
    for t in [*m.parameters(), *m.buffers()]:
        if t.dtype == torch.bfloat16:
            t.data = t.data.half()
    for s in m.modules():
        for k, v in list(vars(s).items()):
            if isinstance(v, torch.Tensor) and v.dtype == torch.bfloat16:
                setattr(s, k, v.half())
            elif v is torch.bfloat16:
                setattr(s, k, torch.float16)
    return m.eval()


class Paresseux(dict):
    """Les 14 Go de modèles dépassent la mémoire de Colab : deux chargés au plus."""
    def __init__(self, chemins):
        super().__init__()
        self.chemins = chemins

    def __contains__(self, nom):
        return nom in self.chemins

    def __missing__(self, nom):
        while len(self) > 1:
            self.pop(next(iter(self)))
        gc.collect(); torch.cuda.empty_cache()
        c = self.chemins[nom]
        try:
            m = modeles.from_pretrained(f"{DEPOT}/{c}")
        except Exception:
            m = modeles.from_pretrained(c)
        self[nom] = demi(m)
        if "flow_model" in nom:  # la carte (15 Go) a plus de place que la mémoire (13 Go) : ils y restent
            m.cuda().cpu = lambda: m
        print("modèle", nom, flush=True)
        return self[nom]


def charger(chemin):
    import json
    from huggingface_hub import hf_hub_download
    args = json.load(open(hf_hub_download(chemin, "pipeline.json")))["args"]
    p = base.Pipeline(Paresseux(args["models"]))
    p._pretrained_args = args
    return p


base.Pipeline.from_pretrained = staticmethod(charger)
rembg.BiRefNet = lambda *a, **k: None  # le fond est déjà détouré
nom, faces, texture = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
os.makedirs("/content/sortie", exist_ok=True)
t = time.time()
pipe = Trellis2ImageTo3DPipeline.from_pretrained(DEPOT)
pipe.cuda()
image = pipe.preprocess_image(Image.open(f"/content/entree/{nom}.png"))
with torch.inference_mode():
    shape, tex, res = pipe.run(image, seed=1, preprocess_image=False, pipeline_type="1024_cascade", return_before_decode=True)
    torch.save((shape.feats.cpu(), shape.coords.cpu(), tex.feats.cpu(), res), f"/content/sortie/{nom}.pt")
    print(f"latents {time.time() - t:.0f} s, résolution {res}", flush=True)
    pipe.models.clear(); gc.collect(); torch.cuda.empty_cache()
    mesh = pipe.decode_latent(shape, tex, res)[0]
del shape, tex
pipe.models.clear(); gc.collect(); torch.cuda.empty_cache()
mesh.attrs = mesh.attrs.float()
print(f"maillage {len(mesh.faces)} faces, {time.time() - t:.0f} s", flush=True)
import o_voxel
glb = o_voxel.postprocess.to_glb(
    vertices=mesh.vertices, faces=mesh.faces, attr_volume=mesh.attrs, coords=mesh.coords, attr_layout=pipe.pbr_attr_layout,
    grid_size=res, aabb=[[-0.5] * 3, [0.5] * 3], decimation_target=faces, texture_size=texture,
    remesh=True, remesh_band=1, remesh_project=0, use_tqdm=False)
glb.export(f"/content/sortie/{nom}.glb")
print(f"glb {os.path.getsize(f'/content/sortie/{nom}.glb')} octets, {time.time() - t:.0f} s", flush=True)
del glb
try:
    from trellis2.renderers import EnvMap
    from trellis2.utils import render_utils
    exr = cv2.cvtColor(cv2.imread("assets/hdri/courtyard.exr", cv2.IMREAD_UNCHANGED), cv2.COLOR_BGR2RGB)
    mesh.simplify(16777216)
    with torch.inference_mode():
        vues = render_utils.render_snapshot(mesh, resolution=768, r=2, fov=36, nviews=4, envmap={"e": EnvMap(torch.tensor(exr, device="cuda"))})
    cle = next(k for k in vues if k.startswith("shaded"))
    Image.fromarray(np.hstack(vues[cle])).save(f"/content/sortie/{nom}-vues.png")
    print("vues", list(vues), flush=True)
except Exception:
    traceback.print_exc()
