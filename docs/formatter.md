# IntelliJ formatter

The canonical [IntelliJ code style](../spikes/java25/style/baseline-java.xml) is checked with the unmodified official JetBrains Qodana JVM Community image. The launcher pins a multi-platform index digest and selects Linux/amd64; [Renovate](../.github/renovate.json) proposes updates. Check without forwarding secrets, access tokens, the Docker socket or the checkout itself. Only staged Git-indexed Java and XML and the style XML are mounted read-only; the runtime has no network, runs as a non-root UID with no added privileges or capabilities, and writes only to bounded ephemeral mounts. Registry access is needed only to provision the image.

The owner accepts the licensing and security considerations for direct use of the bundled formatter (PR #25). CI runs it without a separate approval gate. Do not republish or modify the image or infer redistribution rights.

In a trusted local checkout:

```sh
spikes/java25/qodana/format pull
python3 -B scripts/format.py check
python3 -B scripts/format.py write  # optional; inspect the diff, particularly XML whitespace
```

The dry check rejects mismatches and tool errors; Checkstyle handles rules the CLI misses. On digest updates, verify clean input, a rejected formatting change and unchanged source bytes. The earlier [image probe](../spikes/java25/qodana/README.md) is historical compatibility evidence. Image CVE findings are informational under #24 because this is isolated development tooling. That is neither zero risk nor a waiver for shipped artifacts.
