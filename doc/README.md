# InfraFrontier documentation

Open [Introduction](index.html), [Design](InfraFrontier.html), [User manual](user-manual.html) or [Implementation status](implementation-status.html). Keep the repository layout intact so examples and evidence links work offline.

## Maintaining the documents

| Published page | Edit these sources |
|---|---|
| [Introduction](index.html) | [Introduction source](introduction.md) |
| [Design](InfraFrontier.html) | Edit both language sections directly in the existing HTML. Preserve the section IDs. |
| [User manual](user-manual.html) | [Setup and pilot](user-manual.md) followed by [managed engineering](managed-workflow.md) |
| [Implementation status](implementation-status.html) | [Status source](implementation-status.md). Recheck the evidence and test counts after implementation changes. |

Run from the repository root in a virtual environment. Mistune is only required to rebuild the HTML pages.

```sh
python3 -m pip install mistune==3.2.0
python3 doc/build.py
python3 doc/build.py --check
```

The builder renders the three Markdown-based pages, checks local links and detects stale output. The design guide keeps its language switcher, examples and interactive decision exercise.
