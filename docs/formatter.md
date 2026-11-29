# IntelliJ formatter

The canonical [IntelliJ code style](../spikes/java25/style/baseline-java.xml) is checked with the unmodified official JetBrains Qodana JVM Community image. The launcher pins a multi-platform index digest and selects Linux/amd64; [Renovate](../.github/renovate.json) proposes updates. Check without forwarding secrets, access tokens, the Docker socket or the checkout itself. Only staged Git-indexed Java and XML and the style XML are mounted read-only; the runtime has no network, runs as a non-root UID with no added privileges or capabilities, and writes only to bounded ephemeral mounts. Registry access is needed only to provision the image.

**Owner confirmation required before enabling hosted execution.** An independent check found that the [Community Linters Agreement](https://www.jetbrains.com/legal/docs/agreements/qodana/community-linters/) (§§2.6–2.7, 3.2, 4.2) grants conditional use for reviews/reports without activation. It does not explicitly address calling the bundled IDE's `format.sh` directly, including formatter-only checks or writes on a hosted runner. The [Qodana deployment guide](https://www.jetbrains.com/help/qodana/deploy-qodana.html) documents the image as a linter; the [IntelliJ CLI documentation](https://www.jetbrains.com/help/idea/command-line-formatter.html) documents the CLI but does not make its Qodana image path a supported interface. This is not Qodana's paid Quick-Fix feature. Seek vendor confirmation for direct use, runner placement, and the current-version requirement (§3.1) with digest pinning; then set `BASELINE_QODANA_APPROVED=true`. Until then the reviewed required check **fails**, not skips. A PR can edit its own workflow, so the owner must review the formatter workflow and launcher before authorizing external runs during the hold. Do not republish or modify the image or infer redistribution rights.

Once direct use is confirmed, in a trusted local checkout:

```sh
spikes/java25/qodana/format pull
python3 -B scripts/format.py check
python3 -B scripts/format.py write  # optional; inspect the diff, particularly XML whitespace
```

The dry check rejects mismatches and tool errors; Checkstyle handles rules the CLI misses. On digest updates, verify clean input, a rejected formatting change and unchanged source bytes. The earlier [image probe](../spikes/java25/qodana/README.md) is historical compatibility evidence. Image CVE findings are informational under #24 because this is isolated development tooling. That is neither zero risk nor a waiver for shipped artifacts.
