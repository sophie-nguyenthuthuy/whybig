import io
import json
import tarfile

import pytest


def make_layer_tar(files):
    """files: {path: bytes} -> tar bytes"""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for name, data in files.items():
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            t.addfile(ti, io.BytesIO(data))
    return buf.getvalue()


@pytest.fixture
def make_docker_tar(tmp_path):
    """Build a fake `docker save` tarball from a list of layer dicts."""

    def _make(layers, name="img.tar"):
        layer_blobs = [make_layer_tar(l) for l in layers]
        manifest = [{
            "Config": "cfg.json",
            "RepoTags": ["test:latest"],
            "Layers": [f"l{i}/layer.tar" for i in range(len(layers))],
        }]
        cfg = {"history": [{"created_by": f"RUN step{i}"} for i in range(len(layers))]}
        path = tmp_path / name
        with tarfile.open(path, "w") as t:
            for fname, data in [
                ("manifest.json", json.dumps(manifest).encode()),
                ("cfg.json", json.dumps(cfg).encode()),
            ] + [(f"l{i}/layer.tar", b) for i, b in enumerate(layer_blobs)]:
                ti = tarfile.TarInfo(fname)
                ti.size = len(data)
                t.addfile(ti, io.BytesIO(data))
        return path

    return _make
