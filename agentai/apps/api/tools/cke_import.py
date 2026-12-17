"""Create a reviewed catalog candidate, without network, application DB or AI."""
import argparse
from pathlib import Path

from app.cke.catalog import load_catalog
from app.cke.importing import merge_catalog, write_candidate


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--pdf-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = merge_catalog(load_catalog(args.base), load_catalog(args.manifest), args.pdf_dir)
        write_candidate(result, args.output)
    except (OSError, ValueError):
        print("IMPORT CKE FAILED: check metadata, PDF fingerprints and a new output path.")
        raise SystemExit(1) from None
    print(f"IMPORT CKE OK: {len(result.records)} versioned records; review candidate in Git before release.")


if __name__ == "__main__":
    main()
