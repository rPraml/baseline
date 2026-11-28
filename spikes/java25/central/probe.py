#!/usr/bin/env python3
"""Maven 4 -> verified bytes -> Central-shaped ZIP -> loopback only."""

import argparse
import base64
from contextlib import contextmanager
from email import policy
from email.parser import BytesParser
from hashlib import new as hash_new
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from threading import Thread
from time import perf_counter
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import uuid4
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile, ZipInfo


HERE = Path(__file__).resolve().parent
CACHE = Path.home() / ".cache/baseline-spike"
MAVEN = CACHE / "apache-maven-4.0.0-rc-7"
JDK = CACHE / "zulu25.38.201-ca-jdk25.0.5.1-linux_x64"
GAV = ("example.invalid.baseline", "central-loopback", "1.0.0")
STEM = f"{GAV[1]}-{GAV[2]}"
LAYOUT = f"{GAV[0].replace('.', '/')}/{GAV[1]}/{GAV[2]}"
PRIMARY = tuple(f"{LAYOUT}/{STEM}{suffix}" for suffix in (".jar", "-sources.jar", "-javadoc.jar", ".pom"))
CHECKSUMS = ("md5", "sha1", "sha256")
SIGNATURE_STUB = b"NOT AN OPENPGP SIGNATURE - LOOPBACK FIXTURE ONLY\n"
HOST = "127.0.0.1"
UPLOAD = "/api/v1/publisher/upload"
MODE = "USER_MANAGED"
NAME = "central-loopback"
# Fixed wire-format sentinel, not derived from credentials or accepted by a real service.
AUTH = "Bearer " + base64.b64encode(b"synthetic-loopback:NOT-A-TOKEN").decode("ascii")
LIMIT = 2 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data, algorithm="sha256"):
    # MD5/SHA-1 are Portal sidecars only; the independent baseline uses SHA-256.
    return hash_new(algorithm, data, usedforsecurity=algorithm == "sha256").hexdigest()


def build(work, repository, offline):
    fixture = work / "fixture"
    shutil.copytree(HERE / "fixture" / "src", fixture / "src")
    shutil.copyfile(HERE / "fixture" / "pom.xml", fixture / "pom.xml")
    settings = work / "settings.xml"
    settings.write_text("<settings/>\n", encoding="utf-8")
    toolchains = work / "toolchains.xml"
    toolchains.write_text("<toolchains/>\n", encoding="utf-8")
    env = {"HOME": str(work), "JAVA_HOME": str(JDK), "PATH": f"{JDK}/bin:/usr/bin:/bin",
           "LANG": "C.UTF-8", "TZ": "UTC", "MAVEN_SKIP_RC": "true"}
    command = [str(MAVEN / "bin/mvn"), "-B", "-ntp", "-V", "-C", "-s", str(settings),
               "-is", str(settings), "-ps", str(settings), "-t", str(toolchains), "-it", str(toolchains),
               f"-Duser.home={work}", f"-Dmaven.repo.local={repository}"]
    if offline:
        command.append("--offline")
    log = work / "maven.log"
    start = perf_counter()
    with log.open("wb") as output:
        result = subprocess.run(command + ["clean", "install"], cwd=fixture, env=env,
                                stdout=output, stderr=subprocess.STDOUT, timeout=180)
    print(f"Maven clean install (includes verify): {perf_counter() - start:.3f} s")
    require(result.returncode == 0, f"Maven failed; see {log}")
    build_log = log.read_text(encoding="utf-8")
    require("Apache Maven 4.0.0-rc-7 " in build_log and "Java version: 25.0.5.1," in build_log,
            "unexpected Maven/JDK version")
    report = ET.parse(fixture / "target/surefire-reports/TEST-example.baseline.AnswerTest.xml").getroot()
    require(tuple(report.get(k) for k in ("tests", "failures", "errors", "skipped")) == ("1", "0", "0", "0"),
            "fixture test did not pass")
    artifacts = {path: (repository / path).read_bytes() for path in PRIMARY}
    for path in PRIMARY[:-1]:
        require(artifacts[path] == (fixture / "target" / Path(path).name).read_bytes(),
                f"target and installed JAR differ: {path}")
    pom_path = repository / PRIMARY[-1]
    require(re.search(r"Installing .*?/target/consumer-[^/\s]+\.pom to " + re.escape(str(pom_path)), build_log),
            "no consumer POM install in this invocation")
    pom = ET.fromstring(artifacts[PRIMARY[-1]])
    ns = {"": "http://maven.apache.org/POM/4.0.0"}
    require(tuple(pom.findtext(tag, namespaces=ns) for tag in ("modelVersion", "groupId", "artifactId", "version"))
            == ("4.0.0", *GAV), "unexpected consumer POM model or GAV")
    for tag in ("name", "description", "url", "licenses/license/name", "licenses/license/url",
                "developers/developer/name", "scm/url", "scm/connection", "scm/developerConnection"):
        require(pom.findtext(tag, namespaces=ns), f"missing POM metadata: {tag}")
    with ZipFile(io.BytesIO(artifacts[PRIMARY[0]])) as jar:
        member = "example/baseline/Answer.class"
        class_bytes = jar.read(member)
        require(class_bytes[:8] == bytes.fromhex("cafebabe00000045"), "expected Java 25 non-preview bytecode")
        require(class_bytes == (fixture / "target/classes" / member).read_bytes(), "packaged class differs")
    for index, member in ((1, "example/baseline/Answer.java"), (2, "example/baseline/Answer.html")):
        with ZipFile(io.BytesIO(artifacts[PRIMARY[index]])) as jar:
            require(jar.read(member), f"empty attachment member: {member}")
    return artifacts


def sidecars(data):
    return {f".{alg}": digest(data, alg).encode("ascii") for alg in CHECKSUMS} | {".asc": SIGNATURE_STUB}


def package(entries):
    output = io.BytesIO()
    with ZipFile(output, "w") as archive:
        for path, data in sorted(entries.items()):
            # Fixed ordering, metadata and no compression variability in this small fixture.
            archive.writestr(ZipInfo(path, (2025, 1, 1, 0, 0, 0)), data)
    return output.getvalue()


def validate_bundle(bundle, verified):
    with ZipFile(io.BytesIO(bundle)) as archive:
        names = archive.namelist()
        expected = {path + suffix for path in PRIMARY for suffix in ("", ".asc", *(f".{a}" for a in CHECKSUMS))}
        require(len(names) == len(expected) and set(names) == expected, "archive entries differ")
        require(sum(info.file_size for info in archive.infolist()) <= LIMIT, "archive too large")
        for path in PRIMARY:
            data = archive.read(path)
            for suffix, expected_bytes in sidecars(data).items():
                require(archive.read(path + suffix) == expected_bytes, f"sidecar mismatch: {path}{suffix}")
            require(digest(data) == verified[path], f"verified SHA-256 mismatch: {path}")


@contextmanager
def receiver(verified):
    received = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass  # Do not emit HTTP headers or payloads.

        def reply(self, status, message):
            payload = message.encode("ascii")
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=UTF-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_POST(self):
            self.connection.settimeout(5)
            url = urlsplit(self.path)
            if url.path != UPLOAD:
                self.reply(404, "upload route only")
                return
            if self.headers.get_all("Authorization") != [AUTH]:
                self.reply(401, "expected synthetic Bearer header")
                return
            if parse_qs(url.query, keep_blank_values=True) != {"name": [NAME], "publishingType": [MODE]}:
                self.reply(400, "explicit USER_MANAGED required")
                return
            try:
                content_type = self.headers.get("Content-Type", "")
                length = int(self.headers.get("Content-Length", "0"))
                require(0 < length <= LIMIT, "invalid request length")
                body = self.rfile.read(length)
                mime = BytesParser(policy=policy.default).parsebytes(
                    b"Content-Type: " + content_type.encode("ascii") + b"\r\n\r\n" + body)
                require(mime.get_content_type() == "multipart/form-data" and not mime.defects, "invalid multipart")
                parts = list(mime.iter_parts())
                require(len(parts) == 1, "expected one bundle part")
                part = parts[0]
                require(part.get_content_disposition() == "form-data"
                        and part.get_param("name", header="Content-Disposition") == "bundle"
                        and part.get_filename() == "central-bundle.zip"
                        and part.get_content_type() == "application/octet-stream", "invalid bundle part")
                bundle = part.get_payload(decode=True)
            except (ValueError, TimeoutError) as exc:
                self.reply(400, str(exc))
                return
            try:
                validate_bundle(bundle, verified)
            except (BadZipFile, ValueError) as exc:
                self.reply(422, str(exc))
                return
            received.append(digest(bundle))
            self.reply(201, str(uuid4()))  # Synthetic deployment ID; no status/publish route.

    with HTTPServer((HOST, 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        thread.start()
        try:
            yield server.server_port, received
        finally:
            server.shutdown()
            thread.join()


def post(port, bundle, params, part_name="bundle"):
    # Test transport: literal loopback, no endpoint input, proxies, redirects or retries.
    boundary = "baseline-" + uuid4().hex
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="{part_name}"; '
            'filename="central-bundle.zip"\r\nContent-Type: application/octet-stream\r\n\r\n').encode("ascii")
    body += bundle + f"\r\n--{boundary}--\r\n".encode("ascii")
    client = HTTPConnection(HOST, port, timeout=5)
    try:
        client.request("POST", f"{UPLOAD}?{urlencode(params)}", body, {
            "Authorization": AUTH, "Content-Type": f"multipart/form-data; boundary={boundary}",
        })
        response = client.getresponse()
        return response.status, response.headers.get_content_type(), response.read().decode("ascii")
    finally:
        client.close()


def exercise(bundle, entries, verified):
    params = [("name", NAME), ("publishingType", MODE)]
    jar = PRIMARY[0]
    changed = entries[jar] + b"changed after verification"
    stale = entries | {jar: changed}
    rewritten = stale | {jar + suffix: data for suffix, data in sidecars(changed).items()}
    missing = {path: data for path, data in entries.items() if path != jar + ".asc"}
    with receiver(verified) as (port, received):
        start = perf_counter()
        status, content_type, deployment_id = post(port, bundle, params)
        require((status, content_type) == (201, "text/plain") and re.fullmatch(
            r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", deployment_id),
            "expected 201 and a plain-text deployment ID")
        require(received == [digest(bundle)], "receiver did not accept the exact ZIP bytes")
        print(f"Loopback POST + validation: {perf_counter() - start:.3f} s (201, synthetic ID)")
        cases = (
            ("stale checksum", package(stale), params, "bundle", 422, "sidecar mismatch:"),
            ("regenerated checksums", package(rewritten), params, "bundle", 422, "verified SHA-256 mismatch:"),
            ("missing signature slot", package(missing), params, "bundle", 422, "archive entries differ"),
            ("AUTOMATIC", bundle, [("name", NAME), ("publishingType", "AUTOMATIC")], "bundle", 400,
             "explicit USER_MANAGED required"),
            ("omitted mode", bundle, params[:1], "bundle", 400, "explicit USER_MANAGED required"),
            ("duplicate mode", bundle, params + [("publishingType", "AUTOMATIC")], "bundle", 400,
             "explicit USER_MANAGED required"),
            ("wrong part name", bundle, params, "not-bundle", 400, "invalid bundle part"),
        )
        for label, payload, query, part_name, expected, message in cases:
            status, _, detail = post(port, payload, query, part_name)
            require(status == expected and detail.startswith(message), f"{label}: unexpected {status} {detail}")
            print(f"Rejected {label}: {status} {detail}")
        require(received == [digest(bundle)], "a negative request was accepted")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="use the populated Maven dependency cache only")
    args = parser.parse_args()
    root = CACHE / "central-round9"
    root.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=root))
    print(f"Evidence: {work}", flush=True)
    artifacts = build(work, root / "repository", args.offline)
    start = perf_counter()
    verified = {path: digest(data) for path, data in artifacts.items()}
    (work / "verified-sha256.json").write_text(json.dumps(verified, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    entries = artifacts | {path + suffix: sidecar for path, data in artifacts.items()
                           for suffix, sidecar in sidecars(data).items()}
    bundle_path = work / "central-bundle.zip"
    bundle_path.write_bytes(package(entries))
    bundle = bundle_path.read_bytes()
    require(bundle == package(entries), "ZIP packaging is not deterministic")
    validate_bundle(bundle, verified)
    print(f"Manifest + ZIP + preflight: {perf_counter() - start:.3f} s; {len(bundle)} bytes; SHA-256 {digest(bundle)}")
    exercise(bundle, entries, verified)
    print("PASS (loopback only; not a publishable bundle)")


if __name__ == "__main__":
    main()
