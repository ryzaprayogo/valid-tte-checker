#!/usr/bin/env python3
"""Inspect embedded digital signatures in PDF files."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path


def inspect_pdf(path: Path) -> tuple[int, list[dict[str, object]]]:
    from pyhanko.pdf_utils.reader import PdfFileReader
    from pyhanko.sign.validation import validate_pdf_signature
    from pyhanko_certvalidator import ValidationContext

    try:
        with path.open("rb") as stream:
            reader = PdfFileReader(stream)
            signatures = reader.embedded_signatures
            results = []
            for sig in signatures:
                status = validate_pdf_signature(
                    sig, signer_validation_context=ValidationContext(
                        trust_roots=[], allow_fetching=False
                    )
                )
                cert = sig.signer_cert
                results.append({
                    "field": str(sig.field_name),
                    "signer": cert.subject.human_friendly if cert else "Tidak diketahui",
                    "signed_at": str(sig.self_reported_timestamp) if sig.self_reported_timestamp else "Tidak tersedia",
                    "format": f"PDF CMS ({sig.sig_object['/SubFilter']})",
                    "digest": str(sig.md_algorithm) if sig.md_algorithm else "Tidak diketahui",
                    "integrity": bool(status.intact),
                    "cryptographic_validity": bool(status.valid),
                    "certificate_trusted": bool(status.trusted),
                    "coverage": str(status.coverage),
                    "summary": str(status.summary()),
                })
            return 0, results
    except Exception as exc:  # malformed, encrypted, or unsupported PDFs
        print(f"Gagal membaca PDF: {exc}", file=sys.stderr)
        return 2, []


def main() -> int:
    parser = argparse.ArgumentParser(description="Periksa tanda tangan elektronik tertanam pada PDF.")
    parser.add_argument("files", type=Path, nargs="+", help="satu atau beberapa file PDF")
    parser.add_argument("--json", action="store_true", help="keluarkan hasil sebagai JSON")
    args = parser.parse_args()
    results = []
    for path in args.files:
        if not path.is_file():
            results.append({"file": str(path), "error": "File tidak ditemukan."})
        elif path.suffix.lower() != ".pdf":
            results.append({"file": str(path), "error": "Format belum didukung. Saat ini hanya PDF."})
        else:
            code, signatures = inspect_pdf(path)
            if code:
                results.append({"file": str(path), "error": "Gagal membaca PDF."})
            else:
                results.append({"file": str(path), "signature_found": bool(signatures),
                                "signature_count": len(signatures), "signatures": signatures})
    has_errors = any("error" in result for result in results)
    has_unsigned = any(result.get("signature_found") is False for result in results)
    if args.json:
        print(json.dumps({
            "results": results,
            "note": "Waktu berasal dari klaim dokumen; sertifikat tepercaya memerlukan trust store. Bukan penetapan legalitas atau status PSrE.",
        }, ensure_ascii=False, indent=2))
        return 2 if has_errors else (1 if has_unsigned else 0)
    for result in results:
        print(f"\n📄 {result['file']}")
        if "error" in result:
            print(f"Gagal: {result['error']}")
            continue
        signatures = result["signatures"]
        if not signatures:
            print("Tanda tangan tertanam: tidak ditemukan")
            continue
        print(f"Tanda tangan tertanam: ditemukan ({len(signatures)})")
        for index, item in enumerate(signatures, 1):
            print(f"\nTanda tangan #{index}")
            for label, key in (("Kolom", "field"), ("Penandatangan (sertifikat)", "signer"),
                               ("Waktu yang dicantumkan", "signed_at"), ("Format", "format"),
                               ("Digest", "digest"), ("Integritas byte", "integrity"),
                               ("Validitas kriptografis", "cryptographic_validity"),
                               ("Sertifikat tepercaya", "certificate_trusted"),
                               ("Cakupan dokumen", "coverage"), ("Ringkasan", "summary")):
                print(f"{label}: {item[key]}")
    print("\nCatatan: waktu berasal dari klaim dokumen; hasil bukan penetapan legalitas atau status PSrE.")
    return 2 if has_errors else (1 if has_unsigned else 0)

if __name__ == "__main__":
    raise SystemExit(main())
