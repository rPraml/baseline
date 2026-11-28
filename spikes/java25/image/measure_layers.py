#!/usr/bin/env python3
"""Estimate registry layer bytes from a single-image trusted local Docker save archive."""

import hashlib
import json
from pathlib import Path
import sys
import tarfile
import zlib


def estimate(archive):
    with tarfile.open(archive, mode="r:") as tar:
        [manifest] = json.load(tar.extractfile("manifest.json"))
        config = tar.extractfile(manifest["Config"]).read()
        config_id = hashlib.sha256(config).hexdigest()
        layers = json.loads(config)["rootfs"]["diff_ids"]
        result = []
        for path, diff_id in zip(manifest["Layers"], layers, strict=True):
            compressor = zlib.compressobj(level=6, wbits=31)
            digest = hashlib.sha256()
            count = 0
            member = tar.getmember(path)
            with tar.extractfile(member) as layer:
                for block in iter(lambda: layer.read(4 * 1024 * 1024), b""):
                    digest.update(block)
                    count += len(compressor.compress(block))
            if "sha256:" + digest.hexdigest() != diff_id:
                raise ValueError("Expected uncompressed Docker layer matching its diff ID")
            count += len(compressor.flush())
            result.append({"diff_id": diff_id, "tar_bytes": member.size, "gzip_bytes": count})
        return {"image_config": "sha256:" + config_id, "layers": result,
                "estimated_gzip_layer_bytes": sum(item["gzip_bytes"] for item in result)}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: measure_layers.py <uncompressed Docker save archive>")
    print(json.dumps(estimate(Path(sys.argv[1])), indent=2))
