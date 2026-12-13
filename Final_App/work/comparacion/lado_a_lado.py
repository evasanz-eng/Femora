# Figura: T1 | MuscleSense | MuscleMap en 3 cortes. Uso: python -I lado_a_lado.py <alias> <region ms: thigh|calf> <png>
import sys, numpy as np, nibabel as nib, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
R="/home/pepe/Escritorio/01_Universidad/Hackthon"; C=R+"/work/comparacion"
alias, reg, out = sys.argv[1:4]
nm={"tk2_muslo":"tk2__MR_TRAT1_TSE_muslo","tk2_tibia":"tk2__MR_TRAT1_TSE_tibia","lmna_448-2":"lmna__MR_t1_tse_TRA_448-2","sma_blocs":"sma__MR_t1_tse_ax_2_blocs"}[alias]
v=nib.load(f"{R}/work/nifti/{nm}/t1.nii.gz").get_fdata()
ms=np.asarray(nib.load(f"{C}/in_musclesense/{reg}/{alias}/{reg}_parcellation_t1.nii.gz").dataobj).astype(int)
mm=np.asarray(nib.load(f"{C}/musclemap/{alias}/{alias}_dseg.nii.gz").dataobj).astype(int)
bone_mm={6151,6152,6160,6171,6172,7231,7232,8161,8162,8171,8172}
n=v.shape[2]; zs=[int(n*f) for f in (.2,.5,.8)]
fig,ax=plt.subplots(3,3,figsize=(15,9))
def col(m): 
    rng=np.random.default_rng(1); lut=rng.random((100000,3)); return lut[m%100000]
for r,z in enumerate(zs):
    im=v[:,:,z]; lo,hi=np.percentile(im,1),np.percentile(im,99.5)
    for c,(t,m) in enumerate([("T1",None),("MuscleSense",ms),("MuscleMap",mm)]):
        a=ax[r,c]; a.imshow(im.T,cmap="gray",origin="lower",vmin=lo,vmax=hi)
        if m is not None:
            s=m[:,:,z]; ov=np.zeros(s.shape+(4,)); ov[s>0,:3]=col(s)[s>0]; ov[s>0,3]=.6
            a.imshow(np.transpose(ov,(1,0,2)),origin="lower",interpolation="nearest")
        a.set_title(f"{t} - corte {z}",fontsize=9); a.axis("off")
fig.tight_layout(); fig.savefig(out,dpi=60)
