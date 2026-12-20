import datetime as dt
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from reportlab.pdfgen import canvas
from pyhanko.sign import signers
from pyhanko.sign.fields import SigFieldSpec
from pyhanko.sign.signers import PdfSignatureMetadata
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "tte_check.py"


def make_pdf(path: Path) -> None:
    doc = canvas.Canvas(str(path))
    doc.drawString(72, 720, "Dokumen uji sintetis")
    doc.save()


def make_signed_pdf(path: Path, directory: Path) -> None:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Signer Uji Sintetis")])
    now = dt.datetime.now(dt.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(issuer).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - dt.timedelta(days=1))
            .not_valid_after(now + dt.timedelta(days=30)).add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
            .sign(key, hashes.SHA256()))
    pfx = directory / "ephemeral-test-only.p12"
    pfx.write_bytes(serialization.pkcs12.serialize_key_and_certificates(
        b"synthetic test", key, cert, None, serialization.BestAvailableEncryption(b"test-only")))
    signer = signers.SimpleSigner.load_pkcs12(str(pfx), passphrase=b"test-only")
    unsigned = directory / "unsigned.pdf"
    make_pdf(unsigned)
    with unsigned.open("rb") as source, path.open("wb") as destination:
        signers.PdfSigner(PdfSignatureMetadata(field_name="Signature1"), signer,
                          new_field_spec=SigFieldSpec("Signature1")).sign_pdf(
                              IncrementalPdfFileWriter(source), output=destination)


class CliTests(unittest.TestCase):
    def test_unsigned_pdf_reports_no_signature(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "unsigned.pdf"
            make_pdf(path)
            run = subprocess.run([sys.executable, str(CLI), str(path)], text=True, capture_output=True)
            self.assertEqual(run.returncode, 1, run.stderr)
            self.assertIn("tidak ditemukan", run.stdout)

    def test_signed_pdf_detects_crypto_but_not_trust(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "signed.pdf"
            make_signed_pdf(path, Path(tmp))
            run = subprocess.run([sys.executable, str(CLI), str(path)], text=True, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
            self.assertIn("ditemukan (1)", run.stdout)
            self.assertIn("Signer Uji Sintetis", run.stdout)
            self.assertIn("Sertifikat tepercaya: False", run.stdout)
            self.assertIn("Validitas kriptografis: True", run.stdout)

    def test_json_output_is_machine_readable_for_unsigned_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "unsigned.pdf"
            make_pdf(path)
            run = subprocess.run([sys.executable, str(CLI), "--json", str(path)], text=True, capture_output=True)
            self.assertEqual(run.returncode, 1, run.stderr)
            result = json.loads(run.stdout)["results"][0]
            self.assertFalse(result["signature_found"])
            self.assertEqual(result["signature_count"], 0)
            self.assertEqual(result["signatures"], [])

    def test_json_output_contains_signature_details(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "signed.pdf"
            make_signed_pdf(path, Path(tmp))
            run = subprocess.run([sys.executable, str(CLI), str(path), "--json"], text=True, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
            result = json.loads(run.stdout)["results"][0]
            self.assertTrue(result["signature_found"])
            self.assertEqual(result["signature_count"], 1)
            self.assertTrue(result["signatures"][0]["cryptographic_validity"])

    def test_batch_signed_and_unsigned_json_keeps_both_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            signed = Path(tmp) / "signed.pdf"
            unsigned = Path(tmp) / "unsigned.pdf"
            make_signed_pdf(signed, Path(tmp))
            make_pdf(unsigned)
            run = subprocess.run([sys.executable, str(CLI), "--json", str(signed), str(unsigned)],
                                 text=True, capture_output=True)
            self.assertEqual(run.returncode, 1, run.stderr + run.stdout)
            results = json.loads(run.stdout)["results"]
            self.assertEqual(len(results), 2)
            self.assertTrue(results[0]["signature_found"])
            self.assertFalse(results[1]["signature_found"])

    def test_batch_keeps_valid_result_when_another_file_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            unsigned = Path(tmp) / "unsigned.pdf"
            make_pdf(unsigned)
            missing = Path(tmp) / "missing.pdf"
            run = subprocess.run([sys.executable, str(CLI), str(unsigned), str(missing)],
                                 text=True, capture_output=True)
            self.assertEqual(run.returncode, 2)
            self.assertIn("tidak ditemukan", run.stdout)
            self.assertIn("File tidak ditemukan", run.stdout)


if __name__ == "__main__":
    unittest.main()
