Historical paper-preparation instructions.

Copy scripts/prepare_papers.py, data/papers/ and logs/preparation/ into the existing SciAudit repository (merge directories). Do not replace the official schema.
To reproduce with the supplied PDFs in papers/:
  python -m pip install pymupdf==1.26.7 jsonschema
  python scripts/prepare_papers.py
The script checks the original repository's paper.schema.json. All 61 pages, 36 numbered tables, and table captions were extracted, with spot checks on the PDF originals. Table areas are configured for these specific PDF versions, and row layout is based on coordinates, not inferred scientific data. Some merged cells, charts, formulae, and multi-column section assignments may require manual correction. The complete visual content of charts is not reconstructed; embedded text and captions are retained. Do not change bid values once manual annotation starts; re-run and inspect before freezing. Verify distribution rights before publishing extracted full texts; the script alone can reproduce them locally. No claims or annotations were generated. No LLM used for extraction or labeling.
