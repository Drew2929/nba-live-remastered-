import sys; sys.path[:0]=['/home/claude/warm','/home/claude/l19']
import gnf,numpy as np
from garment import warp
from scipy.ndimage import map_coordinates,distance_transform_edt
from PIL import Image
W,H=1024,2048
a=warp('pc/warmup_shols_avg_lod0_model.mcd','pc/19/warmup_nikejacket_avg_lod0_model',W,H); b=warp('pc/warmup_snpant_avg_lod0_model.mcd','pc/19/warmup_nikepants_avg_lod0_model',W,H)
np.savez_compressed('maps.npz',j=a,p=b)
