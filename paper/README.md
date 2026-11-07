# Paper (EACL 2027 SRW, anonymous review version)

Files: `main.tex`, `references.bib`, and `submission.pdf`, the PDF as submitted on 2026-11-07
(`main.tex` matches it).

**Option 1 (Overleaf).** Open the official ACL Overleaf template, replace its `.tex` with `main.tex`, add `references.bib`.

**Option 2 (local).** Download `acl.sty` and `acl_natbib.bst` from https://github.com/acl-org/acl-style-files into this folder, then:

    pdflatex main && bibtex main && pdflatex main && pdflatex main

The class is `\documentclass[11pt]{article}` with `\usepackage[review]{acl}` (anonymous, line numbers on); the
paper also uses `pgfplots`, `adjustbox` and `float`, all standard on Overleaf and TeX Live.
`references.bib` has full metadata, verified 2026-11-06 against arXiv, ACL Anthology, Crossref, Zenodo and LessWrong.
The main text must fit 8 pages (references, Limitations and appendix are outside the limit).
The paper is anonymised: no author names, affiliations or links to this repository. For review, share code through an anonymised mirror (e.g. anonymous.4open.science), not this repo.
