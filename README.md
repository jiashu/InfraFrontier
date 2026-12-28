# InfraFrontier

InfraFrontier plans AI infrastructure work, runs scoped tasks in Git worktrees and connects acceptance decisions to test evidence.

## Documentation

[Open the documentation set](doc/index.html) in a browser. The HTML pages work offline with the repository checked out.

| Document | Use it to |
|---|---|
| [Introduction](doc/index.html) | Choose between planning and managed engineering. |
| [Design](doc/InfraFrontier.html) · English / 中文 | Explore architecture, engineering decisions, protocol design and rollout proposals. |
| [User manual](doc/user-manual.html) | Install the CLI, run examples, manage tasks and recover interrupted work. |
| [Implementation status](doc/implementation-status.html) | Check local coverage, limitations and external dependencies. |

## Try it

[Inspect the simulated Kanban](examples/transfer/reports/index.html#kanban) or run a local engineering cycle. Use Python 3.10+, Git and a virtual environment on macOS or Linux. Choose a new output directory.

```sh
python3 -m pip install -r requirements.txt
python3 examples/reference/demo.py /tmp/infrafrontier-example
```

The example prints a dashboard path. It runs real local checks and simulates the reviewer and release roles. It never deploys.

## Contribute

Run `make test simulator-test` to verify the harness. See [maintaining the documents](doc/README.md) for the source files and rebuild command.
