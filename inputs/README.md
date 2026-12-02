# Approved Inputs

Place only the artifacts that are authorized for analysis in this folder. Use
subfolders for projects, for example:

```text
inputs/customer-onboarding/
```

Accepted inputs include documents, spreadsheets, presentations, CSV, Markdown,
source repositories, OpenAPI specifications, schemas, Kubernetes or Terraform
files, diagrams, images, exported tickets, and copied URLs in a text file.

Before analysis, identify:

- the business goal;
- the project or system name;
- in-scope and out-of-scope material;
- artifact owner and approximate date;
- any redactions or confidentiality limits;
- whether external URLs may be opened.

Do not place passwords, tokens, private keys, payment data, or unrelated
personal/customer data here. Raw inputs remain source evidence; extracted
enterprise understanding belongs in `knowledge/` and durable decisions belong
in `memory/`.

After adding artifacts, start the provider CLI and request:

```text
Analyze inputs/customer-onboarding. Begin with discovery only. Inventory the
artifacts, identify blocking gaps, extract enterprise understanding, and do not
design or generate code yet.
```

For an industry trend:

```text
Research current autonomous [domain] architecture trends for the last 12
months. Load industry-research, request URL access only if needed, cite dated
sources, separate evidence from recommendation, and assess fit for this
project.
```
