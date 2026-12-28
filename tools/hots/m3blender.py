"""Headless M3/M3A driver for Blender + m3studio (tools/blender/scripts/addons/io_scene_m3studio).

Run through tools/hots/m3.sh (sets BLENDER_USER_SCRIPTS so the user's own Blender profile is untouched):
  m3.sh info      <in.m3> [--anims <a.m3a> ...]
  m3.sh roundtrip <in.m3> <out.m3> [--anims ...]      import -> export -> reimport, compare summaries
  m3.sh run       <script.py> [args...]                your own bpy script; `import m3blender as M` gives the helpers below
  m3.sh export    <in.m3> <out.m3|out.m3a> [--anims ...] [--opt k=v ...]   write .m3 or animations-only .m3a
  m3.sh blend     <in.m3> <out.blend> [--anims ...]    import and save a .blend for inspection
Export options (--opt): output_anims, cull_unused_bones, cull_material_layers, use_only_max_bounds, section_reuse_mode

Helpers: M.load(path, anims=[...]) -> armature object; M.export(ob, path); M.summary(ob) -> dict.
Never point an output path inside mods/ (read-only reference data).
"""
import os
import sys

import addon_utils
import bpy

ADDON = "io_scene_m3studio"


def _enable():
    # m3studio builds viewport-overlay shaders at import; background Blender has no GPU.
    # Pre-seed a no-op stand-in for that one module instead of patching the pinned add-on.
    if bpy.app.background and ADDON + ".bl_graphics_draw" not in sys.modules:
        import types
        stub = types.ModuleType(ADDON + ".bl_graphics_draw")
        stub.draw = lambda *a, **k: None
        sys.modules[ADDON + ".bl_graphics_draw"] = stub
    if ADDON not in {m.__name__ for m in addon_utils.modules() if addon_utils.check(m.__name__)[1]}:
        addon_utils.enable(ADDON, default_set=False)
    mod = sys.modules[ADDON]
    return mod


def _report(importer_or_exporter):
    trace = getattr(importer_or_exporter, "exception_trace", None)
    if trace:
        raise RuntimeError("m3studio failed:\n" + trace)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _enable()


def load(path, anims=()):
    """Import an .m3 (mesh, rig, animations, effects) and optionally merge .m3a animation files into it."""
    mod = _enable()
    imp_mod = sys.modules[ADDON + ".io_m3_import"]
    before = set(bpy.data.objects)
    importer = imp_mod.Importer(None)
    importer.m3_import(os.path.abspath(path), None)
    new = [o for o in bpy.data.objects if o not in before and o.type == "ARMATURE"]
    if not new:
        raise RuntimeError(f"no armature created importing {path}")
    ob = new[0]
    for a in anims:
        imp_mod.Importer(None).m3a_import(os.path.abspath(a), ob)
    return ob


def export(ob, path, **opts):
    mod = _enable()
    exp_mod = sys.modules[ADDON + ".io_m3_export"]
    mods = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mods")
    if os.path.abspath(path).replace("\\", "/").lower().startswith(os.path.abspath(mods).replace("\\", "/").lower() + "/"):
        raise SystemExit("refusing to write inside mods/ (read-only)")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.context.view_layer.objects.active = ob
    # Operator defaults from io_scene_m3studio/__init__.py (M3ExportOperator); face_storage_mode and
    # vert_format_lookup are hidden there because only STANDARD is stable.
    import types
    op = types.SimpleNamespace(output_anims=True, section_reuse_mode="EXPLICIT", face_storage_mode="STANDARD",
                               vert_format_lookup="STANDARD", cull_unused_bones=True, cull_material_layers=True,
                               use_only_max_bounds=False,
                               report=lambda level, msg: print(f"m3studio {sorted(level)}: {msg}"))
    for k, v in opts.items():
        setattr(op, k, v)
    exp_mod.m3_export(ob=ob, filepath=os.path.abspath(path), bl_op=op)
    if not os.path.isfile(path):
        raise RuntimeError(f"export produced no file: {path}")
    return path


def summary(ob):
    meshes = [c for c in ob.children if c.type == "MESH"]
    s = {
        "bones": len(ob.data.bones),
        "meshes": len(meshes),
        "verts": sum(len(m.data.vertices) for m in meshes),
        "faces": sum(len(m.data.polygons) for m in meshes),
        "materials": len(ob.m3_materialrefs),
        "material_layers": len(ob.m3_materiallayers),
        "anim_groups": len(ob.m3_animation_groups),
        "anim_names": sorted(g.name for g in ob.m3_animation_groups)[:12],
        "attachments": len(ob.m3_attachmentpoints),
        "particles": len(getattr(ob, "m3_particlesystems", [])),
        "ribbons": len(getattr(ob, "m3_ribbons", [])),
        "lights": len(getattr(ob, "m3_lights", [])),
        "textures": sorted({l.color_bitmap for l in ob.m3_materiallayers if getattr(l, "color_bitmap", "")})[:20],
    }
    return s


OPTS = {}


def _anims(argv):
    out, rest, i = [], [], 0
    while i < len(argv):
        if argv[i] == "--opt":            # export option, e.g. --opt output_anims=0 --opt cull_unused_bones=0
            k, v = argv[i + 1].split("=", 1)
            OPTS[k] = {"0": False, "1": True, "false": False, "true": True}.get(v.lower(), v)
            i += 2
        elif argv[i] == "--anims":
            i += 1
            while i < len(argv) and not argv[i].startswith("--"):
                out.append(argv[i]); i += 1
        else:
            rest.append(argv[i]); i += 1
    return rest, out


def main(argv):
    if not argv:
        print(__doc__); return 2
    cmd, args = argv[0], argv[1:]
    args, anims = _anims(args)
    reset()
    if cmd == "info":
        ob = load(args[0], anims)
        for k, v in summary(ob).items():
            print(f"{k:16} {v}")
    elif cmd == "roundtrip":
        ob = load(args[0], anims)
        a = summary(ob)
        export(ob, args[1], **OPTS)
        b = summary(load(args[1]))          # same scene: resetting with live Python references crashes Blender
        print(f"{'field':16} {'original':>12} {'re-exported':>12}")
        diff = 0
        for k in a:
            mark = "" if a[k] == b[k] else "   <-- differs"
            diff += bool(mark)
            if not isinstance(a[k], list) or mark:
                print(f"{k:16} {str(a[k]):>12} {str(b[k]):>12}{mark}")
        print(f"sizes: {os.path.getsize(args[0])} -> {os.path.getsize(args[1])} bytes; {diff} field(s) differ")
        return 1 if diff else 0
    elif cmd == "export":                 # import (+anims) and write .m3 or .m3a (by extension) with --opt options
        ob = load(args[0], anims)
        export(ob, args[1], **OPTS)
        print("wrote", args[1], os.path.getsize(args[1]), "bytes")
    elif cmd == "blend":
        load(args[0], anims)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args[1]))
        print("saved", args[1])
    elif cmd == "run":
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        sys.argv = [args[0]] + args[1:]
        g = {"__name__": "__main__", "__file__": args[0]}
        exec(compile(open(args[0], encoding="utf-8").read(), args[0], "exec"), g)
    else:
        print(__doc__); return 2
    return 0


if __name__ == "__main__":
    rc = main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    sys.stdout.flush()
    os._exit(rc or 0)
