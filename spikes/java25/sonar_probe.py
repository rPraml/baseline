"""Disposable loopback SonarQube Community Build spike (never use against a shared server)."""

import base64
import json
import secrets
import subprocess
import time
from urllib.parse import urlencode
from urllib.request import ProxyHandler, Request, build_opener

from probe import LINT_DIAGNOSTIC, copy_fixture, require

IMAGE = "sonarqube@sha256:7b2296713a92b8ea0dd7a083a25faadc59376c9a1e6daf2744a89711c54ea1ba"
SCANNER = "org.sonarsource.scanner.maven:sonar-maven-plugin:5.9.0.7382:sonar"
VERSION = "26.11.0.134175"
PROJECT = "baseline-issue-1"


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=180).strip()


def verify_sonar(output, build, java_home):
    # Use a generated name so a failed/timed-out docker run can still be cleaned up.
    container = f"baseline-java25-{secrets.token_hex(8)}"
    print(f"Starting disposable container {container}", flush=True)
    started = False
    try:
        docker("run", "--detach", "--name", container, "--publish", "127.0.0.1::9000", "-e", "SONAR_TELEMETRY_ENABLE=false",
               "--tmpfs", "/opt/sonarqube/data:rw,uid=1000,gid=0,size=1g", IMAGE)
        started = True
        address = docker("port", container, "9000/tcp")
        require(address.startswith("127.0.0.1:"), "Expected exactly one loopback binding")
        base = f"http://{address}"
        opener = build_opener(ProxyHandler({}))

        def api(path, data=None, auth=None):
            headers = {} if auth is None else {"Authorization": auth}
            body = None if data is None else urlencode(data).encode()
            with opener.open(Request(base + path, data=body, headers=headers), timeout=5) as response:
                return json.loads(response.read() or b"null")

        def basic(password):
            return "Basic " + base64.b64encode(f"admin:{password}".encode()).decode()

        start = time.monotonic()
        for _ in range(90):
            try:
                status = api("/api/system/status")
                if status["status"] == "UP":
                    break
            except OSError:
                pass
            time.sleep(2)
        else:
            raise RuntimeError("Disposable SonarQube did not become UP")
        require(status["version"] == VERSION, "Unexpected server version")
        print(f"SonarQube {VERSION}: UP in {time.monotonic() - start:.2f}s", flush=True)
        # Guarantee each character class expected by the server's password policy.
        password = secrets.token_urlsafe(32) + "Aa0!"
        api("/api/users/change_password", {"login": "admin", "previousPassword": "admin", "password": password}, basic("admin"))
        admin = basic(password)
        api("/api/projects/create", {"project": PROJECT, "name": PROJECT}, admin)
        token = api("/api/user_tokens/generate", {"name": "issue-1-local-probe", "projectKey": PROJECT,
                                                "type": "PROJECT_ANALYSIS_TOKEN"}, admin)["token"]
        env = {"SONAR_HOST_URL": base, "SONAR_TOKEN": token, "SONAR_USER_HOME": str(output / "sonar-cache")}
        work = copy_fixture(output, "sonar-java")
        build("sonar-build-diagnostic", work, LINT_DIAGNOSTIC, "clean", "verify",
              markers=("All coverage checks have been met.",))
        scan = [SCANNER, f"-Dsonar.projectKey={PROJECT}", f"-Dsonar.java.jdkHome={java_home}",
                "-Dsonar.qualitygate.wait=true", "-Dsonar.qualitygate.timeout=90"]
        scan_log = build("sonar-main-diagnostic", work, *scan, extra_env=env,
                         markers=("Configured Java source version (sonar.java.source): 25", "Sensor JavaSensor",
                                  "Importing 1 report(s)", "QUALITY GATE STATUS: PASSED"))
        require("Unable to parse source file" not in scan_log, "SonarJava encountered a parser error")
        metrics = api(f"/api/measures/component?component={PROJECT}&metricKeys=coverage,line_coverage,branch_coverage,new_coverage",
                      auth=admin)
        measured = {m["metric"]: m.get("value", m.get("period")) for m in metrics["component"]["measures"]}
        gate = api("/api/qualitygates/show?name=Sonar%20way", auth=admin)
        conditions = {condition["metric"]: condition["error"] for condition in gate["conditions"]}
        require(all(float(measured.get(metric, 0)) == 100 for metric in ("line_coverage", "branch_coverage")),
                "Sonar did not import fixture line and branch coverage")
        require("new_coverage" not in measured, "Unexpected new-code measurement on first analysis")
        require(conditions.get("new_coverage") == "80", "Unexpected stock gate new-coverage threshold")
        evidence = {"measures": measured, "stock_gate_thresholds": conditions}
        (output / "sonar-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        build("sonar-pr-unsupported", work, *scan, "-Dsonar.pullrequest.key=1", "-Dsonar.pullrequest.branch=probe",
              "-Dsonar.pullrequest.base=main", status=1, markers=("Developer Edition", "sonar.pullrequest"), extra_env=env)
        docker("stop", "-t", "10", container)
        build("sonar-outage", work, *scan, status=1, markers=("Failed to query server version",), extra_env=env)
    finally:
        try:
            if started:
                with (output / "sonar-server.log").open("wb") as log:
                    subprocess.run(["docker", "logs", container], stdout=log, stderr=subprocess.STDOUT, timeout=30, check=True)
        except (OSError, subprocess.SubprocessError) as error:
            print(f"Could not capture logs for {container}: {error}", flush=True)
        finally:
            removal = subprocess.run(["docker", "rm", "--force", "--volumes", container],
                                     capture_output=True, text=True, timeout=30)
            if removal.returncode and (started or "No such container" not in removal.stderr):
                raise RuntimeError(f"Could not remove {container}: {removal.stderr.strip()}")
