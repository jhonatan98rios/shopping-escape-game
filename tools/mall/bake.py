"""Bakes one lightmap per storey on the GPU. Usage: blender -b --factory-startup --python tools/mall/bake.py -- <samples> <before|outbreak> [storeys, e.g. 4 or 1,2]
Reads tools/mall/bake_<state>.npz (written by build.py). Writes game/public/map/<state>/light_p1..4.webp: four grey bands
stacked top to bottom: ambient occlusion, moonlight, lamps, emergency lights. Values are stored as square roots."""
import bpy, os, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ARG = sys.argv[sys.argv.index('--') + 1:]; SPP, STATE = int(ARG[0]), ARG[1]; KS = [int(v) - 1 for v in ARG[2].split(',')] if len(ARG) > 2 else list(range(4))      # storeys to bake
N = 2048; OUT = os.path.join(HERE, '..', '..', 'game', 'public', 'map', STATE)
D = np.load(os.path.join(HERE, f'bake_{STATE}.npz')); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA'):                                  # never probe every backend: the oneAPI one crashes on this driver
    try: pr.compute_device_type = t; pr.get_devices_for_type(t); [setattr(d, 'use', d.type == t) for d in pr.devices]; sc.cycles.device = 'GPU'; print('@ device', t, [d.name for d in pr.devices if d.use]); break
    except Exception as e: print('@', t, e)
sc.cycles.use_adaptive_sampling = False; sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 3; sc.cycles.sample_clamp_indirect = 3; sc.cycles.use_denoising = False
w = bpy.data.worlds.new('w'); sc.world = w; w.light_settings.distance = 1.6; sc.render.bake.margin = 0; sc.render.bake.use_clear = True
obs = []
for k in range(4):
    p, u = D[f'p{k}'], D[f'u{k}']; me = bpy.data.meshes.new(f'F{k}'); n = len(p); me.from_pydata(p.reshape(-1, 3).tolist(), [], np.arange(n * 4).reshape(-1, 4).tolist()); uv = u.reshape(-1, 2).copy(); uv[:, 1] = 1 - uv[:, 1]; me.uv_layers.new(name='LM').data.foreach_set('uv', uv.reshape(-1))
    im = bpy.data.images.new(f'I{k}', N, N, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; m = bpy.data.materials.new(f'M{k}'); m.use_nodes = True; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (.62, .6, .58, 1); b.inputs['Roughness'].default_value = 1
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; m.node_tree.nodes.active = t; me.materials.append(m); o = bpy.data.objects.new(f'F{k}', me); sc.collection.objects.link(o); obs.append((o, im))
def lights(rows, moon):
    out = []
    for r in rows:
        l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; o = bpy.data.objects.new('l', l); o.location = r[:3]; sc.collection.objects.link(o); out.append(o)
        if moon and r[3] < 0: l.size, l.size_y, l.energy = 3.2, 8.2, 60; o.rotation_euler = (0, -np.pi / 2, 0)      # frosted entrance, facing +x
        elif moon: l.size, l.size_y, l.energy = r[3], r[4], 700
        else: l.size, l.size_y, l.energy = r[3], r[4], 46 * r[5]
    return out
def grab(k, kind, **a):
    o, im = obs[k]; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type=kind, **a)
    x = np.empty(N * N * 4, 'f4'); im.pixels.foreach_get(x); return x.reshape(N, N, 4)[::-1, :, 0].copy()
def clean(img, rects, passes=(1,)):
    """Blurs inside each rectangle only, then fills its gutter, so nothing bleeds between surfaces.
    Narrow pieces come out nearly even, which hides their noise. Extra passes widen the kernel; contact shadows stay crisp because they live in the occlusion band."""
    out = np.zeros_like(img); out[:3, :4] = np.median(img[img > 0]) if (img > 0).any() else 0; ker = np.array([1, 4, 6, 4, 1], 'f4') / 16
    for x, y, w, h in rects:
        r = img[y:y+h, x:x+w]
        for s in passes:
            q = np.pad(r, 2 * s, mode='edge'); q = sum(ker[i] * q[i * s:i * s + h, :] for i in range(5)); r = sum(ker[i] * q[:, i * s:i * s + w] for i in range(5))
        out[y-1:y+h+1, x-1:x+w+1] = np.pad(r, 1, mode='edge')
    return out
t0 = time.time(); res = {k: [] for k in KS}
sc.cycles.samples = SPP
for k in KS: res[k].append(clean(grab(k, 'AO'), D[f'r{k}']))
print(f'@ AO {time.time()-t0:.0f}s', flush=True); dif = dict(pass_filter={'DIRECT', 'INDIRECT'})
for nm, moon in (('moons', True), ('lamps', False), ('emergency', False)):
    sc.cycles.samples = SPP * 2; rows = D[nm]
    for k in KS:                                             # lamps are switched per storey, so each storey only sees its own
        ls = lights(rows if moon else rows[(rows[:, 2] > k * 6.4) & (rows[:, 2] < (k + 1) * 6.4)], moon); res[k].append(clean(grab(k, 'DIFFUSE', **dif), D[f'r{k}'], (1, 2, 4))); [bpy.data.objects.remove(o) for o in ls]
    print(f'@ {nm} {time.time()-t0:.0f}s', [round(float(np.percentile(res[k][-1], 99)), 3) for k in KS], flush=True)
from subprocess import run
for k in KS: np.save(f'/tmp/light_{os.getpid()}_{k}.npy', np.concatenate([(np.sqrt(np.clip(v, 0, 1)) * 255).astype('uint8') for v in res[k]], 0))
run(['python3', '-c', f"import numpy as np,os\nfrom PIL import Image\nfor k in {KS}:\n p='/tmp/light_{os.getpid()}_%d.npy'%k; Image.fromarray(np.load(p)).save(r'{OUT}/light_p%d.webp'%(k+1),quality=84,method=4); os.remove(p); print('@ p%d'%(k+1), os.path.getsize(r'{OUT}/light_p%d.webp'%(k+1))//1024,'KB')"])
print(f'@ done {time.time()-t0:.0f}s')
