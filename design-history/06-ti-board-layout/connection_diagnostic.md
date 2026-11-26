# Mac connection diagnosis — November 24, 2026

The Mac and its project folder were intact. The immediate cause of the missing folder/tools was a change in the active execution connection.

1. The Mac execution connection reported `exec-server transport disconnected` and later `Transport closed`; that environment became unavailable.
2. The selected execution environment changed to a Debian Linux workspace under `/workspace/scratch/5a233f9ac653`. That environment did not mount `/Users/hoangpham/Documents/KiCad/scratch/buck_2kw`, and the Mac LTspice and Node tool namespaces were not exposed. The available Linux KiCad was version 9.0.2.
3. The original Mac environment was selected again. Both terminal and Node probes returned `Darwin`, the original project directory was readable, and KiCad reported 10.0.3. The LTspice server reported its Mac executable available, the expected project allowed path, and an empty diagnostics list. The uncommitted board and routing scripts were still present.

This establishes an execution-environment binding problem, rather than evidence of project deletion or a KiCad/LTspice configuration failure. The underlying trigger for the Mac disconnection or environment-selection change is not visible in these checks. No simulator configuration or filesystem permission change was needed to restore access.

The incomplete Linux recovery did not change the GitHub repository or the Mac checkout. Engineering work resumed on the original Mac files. Future reconnect checks should verify the host, absolute project path and tool capabilities before starting recovery or changing configuration.
