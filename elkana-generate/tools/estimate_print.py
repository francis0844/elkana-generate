"""Read print estimates from a sliced 3MF, or slice a model in temporary storage."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

import trimesh

from product import read_3mf, read_colour_set
from slice import MATERIAL, find_bambu

GEOMETRY_FORMATS = {".stl", ".obj", ".ply", ".off", ".glb", ".gltf"}


def run_slicer(command, directory):
    result = subprocess.run(command, cwd=directory, capture_output=True, text=True)
    if result.returncode:
        detail = "\n".join((result.stdout + "\n" + result.stderr).splitlines()[-20:])
        raise ValueError(f"Slicing failed (exit {result.returncode}).\n{detail}")


def has_project_settings(path):
    with zipfile.ZipFile(path) as archive:
        return "Metadata/project_settings.config" in archive.namelist()


def complete(plates):
    return bool(plates) and all(plate["seconds"] > 0 and plate["grams"] > 0 for plate in plates)


def estimate(models, material, settings):
    project = len(models) == 1 and models[0].suffix.lower() == ".3mf"
    if project:
        plates = read_colour_set(models[0])
        if complete(plates):
            return "embedded slice", plates

    with tempfile.TemporaryDirectory(prefix="elkana-estimate-") as temporary:
        scratch = Path(temporary)
        output = scratch / "estimate.3mf"
        if project and has_project_settings(models[0]):
            # The project's placement, filament assignments, printer and process all matter.
            exe, _ = find_bambu()
            run_slicer([str(exe), "--orient", "0", "--arrange", "0", "--slice", "0",
                        "--outputdir", str(scratch), "--export-3mf", output.name,
                        str(models[0])], scratch)
            source = "sliced using saved 3MF project settings"
            plates = read_3mf(output)
        else:
            inputs = []
            for index, model in enumerate(models):
                if model.suffix.lower() in {".stl", ".3mf"}:
                    inputs.append(model)
                    continue
                mesh = trimesh.load_scene(model).to_mesh()
                if not len(mesh.faces) or not mesh.is_volume:
                    raise ValueError(f"{model.name} needs a closed printable mesh.")
                if model.suffix.lower() in {".glb", ".gltf"}:
                    mesh.apply_scale(1000)  # glTF stores positions in meters; STL uses mm here.
                path = scratch / f"{index}-{model.stem}.stl"
                mesh.export(path)
                inputs.append(path)

            command = [sys.executable, str(Path(__file__).with_name("slice.py"))]
            if settings:
                command += ["--settings", str(settings)]
            if material or not settings:
                command += ["--material", material or "petg"]
            run_slicer([*command, str(output), *map(str, inputs)], scratch)
            plates = read_colour_set(output)
            source = ("sliced using design print settings" if settings
                      else f"sliced using the configured printer and {material or 'PETG'} profile")
        if not complete(plates):
            raise ValueError("The slicer did not produce complete time and filament estimates.")
        return source, plates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="+", type=Path)
    parser.add_argument("--material", choices=MATERIAL, help="profile for raw geometry; defaults to PETG")
    parser.add_argument("--settings", type=Path, help="Elkana print settings JSON for raw geometry")
    args = parser.parse_args()
    models = [model.expanduser().resolve() for model in args.models]
    for model in models:
        if not model.is_file():
            parser.error(f"model file not found: {model}")
        if model.suffix.lower() not in GEOMETRY_FORMATS | {".3mf"}:
            parser.error(f"unsupported model format: {model.suffix}; export a printable 3MF or STL")
    if len(models) > 1 and any(model.suffix.lower() == ".3mf" for model in models):
        parser.error("estimate separate 3MF projects individually to preserve their settings")
    try:
        settings = args.settings.expanduser().resolve() if args.settings else None
        source, plates = estimate(models, args.material, settings)
    except (ValueError, OSError, zipfile.BadZipFile) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps({"source": source, "models": [str(model) for model in models], "plates": plates}, indent=2))


if __name__ == "__main__":
    main()
