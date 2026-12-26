import hashlib
import io
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageDraw
from ENGINE.frost import frost, main


class FrostTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "input"
        self.result = self.root / "output"
        self.source.mkdir()
        self.image = self.source / "SH-0001.png"
        image = Image.new("RGBA", (1000, 1000))
        ImageDraw.Draw(image).rectangle((100, 250, 900, 750), fill=(20, 40, 70, 255))
        image.save(self.image)

    def call(self, *args):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return main([str(self.source), "--output", str(self.result), *args])

    def test_opaque_square_neutral_background(self):
        image = frost(self.image)
        self.assertEqual(image.mode, "RGB")
        self.assertEqual(image.size, (512, 512))
        self.assertGreater(min(image.getpixel((0, 0))), 235)
        self.assertLess(max(image.getpixel((256, 256))), 100)

    def test_preserves_original_and_skips_existing(self):
        before = hashlib.sha256(self.image.read_bytes()).hexdigest()
        self.assertEqual(self.call(), 0)
        target = self.result / "SH-0001.webp"
        with Image.open(target) as rendered:
            self.assertEqual(rendered.size, (512, 512))
        result_before = target.read_bytes()
        self.assertEqual(self.call("--strength", "0.018"), 0)
        self.assertEqual(target.read_bytes(), result_before)
        self.assertEqual(self.call("--strength", "0.018", "--overwrite"), 0)
        self.assertNotEqual(target.read_bytes(), result_before)
        self.assertEqual(hashlib.sha256(self.image.read_bytes()).hexdigest(), before)

    def test_duplicate_names_are_rejected_before_writing(self):
        Image.new("RGB", (100, 100), "white").save(self.source / "SH-0001.jpg")
        with self.assertRaises(SystemExit):
            self.call()
        self.assertFalse(list(self.result.glob("*.webp")))

    def test_corrupt_file_fails_without_stopping_others(self):
        (self.source / "broken.png").write_bytes(b"not an image")
        self.assertEqual(self.call(), 1)
        self.assertTrue((self.result / "SH-0001.webp").exists())
        self.assertFalse((self.result / "broken.webp").exists())

    def test_reject_same_output_directory(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main([str(self.source), "--output", str(self.source), "--overwrite"])
        self.assertTrue(self.image.exists())


if __name__ == "__main__":
    unittest.main()
