# AGENTS.md — arcbos.com

Public website of Shanghai ARCBOS Systems Ltd. at https://arcbos.com: plain static HTML, served by GitHub Pages from the root of `main`. A merge to `main` changes the live site. [README.md](README.md) has the workflow.

## Authority

Standing engineering authority: routine R0–R2 work (wording fixes, layout, links, pictures, build and check tooling) proceeds without asking. Only R3 decisions go to the Owner:

- product claims, prices, status dates and commitments to customers
- company details (name, address, contact)
- the domain, DNS or the repository's visibility

## Rules

- Edit `_src/en.json` and `_src/zh.json` together; both languages state the same facts.
- Then run `python3 _tools/build.py` and `python3 _tools/check.py`, and commit the source and the generated pages together. Never edit the generated pages by hand.
- This repository is public. Commit no internal notes, customer data, personal details or secrets, and keep them out of commit messages and branch names.
