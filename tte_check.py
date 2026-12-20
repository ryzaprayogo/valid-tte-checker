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
    parser.add_argument("file", type=Path, help="file PDF yang akan diperiksa")
    parser.add_argument("--json", action="store_true", help="keluarkan hasil sebagai JSON")
    args = parser.parse_args()
    if not args.file.is_file():
        print(f"File tidak ditemukan: {args.file}", file=sys.stderr)
        return 2
    if args.file.suffix.lower() != ".pdf":
        print("Format belum didukung. Saat ini hanya PDF.", file=sys.stderr)
        return 2
    code, signatures = inspect_pdf(args.file)
    if code:
        if args.json:
            print(json.dumps({"file": str(args.file), "error": "Gagal membaca PDF."}, ensure_ascii=False))
        return code
    if args.json:
        print(json.dumps({
            "file": str(args.file),
            "signature_found": bool(signatures),
            "signature_count": len(signatures),
            "signatures": signatures,
            "note": "Waktu berasal dari klaim dokumen; sertifikat tepercaya memerlukan trust store. Bukan penetapan legalitas atau status PSrE.",
        }, ensure_ascii=False, indent=2))
        return 0 if signatures else 1
    if not signatures:
        print("Tanda tangan tertanam: tidak ditemukan")
        return 1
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
    print("\nCatatan: waktu berasal dari klaim dokumen; kepercayaan sertifikat memerlukan trust store yang sesuai.")
    print("Hasil ini bukan penetapan keabsahan hukum atau status PSrE.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
