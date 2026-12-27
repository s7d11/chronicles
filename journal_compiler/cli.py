"""CLI entrypoint: `python3 -m journal_compiler.cli [--compile] [--skip-pdf] [--sync-site]`."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from journal_compiler.application.builder import build_compendium
from journal_compiler.application.journal_binder import bind_complete_journal
from journal_compiler.application.volume_builder import build_edition_papers


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile The Sebeni Chronicle into IJCAI-27 journal publications")
    parser.add_argument("--repo-root", default=".", help="Path to chronicles repository root")
    parser.add_argument("--compile", action="store_true", help="Run pdflatex + bibtex compilation")
    parser.add_argument("--skip-pdf", action="store_true", help="Generate .tex/.dat assets only (skip pdflatex)")
    parser.add_argument("--sync-site", action="store_true", help="Copy PDF and JSON summary to site/")
    parser.add_argument("--no-download", action="store_true", help="Do not download IJCAI-27 kit if missing")
    parser.add_argument("--all-editions", action="store_true", help="Generate standalone IJCAI-27 paper per edition")
    parser.add_argument("--bind-journal", action="store_true", help="Bind all compiled standalone PDFs into one complete journal PDF")
    parser.add_argument("--volume", choices=["vol-01", "vol-02", "vol-03"], help="Restrict standalone papers to one volume")
    parser.add_argument("--edition", help="Generate/compile a single standalone edition paper (e.g. vol-03-no-01)")
    args = parser.parse_args()

    do_compile = args.compile and not args.skip_pdf
    root = Path(args.repo_root).resolve()

    if args.all_editions or args.volume or args.edition:
        result = build_edition_papers(
            root,
            compile_pdf=do_compile,
            sync_site=args.sync_site,
            volume_filter=args.volume,
            edition_filter=args.edition,
        )
        if args.bind_journal and do_compile and result["all_ok"]:
            result["complete_journal"] = bind_complete_journal(root, sync_site=args.sync_site)
        print(json.dumps(result, indent=2))
        if do_compile and not result["all_ok"]:
            sys.exit(1)
        return

    if args.bind_journal:
        result = bind_complete_journal(root, sync_site=args.sync_site)
        print(json.dumps(result, indent=2))
        if not result["compiled_ok"]:
            sys.exit(1)
        return

    result = build_compendium(
        root,
        compile_pdf=do_compile,
        sync_site=args.sync_site,
        allow_kit_download=not args.no_download,
    )
    print(json.dumps(result, indent=2))
    if do_compile and not result["pdf_compiled"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
