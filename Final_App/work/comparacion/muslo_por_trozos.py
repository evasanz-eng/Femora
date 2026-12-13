# Parte cada volumen en trozos de N cortes en z (el modelo es 2D, así que es equivalente), ejecuta MuscleSense muslo
# trozo a trozo y reúne la salida. Uso: python -I muslo_por_trozos.py <alias> [N]
import sys, os, subprocess, numpy as np, nibabel as nib
R = "/home/pepe/Escritorio/01_Universidad/Hackthon"; C = R + "/work/comparacion"
alias = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 12
im = nib.load(f"{C}/in_musclesense/thigh/{alias}/t1.nii.gz"); v = np.asarray(im.dataobj); nz = v.shape[2]
base = f"{C}/thigh_chunks/{alias}"; salida = np.zeros(v.shape, np.int16)
for k, z0 in enumerate(range(0, nz, N)):
    z1 = min(nz, z0 + N); d = f"{base}/c{k}/c{k}"; os.makedirs(d, exist_ok=True)
    nib.save(nib.Nifti1Image(v[:, :, z0:z1], im.affine, im.header), f"{d}/t1.nii.gz")
    pf = f"{d}/thigh_parcellation_t1.nii.gz"
    if not os.path.exists(pf):
        cmd = f"source ~/miniconda3/etc/profile.d/conda.sh; conda activate muscledecode; cd {R}/repositorios_parecidos/musclesense; echo | python mmseg_ll.py -al thigh -modalities t1 -inputdir {base}/c{k} --ncpus 1"
        r = subprocess.run(["bash", "-c", cmd], stdout=open(f"{base}/log_c{k}.txt", "w"), stderr=subprocess.STDOUT)
        print(alias, "trozo", k, z0, z1, "RC", r.returncode, flush=True)
    if os.path.exists(pf): salida[:, :, z0:z1] = np.asarray(nib.load(pf).dataobj)
    else: print("SIN SALIDA trozo", k, flush=True)
nib.save(nib.Nifti1Image(salida, im.affine), f"{C}/in_musclesense/thigh/{alias}/thigh_parcellation_t1.nii.gz")
print(alias, "reunido", salida.shape, "labels", np.unique(salida)[:40].tolist())
